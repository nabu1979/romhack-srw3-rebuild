"""Apply reviewed v30 after lifecycle recipe, preserving original private shard/object evidence."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);R=ap.parse_args().root.resolve()
C=R/'private/android-baseline/project/candidate';D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-window-template-repair-v30';G=R/'private/android-baseline/project/generated';O=R/'private/android-v7-originals';assert O.is_dir()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={'native_bridge.cpp':'83f0dc1829007763afb38f18176a71781258f65f84e9ecc912e4e07b82b4966a','window_template_repair.h':'5b65eebc92a35be52ca6323477c4ee45a09d26d5d1d5ccb6f724dc6d5253027e','generate_window_hook.py':'1b98bdaaa19200bd4e978c4f51c614c74420995532eeaae5c8605ecc73613b8a'}
for n,h in pins.items():assert sha(D/n)==h,n
assert sha(C/'native_bridge.cpp')==sha(O/'candidate/native_bridge.cpp')
p=G/'SLPS_025.30_full_125.c';assert sha(p)=='62c2c6af08890af33d2b626f64e34d9e3186f2ba0f673bf691073468387b4d39'
saved=O/p.name;assert not saved.exists();shutil.copy2(p,saved)
derived=O/'derived_125.c';subprocess.run([sys.executable,str(D/'generate_window_hook.py'),str(saved),str(derived)],check=True)
assert sha(derived)=='4526f7fc768b79a4d942689c3846d20a7e9be9e44a0347afcd0b9addc5b70bf6'
s=derived.read_text();assert s.replace('extern void srw_map_window_template_block(const CPUState* cpu);\n','').replace('    srw_map_window_template_block(cpu);\n','')==saved.read_text()
for n in ['native_bridge.cpp','window_template_repair.h']:shutil.copy2(D/n,C/n)
shutil.copy2(derived,p)
q=R/'private/android-baseline/PREPARATION.json';j=json.loads(q.read_text())
for n in ['native_bridge.cpp','window_template_repair.h']:j['candidate_source_hashes'][n]=pins[n]
j['source_snapshot']+=' + v30 owned background-template repair';j['android_window_shard_sha256']=sha(p);q.write_text(json.dumps(j,indent=2)+'\n')
(R/'private/android-v7-window-apply.json').write_text(json.dumps({'authored_pins':pins,'original_shard_sha256':sha(saved),'derived_shard_sha256':sha(p),'inverse_exact':True,'hook_count':1},indent=2)+'\n')
