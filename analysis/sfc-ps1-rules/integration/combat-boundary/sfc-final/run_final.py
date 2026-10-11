"""Run unchanged ordinary SFC resolution in a fresh PRIVATE bsnes fixture directory.
No download/build/install. --frontend is the explicit final_frontend.cpp binary.
ROM, WRAM and fixture files are PRIVATE. Only --results is publishable.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
from final_damage import ordinary_final,critical_outcome,PAIRED_CORE,vectors
from inspect_final import load_rom,SPANS,write_new_json

def build(d):
 rom=bytearray(d)+bytearray([255])*(0x200000-len(d))
 code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
 def emit(h):code.extend(bytes.fromhex(h))
 def lda(v):code.extend(b'\xa9'+v.to_bytes(2,'little'))
 def sta(addr):code.extend(b'\x8d'+addr.to_bytes(2,'little'))
 def get(addr):code.extend(b'\xad'+addr.to_bytes(2,'little'))
 def put(addr,v):lda(v);sta(addr)
 def byte(addr,v):emit('e2 20');code.extend(bytes([0xa9,v]));sta(addr);emit('c2 20')
 def save(addr):code.extend(b'\x8f'+addr.to_bytes(3,'little'))
 def rng(words):
  put(0x83,0)
  for p,v in enumerate(words):
   ptr=p*2;put(0x1f00+((ptr-0x6e)&126),v);put(0x1f00+((ptr-0x30)&126),0)
 rawcases=[]
 for v in vectors():
  rawcases.append(dict(v,heat=v.get('critical',False),raw_hit=99,raw_critical=1))
 for name, ar,al,dr,dl,flag,heat,r in [
  ('equal_reaction_random_zero',73,145,73,145,False,False,0),
  ('equal_reaction_random_one',73,145,73,145,False,False,1),
  ('clipped_reaction_below',200,100,50,50,False,False,50),
  ('clipped_reaction_equal',200,100,50,50,False,False,51),
  ('max_delta_wrap',255,255,0,255,False,False,255),
  ('flag0100_below',255,255,0,255,True,False,127),
  ('flag0100_equal',255,255,0,255,True,False,128),
  ('heat_skips_random_zero',73,145,73,145,False,True,0),
  ('heat_skips_random_255',73,145,73,145,False,True,255),
  ('low_byte_not_mod100',73,145,73,145,False,False,256)]:
  c=critical_outcome(attacker_reaction=ar,attacker_limit=al,defender_reaction=dr,defender_limit=dl,attacker_flag_0100=flag,heat=heat,rng_word=r)
  rawcases.append(dict(name=name,core_damage=651,current_hp=1500,hit=True,critical=c['critical'],
   heat=heat,raw_hit=99,raw_critical=r,reaction_inputs=[ar,al,dr,dl],flag0100=flag))
 for defend,heat in [(False,False),(True,False),(False,True),(True,True)]:
  rawcases.append(dict(name=f'paired_original_core_def{int(defend)}_heat{int(heat)}',
   core_damage=650,current_hp=1500,hit=True,defend=defend,critical=heat,heat=heat,
   raw_hit=56,raw_critical=1,prepared_core=PAIRED_CORE))
 cases=[]
 for i,c in enumerate(rawcases):
  f={k:c[k] for k in ('core_damage','current_hp','hit','defend','critical','raw_u16_boundary') if k in c}
  expected=ordinary_final(**f)
  ar,al,dr,dl=c.get('reaction_inputs',[73,145,73,145]);heat=c['heat']
  crit=critical_outcome(attacker_reaction=ar,attacker_limit=al,defender_reaction=dr,defender_limit=dl,
   attacker_flag_0100=c.get('flag0100',False),heat=heat,rng_word=c['raw_critical'])
  for addr,v in [(0xe8c,0x0200),(0xe8e,56),(0xe84,0),(0xe86,0),
   (0x1386,0x4000 if heat else 0),(0x1388,0),(0x1306,0x100 if c.get('flag0100') else 0),
   (0x1308,0),(0x1906,0),(0x1908,0),(0x1788,0),(0x1808,c['current_hp']),
   (0x1888,65535),(0xe92,c['core_damage']),(0xe96,100 if c['hit'] else 0),
   (0xee7,c['core_damage']),(0xee9,0)]:put(addr,v)
  for addr,v in [(0x1a06,ar),(0x1a86,al),(0x1a08,dr),(0x1a88,dl)]:byte(addr,v)
  if 'prepared_core' in c:
   addrs=dict(pilot_attack_scaled=0xec0,weapon_power=0xee2,weapon_terrain_percent=0xedd,
    attack_terrain_percent=0xec3,attack_morale=0xec2,defense_value=0xecc,
    defense_terrain_percent=0xecf,defense_morale=0xece,tile_damage_percent=0xee6,
    weapon_accuracy=0xee4,attacker_accuracy=0xec8,defender_evasion=0xed4,
    size_percent=0xed8,tile_hit_percent=0xee5)
   words={'pilot_attack_scaled','weapon_power','defense_value','attacker_accuracy','defender_evasion','size_percent'}
   for k,addr in addrs.items():
    (put if k in words else byte)(addr,PAIRED_CORE[k])
   emit('a0 03 00 22 1e 9d 00');get(0xee7);sta(0xe92);get(0xee9);sta(0xe96)
  rng([c['raw_hit'],c['raw_critical']])
  if c.get('defend'):emit('22 04 ff 02')
  emit('22 00 ff 02')
  for j,addr in enumerate([0xe92,0xe84,0x83,0x1808,0xee7,0xee9]):get(addr);save(0x7e3000+i*12+j*2)
  draws=1+(crit['rng_draws'] if c['hit'] else 0)
  exp=[expected['damage_result'],expected['result_flags'],draws*2,c['current_hp'],c['core_damage'],57 if 'prepared_core' in c else 0]
  cases.append(dict(input=c,expected=exp,stage_model=expected,critical_model=crit))
 lda(0x5346);save(0x7e2f00);lda(len(cases));save(0x7e2f02);byte(0x2fff,255);emit('80 fe')
 if len(code)>0x8000:raise ValueError('Bootstrap exceeds reserved bank')
 patches={'reset_trampoline':(0,bytes.fromhex('5c 00 80 30')),
  'same_bank_adapters':(0x17f00,bytes.fromhex('20 6c da 6b 20 c2 d6 6b')),
  'appended_bootstrap':(0x180000,code)}
 for _,(o,b) in patches.items():rom[o:o+len(b)]=b
 spans={n:dict(file_start=hex(lo),file_end_exclusive=hex(hi),
  source_sha256=hashlib.sha256(d[lo:hi]).hexdigest(),fixture_sha256=hashlib.sha256(rom[lo:hi]).hexdigest(),unchanged=d[lo:hi]==rom[lo:hi]) for n,(lo,hi) in SPANS.items()}
 if not all(s['unchanged'] for s in spans.values()):raise ValueError('Original span changed')
 return rom,cases,spans,{n:[o,o+len(b)] for n,(o,b) in patches.items()}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--frontend',required=True);p.add_argument('--work-dir',required=True);p.add_argument('--results',required=True);a=p.parse_args()
 work=Path(a.work_dir);result=Path(a.results);frontend=Path(a.frontend).resolve()
 if work.exists() or work.is_symlink():raise FileExistsError('Work directory must be new')
 if result.exists() or result.is_symlink():raise FileExistsError('Results must be new')
 if not frontend.is_file() or not os.access(frontend,os.X_OK):raise ValueError('Explicit existing frontend not executable')
 d=load_rom(a.rom);rom,cases,spans,patches=build(d);work.mkdir(parents=True)
 (work/'fixture.sfc').write_bytes(rom)
 (work/'fixture.bml').write_text('''game
  label: Private SRW3 ordinary final-damage fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''')
 command=['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str((work/'fixture.sfc').resolve()),str((work/'fixture.bml').resolve()),str((work/'result.wram').resolve())]
 run=subprocess.run(command,text=True,capture_output=True,timeout=30)
 (work/'stdout.json').write_text(run.stdout);(work/'stderr.txt').write_text(run.stderr)
 if run.returncode:raise RuntimeError('Frontend failed: '+str(run.returncode)+' '+run.stderr)
 w=(work/'result.wram').read_bytes()
 if len(w)!=0x20000 or int.from_bytes(w[0x2f00:0x2f02],'little')!=0x5346 or int.from_bytes(w[0x2f02:0x2f04],'little')!=len(cases):raise ValueError('Completion marker/count missing')
 for i,c in enumerate(cases):
  c['actual_bsnes']=[int.from_bytes(w[0x3000+i*12+j*2:0x3002+i*12+j*2],'little') for j in range(6)]
  c['passed']=c['actual_bsnes']==c['expected']
 meta=dict(source_sha256=hashlib.sha256(d).hexdigest(),source_unchanged_after_run=hashlib.sha256(Path(a.rom).read_bytes()).digest()==hashlib.sha256(d).digest(),
  fixture_sha256=hashlib.sha256(rom).hexdigest(),frontend_sha256=hashlib.sha256(frontend.read_bytes()).hexdigest(),
  frontend_kind='New small LoROM frontend linked to previously approved bsnes objects; not historic game-probe',
  frontend_runtime=json.loads(run.stdout),timeout_seconds=30,affinity_cores=1,
  output_fields=['damage_result','result_flags','rng_pointer','unchanged_current_hp','core_damage','core_hit'],
  case_count=len(cases),passed=sum(c['passed'] for c in cases),spans=spans,private_patch_ranges=patches,cases=cases)
 write_new_json(result,meta);print(json.dumps({k:meta[k] for k in ('case_count','passed','source_unchanged_after_run','frontend_runtime')}))
 if meta['passed']!=meta['case_count']:raise ValueError('Original CPU mismatch: '+str([c for c in cases if not c['passed']]))
if __name__=='__main__':main()
