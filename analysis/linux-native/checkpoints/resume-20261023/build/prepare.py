"""Fresh x86 source assembly from Git-pinned authored inputs and verified generated outputs."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
P=R/'private/project-x86-v4';G=R/'private/project/generated';O=R/'private/map-presentation-20261020/game'
C=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint';V=C/'b9-continuation-v4'
pins=json.loads((HERE/'GIT_SOURCE_PINS.json').read_text());inputs={};outputs={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def authored(p):
 rel=str(p.relative_to(R));key=rel if rel.startswith('analysis/')else rel.replace('public/','analysis/linux-native/',1)
 b=p.read_bytes();assert key in pins['files'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==pins['files'][key],key
 return p
def cp(src,dst):
 assert src.is_file()and not src.is_symlink();b=src.read_bytes();inputs[str(src.relative_to(R))]=hashlib.sha256(b).hexdigest();dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b);outputs[str(dst.relative_to(P))]=hashlib.sha256(b).hexdigest()
assert not P.exists()
om=json.loads((O/'manifest.json').read_text());assert om['schema']=='srw-private-native-route-recipe-v1'
for n,h in om['outputs'].items():assert '/'not in n and '..'not in n and sha(O/n)==h
for n,h in om['input_pins'].items():assert sha(G/f'SLPS_025.30_full_{n}.c')==h
D=R/'private/recovered-sound-overlay';sm=json.loads((D/'SOUND_GENERATION.json').read_text());orig=G/'SLPS_025.30_full_116.c';derived=D/orig.name
assert sha(orig)==sm['input_sha256']=='05c194bb0d171a409dafce1f4f5d8a5df906d682363c902b1992c0443af0b733'
assert sha(derived)==sm['output_sha256']=='76b015c8c5b9c9e59847dccce9b85be9a7d76a007a183944fd75f549ed0a8bbe'
b=derived.read_bytes();decl=b'extern void srw_map_sound_block(const CPUState*, uint32_t);\n';assert b.count(decl)==1;b=b.replace(decl,b'')
for site in sm['sites']:
 call=f'    srw_map_sound_block(cpu, 0x{int(site,16):08X}u);\n'.encode();assert b.count(call)==1;b=b.replace(call,b'')
assert b==orig.read_bytes()and len(sm['sites'])==9
# Validate all directly used authored source before constructing fresh target.
dirs=[R/'analysis/linux-native/ps1-native-input-v2',R/'analysis/linux-native/ps1-native-no-animation-v1',R/'public/ps1-map-presentation-v1',C,V]
for d in dirs:
 for f in d.glob('*.h'):authored(f)
for n in ['native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp']:authored(V/n)
authored(C/'presentation.cpp');authored(R/'analysis/linux-native/ps1-native-input-v2/native_input.cpp')
P.mkdir()
for f in G.iterdir():
 if f.suffix in ('.c','.h'):cp(f,P/'generated'/f.name)
cp(derived,P/'generated'/orig.name)
# Quoted includes must resolve to one consistent final v4 ABI in all six TUs.
for d in dirs[:3]:
 for f in d.glob('*.h'):cp(f,P/'candidate'/f.name)
for f in O.glob('*.h'):cp(f,P/'candidate'/f.name)
for d in [C,V]:
 for f in d.glob('*.h'):cp(f,P/'candidate'/f.name)
for n in ['native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp']:cp(V/n,P/'candidate'/n)
cp(C/'presentation.cpp',P/'candidate/presentation.cpp');cp(R/'analysis/linux-native/ps1-native-input-v2/native_input.cpp',P/'candidate/native_input.cpp')
cp(R/'private/project/game.toml',P/'game.toml')
for n in ['CMakeLists.txt','native-target.cmake']:cp(HERE/n,P/n)
for d in [R/'private/skip-recovery-v1/runtime',R/'private/input-replay-v1',R/'private/psxrecomp-software']:
 for f in d.rglob('*'):
  if f.is_file()and not f.is_symlink():inputs[str(f.relative_to(R))]=sha(f)
for n in om['outputs']:inputs[str((O/n).relative_to(R))]=sha(O/n)
assert all(sha(R/n)==h for n,h in inputs.items())
(P/'PREPARATION.json').write_text(json.dumps({'base_git_commit':pins['commit'],'all_objects_fresh':True,'historical_binary_dependency':False,'authored_git_blob_checks':True,'sound_inverse9hooks':True,'inputs':inputs,'outputs':outputs,'configured':False,'game_execution':False},indent=2)+'\n')
print('Prepared',P,'inputs',len(inputs),'outputs',len(outputs))
