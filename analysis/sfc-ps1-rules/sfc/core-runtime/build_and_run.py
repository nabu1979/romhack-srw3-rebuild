"""Independent bsnes fixtures for unchanged SFC growth and combat-core routines.
Requires an exact owned ROM and an existing approved game-probe executable.
All ROM, WRAM, state, and image outputs under --work-dir are private.
"""
from pathlib import Path
import argparse,sys,json,hashlib,os,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom,pilot_growth,combat_core
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',required=True);p.add_argument('--frontend',required=True);p.add_argument('--work-dir',required=True);p.add_argument('--results',default='bsnes_results.json')
a=p.parse_args();work=Path(a.work_dir).resolve();work.mkdir(parents=True,exist_ok=True)
d=load_rom(a.rom);rom=bytearray(d)+bytearray([255])*(0x200000-len(d))
code=bytearray.fromhex('78 18 fb d8 c2 30 a9 00 00 5b a2 ff 1f 9a f4 00 00 ab ab 9c 00 42 e2 20 a9 8f 8d 00 21 c2 30')
def emit(h):code.extend(bytes.fromhex(h))
def lda(v):code.extend(b'\xa9'+int(v).to_bytes(2,'little'))
def sta(addr):code.extend(b'\x8d'+int(addr).to_bytes(2,'little'))
def save(addr):code.extend(b'\x8f'+int(addr).to_bytes(3,'little'))
def ldabs(addr):code.extend(b'\xad'+int(addr).to_bytes(2,'little'))
cases=[]
growth=[(0,0,0,0),(0,0,0,1),(0,0,0,2),(0,0,0,7),(0,0,0,8),
        (250,0,0,3),(250,0,0,4),(250,0,0,5),(250,0,0,6),
        (0,0,0,99),(0,0,0,100),(56,1,1,1),(16,2,2,1),(60,3,1,1),
        (70,4,1,1),(70,4,1,99),(0,1,7,100),(255,4,0,0)]
for base,group,pattern,steps in growth:
    for addr,v in [(4,pattern),(6,steps),(0x20,0)]:lda(v);sta(addr)
    lda(base);code.extend(b'\xa2'+(group*8).to_bytes(2,'little'));emit('22 00 ff 00')
    off=0x7e3000+len(cases)*8;save(off);ldabs(4);save(off+2);lda(0);save(off+4);save(off+6)
    cases.append({'kind':'growth','input':{'base':base,'group':group,'pattern':pattern,'steps':steps},'expected':[pilot_growth(d,base,group,pattern,steps),0,0,0]})
base=dict(pilot_attack_scaled=180,weapon_power=1000,weapon_terrain_percent=100,attack_terrain_percent=100,attack_morale=100,
          defense_value=296,defense_terrain_percent=100,defense_morale=100,tile_damage_percent=100,
          weapon_accuracy=100,attacker_accuracy=259,defender_evasion=296,size_percent=100,tile_hit_percent=100)
combat=[('ordinary',{}),('negative_damage',dict(pilot_attack_scaled=0,weapon_power=0,defense_value=3060)),
        ('exact_cancel',dict(pilot_attack_scaled=0,weapon_power=1000,defense_value=1000)),
        ('maximum_products',dict(pilot_attack_scaled=2550,weapon_power=2550,attack_terrain_percent=100,attack_morale=200,defense_value=0)),
        ('minimum_nonzero_damage',dict(pilot_attack_scaled=0,weapon_power=1,defense_value=0)),
        ('damage_floor_below_one',dict(pilot_attack_scaled=0,weapon_power=1,defense_value=0,attack_terrain_percent=95)),
        ('tile_damage_round_down',dict(pilot_attack_scaled=0,weapon_power=1,defense_value=0,tile_damage_percent=90)),
        ('weapon_component_round_down',dict(pilot_attack_scaled=0,weapon_power=11,weapon_terrain_percent=40,defense_value=0)),
        ('negative_hit',dict(weapon_accuracy=0,attacker_accuracy=0,defender_evasion=765)),
        ('hit_size_round_down',dict(weapon_accuracy=1,attacker_accuracy=0,defender_evasion=0,size_percent=80)),
        ('hit_two_roundings',dict(weapon_accuracy=2,attacker_accuracy=0,defender_evasion=0,size_percent=80,tile_hit_percent=50)),
        ('hit_one_after_roundings',dict(weapon_accuracy=3,attacker_accuracy=0,defender_evasion=0,size_percent=80,tile_hit_percent=50)),
        ('hit_below_cap',dict(weapon_accuracy=200,attacker_accuracy=0,defender_evasion=0,size_percent=140,tile_hit_percent=90)),
        ('hit_exact_cap',dict(weapon_accuracy=255,attacker_accuracy=0,defender_evasion=0,size_percent=100)),
        ('hit_above_cap',dict(weapon_accuracy=205,attacker_accuracy=0,defender_evasion=0,size_percent=140,tile_hit_percent=90)),
        ('hit_maximum',dict(weapon_accuracy=255,attacker_accuracy=510,defender_evasion=0,size_percent=140)),
        ('mixed_terrain_morale',dict(weapon_power=1230,weapon_terrain_percent=70,attack_terrain_percent=85,attack_morale=137,defense_value=501,defense_terrain_percent=65,defense_morale=113,tile_damage_percent=90,size_percent=80,tile_hit_percent=90)),
        ('zero_weapon_terrain',dict(weapon_terrain_percent=0,defense_value=0))]
