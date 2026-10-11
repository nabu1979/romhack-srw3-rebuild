"""Small original-command bsnes fixture for focus preparation and hit overrides.
Inputs and output files under --work-dir are PRIVATE, not publication artifacts.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom
from spirit_hit_rules import effective_intuition,prepared_hit,adjusted_hit
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--frontend',required=True);p.add_argument('--work-dir',required=True);p.add_argument('--results',required=True);a=p.parse_args()
work=Path(a.work_dir).resolve();work.mkdir(parents=True,exist_ok=True);d=load_rom(a.rom);rom=bytearray(d)+bytearray([255])*(0x200000-len(d))
code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(v):code.extend(b'\x8d'+int(v).to_bytes(2,'little'))
def save(v):code.extend(b'\x8f'+int(v).to_bytes(3,'little'))
def ldabs(v):code.extend(b'\xad'+int(v).to_bytes(2,'little'))
def put(addr,value):lda(value);sta(addr)
def byte(addr,value):emit('e2 20');code.extend(bytes((0xa9,value)));sta(addr);emit('c2 20')
def capture(addrs):
    off=0x7e3000+len(cases)*16
    for j,addr in enumerate(addrs):ldabs(addr);save(off+j*2)
def rng(raw1,raw2=None):
    put(0x83,0)
    for ptr,raw in [(0,raw1)]+([(2,raw2)]if raw2 is not None else[]):
        put(0x1f00+((ptr-0x6e)&126),raw);put(0x1f00+((ptr-0x30)&126),0)
cases=[]
# Status setters stop at EA40, after status update but before SP/event continuation.
for index,entry,bit in [(9,0xe9d6,0x1000),(10,0xe9ef,0x0800),(12,0xea21,0x0400)]:
    for initial in (0,0x0200):
        put(0xe82,0);put(0x1386,initial);code.extend(b'\x22'+(0x020000|entry).to_bytes(3,'little'))
        capture([0x1386]);cases.append(dict(kind='status_producer',index=index,initial=initial,expected=[initial|bit]))
# Focus saturation and additive position in the attacker/defender preparation.
for direction in ('attacker','defender'):
    for raw,status in [(200,0),(200,0x400),(205,0x400),(206,0x400),(255,0),(255,0x400),(0,0),(0,0x400)]:
        put(0x1386,status);byte(0x1906,raw);byte(0x1986,50);byte(0x1a86,100);byte(0x1606,39);put(0xed4,80)
        emit('e2 30 a0 00');emit('22 69 9b 00'if direction=='attacker'else'22 28 9c 00')
        addr=0xec8 if direction=='attacker'else 0xed4;capture([addr]);cases.append(dict(kind='focus_preparation',direction=direction,raw=raw,status=hex(status),expected=[(50 if direction=='attacker'else 80)+effective_intuition(raw,status)]))
base=dict(accuracy=50,limit=100,intuition=200,attacker_status=0,defense_base=80,defender_intuition=200,defender_status=0,weapon_accuracy=100,size_percent=100,tile_percent=100)
vectors=[('plain',{},False),('attacker_focus',dict(attacker_status=0x400),False),('defender_focus',dict(defender_status=0x400),False),('both_focus',dict(attacker_status=0x400,defender_status=0x400),False),('focus_saturation',dict(intuition=240,attacker_status=0x400),False),('evade',{},True),('focus_then_evade',dict(attacker_status=0x400),True),('sure_hit_after_evade',dict(attacker_status=0x1400),True),('flash_after_focus_evade',dict(attacker_status=0x400,defender_status=0x800),True),('flash_beats_sure_hit',dict(attacker_status=0x1400,defender_status=0xc00),True),('cap255_then_evade',dict(accuracy=255,limit=255,intuition=255,defense_base=0,defender_intuition=0),True),('uncapped100',dict(accuracy=255,limit=255,intuition=255,defense_base=0,defender_intuition=0),False)]
for name,changes,evade in vectors:
    f={**base,**changes};expect=prepared_hit(**f)
    put(0x1386,f['attacker_status']);put(0x1388,f['defender_status'])
    for addr,val in [(0x1906,f['intuition']),(0x1908,f['defender_intuition']),(0x1986,f['accuracy']),(0x1a86,f['limit']),(0x1608,39),(0x1909,0)]:byte(addr,val)
    emit('e2 30 a0 00 22 69 9b 00');put(0xed4,f['defense_base']);emit('e2 30 a0 02 22 28 9c 00')
    put(0xed8,f['size_percent']);byte(0xee4,f['weapon_accuracy']);byte(0xee5,f['tile_percent']);emit('22 cf 9d 00')
    ldabs(0xee9);sta(0xe96);put(0xe8c,0x0200);put(0xe84,0);put(0xe92,1234)
    if evade:emit('22 08 ff 02')
    # Disable unrelated capability branch, then run original override and RNG comparator.
    byte(0x1909,0);rng(99);emit('22 00 ff 02')
    capture([0xec8,0xed4,0xee9,0xe96,0xe84,0xe92,0x83]);adj=adjusted_hit(expect['hit_core'],f['attacker_status'],f['defender_status'],evade=evade);hit=99<adj
    cases.append(dict(kind='focus_core_evade_override',name=name,input=f,evade=evade,raw_rng=99,expected=[expect['attacker_accuracy'],expect['defender_evasion'],expect['hit_core'],adj,(0x200 if evade else 0)|(0 if hit else (0x120 if evade else 0x20)),1234 if hit else 0,2]))
# Both call directions, all four override combinations. Zero still consumes a draw.
for direction in ('normal','counter'):
    for atk,defn in [(0,0),(0x1000,0),(0,0x800),(0x1000,0x800)]:
        first,second=(atk,defn)if direction=='normal'else(defn,atk)
        put(0x1386,first);put(0x1388,second);put(0xe8c,0x0200);put(0xe84,0);put(0xe86,0);byte(0x1907,0);byte(0x1909,0)
        put(0xe96,99 if direction=='normal'else 99<<8);put(0xe92,1234);put(0xe94,5678);rng(99);emit('22 00 ff 02'if direction=='normal'else'22 04 ff 02')
        capture([0xe96,0xe84 if direction=='normal'else 0xe86,0xe92 if direction=='normal'else 0xe94,0x83]);adj=adjusted_hit(99,atk,defn);hit=99<adj
        cases.append(dict(kind='direction_override',direction=direction,attacker_status=hex(atk),defender_status=hex(defn),expected=[adj if direction=='normal'else adj<<8,0 if hit else 0x20,(1234 if direction=='normal'else 5678)if hit else 0,2]))
# Capability's successful zero is earlier than both status overrides; no UI label claimed.
for atk,defn in [(0,0),(0x1000,0),(0,0x800),(0x1000,0x800)]:
    for addr,val in [(0x1386,atk),(0x1388,defn),(0xe8c,0x0200),(0xe84,0),(0xe96,99),(0xe92,1234)]:put(addr,val)
    byte(0x1909,4);byte(0x1609,130);rng(1,99);emit('22 00 ff 02');capture([0xe96,0xe84,0xe92,0x83]);adj=adjusted_hit(99,atk,defn,capability_zero=True);hit=99<adj
    cases.append(dict(kind='prior_capability_zero',attacker_status=hex(atk),defender_status=hex(defn),raw_rng=[1,99],expected=[adj,0x4000|(0 if hit else 0x20),1234 if hit else 0,4]))
lda(0x5348);save(0x7e2f00);lda(len(cases));save(0x7e2f02);emit('80 fe');assert len(code)<0x8000
rom[0:4]=bytes.fromhex('5c008030');rom[0x180000:0x180000+len(code)]=code
rom[0x17f00:0x17f0c]=bytes.fromhex('206cda6b20e2db6b20ccd66b')
rom[0x15ad4:0x15ad7]=bytes.fromhex('c23060');rom[0x15c4a:0x15c4d]=bytes.fromhex('c23060');rom[0x16a40]=0x6b
spans={'attacker_focus_preparation':(0x1b69,0x1b98),'defender_focus_preparation_and_size':(0x1c28,0x1c5e),'hit_core':(0x1dcf,0x1e1b),'evade_half':(0x156cc,0x156d6),'normal_override_and_compare':(0x15a6c,0x15ad4),'counter_override_and_compare':(0x15be2,0x15c4a),'status_setters':(0x169d6,0x16a40),'rng':(0x2dcf,0x2e5a),'multiply16x8':(0x31d1,0x31ff),'divide100':(0x3444,0x3476),'normal_and_counter_call_order':(0x1510c,0x151af),'unit_size_helper':(0x1683,0x169b),'selected_unit_pointer':(0x21010,0x21012),'selected_unit_record':(0x215dc,0x215fe)}
checks={n:{'file_start':hex(lo),'file_end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]}for n,(lo,hi)in spans.items()};assert all(x['unchanged']for x in checks.values())
(work/'fixture.sfc').write_bytes(rom);(work/'fixture.bml').write_text('''game
  label: Private SRW3 spirit hit fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''');ipl=bytearray(64);ipl[:2]=bytes.fromhex('2ffe');ipl[62:]=bytes.fromhex('c0ff');(work/'self-authored-smp-loop.rom').write_bytes(ipl);(work/'inputs.txt').write_text('')
frontend=Path(a.frontend).resolve();env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1'
r=subprocess.run(['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(work/'fixture.sfc'),str(work/'fixture.bml'),str(work/'self-authored-smp-loop.rom'),'20',str(work/'run'),str(work/'inputs.txt')],env=env,text=True,capture_output=True,timeout=30)
(work/'stdout.json').write_text(r.stdout);(work/'stderr.txt').write_text(r.stderr)
if r.returncode:raise RuntimeError(r.stderr)
w=(work/'run.wram').read_bytes();assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x5348,'No completion marker';assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
for i,c in enumerate(cases):c['actual_bsnes']=[int.from_bytes(w[0x3000+i*16+j*2:0x3002+i*16+j*2],'little')for j in range(len(c['expected']))];c['passed']=c['actual_bsnes']==c['expected']
meta={'source_sha256':hashlib.sha256(d).hexdigest(),'fixture_sha256':hashlib.sha256(rom).hexdigest(),'frontend_sha256':hashlib.sha256(frontend.read_bytes()).hexdigest(),'frames':20,'bootstrap_bytes':len(code),'case_count':len(cases),'passed':sum(c['passed']for c in cases),'spans':checks,'private_patch_ranges':{'reset':[0,4],'bootstrap':[0x180000,0x180000+len(code)],'same_bank_adapters':[0x17f00,0x17f0c],'normal_after_hit_sink':[0x15ad4,0x15ad7],'counter_after_hit_sink':[0x15c4a,0x15c4d],'before_sp_event_sink':[0x16a40,0x16a41]},'output_fields_by_kind':{'status_producer':['status_word'],'focus_preparation':['prepared_component'],'focus_core_evade_override':['attacker_accuracy','defender_evasion','hit_core','hit_working_word','action_flags','working_damage','rng_pointer'],'direction_override':['hit_working_word','action_flags','working_damage','rng_pointer'],'prior_capability_zero':['hit_working_word','action_flags','working_damage','rng_pointer']},'cases':cases}
Path(a.results).write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k]for k in ['case_count','passed','bootstrap_bytes']}));assert all(c['passed']for c in cases),[c for c in cases if not c['passed']]
