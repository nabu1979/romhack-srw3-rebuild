"""Apply observation-only v27 Binding to unified Android snapshot; no guard changes."""
from pathlib import Path
import argparse,hashlib,json,shutil,os
ap=argparse.ArgumentParser();ap.add_argument('--root',required=True,type=Path);a=ap.parse_args();R=a.root.resolve()
C=R/'private/android-baseline/project/candidate';D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-shared-dispatch-v27'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
PINS={'native_binding.cpp': {'old': '740823316347b72a6ea0dfb5f7f0f3e6b39a1f4212537139a3c1dfdaa9fe27c9', 'new': '785628311ad27041bdd7ea7606334933e32b9fbb600d7161932e5c985d8ffbcd'}, 'native_binding.h': {'old': 'f116aaa837aeb98adbb58ecc5f5d2c5d10615532af2686e86fb290a6afc80147', 'new': 'b4a80d2c89d13118dc3e6874675fbdfe646f4683a8a7b64b975e89171481f6ed'}}
for n,p in PINS.items():assert sha(C/n)==p['old'] and sha(D/n)==p['new'],n
O=R/'private/android-v5-originals';assert O.is_dir()
for p in C.iterdir():
 if p.is_file():assert sha(p)==sha(O/'candidate'/p.name),p
for n,p in PINS.items():shutil.copyfile(D/n,C/n);assert sha(C/n)==p['new']
for n in ['native_input.cpp','native_binding.cpp','native_bridge.cpp','native_source.cpp']:os.utime(C/n,None)
p=R/'private/android-baseline/PREPARATION.json';j=json.loads(p.read_text())
for n,v in PINS.items():j['candidate_source_hashes'][n]=v['new']
j['source_snapshot']='v25 + v26 terminal rearm + v27 observation-only Binding';j['android_main_sha256']=sha(R/'private/android-baseline/host/main.cpp');p.write_text(json.dumps(j,indent=2)+'\n')
for p in C.iterdir():
 if p.is_file() and p.name not in PINS:assert sha(p)==sha(O/'candidate'/p.name),p
(R/'private/android-v5-apply.json').write_text(json.dumps({'pins':PINS,'other_candidate_bytes_unchanged':True,'force_four_unified_header_translation_units':True},indent=2)+'\n');print('v27 two-file observation applied; four uniform-header TUs scheduled')
