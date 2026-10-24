"""One-TU final v25 effective-slot fix numeric derivative; v15 Binding ABI retained; no runtime or external writes.
Restore this recipe under private/fresh-v4-preparation; --root points to recovered
workspace containing separately verified private inputs and existing build objects.
"""
from pathlib import Path
import argparse,hashlib,json,os,shlex,subprocess
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path.cwd());ap.add_argument('--build-reviewed',action='store_true');a=ap.parse_args();R=a.root.resolve()
B=R/'build/runtime-v4-fresh';C=R/'private/project-x86-v4/candidate';V8=R/'private/numeric-recovery-v24-build';C8=V8/'candidate';D=R/'private/skip-final-v25-build';V=R/'analysis/linux-native/ps1-hit-zero-candidate-v1/hp-pair-checkpoint/skip-final-v25'
BASE=B/'SRW3_UI_x86_v4_recovered_candidate';X=B/'SRW3_UI_x86_v17_primary_lethal_candidate';Y=B/'SRW3_UI_x86_skip_final_v25_candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert a.build_reviewed,'explicit isolated build invocation required'
assert sha(X)=='06c3219366d3b19e2534fae46274479be5789f424552c26dec9b98fd4b993630'
assert sha(BASE)=='4a30265c22fb27835ce1356f7b78fb3d999d27c3b9c625d2ebfd36938d5a6490'
assert not D.exists() and not Y.exists()
old=json.loads((V8/'BUILD.json').read_text())
for n,h in old['private_source_snapshot_hashes'].items():assert sha(C8/n)==h,n
for p,h in old['authored_source_hashes'].items():
 assert sha(R/p)==h,p
protected={}
for folder in ['hayato-v5-build','lethal-defense-v6-build','lethal-defense-v7-build','withdrawal-v8-build','positive-pair-v9-build','ordinary-pair-v10-build','ordinary-pair-v10-fixedlayout-build','ordinary-pair-v10-ownedcontext-build','numeric-guard-v11-build','numeric-single-v12-build','numeric-outcome-v13-build','numeric-zero-v14-build','generic-v15-build','generic-v15-sealedopcode-build','numeric-counterlethal-v16-build','primary-lethal-impact-v17-build','numeric-half-damage-v18-build','numeric-mitigation-v19-build','numeric-recipient-v20-build','numeric-recipient-v20-master-build','numeric-recipient-v21-build','numeric-recipient-v21-direction-build','numeric-recipient-v22-build','numeric-modifier-v23-build','numeric-recovery-v24-build','numeric-linked-feedback-v25-build']:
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
newnames=['native_bridge.cpp','ordinary_numeric_context.h','recipient_resolution.h','ordinary_slot.h']
# Other live D10 files must still match the fixed-layout private snapshot.
for p in V.iterdir():
 if p.name not in newnames and (C8/p.name).is_file() and p.suffix in {'.h','.cpp'}:assert sha(p)==sha(C8/p.name),p.name
inputs={str((V/n).relative_to(R)):sha(V/n) for n in newnames}
for n in newnames:(S/n).write_bytes((V/n).read_bytes())
for p in C8.iterdir():
 if p.is_file() and p.name not in newnames:assert (S/p.name).read_bytes()==p.read_bytes(),p.name
entries=json.loads((B/'compile_commands.json').read_text());commands=[]
for name in ['native_bridge']:
 src=C/(name+'.cpp');e=[x for x in entries if Path(x['file'])==src];assert len(e)==1
 args=shlex.split(e[0]['command']);args[args.index('-o')+1]=str(D/(name+'.cpp.o'));args[args.index(str(src))]=str(S/src.name);assert '-I'+str(C) in args;args[args.index('-I'+str(C))]='-I'+str(S)
 if '-MF' in args:args[args.index('-MF')+1]=str(D/(name+'.d'))
 commands.append(args)
lines=subprocess.check_output([str(R/'private/recovered-host-tools/sysroot/usr/bin/ninja'),'-C',str(B),'-t','commands',BASE.name],text=True).splitlines();links=[l for l in lines if ' -o '+BASE.name+' ' in l];assert len(links)==1
part=[p for p in links[0].split(' && ') if ' -o '+BASE.name+' ' in p];assert len(part)==1;link=shlex.split(part[0]);assert link[0]=='/usr/bin/c++'
for x in link[1:]:
 p=Path(x);p=p if p.is_absolute() else B/p
 if p.is_file() and p.suffix in {'.o','.a','.so'}:protected[str(p)]=sha(p)
for name in ['native_binding','native_bridge','native_source','no_animation','presentation']:
 before=f'CMakeFiles/SRW3_UI_Native_Prototype.dir/candidate/{name}.cpp.o';assert link.count(before)==1
 link[link.index(before)]=str((D if name=='native_bridge' else V8 if name=='presentation' else R/'private/generic-v15-sealedopcode-build' if name in {'native_binding','native_source'} else R/'private/ordinary-pair-v10-build')/(name+'.cpp.o'))
link[link.index('-o')+1]=str(Y);link=[('-Wl,--dependency-file='+str(D/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
env=os.environ.copy();env['LD_LIBRARY_PATH']=str(R/'private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu');env['LIBRARY_PATH']=env['LD_LIBRARY_PATH']
for args in commands:subprocess.run(args,cwd=B,env=env,check=True)
subprocess.run(link,cwd=B,env=env,check=True)
Y.with_suffix('.execution.json').write_bytes(X.with_suffix('.execution.json').read_bytes())
assert all(sha(Path(p))==h for p,h in protected.items());assert all(sha(R/p)==h for p,h in inputs.items())
report={'binary':str(Y.relative_to(R)),'sha256':sha(Y),'size':Y.stat().st_size,'v17_baseline_sha256':sha(X),'rebuilt_tus':['native_bridge'],'retained_v24_tus':['presentation'],'retained_v15_tus':['native_binding','native_source'],'retained_v10_tus':['no_animation'],'authored_source_hashes':inputs,'protected_unchanged_count':len(protected),'private_source_snapshot_hashes':{p.name:sha(p) for p in S.iterdir() if p.is_file()},'limits':['build only; no runtime success inferred','v24 Display header/object unchanged; final v25 effective action-slot resolution; v15 Binding/native_source ABI and v14 sound proof retained','no generated/game payload allowed in Git recipe']}
(D/'BUILD.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
