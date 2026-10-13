if not __debug__:
    raise SystemExit('This verification/build helper must not run with Python optimization enabled')
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,time
root=Path(__file__).resolve().parent
u=root/'upstream';g=root/'getter-source'
control=root/'binaries/pcsx-redux-control'
if not control.is_file(): raise RuntimeError('Control binary must be complete and preserved first')
if not g.is_dir(): raise RuntimeError('Restore getter-source from its temporary staging path first')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(control)!=sha(u/'pcsx-redux'):raise RuntimeError('Control binary copy mismatch')
subprocess.run(['python3',str(root/'verify-source-contract.py')],check=True,stdout=subprocess.DEVNULL)
for name in ['objs','deps']:
 if (g/name).exists():raise RuntimeError(f'Unexpected getter build output already present: {name}')
 shutil.copytree(u/name,g/name,copy_function=shutil.copy2)
lu=u/'third_party/luajit';lg=g/'third_party/luajit'
tracked=set(subprocess.check_output(['git','-C',str(lu),'ls-files','-z']).decode().split('\0'))
luajit_outputs=[]
for p in lu.rglob('*'):
 rel=p.relative_to(lu)
 if not p.is_file() or '.git' in rel.parts or str(rel) in tracked:continue
 target=lg/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);luajit_outputs.append({'path':str(rel),'sha256':sha(p)})
modified={'src/core/gpu.h','src/core/pcsxlua.cc','src/core/pcsxffi.lua'}
dep_records=[];expected=[];unaffected=[];allobj={str(p.relative_to(u)):sha(p) for p in (u/'objs').rglob('*.o')}
for p in (g/'deps').rglob('*.dep'):
 text=p.read_text().replace('\\\n',' ')
 if str(u) in text:raise RuntimeError(f'Copied dependencies refer to control source path: {p}')
 target,body=text.split(':',1);inputs=body.split();bad=[s for s in inputs if not (Path(s) if Path(s).is_absolute() else g/s).exists()]
 if bad:raise RuntimeError(f'Dependency path fails to resolve in getter tree: {p}: {bad}')
 intersect=sorted(set(inputs)&modified)
 if target.strip() in allobj:
  dep_records.append({'object':target.strip(),'modified_dependencies':intersect,'dependency_file':str(p.relative_to(g))})
  (expected if intersect else unaffected).append(target.strip())
if set(expected)|set(unaffected)!=set(allobj):raise RuntimeError('Some copied objects have no parsed dependency file')
if not all(any(n in r['modified_dependencies'] for r in dep_records) for n in modified):raise RuntimeError('A changed source or embedded Lua file has no dependent object')
if 'objs/Release/src/core/pcsxlua.o' not in expected:raise RuntimeError('FFI object is missing from expected rebuilds')
# Ensure the modified source mtimes are strictly newer than the preserved objects.
newtime=max(time.time(),max(p.stat().st_mtime for p in (g/'objs').rglob('*.o'))+1)
for name in modified:os.utime(g/name,(newtime,newtime))
result={'strategy':'incremental getter build from preserved same-toolchain unmodified control objects; not an independent clean build','control_binary_sha256':sha(control),'copied_object_hashes':allobj,'expected_rebuilt_objects':sorted(expected),'expected_shared_objects':sorted(unaffected),'dependency_records':dep_records,'copied_luajit_outputs':luajit_outputs,'modified_source_files':sorted(modified),'control_path_in_dependencies':False,'dependency_paths_resolve_in_getter_tree':True}
(root/'incremental-plan.json').write_text(json.dumps(result,indent=2)+'\n')
print('Copied',len(allobj),'objects; expected rebuilds',len(expected),'; expected shared',len(unaffected),'; LuaJIT outputs',len(luajit_outputs))
