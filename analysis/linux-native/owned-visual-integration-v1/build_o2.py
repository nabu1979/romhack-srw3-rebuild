#!/usr/bin/env python3
"""Isolated 13-TU O2 delta over the frozen visual wait-v3 object map."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shlex,shutil,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
BASE_SHA='40eac7d0d0f393a5812ba07ba6b5925697840f20fe76d28d40528da4879a9a76'
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 base=ROOT/'private/visual-wait-native-o2-v3';normal=ROOT/'private/project/build';prepared=a.prepared.resolve();out=a.output.absolute()
 require(ROOT/'private' in prepared.parents and ROOT/'private' in out.resolve().parents and out==out.resolve() and not out.exists() and not out.is_symlink(),'new separate private output required')
 require(prepared not in out.parents and out not in prepared.parents and prepared!=out,'prepared/output overlap')
 spec=importlib.util.spec_from_file_location('combined_prep',HERE/'prepare_combined.py');prep=importlib.util.module_from_spec(spec);spec.loader.exec_module(prep)
 prep.check_pins();expected,em=prep.prepare(ROOT/'private/project/generated',ROOT/'private/project/disc/SLPS_025.30')
 manifest=json.loads((prepared/'combined-manifest.json').read_text());require(manifest==em,'prepared manifest differs')
 for n,data in expected.items():require((prepared/n).read_bytes()==data,'prepared source differs')
 p=json.loads((base/'build-plan.json').read_text());v=json.loads((base/'build-validation.json').read_text());require(v['binary_sha256']==BASE_SHA,'wrong base')
 protected={str(base/'SRW3_UI_Native_Prototype'):BASE_SHA,
  str(ROOT/'private/owned-native-v4/SRW3_UI_Native_Prototype'):'8cf2f0c50490039adaa9160880f94f58ee5333390eafc02339032d14e3a26ff0',
  str(normal/'SRW3_UI_Native_Prototype'):'a7d99fbf3a3cd0943dd7fe92694e66c3d16f3eb5e8cf40a80d105e481b915a12',
  str(ROOT/'private/run014/saves/openbios/state_8013C000_slot07.pst'):'e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421'}
 for n,h in protected.items():require(sha(n)==h,'protected input mismatch '+n)
 for n,h in p['source_hashes'].items():require(sha(n)==h,'base source mismatch '+n)
 oldmap=p['object_map'];require(len(oldmap)==449,'wrong base map')
 oldobjects={row['object']:sha(row['object']) for row in oldmap}
 require(len(oldobjects)==449,'duplicate base object')
 for row in oldmap:require(oldobjects[row['object']]==row['old_object_sha256'] if row['action']=='reuse' else True,'base reuse object mismatch')
 # Final v3 object map pins also cover its sole replaced object.
 finalmap=json.loads((base/'object-map.json').read_text())
 for row in finalmap:require(sha(row['object'])==row['object_sha256'],'base final object mismatch')
 runtime=ROOT/'private/psxrecomp-visual-wait-v3/runtime/include'
 headers={str(q):sha(q) for q in runtime.rglob('*') if q.is_file()}
 db=json.loads(subprocess.check_output([str(ROOT/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']))
 def record(name):
  found=[r for r in db if r.get('file','').endswith(name)];require(len(found)==1,'compile record ambiguity '+name);return found[0]
 def clean(args):
  result=[];i=0
  while i<len(args):
   s=args[i]
   if s in ('-o','-c','-MF','-MT'):i+=2;continue
   if s=='-MD' or s.startswith('-O'):i+=1;continue
   result.append(s);i+=1
  return result
 includes=['-I'+str(runtime),'-I'+str(prepared),'-I'+str(ROOT/'private/visual-game-admission-v3'),'-I'+str(ROOT/'private/project/generated')]
 includes+=['-I'+str(ROOT/'public'/n) for n in manifest['component_include_dirs']]
 out.mkdir();(out/'objects').mkdir();commands=[];replacements={};newmap=[]
 for shard in [136,137]:
  name=f'SLPS_025.30_full_{shard}.c';src=prepared/name;obj=out/'objects'/f'shard{shard}.o';old=next(r for r in oldmap if Path(r['source']).name==name)
  cmd=clean(shlex.split(record(name)['command']));cmd[1:1]=includes;cmd+=['-O2','-c',str(src),'-o',str(obj)];commands.append(cmd);replacements[old['object']]=(src,obj)
 cpp=clean(p['compile_commands'][0])
 for i,n in enumerate(manifest['components']):
  src=ROOT/'public'/n;obj=out/'objects'/f'owned{i}.o';cmd=list(cpp);cmd[1:1]=includes;cmd+=['-O2','-std=c++17','-c',str(src),'-o',str(obj)];commands.append(cmd)
  newmap.append({'source':str(src),'object':str(obj),'action':'add'})
 require(len(commands)==13,'compile count')
 link=list(p['link_command']);source_hashes={}
 objectmap=[]
 for row in oldmap:
  n=dict(row);n['old_object']=row['object'];n['old_object_sha256']=oldobjects[row['object']]
  if row['object'] in replacements:
   src,obj=replacements[row['object']];link[link.index(row['object'])]=str(obj);n.update(source=str(src),object=str(obj),action='replace')
  else:n['action']='reuse'
  objectmap.append(n)
 objectmap+=newmap
 link[1:1]=[r['object'] for r in newmap];link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
 link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 for row in objectmap:source_hashes[row['source']]=sha(row['source'])
 require(len(source_hashes)==460 and len([x for x in link if x.endswith('.o')])==460,'source/object total')
 plan={'schema':'srw-owned-visual-o2-build-v1','base_binary_sha256':BASE_SHA,'base_plan_sha256':sha(base/'build-plan.json'),'prepared_manifest_sha256':sha(prepared/'combined-manifest.json'),
  'source_hashes':source_hashes,'old_source_hashes':p['source_hashes'],'original_object_hashes':oldobjects,'protected_inputs':protected,'existing_header_hashes':headers,'compile_commands':commands,'link_command':link,'object_map':objectmap}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 def compile_one(pair):
  i,cmd=pair
  with (out/f'compile-{i:02}.log').open('w') as f:subprocess.run(cmd,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',i,Path(cmd[cmd.index('-c')+1]).name,flush=True)
 with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(compile_one,enumerate(commands)))
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 prep.check_pins()
 for group in [protected,p['source_hashes'],oldobjects,headers,source_hashes]:
  for n,h in group.items():require(sha(n)==h,'input changed '+n)
 for n,data in expected.items():require((prepared/n).read_bytes()==data,'prepared changed')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 for row in objectmap:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(objectmap,indent=2)+'\n')
 validation={'schema':'srw-owned-visual-o2-build-validation-v1','compile_count':13,'linked_objects':460,'reused_objects':447,'replaced_objects':2,'added_objects':11,'optimization':'O2','all_original_inputs_unchanged':True,'binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json'),'guest_execution':False}
 (out/'build-validation.json').write_text(json.dumps(validation,indent=2)+'\n');print('LINK OK',json.dumps(validation),flush=True)
if __name__=='__main__':main()
