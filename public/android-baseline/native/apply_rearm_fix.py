"""Apply reviewed five-file rearm fix only to the existing private Android snapshot."""
from pathlib import Path
import argparse,json,hashlib,shutil
ap=argparse.ArgumentParser();ap.add_argument('--root',required=True,type=Path);a=ap.parse_args();R=a.root.resolve()
C=R/'private/android-baseline/project/candidate';D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-rearm-fix-v26'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
PINS={'native_input.h': {'old': '0c87d3842405214891bab2dafe7971ae3b6740eaa1dd87e8bd51202afc58712f', 'new': '43fc37f4501537afc27e94d680225d154029d23638ff9913a307edb0fec5c2df'}, 'native_input.cpp': {'old': '2f8cda168cd53cf29bf107fa734cf2c5e977c4960b3081ec88b2836c6e8dcb9c', 'new': '2ab5cecd57008ad5a32e3687cff8a409773d0bf6ecdc09f00ed3a653a982be23'}, 'native_binding.h': {'old': '2f0d51483ac2811c18c89b28bd27081a47eec4d1d7e77a0654bfe04c236a8edb', 'new': 'f116aaa837aeb98adbb58ecc5f5d2c5d10615532af2686e86fb290a6afc80147'}, 'native_binding.cpp': {'old': 'f89974d63b3492ca6c172744ba3af785a6e30aa9fc0afdfab57d4356347001ea', 'new': '740823316347b72a6ea0dfb5f7f0f3e6b39a1f4212537139a3c1dfdaa9fe27c9'}, 'native_bridge.cpp': {'old': 'f95de942f4fd0b0110835540fbc403c4664736c066e2196c9e9e92fee4033e84', 'new': '5f0761839771babd8fd4e0e995ac7989510b3bad980ad421431e9b1589ff6f12'}}
for n,p in PINS.items():assert sha(C/n)==p['old'] and sha(D/n)==p['new'],n
O=R/'private/android-v3-originals';assert not O.exists();O.mkdir()
shutil.copytree(C,O/'candidate')
paths=['build/android-baseline/libmain.so','build/android-baseline/ELF_AUDIT.json','build/android-baseline/COMPILE_AUDIT.json','private/android-baseline/PREPARATION.json']
original={}
for i,s in enumerate(paths):
 p=R/s;q=O/(str(i)+'-'+p.name);shutil.copyfile(p,q);original[s]={'path':str(q.relative_to(R)),'sha256':sha(p)}
(O/'ORIGINALS.json').write_text(json.dumps(original,indent=2)+'\n')
for n,p in PINS.items():shutil.copyfile(D/n,C/n);assert sha(C/n)==p['new']
prep=R/'private/android-baseline/PREPARATION.json';j=json.loads(prep.read_text())
for n,p in PINS.items():j['candidate_source_hashes'][n]=p['new']
j['source_snapshot']='v25 plus reviewed Android terminal rearm v26';prep.write_text(json.dumps(j,indent=2)+'\n')
report={'schema':'android-v3-apply-v1','pins':PINS,'unchanged_candidate_files':sum(1 for p in C.iterdir() if p.is_file() and p.name not in PINS),'old_binary_preserved':True}
for p in C.iterdir():
 if p.is_file() and p.name not in PINS:assert sha(p)==sha(O/'candidate'/p.name),p
(R/'private/android-v3-apply.json').write_text(json.dumps(report,indent=2)+'\n');print('Five reviewed files applied; old snapshot and binary preserved')
