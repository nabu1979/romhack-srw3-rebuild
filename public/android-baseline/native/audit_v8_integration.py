"""Read-only finite player-caller integration audit; no runtime execution."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);R=ap.parse_args().root.resolve();B=R/'build/android-baseline';O=R/'private/android-v8-originals';C=R/'private/android-baseline/project/candidate';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['audit_compile.py','audit_elf.py']:subprocess.run([sys.executable,str(R/'public/android-baseline/native'/name),'--root',str(R)],check=True)
a=json.loads((B/'ELF_AUDIT.json').read_text());old=json.loads((O/'ELF_AUDIT.json').read_text());assert a['libraries'][1:]==old['libraries'][1:]
assert sha(O/'libmain.so')=='0999799ea51e2252386962d1962e6394a9c0f05592b0d4ae128c6e8f857b5d49'
p=json.loads((O/'PROTECTED.json').read_text());assert all(sha(R/n)==h for n,h in p.items())
j=json.loads((R/'private/android-v8-apply.json').read_text())
for f in C.iterdir():
 if f.is_file():assert sha(f)==(j['pins'][f.name]['new'] if f.name in j['pins'] else sha(O/'candidate'/f.name)),f
runtime=R/'public/android-baseline/native/android_runtime.cpp';assert runtime.read_text().replace('android-v25-v8-moved-attack','android-v25-v7-lifecycle-diagnostics')==(O/'android_runtime.cpp').read_text()
symbols=subprocess.check_output(['nm','-D','--defined-only',str(B/'libmain.so')],text=True);assert sum(x.split()[-1]=='srw_map_window_template_block' for x in symbols.splitlines() if x.split())==1
r={'schema':'android-v8-moved-attack-native-v1','binary':a['libraries'][0],'build_exit':0,'compile_and_ELF_audit_pass':True,'five_candidate_TUs_plus_JNI':True,'source_pins':j['pins'],'revision':j['revision'],'other_candidate_bytes_unchanged':True,'protected_objects_and_sources_count':len(p),'v7_preserved':True,'v30_window_hook_export_exact_once':True,'SDL_cpp_unchanged':True,'audio_graphics_phase_timing_unchanged':True,'device_validation_pending':True,'runtime_evidence':'x86 run271 moved-caller skip accepted, commit/MAP and comparison against run270; not Android device proof','scope':'exact stationary11375 and moved1128D authenticated player callers only, no arbitrary caller/depth allowance'}
(R/'private/android-v8-BUILD_SUMMARY.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
