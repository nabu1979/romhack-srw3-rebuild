#!/usr/bin/env python3
"""O2 delta over the frozen old-snapshot combined runtime, preserving inputs."""
from pathlib import Path
import argparse,hashlib,json,os,shlex,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE='private/visual-cd-wait-native-o2-v3'
PINS={'SRW3_UI_Native_Prototype':'a3cda537b7ccd06b977bc9c5b2e991426185c80befdefd271d464f470658330f','build-plan.json':'6fc574ef029c5d581767dd00a50a01160b7844eb390f3979821803e92c126043','object-map.json':'b76d4aec4b7e062c05690371992584dccb10e57300e7fe94ad19e56990e4e84f'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,m):
 if not v:raise ValueError(m)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prepared=a.prepared.resolve();out=a.output.absolute();base=ROOT/BASE;normal=ROOT/'private/project/build'
 req(ROOT/'private' in prepared.parents and ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'fresh private output')
 req(prepared!=out and prepared not in out.parents and out not in prepared.parents,'separate output')
 protected={str(base/n):h for n,h in PINS.items()}
 for p,h in protected.items():req(sha(p)==h,'base mismatch '+p)
 p=json.loads((base/'build-plan.json').read_text());oldmap=json.loads((base/'object-map.json').read_text());m=json.loads((prepared/'manifest.json').read_text());req(len(oldmap)==462,'base object count')
 protected.update(m['protected_inputs']);protected[str(prepared/'manifest.json')]=sha(prepared/'manifest.json')
 for n,h in m['outputs'].items():protected[str(prepared/n)]=h
 for r in oldmap:protected[r['object']]=r['object_sha256']
 runtime=ROOT/'private/psxrecomp-visual-wait-admission-v1/runtime/include'
 for q in list(runtime.rglob('*'))+list((runtime.parent/'src').glob('*.h'))+list((runtime.parent/'third_party').rglob('*.h')):
  if q.is_file():protected[str(q)]=sha(q)
 # Explicitly seal copied runtime resources, compiler database inputs, and
 # concrete link files. This is a bounded local-reproduction check, not a
 # claim to a hermetic system toolchain or dynamically loaded OS.
 for n in ['assets','bios','mods','psx_execution']:
  for q in (base/n).rglob('*'):
   if q.is_file():protected[str(q)]=sha(q)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:
  protected[str(base/n)]=sha(base/n)
 for n in ['build.ninja','CMakeCache.txt','CMakeFiles/rules.ninja']:
  q=normal/n;req(q.is_file(),'build configuration missing');protected[str(q)]=sha(q)
 for token in p['link_command']:
  if token.endswith(('.a','.so','.so.0','.so.3')):
   q=Path(token);q=q if q.is_absolute() else normal/q
   req(q.is_file(),'link input missing');protected[str(q)]=sha(q)
 for n,h in protected.items():req(sha(n)==h,'input mismatch '+n)
 db=json.loads(subprocess.check_output([str(ROOT/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']))
 original=[r for r in db if r.get('file','').endswith('/runtime/src/main.cpp')];req(len(original)==1,'main compile record')
 original=shlex.split(original[0]['command']);flags=[];i=0
 while i<len(original):
  s=original[i]
  if s in ('-c','-o','-MF','-MT','-MQ'):i+=2;continue
  if s in ('-MD','-MMD','-MP') or s.startswith(('-O','-std=')):i+=1;continue
  flags.append(s);i+=1
 includes=['-I'+str(prepared/'runtime'),'-I'+str(prepared/'game'),'-I'+str(runtime),'-I'+str(runtime.parent/'src'),'-I'+str(ROOT/'private/project/generated')]
 includes+=['-I'+str(q) for q in (prepared/'owned-public').iterdir() if q.is_dir()]
 flags[1:1]=includes;flags+=['-O2','-std=c++17']
 out.mkdir();(out/'objects').mkdir();commands=[];replacements={};add=[]
 wanted=[('main.cpp',prepared/'runtime/main.cpp'),('srw_visual_runtime_bridge.cpp',prepared/'game/srw_visual_runtime_bridge.cpp'),('runtime_bridge.cpp',prepared/'owned-public/sfc-owned-trial/runtime_bridge.cpp')]
 for name,src in wanted:
  rows=[r for r in oldmap if Path(r['source']).name==name];req(len(rows)==1,'ambiguous replacement '+name);obj=out/'objects'/name.replace('.cpp','.o');commands.append(flags+['-c',str(src),'-o',str(obj)]);replacements[rows[0]['object']]=(src,obj)
 for name in ['semantic_runtime.cpp','field_guard.cpp','script_owner.cpp','audio_guard.cpp','resource_guard.cpp','task_guard.cpp']:
  src=prepared/'runtime'/name;req(src.is_file(),'component missing '+name);obj=out/'objects'/name.replace('.cpp','.o');commands.append(flags+['-c',str(src),'-o',str(obj)]);add.append({'source':str(src),'object':str(obj),'action':'add'})
 link=list(p['link_command']);om=[]
 for r in oldmap:
  row=dict(r);row['action']='reuse'
  if r['object'] in replacements:
   src,obj=replacements[r['object']];req(link.count(r['object'])==1,'old object link');link[link.index(r['object'])]=str(obj);row.update(source=str(src),object=str(obj),action='replace')
  om.append(row)
 om+=add;link[1:1]=[r['object'] for r in add];link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 plan={'schema':'srw-semantic-o2-build-v1','protected_inputs':protected,'compile_commands':commands,'link_command':link,'base_object_map_sha256':PINS['object-map.json'],'source_shards_unchanged':True,'old_sfc_snapshot':True}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 def compile_one(pair):
  i,c=pair
  with (out/f'compile-{i:02}.log').open('w') as f:subprocess.run(c,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',i,Path(c[c.index('-c')+1]).name,flush=True)
 with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(compile_one,enumerate(commands)))
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for n,h in protected.items():req(sha(n)==h,'input changed '+n)
 for row in om:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(om,indent=2)+'\n')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 for n,h in protected.items():req(sha(n)==h,'input changed after resource copy '+n)
 result={'schema':'srw-semantic-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':len(commands),'replaced':3,'added':len(add),'reused':459,'linked':len(om),'O2':True,'explicit_protected_inputs_unchanged':True,'hermetic_build':False,'new_guest_logging':False,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
