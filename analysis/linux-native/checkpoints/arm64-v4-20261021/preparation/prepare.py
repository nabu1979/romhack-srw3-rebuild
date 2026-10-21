"""Prepare a fresh private ARM source tree; never execute/build or modify inputs."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[2];P=R/'private/project-arm64-v4';C=R/'private/hp-pair-candidate';V=C/'b9-continuation-v4';G=R/'private/project/generated';O=R/'private/map-presentation-20261020/game'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(x,msg):
 if not x:raise ValueError(msg)
require(not P.exists(),'fresh project required')
require(sha(R/'build/runtime-v8-restored/SRW3_UI_b9_continuation_v4_candidate')=='7b34ae0cb8df86cc007b91279670af626aa0814daad6f07561e114f46fa2401d','v4 binary changed')
vm=json.loads((V/'SOURCE_MANIFEST.json').read_text())['source_hashes']
for n in ['native_binding.cpp','native_binding.h','native_bridge.cpp','native_source.cpp','native_source.h','no_animation.cpp','no_animation.h','b9_source_pins.h']:
 require(sha(V/n)==vm[n],'v4 source pin '+n)
pm=json.loads((C/'POOL_HOST_TEST_STATUS.json').read_text())['files']
for n in ['presentation.cpp','presentation.h','task_pool_lease.h']:require(sha(C/n)==pm[n],'pool pin '+n)
aux=json.loads((C/'SOUND_SOURCE_CHECKPOINT.json').read_text())['files'];aux.update(pm)
for p in C.glob('*.h'):require(p.name in aux and sha(p)==aux[p.name],'auxiliary header pin '+p.name)
om=json.loads((O/'manifest.json').read_text());require(om['schema']=='srw-private-native-route-recipe-v1','overlay schema')
for n,h in om['outputs'].items():require('/'not in n and '..'not in n and sha(O/n)==h,'overlay hash '+n)
for n,h in om['input_pins'].items():require(sha(G/f'SLPS_025.30_full_{n}.c')==h,'overlay input '+n)
sm=json.loads((C/'SOUND_GENERATION.json').read_text());orig=G/'SLPS_025.30_full_116.c';derived=C/'generated'/orig.name
require(sha(orig)==sm['input_sha256']and sha(derived)==sm['output_sha256'],'sound pins')
s=derived.read_bytes();decl=b'extern void srw_map_sound_block(const CPUState*, uint32_t);\n';require(s.count(decl)==1,'sound declaration count');s=s.replace(decl,b'')
for pc in sm['sites']:
 call=f'    srw_map_sound_block(cpu, 0x{int(pc,16):08X}u);\n'.encode();require(s.count(call)==1,'sound call count');s=s.replace(call,b'')
require(s==orig.read_bytes()and len(sm['sites'])==9,'inverse9hooks')
inputs={};outputs={}
def cp(src,dst):
 require(src.is_file()and not src.is_symlink(),'regular source '+str(src));b=src.read_bytes();inputs[str(src.relative_to(R))]=hashlib.sha256(b).hexdigest();dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b);outputs[str(dst.relative_to(P))]=hashlib.sha256(b).hexdigest()
P.mkdir();(P/'candidate').mkdir()
for src in G.iterdir():
 if src.suffix in ('.c','.h'):cp(src,P/'generated'/src.name)
cp(derived,P/'generated'/orig.name)
# Unified directory makes quoted includes see the same v4 Binding/Machine layout.
for directory in [R/'public/ps1-native-input-v2',R/'public/ps1-native-no-animation-v1',R/'public/ps1-map-presentation-v1',O,C,V]:
 for src in sorted(directory.glob('*.h')):cp(src,P/'candidate'/src.name)
for n in ['native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp']:cp(V/n,P/'candidate'/n)
cp(C/'presentation.cpp',P/'candidate/presentation.cpp')
cp(R/'public/ps1-native-input-v2/native_input.cpp',P/'candidate/native_input.cpp')
cp(R/'private/project/game.toml',P/'game.toml')
for src in (R/'private/project/licenses').glob('*'):
 if src.is_file():cp(src,P/'licenses'/src.name)
for n in ['CMakeLists.txt','native-target.cmake']:
 cp(Path(__file__).parent/n,P/n)
# Freeze complete directly used framework/host/include and offline source identities.
for directory in [R/'private/skip-recovery-v1/runtime',R/'private/input-replay-v1',R/'private/psxrecomp-software/runtime',R/'private/psxrecomp-software/recompiler',R/'private/psxrecomp-software/bios',R/'private/psxrecomp-software/generated',R/'build/runtime-v8-restored/_deps/psx_libchdr-src']:
 for p in directory.rglob('*'):
  if p.is_file()and not p.is_symlink()and p.suffix in ('.c','.cpp','.h','.hpp','.inc','.cmake','.txt','.S'):
   inputs[str(p.relative_to(R))]=sha(p)
for n in om['outputs']:inputs[str((O/n).relative_to(R))]=sha(O/n)
for n in ['SRW3_UI_private_recovery','SRW3_UI_hit_zero_pool_candidate','SRW3_UI_b9_continuation_v4_candidate']:
 p=R/'build/runtime-v8-restored'/n;inputs[str(p.relative_to(R))]=sha(p)
require(all(sha(R/n)==h for n,h in inputs.items()),'inputs changed while snapshotting')
(P/'PREPARATION.json').write_text(json.dumps({'schema':'fresh-arm64-v4-source-preparation-v1','inputs':inputs,'outputs':outputs,'sound_inverse9hooks':True,'source_only':True,'no_objects_reused':True,'game_execution':False},indent=2)+'\n')
print('PREPARED',P,'inputs',len(inputs),'outputs',len(outputs))
