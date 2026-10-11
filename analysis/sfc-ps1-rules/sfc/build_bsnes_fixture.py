"""Generate PRIVATE test cartridge from an exact user-owned ROM.
Only the self-authored generator/results may be published, never fixture.sfc.
CPU routine bytes and original sampled real-unit records remain unmodified.
"""
from pathlib import Path
from sfc_rules import *
import json,hashlib,argparse,os,subprocess
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--rom',required=True,help='Exact user-owned SFC ROM')
parser.add_argument('--work-dir',required=True,help='Private fixture/output directory; never publish it')
parser.add_argument('--frontend',help='Existing approved game-probe executable; omit to generate only')
parser.add_argument('--results',default='bsnes_results.json',help='Publishable numerical result JSON when --frontend is supplied')
args=parser.parse_args()
p=Path(args.work_dir).resolve();p.mkdir(parents=True,exist_ok=True)
d=load_rom(args.rom);rom=bytearray(d)+bytearray([0xff])*(0x200000-len(d))
cases=[]
for uid in (1,2,3,31,32):
    b=unit_fields(d,uid)
    for packed in (0,1,7,0xfff,0xffff):cases.append(dict(kind='real_unit',unit_id=uid,base=b,packed=packed,expected=upgrade(b,packed)))
for b,packed in [(dict(hp=64000,en=250,limit=254,armor_raw=253),0xfff),
                 (dict(hp=65535,en=255,limit=255,armor_raw=255),0xfff),
                 (dict(hp=0,en=0,limit=0,armor_raw=0),0),
                 (dict(hp=0,en=0,limit=0,armor_raw=0),0xfff),
                 (dict(hp=9900,en=250,limit=254,armor_raw=254),1),
                 (dict(hp=63435,en=185,limit=185,armor_raw=220),0xfff),
                 (dict(hp=63436,en=186,limit=186,armor_raw=221),0xfff),
                 (dict(hp=65534,en=254,limit=254,armor_raw=254),0),
                 (dict(hp=1000,en=100,limit=100,armor_raw=10),0xf000),
                 (dict(hp=1000,en=100,limit=100,armor_raw=10),0xffff)]:
    cases.append(dict(kind='synthetic_WRAM_record',unit_id=0xcf,base=b,packed=packed,expected=upgrade(b,packed)))
# ID 207 is deliberately routed to $04:0400, a low WRAM mirror. All synthetic
# base fields are initialized by our bootstrap, never taken from proprietary data.
rom[0x21160:0x21162]=(0x0400).to_bytes(2,'little')
code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(a):code.extend(b'\x8d'+int(a).to_bytes(2,'little'))
def stalong(a):code.extend(b'\x8f'+int(a).to_bytes(3,'little'))
for i,c in enumerate(cases):
    if c['kind'].startswith('synthetic'):
        b=c['base'];lda(b['armor_raw']|(b['limit']<<8));sta(0x411);lda(b['en']);sta(0x413);lda(b['hp']);sta(0x414)
    lda(c['packed']);sta(0x18);lda(c['unit_id']);emit('22 2a aa 00')
    for j,a in enumerate((8,10,12,14)):
        code.extend(bytes((0xa5,a)));stalong(0x7e3000+i*8+j*2)
lda(0x5352);stalong(0x7e2f00);lda(len(cases));stalong(0x7e2f02);emit('80 fe')
assert len(code)<0x8000
rom[0:4]=bytes.fromhex('5c 00 80 30')
rom[0x180000:0x180000+len(code)]=code
# Reset vector already $8000. Header/cartridge data are not auto-detected:
# the explicit ROM-only manifest is used by the fixed bsnes frontend.
(p/'fixture.sfc').write_bytes(rom)
(p/'fixture.bml').write_text('''game
  label: Private SRW3 arithmetic fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''')
ipl=bytearray(64);ipl[:2]=bytes.fromhex('2f fe');ipl[62:]=bytes.fromhex('c0 ff');(p/'self-authored-smp-loop.rom').write_bytes(ipl)
(p/'inputs.txt').write_text('')
meta={'case_count':len(cases),'bootstrap_bytes':len(code),'input_sha256':sha256(d).hexdigest(),'private_fixture_sha256':sha256(rom).hexdigest(),'frontend':'existing game-probe; SFC_OBSERVER_OFF=1','private_fixture_changes':{'reset_trampoline':[0,4],'synthetic_pointer_slot':[0x21160,0x21162],'self_authored_bootstrap':[0x180000,0x180000+len(code)],'append_fill':[len(d),len(rom)]},'routine_spans_unchanged':{name:sha256(d[int(v['start'],16):int(v['end_exclusive'],16)]).hexdigest()==sha256(rom[int(v['start'],16):int(v['end_exclusive'],16)]).hexdigest() for name,v in evidence(d)['spans'].items()},'cases':cases}
assert all(meta['routine_spans_unchanged'].values())
(p/'expected.json').write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({k:meta[k] for k in ['case_count','bootstrap_bytes','routine_spans_unchanged']},indent=2))

if args.frontend:
    frontend=Path(args.frontend).resolve()
    cmd=['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(p/'fixture.sfc'),str(p/'fixture.bml'),str(p/'self-authored-smp-loop.rom'),'4',str(p/'run'),str(p/'inputs.txt')]
    env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1'
    result=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=30)
    (p/'stdout.json').write_text(result.stdout);(p/'stderr.txt').write_text(result.stderr)
    if result.returncode:raise RuntimeError(f'bsnes failed: {result.returncode}: {result.stderr}')
    w=(p/'run.wram').read_bytes()
    assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x5352
    assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
    for i,c in enumerate(meta['cases']):
        c['actual_bsnes']={k:int.from_bytes(w[0x3000+i*8+j*2:0x3000+i*8+j*2+2],'little') for j,k in enumerate(['hp','en','limit','armor_raw'])}
        c['passed']=c['actual_bsnes']==c['expected']
    assert all(c['passed'] for c in meta['cases'])
    meta['result']='PASS';meta['frontend_sha256']=hashlib.sha256(frontend.read_bytes()).hexdigest();meta['frames']=4
    Path(args.results).write_text(json.dumps(meta,indent=2)+'\n')
    print(f"Independent bsnes: {sum(c['passed'] for c in meta['cases'])}/{len(cases)} PASS")
