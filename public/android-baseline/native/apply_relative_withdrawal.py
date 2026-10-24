"""Apply reviewed finite player/enemy B9 relative-base repair to unified Android sources."""
from pathlib import Path
import argparse,hashlib,json,shutil,os
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);R=ap.parse_args().root.resolve()
C=R/'private/android-baseline/project/candidate';D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-b9-relative-v28'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
PINS={'native_binding.cpp': {'old': '785628311ad27041bdd7ea7606334933e32b9fbb600d7161932e5c985d8ffbcd', 'new': '2959a9195f6454fc7dc3dba8401ae8d0da1b2a329dab6acf920e92245b9e9aac'}, 'native_binding.h': {'old': 'b4a80d2c89d13118dc3e6874675fbdfe646f4683a8a7b64b975e89171481f6ed', 'new': '5bcd2fb4f00fc3f289b477cfe4e37528f856dcc3b6fef8af85abe39a20a3a636'}, 'no_animation.cpp': {'old': 'f2aba23587a5e8e68aeb1e4ac15595502a66426efed28b4b5062da82c54852d7', 'new': 'b7c0bf32f7ad55d3fd960ec3f038054ff9063ab11986bd56d52d82d2de06c683'}, 'no_animation.h': {'old': '02a4039560d099fcad11e98ea3c55e8fc25b511cfc6bcb150b13247f739907a8', 'new': '02a4039560d099fcad11e98ea3c55e8fc25b511cfc6bcb150b13247f739907a8'}}
assert sha(R/'build/android-baseline/libmain.so')=='29f081c16202b13cc39287dd16f5d0e8446c879e0a056d45b4cc4243d873e463'
for n,v in PINS.items():assert sha(C/n)==v['old'] and sha(D/n)==v['new'],n
O=R/'private/android-v6-originals';assert not O.exists();O.mkdir()
shutil.copytree(C,O/'candidate')
for rel in ['build/android-baseline/libmain.so','build/android-baseline/ELF_AUDIT.json','private/android-baseline/PREPARATION.json','public/android-baseline/native/android_runtime.cpp']:
 p=R/rel;shutil.copy2(p,O/p.name)
for n,v in PINS.items():shutil.copyfile(D/n,C/n)
for n in ['native_input.cpp','native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp']:os.utime(C/n,None)
p=R/'public/android-baseline/native/android_runtime.cpp';s=p.read_text();a='android-v25-v5-diagnostics';b='android-v25-v6-player-withdrawal';assert s.count(a)==1;p.write_text(s.replace(a,b))
p=R/'private/android-baseline/PREPARATION.json';j=json.loads(p.read_text())
for n,v in PINS.items():j['candidate_source_hashes'][n]=v['new']
j['source_snapshot']='v25 + v26 terminal rearm + v27 diagnosis + v28 finite relative-base withdrawal';p.write_text(json.dumps(j,indent=2)+'\n')
for p in C.iterdir():
 if p.is_file():assert sha(p)==(PINS[p.name]['new'] if p.name in PINS else sha(O/'candidate'/p.name)),p
(R/'private/android-v6-apply.json').write_text(json.dumps({'pins':PINS,'other_candidate_bytes_unchanged':True,'five_uniform_header_TUs_scheduled':True,'JNI_revision_only':b,'previous_binary_preserved':sha(O/'libmain.so')},indent=2)+'\n')
print('v28 applied; five unified-header TUs and JNI revision scheduled')