addresses=dict(pilot_attack_scaled=0xec0,weapon_power=0xee2,weapon_terrain_percent=0xedd,attack_terrain_percent=0xec3,attack_morale=0xec2,defense_value=0xecc,defense_terrain_percent=0xecf,defense_morale=0xece,tile_damage_percent=0xee6,weapon_accuracy=0xee4,attacker_accuracy=0xec8,defender_evasion=0xed4,size_percent=0xed8,tile_hit_percent=0xee5)
bytekeys={'weapon_terrain_percent','attack_terrain_percent','defense_terrain_percent','tile_damage_percent','tile_hit_percent','attack_morale','defense_morale','weapon_accuracy'}
for name,changes in combat:
    f={**base,**changes}
    for k,addr in addresses.items():
        if k in bytekeys:emit('e2 20');code.extend(bytes((0xa9,f[k])));sta(addr);emit('c2 20')
        else:lda(f[k]);sta(addr)
    code.extend(bytes.fromhex('a0 03 00 22 1e 9d 00'))
    off=0x7e3000+len(cases)*8;ldabs(0xee7);save(off);ldabs(0xee9);save(off+2);lda(0);save(off+4);save(off+6)
    expected=combat_core(**f);cases.append({'kind':'combat_core','name':name,'input':f,'expected':[expected['damage_core'],expected['hit_core'],0,0]})
lda(0x4352);save(0x7e2f00);lda(len(cases));save(0x7e2f02);emit('80 fe')
assert len(code)<0x8000
rom[0:4]=bytes.fromhex('5c 00 80 30');rom[0x180000:0x180000+len(code)]=code
rom[0x7f00:0x7f04]=bytes.fromhex('20 69 a6 6b')
spans={'growth_routine':(0x2669,0x26be),'growth_pointers_and_series':(0x22ab7,0x22f21),
       'combat_core':(0x1d1e,0x1e1b),'multiply8':(0x31b7,0x31d1),'multiply16x8':(0x31d1,0x31ff),
       'multiply16x16':(0x3241,0x32a5),'divide32x16':(0x3410,0x3444),'divide100':(0x3444,0x3476)}
checks={name:{'start':hex(lo),'end_exclusive':hex(hi),'source_sha256':hashlib.sha256(d[lo:hi]).hexdigest(),'fixture_sha256':hashlib.sha256(rom[lo:hi]).hexdigest(),'unchanged':d[lo:hi]==rom[lo:hi]} for name,(lo,hi) in spans.items()}
assert all(v['unchanged'] for v in checks.values())
(work/'fixture.sfc').write_bytes(rom)
(work/'fixture.bml').write_text('''game
  label: Private SRW3 growth and core fixture
  region: NTSC
  board: LOROM
    memory type=ROM content=Program size=0x200000
board: LOROM
  memory type=ROM content=Program
    map address=00-7d,80-ff:8000-ffff mask=0x8000
''')
ipl=bytearray(64);ipl[:2]=bytes.fromhex('2f fe');ipl[62:]=bytes.fromhex('c0 ff');(work/'self-authored-smp-loop.rom').write_bytes(ipl);(work/'inputs.txt').write_text('')
frontend=Path(a.frontend).resolve();cmd=['taskset','-c',str(min(os.sched_getaffinity(0))),str(frontend),str(work/'fixture.sfc'),str(work/'fixture.bml'),str(work/'self-authored-smp-loop.rom'),'20',str(work/'run'),str(work/'inputs.txt')]
env=dict(os.environ);env.pop('SFC_POKES',None);env['SFC_OBSERVER_OFF']='1'
r=subprocess.run(cmd,env=env,text=True,capture_output=True,timeout=30)
(work/'stdout.json').write_text(r.stdout);(work/'stderr.txt').write_text(r.stderr)
if r.returncode:raise RuntimeError(f'bsnes failed: {r.returncode}: {r.stderr}')
w=(work/'run.wram').read_bytes();assert int.from_bytes(w[0x2f00:0x2f02],'little')==0x4352
assert int.from_bytes(w[0x2f02:0x2f04],'little')==len(cases)
for i,c in enumerate(cases):
    c['actual_bsnes']=[int.from_bytes(w[0x3000+i*8+j*2:0x3000+i*8+j*2+2],'little') for j in range(4)]
    c['passed']=c['actual_bsnes']==c['expected']
meta={'source_sha256':hashlib.sha256(d).hexdigest(),'fixture_sha256':hashlib.sha256(rom).hexdigest(),'frontend_sha256':hashlib.sha256(frontend.read_bytes()).hexdigest(),'bootstrap_bytes':len(code),'frames':20,'counts':{'growth':len(growth),'combat_core':len(combat)},'case_count':len(cases),'passed':sum(c['passed'] for c in cases),'spans':checks,'private_patch_ranges':{'trampoline':[0,4],'growth_rts_adapter':[0x7f00,0x7f04],'appended_bootstrap':[0x180000,0x180000+len(code)]},'cases':cases}
Path(a.results).write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({k:meta[k] for k in ['counts','passed','bootstrap_bytes']},indent=2))
assert all(c['passed'] for c in cases),[c for c in cases if not c['passed']]
