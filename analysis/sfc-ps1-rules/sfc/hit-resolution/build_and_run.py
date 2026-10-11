"""Private bsnes fixture, original RNG and hit comparator slice.
Patched hit branches return at the first confirmed hit; later damage/critical
handling is intentionally excluded. No ROM or generated state may be published.
"""
import sys,os,json,hashlib,subprocess,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom
from hit_rules import resolve
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--rom',required=True,help='Exact user-owned SFC ROM')
parser.add_argument('--frontend',required=True,help='Existing approved game-probe executable')
parser.add_argument('--work-dir',required=True,help='Private fixture/output directory; never publish it')
parser.add_argument('--results',default='bsnes_results.json',help='Publishable numerical result JSON')
args=parser.parse_args()
root=Path(__file__).resolve().parent;private=Path(args.work_dir).resolve();private.mkdir(parents=True,exist_ok=True)
source=Path(args.rom).resolve();d=load_rom(source);r=bytearray(d)+bytearray([255])*(0x200000-len(d));code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(a):code.extend(b'\x8d'+int(a).to_bytes(2,'little'))
def stalong(a):code.extend(b'\x8f'+int(a).to_bytes(3,'little'))
def ldabs(a):code.extend(b'\xad'+int(a).to_bytes(2,'little'))
def initraw(raw,p):
    lda(p);sta(0x83);lda(raw);sta(0x1f00+((p-0x6e)&0x7e));lda(0);sta(0x1f00+((p-0x30)&0x7e))
cases=[]
# Simple direct bounded RNG calls validate the exact quotient/remainder routine.
for raw in (0,1,99,100,101,65535):
    p=126 if len(cases)%2 else 0;initraw(raw,p);lda(100);emit('22 2f ae 00')
    off=0x7e3000+len(cases)*8;stalong(off);ldabs(0x1f00+p);stalong(off+2);ldabs(0x83);stalong(off+4);lda(0);stalong(off+6)
    cases.append(dict(kind='direct_mod100',raw=raw,pointer=p,expected=[raw%100,raw,(p+2)&126,0]))
# Normal hit and counterattack use separate original comparator sites.
for direction in ('normal','counter'):
    for hit in (0,1,5,6,50,95,99,100,255):
        for raw in (0,1,4,5,49,50,94,95,98,99,100,101,65535):
            p=126 if len(cases)%2 else 0;initraw(raw,p)
            lda(0x0200);sta(0xe8c)
            lda(0)
            for a in (0xe84,0xe86,0x1387,0x1389,0x1907,0x1909,0x1607,0x1609):sta(a)
            lda(hit if direction=='normal' else hit<<8);sta(0xe96)
            lda(1234);sta(0xe92);lda(5678);sta(0xe94)
            emit('22 00 ff 02' if direction=='normal' else '22 04 ff 02')
            off=0x7e3000+len(cases)*8
            ldabs(0xe84 if direction=='normal' else 0xe86);stalong(off)
            ldabs(0xe92 if direction=='normal' else 0xe94);stalong(off+2)
            ldabs(0x1f00+p);stalong(off+4);ldabs(0x83);stalong(off+6)
            didhit=resolve(raw,hit);damage=1234 if direction=='normal' else 5678
            cases.append(dict(kind=direction,raw=raw,pointer=p,adjusted_hit=hit,expected_hit=didhit,expected=[0 if didhit else 0x20,damage if didhit else 0,raw,(p+2)&126]))
lda(0x4852);stalong(0x7e2f00);lda(len(cases));stalong(0x7e2f02);emit('80 fe')
assert len(code)<=0x8000,len(code)
# Code-only changes outside the original comparator/RNG slices.
r[0:4]=bytes.fromhex('5c 00 80 30')
r[0x180000:0x180000+len(code)]=code
r[0x17f00:0x17f08]=bytes.fromhex('20 6c da 6b 20 e2 db 6b')
r[0x15ad4:0x15ad7]=bytes.fromhex('c2 30 60')
r[0x15c4a:0x15c4d]=bytes.fromhex('c2 30 60')
spans={'normal_before_hit_branch':(0x15a6c,0x15ad4),'counter_before_hit_branch':(0x15be2,0x15c4a),'rng_step':(0x2dcf,0x2e06),'rng_mod100':(0x2e2f,0x2e5a),'caller_to_normal_hit':(0x1510c,0x1515d),'caller_to_counter_hit':(0x1516f,0x151af)}
checks={name:{'start':hex(a),'end_exclusive':hex(b),'source_sha256':hashlib.sha256(d[a:b]).hexdigest(),'fixture_sha256':hashlib.sha256(r[a:b]).hexdigest(),'unchanged':d[a:b]==r[a:b]} for name,(a,b) in spans.items()}
assert all(v['unchanged'] for v in checks.values())
(private/'fixture.sfc').write_bytes(r)
(private/'fixture.bml').write_text('''game
  label: Private SRW3 hit comparator fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''')
ipl=bytearray(64);ipl[:2]=bytes.fromhex('2f fe');ipl[62:]=bytes.fromhex('c0 ff');(private/'self-authored-smp-loop.rom').write_bytes(ipl);(private/'inputs.txt').write_text('')
frontend=Path(args.frontend).resolve()
cmd=['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(private/'fixture.sfc'),str(private/'fixture.bml'),str(private/'self-authored-smp-loop.rom'),'30',str(private/'run'),str(private/'inputs.txt')]
env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1'
result=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=30)
(private/'stdout.json').write_text(result.stdout);(private/'stderr.txt').write_text(result.stderr)
if result.returncode:raise RuntimeError(f'bsnes failed: {result.returncode}: {result.stderr}')
w=(private/'run.wram').read_bytes()
assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x4852,'completion marker missing'
assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
for i,c in enumerate(cases):
    c['actual_bsnes']=[int.from_bytes(w[0x3000+i*8+j*2:0x3000+i*8+j*2+2],'little') for j in range(4)]
    c['passed']=c['actual_bsnes']==c['expected']
meta={'source_sha256':hashlib.sha256(d).hexdigest(),'fixture_sha256':hashlib.sha256(r).hexdigest(),'frontend_sha256':hashlib.sha256(frontend.read_bytes()).hexdigest(),'frames':30,'bootstrap_bytes':len(code),'case_count':len(cases),'passed':sum(c['passed'] for c in cases),'spans':checks,'synthetic_patch_ranges':{'reset_trampoline':[0,4],'new_bootstrap':[0x180000,0x180000+len(code)],'call_adapters':[0x17f00,0x17f08],'stop_after_normal_hit':[0x15ad4,0x15ad7],'stop_after_counter_hit':[0x15c4a,0x15c4d]},'cases':cases}
Path(args.results).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({k:meta[k] for k in ('case_count','passed','frames','bootstrap_bytes')},indent=2));print(result.stderr)
assert meta['passed']==meta['case_count']
