"""Bounded original-name-consumer, weapon-list and glyph-transfer bsnes fixtures.
Needs an owned exact ROM and the already approved game-probe frontend.
The work directory contains private ROM/font/WRAM/state material; do not publish it.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
from name_evidence import load_rom,evidence,SELECTIONS,SPANS,resolve_name,cpu_to_rom
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',required=True);p.add_argument('--frontend',required=True);p.add_argument('--work-dir',required=True);p.add_argument('--results',required=True)
a=p.parse_args();work=Path(a.work_dir).resolve();work.mkdir(parents=True,exist_ok=True)
d=load_rom(a.rom);ev=evidence(d);rom=bytearray(d)+bytearray([255])*(0x200000-len(d))
code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(v):code.extend(b'\x8d'+int(v).to_bytes(2,'little'))
def save(v):code.extend(b'\x8f'+int(v).to_bytes(3,'little'))
def ldabs(v):code.extend(b'\xad'+int(v).to_bytes(2,'little'))
cases=[]
for label,key in SELECTIONS:
    lda(key);emit('22 cd c7 00') # original resolver; boundary after it returns via one-byte sink.
    off=0x7e3000+len(cases)*8;ldabs(0x1a);save(off);ldabs(0x1c);emit('29 ff 00');save(off+2)
    expected=int(resolve_name(d,key)['string_cpu'],16)
    cases.append({'kind':'name_pointer','label':label,'name_key':hex(key),'expected':expected,'wram_offset':hex(off&0x1ffff)})
# Original unit -> weapon-list producer. Its native RTL is untouched.
lda(39);sta(0x1606);lda(0);sta(0x1587);emit('a0 00 00 22 46 97 00');save(0x7e3080)
for i in range(5):
    code.extend(b'\xaf'+(0x7f7c00+i*2).to_bytes(3,'little'));save(0x7e3082+i*2)
cases.append({'kind':'unit_weapon_list','unit_id':39,'expected_count':5,'expected_words':[int(x['raw'],16)&0x3fff for x in ev['gundam_weapon_entries']]})
# Original small glyph renderer, normal non-half-cell branch; directly initializes its observed context.
font=int(ev['font']['base_cpu'],16)
for addr,v in [(0xf4,font&65535),(0xf6,font>>16),(0xf7,(font+8)&65535),(0xf9,font>>16),(0xe20,0),(0xe1a,0)]:lda(v);sta(addr)
for i,g in enumerate(ev['font']['selected_glyphs']):
    glyph=int(g['code'],16);lda(0);sta(0xe1c);lda(glyph);emit('22 0e c9 00')
    # Copy only the 16 bitmap bytes from output plane 0 to a separate private buffer.
    emit('e2 20')
    for j in range(16):
        code.extend(b'\xaf'+(0x7f8000+j*2).to_bytes(3,'little'));save(0x7e3100+i*16+j)
    emit('c2 30')
    cases.append({'kind':'glyph_transfer','glyph':hex(glyph),'reading':g['reading'],'expected_sha256':g['sha256'],'wram_offset':hex(0x3100+i*16)})
lda(0x4e4d);save(0x7e2f00);lda(len(cases));save(0x7e2f02);emit('80 fe')
assert len(code)<0x8000
rom[0:4]=bytes.fromhex('5c008030');rom[0x180000:0x180000+len(code)]=code
rom[0x47f1]=0x6b # boundary sink replaces first downstream instruction; resolver ends before this byte.
checks={n:{'file_start':hex(lo),'file_end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]}for n,(lo,hi)in SPANS.items()}
# Include selected record/name/glyph data in unchanged assertions, without publishing their bytes.
for x in ev['selected_names']:
    lo=int(x['string_file'],16);hi=lo+len(bytes.fromhex(x['string_bytes']))+1
    checks['name_'+x['label']]={'file_start':hex(lo),'file_end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]}
for name,lo,hi in [('unit_record',0x215dc,0x215fe),('selected_font_region',0x80856,0x81656)]:
    checks[name]={'file_start':hex(lo),'file_end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]}
assert all(x['unchanged']for x in checks.values())
(work/'fixture.sfc').write_bytes(rom)
(work/'fixture.bml').write_text('''game
  label: Private SRW3 name mapping fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''')
ipl=bytearray(64);ipl[:2]=bytes.fromhex('2ffe');ipl[62:]=bytes.fromhex('c0ff');(work/'self-authored-smp-loop.rom').write_bytes(ipl);(work/'inputs.txt').write_text('')
frontend=Path(a.frontend).resolve();env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1'
cmd=['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(work/'fixture.sfc'),str(work/'fixture.bml'),str(work/'self-authored-smp-loop.rom'),'20',str(work/'run'),str(work/'inputs.txt')]
r=subprocess.run(cmd,env=env,text=True,capture_output=True,timeout=30)
(work/'stdout.json').write_text(r.stdout);(work/'stderr.txt').write_text(r.stderr)
if r.returncode:raise RuntimeError(f'bsnes failed {r.returncode}: {r.stderr}')
w=(work/'run.wram').read_bytes();assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x4e4d
assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
for c in cases:
    if c['kind']=='name_pointer':
        off=int(c['wram_offset'],16);c['actual_bsnes']=int.from_bytes(w[off:off+3],'little');c['passed']=c['actual_bsnes']==c['expected']
    elif c['kind']=='unit_weapon_list':
        c['actual_count']=int.from_bytes(w[0x3080:0x3082],'little');c['actual_words']=[int.from_bytes(w[0x3082+i*2:0x3084+i*2],'little')for i in range(5)];c['passed']=c['actual_count']==c['expected_count'] and c['actual_words']==c['expected_words']
    else:
        off=int(c['wram_offset'],16);c['actual_bsnes_sha256']=hashlib.sha256(w[off:off+16]).hexdigest();c['passed']=c['actual_bsnes_sha256']==c['expected_sha256']
meta={'source_sha256':hashlib.sha256(d).hexdigest(),'fixture_sha256':hashlib.sha256(rom).hexdigest(),'frontend_sha256':hashlib.sha256(frontend.read_bytes()).hexdigest(),'frames':20,'bootstrap_bytes':len(code),'case_count':len(cases),'passed':sum(c['passed']for c in cases),'counts':{kind:sum(c['kind']==kind for c in cases)for kind in ['name_pointer','unit_weapon_list','glyph_transfer']},'spans':checks,'private_patch_ranges':{'reset_trampoline':[0,4],'resolver_boundary_return':[0x47f1,0x47f2],'appended_bootstrap':[0x180000,0x180000+len(code)]},'cases':cases}
Path(a.results).write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:meta[k]for k in ['case_count','passed','counts','bootstrap_bytes']}));assert all(c['passed']for c in cases),[c for c in cases if not c['passed']]
