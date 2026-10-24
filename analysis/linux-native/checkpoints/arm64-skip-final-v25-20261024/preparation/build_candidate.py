"""Two-TU ARM derivative of the preserved v17 target build. No execution or package upload."""
from pathlib import Path
import argparse,hashlib,json,os,shlex,subprocess,shutil
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path.cwd());ap.add_argument('--build-reviewed',action='store_true');ap.add_argument('--source-build',type=Path,default=Path('private/numeric-linked-feedback-v25-build'));ap.add_argument('--expected-source-sha',required=True);a=ap.parse_args();R=a.root.resolve();assert a.build_reviewed,'Final source and execution approval required'
B=R/'build/arm64-v17'; C=R/'private/project-arm64-v17/candidate'; X=B/'SRW3_ARM64_v17_internal_candidate'; D=R/'private/arm64-v25-build'; O=R/'build/arm64-v25';Y=O/'SRW3_ARM64_v25_internal_candidate';V=(R/a.source_build).resolve();assert R in V.parents
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(X)=='4c62dc40010b5ef219232915d3567693c02d22d7b176e77e03367595a81ceda9';assert not D.exists() and not O.exists()
report=json.loads((V/'BUILD.json').read_text());assert report['sha256']==a.expected_source_sha and sha(R/report['binary'])==a.expected_source_sha
for n,h in report['private_source_snapshot_hashes'].items():assert sha(V/'candidate'/n)==h,n
for n,h in report['authored_source_hashes'].items():assert sha(R/n)==h,n
subprocess.run(['python3',str(R/'private/arm64-v17-preparation/audit_compile.py')],check=True)
allowed={'native_bridge.cpp','presentation.cpp','presentation.h','ordinary_numeric_context.h','recipient_resolution.h','ordinary_slot.h'}
changed={p.name for p in (V/'candidate').iterdir() if p.is_file() and (not (C/p.name).is_file() or sha(p)!=sha(C/p.name))};assert changed<=allowed,changed
assert {'native_bridge.cpp','presentation.cpp','presentation.h'}<=changed
ninja=str(R/'private/recovered-host-tools/sysroot/usr/bin/ninja')
deps=subprocess.check_output([ninja,'-C',str(B),'-t','deps'],text=True);entry=None;affected=set()
for line in deps.splitlines():
 if line and not line.startswith(' '):entry=line.split(': #deps ',1)[0]
 elif line.strip() in {str(C/n) for n in changed}:affected.add(entry)
expected={f'CMakeFiles/SRW3_UI_Native_Prototype.dir/candidate/{n}.cpp.o' for n in ['native_bridge','presentation']};assert affected==expected,affected
lines=subprocess.check_output([ninja,'-C',str(B),'-t','commands',X.name],text=True).splitlines();ls=[l for l in lines if ' -o '+X.name+' ' in l];assert len(ls)==1;parts=[p for p in ls[0].split(' && ') if ' -o '+X.name+' ' in p];assert len(parts)==1;link=shlex.split(parts[0]);assert 'aarch64-linux-gnu' in link[0]
protected={str(p):sha(p) for p in [X,X.with_suffix('.execution.json'),*(C.iterdir())] if p.is_file()};linked=[]
for x in link[1:]:
 p=Path(x);p=p if p.is_absolute() else B/p
 if p.is_file() and p.suffix in {'.o','.a','.so'}:
  protected[str(p)]=sha(p);linked.append(p)
  if p.suffix=='.o':assert 'AArch64' in subprocess.check_output(['readelf','-h',str(p)],text=True),p
D.mkdir();O.mkdir();S=D/'candidate';S.mkdir()
for p in (V/'candidate').iterdir():
 if p.is_file():(S/p.name).write_bytes(p.read_bytes())
entries=json.loads((B/'compile_commands.json').read_text());commands=[]
for name in ['native_bridge','presentation']:
 src=C/(name+'.cpp');es=[e for e in entries if Path(e['file'])==src];assert len(es)==1;args=es[0].get('arguments') or shlex.split(es[0]['command']);assert 'aarch64-linux-gnu' in args[0];args[args.index('-o')+1]=str(D/(name+'.cpp.o'));args[args.index(str(src))]=str(S/src.name);assert '-I'+str(C) in args;args[args.index('-I'+str(C))]='-I'+str(S)
 if '-MF' in args:args[args.index('-MF')+1]=str(D/(name+'.d'))
 commands.append(args);obj=f'CMakeFiles/SRW3_UI_Native_Prototype.dir/candidate/{name}.cpp.o';assert link.count(obj)==1;link[link.index(obj)]=str(D/(name+'.cpp.o'))
link[link.index('-o')+1]=str(Y);link=[('-Wl,--dependency-file='+str(D/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
for args in commands:subprocess.run(args,cwd=B,check=True)
subprocess.run(link,cwd=B,check=True);Y.with_suffix('.execution.json').write_bytes(X.with_suffix('.execution.json').read_bytes())
assert all(sha(Path(p))==h for p,h in protected.items());assert all(sha(S/n)==h for n,h in report['private_source_snapshot_hashes'].items())
companions={}
for directory in ['bios','assets','psx_execution']:
 shutil.copytree(B/directory,O/directory)
 for p in (O/directory).rglob('*'):
  if p.is_file():assert sha(p)==sha(B/p.relative_to(O));companions[str(p.relative_to(O))]=sha(p)
(O/'COMPANION_FILES.json').write_text(json.dumps(companions,indent=2)+'\n')
out={'schema':'arm64-v25-two-tu-build-v1','binary':str(Y.relative_to(R)),'sha256':sha(Y),'size':Y.stat().st_size,'baseline_arm_sha256':sha(X),'source_snapshot_binary_sha256':a.expected_source_sha,'rebuilt_tus':['native_bridge','presentation'],'changed_snapshot_files':sorted(changed),'affected_baseline_objects':sorted(affected),'linked_target_inputs':len(linked),'protected_unchanged':True,'protected_count':len(protected),'source_snapshot_hashes':report['private_source_snapshot_hashes'],'authored_source_hashes':report['authored_source_hashes'],'commands':commands,'game_execution':False}
(D/'BUILD.json').write_text(json.dumps(out,indent=2)+'\n');(O/'BUILD.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k not in {'commands','source_snapshot_hashes','authored_source_hashes'}}))
