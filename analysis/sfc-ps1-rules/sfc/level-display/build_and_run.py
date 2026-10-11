"""Private bsnes fixture: roster level -> growth -> working -> UI digit stream.
No game boot, experience awards or SRAM save/load routines are executed.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
from level_rules import load_rom,amuro_stats,decimal_queue,level_glyph_stream
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--frontend',required=True);p.add_argument('--work-dir',required=True);p.add_argument('--results',required=True);a=p.parse_args()
work=Path(a.work_dir).resolve();work.mkdir(parents=True,exist_ok=True);d=load_rom(a.rom);rom=bytearray(d)+bytearray([255])*(0x200000-len(d));code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(v):code.extend(b'\x8d'+int(v).to_bytes(2,'little'))
def save(v):code.extend(b'\x8f'+int(v).to_bytes(3,'little'))
def ldabs(v):code.extend(b'\xad'+int(v).to_bytes(2,'little'))
def put(addr,v):lda(v);sta(addr)
def savebyte(addr,out):ldabs(addr);emit('29 ff 00');save(out)
cases=[]
for raw in [0,1,2,9,10,50,98,99]:
    # Construct a single active roster entry: low byte pilot3, high byte level.
    for addr,val in [(0x10ed,3|(raw<<8)),(0x1271,0),(0x20,0),(0x16,0),(0x10,0),(0x1003,0),(0x1686,0)]:put(addr,val)
    emit('a2 00 00 a0 00 00 22 47 a5 00')
    out=0x7e3000+len(cases)*32
    savebyte(0x1587,out);ldabs(6);save(out+2)
    for j,addr in enumerate([0x1987,0x1986,0x1a07,0x1a06,0x1687]):savebyte(addr,out+4+j*2)
    # The original UI caller reads the just-copied working level, no arithmetic.
    put(0x85,0);put(0x87,0);put(0x200,0);put(0x202,0);emit('e2 30 a0 00 22 23 cb 01')
    for j,addr in enumerate([0x200,0x201,0x202]):savebyte(addr,out+14+j*2)
    ldabs(0x85);save(out+20)
    # Run original F5 handler at the actual template operand F5 82.
    put(0x1a,0xd101);put(0x1c,3);put(0x1e,0);emit('22 9f ce 00')
    emit('22 00 ff 00');save(out+22);emit('22 00 ff 00');save(out+24)
    ldabs(0x87);save(out+26)
    expected_queue=list(decimal_queue(raw));expected_queue+=([0]*(3-len(expected_queue)))
    stats=amuro_stats(d,raw);glyphs=list(level_glyph_stream(raw))
    cases.append({'raw_roster_level':raw,'pilot_id':3,'expected_stats':stats,'expected':[raw,raw,*stats.values(),*expected_queue,len(decimal_queue(raw)),*glyphs,len(decimal_queue(raw))]})
lda(0x4c56);save(0x7e2f00);lda(len(cases));save(0x7e2f02);emit('80 fe');assert len(code)<0x8000
rom[0:4]=bytes.fromhex('5c008030');rom[0x180000:0x180000+len(code)]=code
rom[0x258a]=0x6b;rom[0xcb2a:0xcb2d]=bytes.fromhex('c2306b');rom[0x4804]=0x6b;rom[0x7f00:0x7f04]=bytes.fromhex('209ecd6b')
spans={'roster_growth_working_bridge':(0x2547,0x258a),'growth_dispatch_and_core':(0x2669,0x2739),'growth_tables':(0x22ab7,0x22f21),'pilot3_pointer':(0x20006,0x20008),'pilot3_record':(0x20182,0x2019a),'ui_level_to_decimal':(0xcb23,0xcb2a),'decimal_formatter':(0x2b8b,0x2bc9),'queue_write':(0x2ad7,0x2aee),'queue_read':(0x2b13,0x2b2a),'f5_numeric_consumer':(0x4e9f,0x4ecf),'numeric_glyph_fetch':(0x4d9e,0x4dc6),'level_template_label_and_format':(0x1d0fc,0x1d102)}
checks={n:{'file_start':hex(lo),'file_end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]}for n,(lo,hi)in spans.items()};assert all(x['unchanged']for x in checks.values())
(work/'fixture.sfc').write_bytes(rom);(work/'fixture.bml').write_text('''game
  label: Private SRW3 level display fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''');ipl=bytearray(64);ipl[:2]=bytes.fromhex('2ffe');ipl[62:]=bytes.fromhex('c0ff');(work/'self-authored-smp-loop.rom').write_bytes(ipl);(work/'inputs.txt').write_text('')
frontend=Path(a.frontend).resolve();env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1';r=subprocess.run(['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(work/'fixture.sfc'),str(work/'fixture.bml'),str(work/'self-authored-smp-loop.rom'),'20',str(work/'run'),str(work/'inputs.txt')],env=env,capture_output=True,text=True,timeout=30)
(work/'stdout.json').write_text(r.stdout);(work/'stderr.txt').write_text(r.stderr)
if r.returncode:raise RuntimeError(r.stderr)
w=(work/'run.wram').read_bytes();assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x4c56;assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
for i,c in enumerate(cases):c['actual_bsnes']=[int.from_bytes(w[0x3000+i*32+j*2:0x3002+i*32+j*2],'little')for j in range(len(c['expected']))];c['passed']=c['actual_bsnes']==c['expected']
meta={'source_sha256':hashlib.sha256(d).hexdigest(),'fixture_sha256':hashlib.sha256(rom).hexdigest(),'frontend_sha256':hashlib.sha256(frontend.read_bytes()).hexdigest(),'frames':20,'bootstrap_bytes':len(code),'case_count':len(cases),'passed':sum(c['passed']for c in cases),'output_fields':['working_level','growth_steps','control','accuracy','attack','reaction','sp','queue_length_byte','queue_first_digit','queue_second_digit_or_0','queue_write_pointer','glyph1','glyph2','queue_read_pointer'],'spans':checks,'private_patch_ranges':{'reset':[0,4],'bootstrap':[0x180000,0x180000+len(code)],'after_working_copy_sink':[0x258a,0x258b],'after_ui_decimal_sink':[0xcb2a,0xcb2d],'after_f5_handler_sink':[0x4804,0x4805],'glyph_fetch_adapter':[0x7f00,0x7f04]},'cases':cases}
Path(a.results).write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k]for k in ['case_count','passed','bootstrap_bytes']}));assert all(c['passed']for c in cases),[c for c in cases if not c['passed']]
