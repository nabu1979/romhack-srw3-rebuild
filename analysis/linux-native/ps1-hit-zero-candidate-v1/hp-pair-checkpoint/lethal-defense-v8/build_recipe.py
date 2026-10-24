"""Rebuild three ABI-dependent TUs against v8; no guest/runtime execution.
Use --root RECOVERED_WORKSPACE. Requires prior private fresh-v4 build and reviewed
v8 authored source at the repo-relative path below; checkpoint alone is not a kit.
"""
import argparse,hashlib,json,os,shlex,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path.cwd());ap.add_argument('--build-reviewed',action='store_true');a=ap.parse_args()
R=a.root.resolve();B=R/'build/runtime-v4-fresh';C=R/'private/project-x86-v4/candidate';D=R/'private/withdrawal-v8-build';V=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/lethal-defense-v8'
X=B/'SRW3_UI_x86_v4_recovered_candidate';Y=B/'SRW3_UI_x86_v8_withdrawal_bound_candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert a.build_reviewed,'explicit post-review execution flag required'
assert sha(X)=='4a30265c22fb27835ce1356f7b78fb3d999d27c3b9c625d2ebfd36938d5a6490'
assert not D.exists() and not Y.exists()
# Same final v5 base headers, then all affected v8 definitions share one snapshot.
V5=R/'private/hayato-v5-build';C5=V5/'candidate'
old=json.loads((V5/'BUILD.json').read_text())
for n,h in old['private_source_snapshot_hashes'].items():assert sha(C5/n)==h,n
for n in ['native_source.cpp','native_source.h']:assert (C5/n).read_bytes()==(V/n).read_bytes(),n
older=[(B/'SRW3_UI_x86_v5_hayato_candidate','79d1a83deffa0a1809854066a472310c2880c5874114d7a9e601b933e8d936dc',V5),(B/'SRW3_UI_x86_v6_lethal_defense_candidate','43b69ba437e3112d9844b26fed24f67b4dc199bf630df67ff5de6c791da02778',R/'private/lethal-defense-v6-build'),(B/'SRW3_UI_x86_v7_attacker_bound_candidate','15fd6dc1d51fd7a3a1f657aba1d0fd5678ce77c1e217eebecd9eb12320f7e596',R/'private/lethal-defense-v7-build')]
for binary,digest,base in older:
 assert sha(binary)==digest
 previous=json.loads((base/'BUILD.json').read_text())
 for n,h in previous['private_source_snapshot_hashes'].items():assert sha(base/'candidate'/n)==h,n
D.mkdir();S=D/'candidate';S.mkdir()
for p in C5.iterdir():
 if p.is_file(): (S/p.name).write_bytes(p.read_bytes())
for n in ['native_binding.cpp','native_binding.h','native_bridge.cpp','native_source.cpp','native_source.h','withdrawal_receipt.h','lethal_defense_source_context.h']:(S/n).write_bytes((V/n).read_bytes())
entries=json.loads((B/'compile_commands.json').read_text());commands=[];replacements={}
for name in ['native_binding','native_bridge','native_source']:
 src=C/(name+'.cpp');e=[e for e in entries if Path(e['file'])==src];assert len(e)==1
 args=shlex.split(e[0]['command']);oldobj=Path(args[args.index('-o')+1]);oldobj=oldobj if oldobj.is_absolute() else B/oldobj
 obj=D/(name+'.cpp.o');args[args.index('-o')+1]=str(obj);assert args.count(str(src))==1;args[args.index(str(src))]=str(S/src.name)
 assert '-I'+str(C) in args;args[args.index('-I'+str(C))]='-I'+str(S)
 if '-MF' in args:args[args.index('-MF')+1]=str(D/(name+'.d'))
 commands.append(args);replacements[oldobj.resolve()]=obj
lines=subprocess.check_output([str(R/'private/recovered-host-tools/sysroot/usr/bin/ninja'),'-C',str(B),'-t','commands',X.name],text=True).splitlines()
links=[l for l in lines if ' -o '+X.name+' ' in l];assert len(links)==1
part=[p for p in links[0].split(' && ') if ' -o '+X.name+' ' in p];assert len(part)==1
link=shlex.split(part[0]);assert link[0]=='/usr/bin/c++'
protected={str(p):sha(p) for p in [X,X.with_suffix('.execution.json'),B/'SRW3_UI_x86_v4_depth_diagnostic']}
for p in C.iterdir():
 if p.is_file():protected[str(p)]=sha(p)
for binary,digest,base in older:
 protected[str(binary)]=sha(binary);protected[str(binary.with_suffix('.execution.json'))]=sha(binary.with_suffix('.execution.json'))
 for p in (base/'candidate').iterdir():
  if p.is_file():protected[str(p)]=sha(p)
 for p in base.glob('*.o'):protected[str(p)]=sha(p)
for x in link[1:]:
 p=Path(x);p=p if p.is_absolute() else B/p
 if p.is_file() and p.suffix in {'.o','.a','.so'}:protected[str(p)]=sha(p)
for old,obj in replacements.items():
 tokens=[x for x in link if (B/x).resolve()==old];assert len(tokens)==1
 link[link.index(tokens[0])]=str(obj)
link[link.index('-o')+1]=str(Y)
link=[('-Wl,--dependency-file='+str(D/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(R/'private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu');env['LIBRARY_PATH']=env['LD_LIBRARY_PATH']
inputs={str(p.relative_to(R)):sha(p) for p in V.iterdir() if p.is_file() and p.suffix in {'.cpp','.h'}}
for args in commands:subprocess.run(args,cwd=B,env=env,check=True)
subprocess.run(link,cwd=B,env=env,check=True)
Y.with_suffix('.execution.json').write_bytes(X.with_suffix('.execution.json').read_bytes())
assert all(sha(Path(p))==h for p,h in protected.items())
assert all(sha(R/p)==h for p,h in inputs.items())
report={'binary':str(Y.relative_to(R)),'sha256':sha(Y),'size':Y.stat().st_size,'baseline_sha256':sha(X),'three_tus':['native_binding','native_bridge','native_source'],'v8_authored_source_hashes':inputs,'protected_unchanged_count':len(protected),'private_source_snapshot_hashes':{p.name:sha(p) for p in S.iterdir() if p.is_file()},'limits':['build only; no game execution','Machine/presentation/shard116 unchanged baseline objects','private generated/data-derived headers are not Git deliverables']}
(D/'BUILD.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
