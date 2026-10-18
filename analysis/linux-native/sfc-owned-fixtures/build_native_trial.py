#!/usr/bin/env python3
"""Isolated relink using unchanged normal objects plus two prepared shards.
No source or output in the original project is modified. Private output only.
"""
import argparse,hashlib,json,os,shlex,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('prepared',type=Path);p.add_argument('output',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
 b=Path(__file__).resolve().parents[2];normal=b/'private/project/build'
 prepared=a.prepared.resolve();out=a.output.resolve()
 if b/'private' not in out.parents or out.exists():raise ValueError('new private output required')
 manifest=json.loads((prepared/'manifest.json').read_text())
 for i in (136,137):
  data=(prepared/f'SLPS_025.30_full_{i}.c').read_bytes()
  if hashlib.sha256(data).hexdigest()!=manifest[f'patched_shard{i}_sha256']:raise ValueError('prepared hash differs')
 db=json.loads(subprocess.check_output([str(b/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']))
 def record(suffix):
  hits=[x for x in db if x.get('file','').endswith(suffix)]
  if len(hits)!=1:raise ValueError('ambiguous compile entry')
  return hits[0]
 def compile_command(rec,source,obj,cpp=False):
  args=shlex.split(rec['command']);new=[];i=0
  while i<len(args):
   s=args[i]
   if s in ('-o','-MF','-MT','-c'):i+=2;continue
   if s=='-MD':i+=1;continue
   new.append(s);i+=1
  new+=['-I'+str(b/'private/project/generated')]
  for name in ('sfc-core','sfc-growth-input','sfc-mech-input','sfc-prepared-input'):
   new+=['-I'+str(b/'public'/name)]
  if cpp:new+=['-std=c++17']
  return new+['-c',str(source),'-o',str(obj)]
 cmds=[];replacements={}
 for i in (136,137):
  rec=record(f'SLPS_025.30_full_{i}.c');obj=out/f'shard{i}.o'
  old=shlex.split(rec['command']);replacements[old[old.index('-o')+1]]=str(obj)
  cmds.append(compile_command(rec,prepared/f'SLPS_025.30_full_{i}.c',obj))
 # Source inventory comes from the reviewed authored preparation script.
 import importlib.util
 spec=importlib.util.spec_from_file_location('prep',b/'public/sfc-owned-trial/prepare_owned_source.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 cpp=record('runtime/src/main.cpp');extras=[]
 for index,source in enumerate(m.SOURCES):
  path=b/'public'/source
  if not path.is_file():raise ValueError('component incomplete: '+source)
  obj=out/f'component{index}.o';extras.append(str(obj));cmds.append(compile_command(cpp,path,obj,True))
 line=subprocess.check_output([str(b/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','commands','SRW3_UI_Native_Prototype'],text=True).splitlines()[-1]
 parts=line.split(' && ')
 if parts[0]!=':':raise ValueError('unexpected link shell shape')
 link=shlex.split(parts[1]);count=0
 for i,s in enumerate(link):
  if s in replacements:link[i]=replacements[s];count+=1
  if s.startswith('-Wl,--dependency-file='):link[i]='-Wl,--dependency-file='+str(out/'link.d')
 if count!=2:raise ValueError('missing replaced object')
 index=link.index('-o');link[index+1]=str(out/'SRW3_UI_Native_Prototype')
 # Put authored object inputs before static library resolution.
 link[1:1]=extras;cmds.append(link)
 if not a.execute:
  print(json.dumps(dict(scope='dry-run only',compile_steps=len(cmds)-1,replaced_objects=2,output=str(out))));return
 source_paths=[Path(cmd[cmd.index('-c')+1]) for cmd in cmds[:-1]]
 source_paths += list((b/'public/sfc-owned-trial').glob('*.hpp'))
 source_hashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}
 out.mkdir()
 baseline=normal/'SRW3_UI_Native_Prototype';before=hashlib.sha256(baseline.read_bytes()).hexdigest()
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(b/'sysroot/usr/lib/x86_64-linux-gnu')
 with (out/'build.log').open('w') as log:
  for cmd in cmds:
   log.write(shlex.join(cmd)+'\n');log.flush();subprocess.run(cmd,cwd=normal,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 if hashlib.sha256(baseline.read_bytes()).hexdigest()!=before:raise RuntimeError('normal binary changed')
 if any(hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest for path,digest in source_hashes.items()):raise RuntimeError('source changed during build')
 for name in ('assets','bios','mods','psx_execution'):
  if (normal/name).exists():(out/name).symlink_to(normal/name,target_is_directory=True)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):
  if (normal/name).exists():(out/name).write_bytes((normal/name).read_bytes())
 report=dict(source_sha256=source_hashes,normal_binary_sha256=before,normal_binary_unchanged=True,replaced_objects=2,trial_sha256=hashlib.sha256((out/'SRW3_UI_Native_Prototype').read_bytes()).hexdigest(),game_run=False)
 (out/'build-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
