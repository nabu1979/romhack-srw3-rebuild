"""Reviewed lifecycle observations + timing; execute only after parent integration-ready instruction."""
from pathlib import Path
import argparse,hashlib,json,shutil,os,subprocess,sys
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);R=ap.parse_args().root.resolve()
C=R/'private/android-baseline/project/candidate';D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-prompt-diagnostics-v29'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
PINS={'native_binding.cpp': {'old': '2959a9195f6454fc7dc3dba8401ae8d0da1b2a329dab6acf920e92245b9e9aac', 'new': 'eff1cc22442fda794ba8ae93ff11cf5e70f6d7e32ca7760f7fc8ad36d5bb470b'}, 'native_binding.h': {'old': '5bcd2fb4f00fc3f289b477cfe4e37528f856dcc3b6fef8af85abe39a20a3a636', 'new': '3ca59b577b484b119f17dd001a3d866ceaf0e4908f0f949ffebeda0810415730'}}
assert sha(R/'build/android-baseline/libmain.so')=='6fd8d748fe69563d4039647e717d4ee37128c3d8bec599e34bb5d335dc58ddc8'
for n,v in PINS.items():assert sha(C/n)==v['old'] and sha(D/n)==v['new'],n
main=R/'private/android-baseline/host/main.cpp'
assert sha(main)=='5c06106081b40d65d3496037a45ea204beb8ede6118364a25a412d5ee7be3da0'
O=R/'private/android-v7-originals';assert not O.exists();O.mkdir()
shutil.copytree(C,O/'candidate')
for rel in ['build/android-baseline/libmain.so','build/android-baseline/ELF_AUDIT.json','private/android-baseline/PREPARATION.json','public/android-baseline/native/android_runtime.cpp','private/android-baseline/host/main.cpp']:
 p=R/rel;shutil.copy2(p,O/p.name)
for n,v in PINS.items():shutil.copyfile(D/n,C/n)
for n in ['native_input.cpp','native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp']:os.utime(C/n,None)
subprocess.run([sys.executable,str(R/'public/android-baseline/native/apply_phase_timing.py'),'--main',str(main)],check=True)
p=R/'public/android-baseline/native/android_runtime.cpp';s=p.read_text();a='android-v25-v6-player-withdrawal';b='android-v25-v7-lifecycle-diagnostics';assert s.count(a)==1;p.write_text(s.replace(a,b))
p=R/'private/android-baseline/PREPARATION.json';j=json.loads(p.read_text())
for n,v in PINS.items():j['candidate_source_hashes'][n]=v['new']
j['android_main_sha256']=sha(main);j['source_snapshot']='v25 + v26 rearm + v28 relative-base + v29 lifecycle diagnostics';p.write_text(json.dumps(j,indent=2)+'\n')
for p in C.iterdir():
 if p.is_file():assert sha(p)==(PINS[p.name]['new'] if p.name in PINS else sha(O/'candidate'/p.name)),p
(R/'private/android-v7-apply.json').write_text(json.dumps({'pins':PINS,'other_candidate_bytes_unchanged':True,'five_uniform_header_TUs_scheduled':True,'JNI_revision_only':b,'main_timing_only_sha256':sha(main),'previous_binary_preserved':sha(O/'libmain.so')},indent=2)+'\n')
print('v29 observation and timing applied; no guard relaxation')
