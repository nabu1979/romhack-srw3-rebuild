"""Read configured ARM compile graph and verify source consistency before build."""
from pathlib import Path
import hashlib,json,shlex
R=Path(__file__).resolve().parents[2];P=R/'private/project-arm64-v17';B=R/'build/arm64-v17';T=R/'private/arm64-v4-tooling'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
m=json.loads((P/'PREPARATION.json').read_text())
for n,h in m['inputs'].items():require(sha(R/n)==h,'original input changed '+n)
for n,h in m['outputs'].items():require(sha(P/n)==h,'prepared source changed '+n)
es=json.loads((B/'compile_commands.json').read_text());files=[str(Path(e['file']).resolve())for e in es]
for name in ['native_binding','native_bridge','native_source','no_animation','presentation','native_input']:
 require(files.count(str(P/'candidate'/f'{name}.cpp'))==1,'candidate count '+name)
 require(not any('/public/'in f and f.endswith('/'+name+'.cpp')for f in files),'stale candidate source '+name)
require(files.count(str(P/'generated/SLPS_025.30_full_116.c'))==1,'sound shard count')
for n in [115,122,123,137,148]:
 require(files.count(str(R/f'private/map-presentation-20261020/game/SLPS_025.30_full_{n}.c'))==1,'route shard count')
 require(str(P/f'generated/SLPS_025.30_full_{n}.c')not in files,'duplicate baseline shard')
require(not any(f.endswith('/gpu_gl_renderer.c')for f in files),'desktop GL source')
require(any(f.endswith('/gpu_gl_renderer_stub.c')for f in files),'software stub absent')
for e in es:
 args=e.get('arguments')or shlex.split(e['command']);require('aarch64-linux-gnu-'in Path(args[0]).name,'host compiler leak '+args[0])
 require(not any('x86_64-linux-gnu'in a for a in args),'x86 flags/library leak')
 require(not any(a.endswith('.o')for a in args[:args.index('-o')]),'object input reuse')
 obj=Path(args[args.index('-o')+1]);obj=obj if obj.is_absolute()else Path(e['directory'])/obj
 require(B in obj.resolve().parents,'object outside fresh tree')
 require('--sysroot='+str(T/'target')in args,'explicit target sysroot missing')
 require(not any(x in args for x in ['-DPSX_COSIM','-DPSX_PGXP=1','-DPSX_OVERLAY_DLL_BUILD']), 'unsupported execution ABI')
 if '/candidate/'in e['file'] or '/generated/SLPS_025.30_'in e['file'] or '/private/map-presentation-20261020/game/SLPS_025.30_'in e['file']:
  require('-DPSX_ENABLE_BLOCK_CYCLES=1'in args and '-DPSX_NATIVE_BUILD=1'in args,'CPU execution macros missing')
  require(any(a.startswith('-DPSX_EXECUTION_PROFILE_CONFIG=')and str(B/'psx_execution')in a for a in args),'fresh shared execution profile missing')
 if '/candidate/'in e['file']:
  includes=[x[2:]for x in args if x.startswith('-I')];require(str(P/'candidate')in includes,'unified header directory absent')
  competing=[x for x in includes if any(y in x for y in ['/candidate','/hp-pair-candidate','/ps1-map-presentation-v1','/ps1-native-no-animation-v1','/map-presentation-20261020/game'])]
  require(competing and competing[0]==str(P/'candidate'),'stale candidate include precedence')
 if e['file'].endswith('/private/skip-recovery-v1/runtime/main.cpp'):
  require('-DPSX_ENABLE_OPENGL=0'in args and '-DPSX_ENABLE_OPENGL=1'not in args,'hostmain GL override')
report={'schema':'arm64-v17-compile-audit-v1','translation_units':len(es),'all_compilers_aarch64':True,'no_x86_objects_reused':True,'candidate_layout_unified':True,'sound_inverse_proof':m['sound_inverse9hooks'],'protected_hashes_unchanged':True,'game_execution':False}
(B/'COMPILE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
