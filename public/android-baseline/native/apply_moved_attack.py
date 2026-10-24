"""Apply the reviewed finite moved/stationary player-caller repair; preserve v7."""
from pathlib import Path
import argparse,hashlib,json,shutil,os,shlex
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);R=ap.parse_args().root.resolve()
C=R/'private/android-baseline/project/candidate';D=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/android-moved-attack-v31';B=R/'build/android-baseline';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
PINS={'native_binding.cpp': {'old': 'eff1cc22442fda794ba8ae93ff11cf5e70f6d7e32ca7760f7fc8ad36d5bb470b', 'new': 'b8a2fb96d73b90331ec14d1110599d9b7609f21ef797f96d535336cd31717718'}, 'native_binding.h': {'old': '3ca59b577b484b119f17dd001a3d866ceaf0e4908f0f949ffebeda0810415730', 'new': '3ca59b577b484b119f17dd001a3d866ceaf0e4908f0f949ffebeda0810415730'}, 'native_input.cpp': {'old': '2ab5cecd57008ad5a32e3687cff8a409773d0bf6ecdc09f00ed3a653a982be23', 'new': 'e28f47256164ff55c46b8086b8a2f497a667b2e75167ffe40eef9b0fb25c70f2'}, 'native_input.h': {'old': '43fc37f4501537afc27e94d680225d154029d23638ff9913a307edb0fec5c2df', 'new': '43fc37f4501537afc27e94d680225d154029d23638ff9913a307edb0fec5c2df'}, 'no_animation.cpp': {'old': 'b7c0bf32f7ad55d3fd960ec3f038054ff9063ab11986bd56d52d82d2de06c683', 'new': '488b26602084463b169068a6dba9542b37f1e5c733ff565ba6c7a43abaaff14d'}, 'no_animation.h': {'old': '02a4039560d099fcad11e98ea3c55e8fc25b511cfc6bcb150b13247f739907a8', 'new': '02a4039560d099fcad11e98ea3c55e8fc25b511cfc6bcb150b13247f739907a8'}, 'player_callers.h': {'old': None, 'new': 'f54fa774dc13948a5f65b66a091fc023ae98e3a7c8238fd3c4641ba0d23ff790'}}
assert sha(B/'libmain.so')=='0999799ea51e2252386962d1962e6394a9c0f05592b0d4ae128c6e8f857b5d49'
for n,v in PINS.items():
 assert sha(D/n)==v['new'],n
 assert (sha(C/n)==v['old']) if v['old'] else not (C/n).exists(),n
O=R/'private/android-v8-originals';assert not O.exists();O.mkdir();shutil.copytree(C,O/'candidate');(O/'objects').mkdir()
for p in [B/'libmain.so',B/'ELF_AUDIT.json',R/'private/android-baseline/PREPARATION.json',R/'public/android-baseline/native/android_runtime.cpp']:shutil.copy2(p,O/p.name)
names={'native_input.cpp','native_binding.cpp','native_bridge.cpp','native_source.cpp','no_animation.cpp','android_runtime.cpp'};protected={}
for e in json.loads((B/'compile_commands.json').read_text()):
 p=Path(e['file']);args=e.get('arguments') or shlex.split(e['command']);obj=Path(e['directory'])/args[args.index('-o')+1]
 if p.name in names:shutil.copy2(obj,O/'objects'/obj.name)
 elif obj.exists():protected[str(obj.relative_to(R))]=sha(obj)
for p in list((R/'private/map-presentation-20261020/game').glob('SLPS_025.30_full_*.c'))+[R/'private/android-baseline/project/generated/SLPS_025.30_full_116.c',R/'private/android-baseline/project/generated/SLPS_025.30_full_125.c',R/'private/android-baseline/host/main.cpp']:protected[str(p.relative_to(R))]=sha(p)
(O/'PROTECTED.json').write_text(json.dumps(protected,indent=2)+'\n')
for n in PINS:shutil.copy2(D/n,C/n)
for n in names-{'android_runtime.cpp'}:os.utime(C/n,None)
p=R/'public/android-baseline/native/android_runtime.cpp';s=p.read_text();old='android-v25-v7-lifecycle-diagnostics';new='android-v25-v8-moved-attack';assert s.count(old)==1;p.write_text(s.replace(old,new))
p=R/'private/android-baseline/PREPARATION.json';j=json.loads(p.read_text())
for n,v in PINS.items():j['candidate_source_hashes'][n]=v['new']
j['source_snapshot']+=' + v31 exact moved/stationary player callers';p.write_text(json.dumps(j,indent=2)+'\n')
for p in C.iterdir():
 if p.is_file():assert sha(p)==(PINS[p.name]['new'] if p.name in PINS else sha(O/'candidate'/p.name)),p
(R/'private/android-v8-apply.json').write_text(json.dumps({'pins':PINS,'other_candidate_bytes_unchanged':True,'revision':new,'old_binary_preserved':sha(O/'libmain.so'),'untouched_objects_and_sources_count':len(protected)},indent=2)+'\n')
print('v31 applied: finite two callers, v7 preserved')
