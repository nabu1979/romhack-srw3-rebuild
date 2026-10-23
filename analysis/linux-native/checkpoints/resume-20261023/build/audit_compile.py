"""Post-configure audit only; no compilation or guest execution."""
from pathlib import Path
import json,shlex,hashlib
R=Path(__file__).resolve().parents[2];B=R/'build/runtime-v4-fresh';P=R/'private/project-x86-v4';O=R/'private/map-presentation-20261020/game'
entries=json.loads((B/'compile_commands.json').read_text());seen={}
for e in entries:
 f=Path(e['file']).resolve();seen.setdefault(f,[]).append(e)
 assert Path(e['directory']).resolve()==B
for name in ['native_input','native_binding','native_bridge','native_source','no_animation','presentation']:
 f=P/'candidate'/(name+'.cpp');assert len(seen.get(f,[]))==1,str(f)
for shard in [115,122,123,137,148]:
 assert len(seen.get(O/f'SLPS_025.30_full_{shard}.c',[]))==1
 assert P/'generated'/f'SLPS_025.30_full_{shard}.c' not in seen
assert len(seen.get(P/'generated/SLPS_025.30_full_116.c',[]))==1
main=R/'private/skip-recovery-v1/runtime/main.cpp';assert len(seen.get(main,[]))==1
assert '-DPSX_ENABLE_OPENGL=0' in seen[main][0]['command'] and '-DPSX_ENABLE_OPENGL=1' not in seen[main][0]['command']
assert not any(f.name=='gpu_gl_renderer.c' for f in seen)
assert any(f.name=='gpu_gl_renderer_stub.c' for f in seen)
for f,es in seen.items():
 if '/generated/SLPS_' in str(f) or f.parent==P/'candidate' or f==main:
  assert len(es)==1
  cmd=es[0]['command'];args=shlex.split(cmd)
  assert '-DPSX_ENABLE_BLOCK_CYCLES=1' in args and '-DPSX_NATIVE_BUILD=1' in args,str(f)
  assert not any(x.startswith(('-DPSX_COSIM','-DPSX_OVERLAY_DLL_BUILD','-DPSX_PGXP=1')) for x in args)
  assert '-O2' in args and '-flto' not in args
  if f.parent==P/'candidate':
   includes=[x[2:] for x in args if x.startswith('-I')]
   competing=[x for x in includes if 'candidate' in x or 'ps1-map-presentation' in x or 'ps1-native-no-animation' in x]
   assert competing and competing[0]==str(P/'candidate'),(f,competing)
profiles=set()
for e in entries:
 if 'CMakeFiles/SRW3_UI_Native_Prototype.dir/' in e['command']:
  args=shlex.split(e['command'])
  assert '-DPSX_ENABLE_BLOCK_CYCLES=1' in args and '-DPSX_NATIVE_BUILD=1' in args
  config=[x for x in args if x.startswith('-DPSX_EXECUTION_PROFILE_CONFIG=')]
  assert len(config)==1;profiles.add(config[0])
assert len(profiles)==1
assert '#define PSX_EXECUTION_ENHANCED 1' in (B/'psx_execution/SRW3_UI_Native_Prototype/profile.h').read_text()
cache=(B/'CMakeCache.txt').read_text()
for setting in ['PSX_ENABLE_OPENGL:BOOL=OFF','PSX_DEBUG_TOOLS:BOOL=ON','PSX_NETPLAY:BOOL=OFF','PSX_REWIND:BOOL=OFF','PSX_EXECUTION_PROFILE:STRING=ENHANCED']:
 assert setting in cache,setting
report={'status':'compile graph audit passed; not build/runtime verification','entries':len(entries),'six_modules_once':True,'five_original_overlay_shards_once':True,'derived116_once':True,'main_GL0':True,'unified_candidate_headers':True,'fresh_build_tree':True,'O2_BLOCK_CYCLES_NATIVE_BUILD':True,'compile_commands_sha256':hashlib.sha256((B/'compile_commands.json').read_bytes()).hexdigest()}
(B/'COMPILE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
