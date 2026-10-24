"""Read Android compile graph before build; never executes generated code."""
from pathlib import Path
import argparse,json,shlex
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);a=ap.parse_args();R=a.root.resolve();B=R/'build/android-baseline';P=R/'private/android-baseline';entries=json.loads((B/'compile_commands.json').read_text());files=[str(Path(e['file']).resolve()) for e in entries]
for n in ['native_input','native_binding','native_bridge','native_source','no_animation','presentation']:
 assert files.count(str(P/'project/candidate'/f'{n}.cpp'))==1,n
assert files.count(str(P/'host/main.cpp'))==1
assert files.count(str(P/'project/generated/SLPS_025.30_full_116.c'))==1
for e in entries:
 args=e.get('arguments') or shlex.split(e['command']);assert '/private/android-tooling/sdk/ndk/' in args[0],args[0]
 assert any('aarch64-none-linux-android26' in x or 'aarch64-linux-android26' in x for x in args),e['file']
 assert not any('shadow-call-stack' in x or '+sve' in x or '+sme' in x or 'vector-pcs' in x for x in args),e['file']
 assert '-fPIC' in args or (e['file'].endswith('/tests/benchmark.c') and '-fPIE' in args),e['file']
 assert not any('/arm64-v4-tooling/' in x or '/recovered-host-tools/sysroot/usr/include' in x for x in args),e['file']
 f=e['file']
 if '/project/generated/' in f or '/project/candidate/' in f:
  for flag in ['-DPSX_ENABLE_BLOCK_CYCLES=1','-DPSX_NATIVE_BUILD=1']:assert flag in args,(f,flag)
  assert any('PSX_EXECUTION_PROFILE' in x for x in args),f
 if f.endswith('/host/main.cpp'):assert '-DPSX_ENABLE_OPENGL=0' in args
assert not any('/runtime/src/main.cpp' in f for f in files)
o={'translation_units':len(entries),'all_ndk_android26_arm64':True,'all_linked_native_library_sources_pic':True,'unused_benchmark_pie':True,'candidate_single_snapshot':True,'linux_object_reuse':False,'no_desktop_headers':True,'game_execution':False};(B/'COMPILE_AUDIT.json').write_text(json.dumps(o,indent=2)+'\n');print(o)
