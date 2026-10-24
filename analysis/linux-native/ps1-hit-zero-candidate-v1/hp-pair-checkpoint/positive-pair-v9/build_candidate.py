"""Bridge-only v9 derivative of verified v8; no runtime or external writes.
Restore this recipe under private/fresh-v4-preparation; --root points to recovered
workspace containing separately verified private inputs and existing build objects.
"""
from pathlib import Path
import argparse,hashlib,json,os,shlex,subprocess
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path.cwd());ap.add_argument('--build-reviewed',action='store_true');a=ap.parse_args();R=a.root.resolve()
B=R/'build/runtime-v4-fresh';C=R/'private/project-x86-v4/candidate';V8=R/'private/withdrawal-v8-build';C8=V8/'candidate';D=R/'private/positive-pair-v9-build';V=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/positive-pair-v9'
BASE=B/'SRW3_UI_x86_v4_recovered_candidate';X=B/'SRW3_UI_x86_v8_withdrawal_bound_candidate';Y=B/'SRW3_UI_x86_v9_positive_pair_candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert a.build_reviewed,'parent review/full-suite execution approval required'
assert sha(X)=='82b3cd5810747b7d864096a72edba8551a8b3701d255a1dcd3d74f578161a62d'
assert sha(BASE)=='4a30265c22fb27835ce1356f7b78fb3d999d27c3b9c625d2ebfd36938d5a6490'
assert not D.exists() and not Y.exists()
old=json.loads((V8/'BUILD.json').read_text())
for n,h in old['private_source_snapshot_hashes'].items():assert sha(C8/n)==h,n
for p,h in old['v8_authored_source_hashes'].items():assert sha(R/p)==h,p
protected={}
for folder in ['hayato-v5-build','lethal-defense-v6-build','lethal-defense-v7-build','withdrawal-v8-build']:
 q=R/'private'/folder;report=json.loads((q/'BUILD.json').read_text());binary=R/report['binary'];assert sha(binary)==report['sha256']
 for p in [binary,binary.with_suffix('.execution.json'),*q.glob('*.o'),*(q/'candidate').iterdir()]:
  if p.is_file():protected[str(p)]=sha(p)
for p in [BASE,BASE.with_suffix('.execution.json'),B/'SRW3_UI_x86_v4_depth_diagnostic']:
 protected[str(p)]=sha(p)
for p in C.iterdir():
 if p.is_file():protected[str(p)]=sha(p)
D.mkdir();S=D/'candidate';S.mkdir()
for p in C8.iterdir():
 if p.is_file():(S/p.name).write_bytes(p.read_bytes())
newnames=['native_bridge.cpp','bounded_slot_source.h','positive_pair_source_context.h']
inputs={str((V/n).relative_to(R)):sha(V/n) for n in newnames}
for n in newnames:(S/n).write_bytes((V/n).read_bytes())
for p in C8.iterdir():
 if p.is_file() and p.name not in newnames:assert (S/p.name).read_bytes()==p.read_bytes(),p.name
src=C/'native_bridge.cpp';entries=json.loads((B/'compile_commands.json').read_text());e=[x for x in entries if Path(x['file'])==src];assert len(e)==1
args=shlex.split(e[0]['command']);args[args.index('-o')+1]=str(D/'native_bridge.cpp.o');args[args.index(str(src))]=str(S/'native_bridge.cpp');assert '-I'+str(C) in args;args[args.index('-I'+str(C))]='-I'+str(S)
if '-MF' in args:args[args.index('-MF')+1]=str(D/'native_bridge.d')
lines=subprocess.check_output([str(R/'private/recovered-host-tools/sysroot/usr/bin/ninja'),'-C',str(B),'-t','commands',BASE.name],text=True).splitlines();links=[l for l in lines if ' -o '+BASE.name+' ' in l];assert len(links)==1
part=[p for p in links[0].split(' && ') if ' -o '+BASE.name+' ' in p];assert len(part)==1;link=shlex.split(part[0]);assert link[0]=='/usr/bin/c++'
for x in link[1:]:
 p=Path(x);p=p if p.is_absolute() else B/p
 if p.is_file() and p.suffix in {'.o','.a','.so'}:protected[str(p)]=sha(p)
for name in ['native_binding','native_bridge','native_source']:
 before=f'CMakeFiles/SRW3_UI_Native_Prototype.dir/candidate/{name}.cpp.o';assert link.count(before)==1
 link[link.index(before)]=str((D if name=='native_bridge' else V8)/(name+'.cpp.o'))
link[link.index('-o')+1]=str(Y);link=[('-Wl,--dependency-file='+str(D/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(R/'private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu');env['LIBRARY_PATH']=env['LD_LIBRARY_PATH']
subprocess.run(args,cwd=B,env=env,check=True);subprocess.run(link,cwd=B,env=env,check=True)
Y.with_suffix('.execution.json').write_bytes(X.with_suffix('.execution.json').read_bytes())
assert all(sha(Path(p))==h for p,h in protected.items());assert all(sha(R/p)==h for p,h in inputs.items())
report={'binary':str(Y.relative_to(R)),'sha256':sha(Y),'size':Y.stat().st_size,'v8_baseline_sha256':sha(X),'rebuilt_tus':['native_bridge'],'retained_v8_tus':['native_binding','native_source'],'authored_source_hashes':inputs,'protected_unchanged_count':len(protected),'private_source_snapshot_hashes':{p.name:sha(p) for p in S.iterdir() if p.is_file()},'limits':['build only; no runtime success inferred','v8 Binding/Machine/receipt/context retained unchanged','no generated/game payload allowed in Git recipe']}
(D/'BUILD.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
