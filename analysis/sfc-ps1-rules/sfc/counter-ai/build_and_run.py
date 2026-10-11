"""Private bounded bsnes fixture for original SFC counter-policy decision code."""
import argparse,sys,os,json,hashlib,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom
from counter_rules import choose
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rom',required=True);ap.add_argument('--frontend',required=True);ap.add_argument('--work-dir',required=True);ap.add_argument('--results',default='bsnes_results.json');a=ap.parse_args()
work=Path(a.work_dir).resolve();work.mkdir(parents=True,exist_ok=True);d=load_rom(a.rom);rom=bytearray(d)+bytearray([255])*(0x200000-len(d))
code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(v):code.extend(b'\x8d'+int(v).to_bytes(2,'little'))
def save(v):code.extend(b'\x8f'+int(v).to_bytes(3,'little'))
def ldabs(v):code.extend(b'\xad'+int(v).to_bytes(2,'little'))
base=dict(policy=0xc0,predicted_damage=200,working_damage=201,current_hp=1000,maximum_hp=2000,armor_raw=41,intuition_raw=200,working_hit=99,weapon_flags=0xc0)
rawcases=[]
for armor,intuition in [(40,199),(40,200),(40,201),(41,200),(41,204),(41,205),(42,205),(0,0),(255,255)]:rawcases.append((f'armor{armor}_intuition{intuition}',dict(armor_raw=armor,intuition_raw=intuition),0,60))
for damage,hp in [(200,100),(200,101),(201,100),(201,101),(201,102),(199,100),(199,101),(0,0),(0,1),(65535,32768),(65535,32769)]:rawcases.append((f'damage{damage}_hp{hp}',dict(predicted_damage=damage,working_damage=damage,current_hp=hp,maximum_hp=max(hp,2000),armor_raw=100,intuition_raw=0),0,60))
for status in (0,0x400):
    for reaction in (0,255):rawcases.append((f'focusflag{status}_reaction{reaction}',{},status,reaction))
for hit in (0,100,255):rawcases.append((f'hit_input{hit}',dict(working_hit=hit),0,60))
rawcases += [('mode00',dict(policy=0),0,60),('mode80_below',dict(policy=0x80,current_hp=99,maximum_hp=201),0,60),('mode80_equal',dict(policy=0x80,current_hp=100,maximum_hp=201),0,60),('mode80_above',dict(policy=0x80,current_hp=101,maximum_hp=201),0,60),('mode40_lethal',dict(policy=0x40,predicted_damage=201,current_hp=201),0,60),('mode40_nonlethal',dict(policy=0x40,predicted_damage=201,current_hp=202),0,60),('separate_working_damage',dict(predicted_damage=200,working_damage=1001,current_hp=101),0,60)]
cases=[]
for name,changes,focus,reaction in rawcases:
    v={**base,**changes};status=v['policy']|focus
    fields={0xe8d:2,0xeda:v['weapon_flags'],0xee7:v['predicted_damage'],0xe92:v['working_damage'],0xe96:v['working_hit'],0x1808:v['current_hp'],0x1888:v['maximum_hp'],0x1a89:v['armor_raw'],0x1908:v['intuition_raw'],0x1a08:reaction,0x1388:status,0xed6:status&0xfcc0}
    for addr,value in fields.items():lda(value);sta(addr)
    lda(0);save(0x7e2f20);emit('22 00 ff 02')
    off=0x7e3000+len(cases)*10
    for j,addr in enumerate((0xe84,0xe92,0xe96)):ldabs(addr);save(off+j*2)
    emit('af 20 2f 7e');save(off+6);ldabs(0x1908);save(off+8)
    expected=choose(**v);cases.append({'name':name,'input':v,'focus_flag_0400':bool(focus),'reaction_raw':reaction,'expected':list(expected.values())})
lda(0x4152);save(0x7e2f00);lda(len(cases));save(0x7e2f02);emit('80 fe');assert len(code)<0x8000
rom[0:4]=bytes.fromhex('5c 00 80 30');rom[0x180000:0x180000+len(code)]=code;rom[0x17f00:0x17f04]=bytes.fromhex('20 66 d6 6b')
# Stop only when dispatch would leave the scoped choice routine for weapon AI.
patches={'reset_trampoline':[0,4],'same_bank_call_adapter':[0x17f00,0x17f04],'bootstrap':[0x180000,0x180000+len(code)]}
for route,off in ((1,0x156d6),(2,0x1572a),(3,0x157a3)):
    rom[off:off+8]=b'\xa9'+route.to_bytes(2,'little')+bytes.fromhex('8f 20 2f 7e 60');patches[f'out_of_scope_route{route}']=[off,off+8]
spans={'policy_and_defend_evade':(0x15666,0x156d6),'attacker_effective_intuition':(0x1b7a,0x1b98),'defender_effective_intuition':(0x1c28,0x1c45),'focus_flag_setter_and_sp_cost':(0x16a21,0x16a58),'main_call_order':(0x1513b,0x1515d)}
checks={k:{'start':hex(lo),'end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]} for k,(lo,hi) in spans.items()};assert all(x['unchanged'] for x in checks.values())
(work/'fixture.sfc').write_bytes(rom);(work/'fixture.bml').write_text('''game
  label: Private SRW3 defend evade fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''');ipl=bytearray(64);ipl[:2]=bytes.fromhex('2f fe');ipl[62:]=bytes.fromhex('c0 ff');(work/'self-authored-smp-loop.rom').write_bytes(ipl);(work/'inputs.txt').write_text('')
frontend=Path(a.frontend).resolve();cmd=['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(work/'fixture.sfc'),str(work/'fixture.bml'),str(work/'self-authored-smp-loop.rom'),'10',str(work/'run'),str(work/'inputs.txt')]
env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1';run=subprocess.run(cmd,env=env,text=True,capture_output=True,timeout=30);(work/'stdout.json').write_text(run.stdout);(work/'stderr.txt').write_text(run.stderr)
if run.returncode:raise RuntimeError(run.stderr)
w=(work/'run.wram').read_bytes();assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x4152;assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
for i,c in enumerate(cases):c['actual_bsnes']=[int.from_bytes(w[0x3000+i*10+j*2:0x3000+i*10+j*2+2],'little') for j in range(5)];c['passed']=c['actual_bsnes']==c['expected']
meta={'source_sha256':hashlib.sha256(d).hexdigest(),'fixture_sha256':hashlib.sha256(rom).hexdigest(),'frontend_sha256':hashlib.sha256(frontend.read_bytes()).hexdigest(),'frames':10,'bootstrap_bytes':len(code),'case_count':len(cases),'passed':sum(c['passed'] for c in cases),'output_order':['flags','working_damage','working_hit','out_of_scope_route','raw_intuition'],'spans':checks,'private_patch_ranges':patches,'cases':cases}
Path(a.results).write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k] for k in ['case_count','passed','bootstrap_bytes']},indent=2));assert all(c['passed'] for c in cases),[c for c in cases if not c['passed']]
