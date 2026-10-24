"""Isolated bridge-only v7 derivative with retained v5 ABI and preserved v6. No runtime execution.
Requires recovered private workspace; repo checkpoint alone is insufficient.
"""
import argparse,hashlib,json,os,shlex,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path.cwd());ap.add_argument('--build-reviewed',action='store_true');a=ap.parse_args();R=a.root.resolve()
B=R/'build/runtime-v4-fresh';C=R/'private/project-x86-v4/candidate';V5=R/'private/hayato-v5-build';D=R/'private/lethal-defense-v7-build'
V=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v7';X=B/'SRW3_UI_x86_v5_hayato_candidate';Y=B/'SRW3_UI_x86_v7_attacker_bound_candidate';BASE=B/'SRW3_UI_x86_v4_recovered_candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert a.build_reviewed,'parent post-review execution approval required'
assert sha(X)=='79d1a83deffa0a1809854066a472310c2880c5874114d7a9e601b933e8d936dc'
assert sha(BASE)=='4a30265c22fb27835ce1356f7b78fb3d999d27c3b9c625d2ebfd36938d5a6490'
V6=R/'private/lethal-defense-v6-build';X6=B/'SRW3_UI_x86_v6_lethal_defense_candidate'
assert sha(X6)=='43b69ba437e3112d9844b26fed24f67b4dc199bf630df67ff5de6c791da02778'
old6=json.loads((V6/'BUILD.json').read_text())
for n,h in old6['private_source_snapshot_hashes'].items():assert sha(V6/'candidate'/n)==h,n
for p,h in old6['authored_source_hashes'].items():assert sha(R/p)==h,p
assert not D.exists() and not Y.exists()
old= json.loads((V5/'BUILD.json').read_text())
for n,h in old['private_source_snapshot_hashes'].items():assert sha(V5/'candidate'/n)==h,n
for p,h in old['v5_authored_source_hashes'].items():assert sha(R/p)==h,p
D.mkdir();S=D/'candidate';S.mkdir()
for p in (V5/'candidate').iterdir():
 if p.is_file():(S/p.name).write_bytes(p.read_bytes())
for n in ['native_bridge.cpp','lethal_defense_source_context.h']:(S/n).write_bytes((V/n).read_bytes())
for n in ['native_binding.h','native_binding.cpp','native_source.h','native_source.cpp','no_animation.h','no_animation.cpp','presentation.h','presentation.cpp']:
 assert (S/n).read_bytes()==(V5/'candidate'/n).read_bytes(),n
src=C/'native_bridge.cpp';entries=json.loads((B/'compile_commands.json').read_text());e=[e for e in entries if Path(e['file'])==src];assert len(e)==1
args=shlex.split(e[0]['command']);args[args.index('-o')+1]=str(D/'native_bridge.cpp.o');args[args.index(str(src))]=str(S/'native_bridge.cpp');assert '-I'+str(C) in args;args[args.index('-I'+str(C))]='-I'+str(S)
if '-MF' in args:args[args.index('-MF')+1]=str(D/'native_bridge.d')
lines=subprocess.check_output([str(R/'private/recovered-host-tools/sysroot/usr/bin/ninja'),'-C',str(B),'-t','commands',BASE.name],text=True).splitlines();links=[l for l in lines if ' -o '+BASE.name+' ' in l];assert len(links)==1
part=[p for p in links[0].split(' && ') if ' -o '+BASE.name+' ' in p];assert len(part)==1;link=shlex.split(part[0]);assert link[0]=='/usr/bin/c++'
protected={str(p):sha(p) for p in [BASE,X,B/'SRW3_UI_x86_v4_depth_diagnostic',X.with_suffix('.execution.json')]}
for base in [V5,V6]:
 for p in (base/'candidate').iterdir():
  if p.is_file():protected[str(p)]=sha(p)
 for p in base.glob('*.o'):protected[str(p)]=sha(p)
protected[str(X6)]=sha(X6);protected[str(X6.with_suffix('.execution.json'))]=sha(X6.with_suffix('.execution.json'))
for p in V5.glob('*.o'):protected[str(p)]=sha(p)
for x in link[1:]:
 p=Path(x);p=p if p.is_absolute() else B/p
 if p.is_file() and p.suffix in {'.o','.a','.so'}:protected[str(p)]=sha(p)
for name in ['native_binding','native_bridge','native_source']:
 before=f'CMakeFiles/SRW3_UI_Native_Prototype.dir/candidate/{name}.cpp.o';assert link.count(before)==1
 after=(D if name=='native_bridge' else V5)/(name+'.cpp.o');link[link.index(before)]=str(after)
link[link.index('-o')+1]=str(Y);link=[('-Wl,--dependency-file='+str(D/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
inputs={str((V/n).relative_to(R)):sha(V/n) for n in ['native_bridge.cpp','lethal_defense_source_context.h']}
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(R/'private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu');env['LIBRARY_PATH']=env['LD_LIBRARY_PATH']
subprocess.run(args,cwd=B,env=env,check=True);subprocess.run(link,cwd=B,env=env,check=True)
Y.with_suffix('.execution.json').write_bytes(X.with_suffix('.execution.json').read_bytes())
assert all(sha(Path(p))==h for p,h in protected.items());assert all(sha(R/p)==h for p,h in inputs.items())
report={'binary':str(Y.relative_to(R)),'sha256':sha(Y),'size':Y.stat().st_size,'v5_baseline_sha256':sha(X),'preserved_v6_sha256':sha(X6),'rebuilt_tus':['native_bridge'],'retained_v5_tus':['native_binding','native_source'],'authored_source_hashes':inputs,'protected_unchanged_count':len(protected),'private_source_snapshot_hashes':{p.name:sha(p) for p in S.iterdir() if p.is_file()},'limits':['build only, runtime unverified','v5 Binding/Machine/CPUState layout not changed','no generated/game data included in Git recipe']}
(D/'BUILD.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
