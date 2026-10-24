"""Post-link v7 integration evidence; no game execution or raw payload output."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);R=ap.parse_args().root.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();O=R/'private/android-v7-originals';B=R/'build/android-baseline';C=R/'private/android-baseline/project/candidate';G=R/'private/android-baseline/project/generated'
subprocess.run([sys.executable,str(R/'public/android-baseline/native/audit_compile.py'),'--root',str(R)],check=True)
subprocess.run([sys.executable,str(R/'public/android-baseline/native/audit_elf.py'),'--root',str(R)],check=True)
a=json.loads((B/'ELF_AUDIT.json').read_text());old=json.loads((O/'ELF_AUDIT.json').read_text());assert a['libraries'][1:]==old['libraries'][1:]
assert sha(O/'libmain.so')=='6fd8d748fe69563d4039647e717d4ee37128c3d8bec599e34bb5d335dc58ddc8'
protected=json.loads((O/'PROTECTED.json').read_text())
for rel,h in protected.items():
 p=R/rel
 if p.suffix=='.o':assert sha(O/'objects'/p.name)==h,p
 else:assert sha(p)==h,p
s=(G/'SLPS_025.30_full_125.c').read_text();decl='extern void srw_map_window_template_block(const CPUState* cpu);\n';hook='    srw_map_window_template_block(cpu);\n';assert s.count(decl)==s.count(hook)==1;assert s.replace(decl,'').replace(hook,'')==(O/'SLPS_025.30_full_125.c').read_text()
assert sha(G/'SLPS_025.30_full_125.c')=='4526f7fc768b79a4d942689c3846d20a7e9be9e44a0347afcd0b9addc5b70bf6'
e=json.loads((B/'compile_commands.json').read_text());assert sum(Path(x['file'])==G/'SLPS_025.30_full_125.c' for x in e)==1
symbols=subprocess.check_output(['nm','-D','--defined-only',str(B/'libmain.so')],text=True);assert sum(x.split()[-1]=='srw_map_window_template_block' for x in symbols.splitlines() if x.split())==1
jni=R/'public/android-baseline/native/android_runtime.cpp';assert jni.read_text().replace('android-v25-v7-lifecycle-diagnostics','android-v25-v6-player-withdrawal')==(O/'android_runtime.cpp').read_text()
v29=json.loads((R/'private/android-v7-apply.json').read_text());v30=json.loads((R/'private/android-v7-window-apply.json').read_text())
report={'schema':'android-v7-integrated-native-v1','binary':a['libraries'][0],'build_exit':0,'compile_and_ELF_audit_pass':True,'v29_pins':v29['pins'],'v30_authored_pins':v30['authored_pins'],'full125_inverse_exact':True,'window_hook_export_exact_once':True,'full125_compile_entry_exact_once':True,'old8objects_snapshot_preserved':True,'old116_and_5overlay_sources_preserved':True,'old_v6_binary_preserved':True,'SDL_cpp_unchanged':True,'JNI_revision_only':'android-v25-v7-lifecycle-diagnostics','phase_timing_main_sha256':sha(R/'private/android-baseline/host/main.cpp'),'device_validation_pending':True,'limits':['v30 representative runtime is x86, not Android device proof','v29 lifecycle and four timing buckets are observations, not a phase8 rearm repair','timing is partial wall intervals, not CPU utilization or 100% decomposition','audio algorithm, game cadence and nearest rendering unchanged']}
(R/'private/android-v7-BUILD_SUMMARY.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
