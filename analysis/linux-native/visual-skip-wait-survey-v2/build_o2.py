#!/usr/bin/env python3
"""Four-TU count-only delta over the frozen fixed-SFC/visual-wait-v3 binary."""
from pathlib import Path
import argparse,hashlib,json,os,shlex,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[2]
BASE_SHA='19328a4b0ab3d847d6d7d24ba64b1e14bde0052a67c9deca9db8a8dc721cb9a2'
PLAN_SHA='254ea357d69963bcb02c9dbc449ace91c8f7327b8d9997655e77a530470719e8'
MAP_SHA='9c9d93d38217692d930558d47385c9a4690b895ab4e51f04133b0500d8f3b865'
def require(x,msg):
 if not x:raise ValueError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
 base=ROOT/'private/owned-visual-native-o2-v1';oldruntime=ROOT/'private/psxrecomp-visual-wait-v3';normal=ROOT/'private/project/build';prepared=a.prepared.resolve();out=a.output.absolute()
 require(ROOT/'private' in prepared.parents and ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'absent separate private output required')
 require(out!=prepared and out not in prepared.parents and prepared not in out.parents,'output overlap')
 require(sha(base/'SRW3_UI_Native_Prototype')==BASE_SHA and sha(base/'build-plan.json')==PLAN_SHA and sha(base/'object-map.json')==MAP_SHA,'base identity')
 p=json.loads((base/'build-plan.json').read_text());oldmap=json.loads((base/'object-map.json').read_text());manifest=json.loads((prepared/'survey-manifest.json').read_text())
 protected=dict(p['protected_inputs']);protected[str(base/'SRW3_UI_Native_Prototype')]=BASE_SHA
 for n,h in protected.items():require(sha(n)==h,'protected mismatch '+n)
 historical={};live={};preserved={}
 for n,h in p['source_hashes'].items():
  live[n]=sha(n)
  if live[n]!=h:
   rel=Path(n).relative_to(ROOT);backup=ROOT/'private/owned-visual-reproduction-v1'/rel
   require(sha(backup)==h,'missing exact historical source '+n);historical[n]={'snapshot':str(backup),'sha256':h};preserved[str(backup)]=h
 require(set(historical)=={str(ROOT/'public/sfc-resolution-kernel/sfc_resolution_kernel.cpp')},'unexpected changed source set')
 oldhash={r['object']:sha(r['object']) for r in oldmap};require(len(oldhash)==460,'base objects')
 for row in oldmap:require(oldhash[row['object']]==row['object_sha256'],'base object mismatch')
 for n,h in manifest['outputs'].items():require(sha(prepared/n)==h,'prepared mismatch')
 headers={str(q):sha(q) for folder in (oldruntime/'runtime/include',oldruntime/'runtime/src') for q in folder.rglob('*') if q.is_file() and q.suffix in ('.h','.hpp','.inc')}
 # The private runtime's main and local host include are the exact base inputs.
 require(sha(oldruntime/'runtime/src/main.cpp')==manifest['input_sha256']['runtime/src/main.cpp'],'main source')
 require(sha(oldruntime/'runtime/src/srw_visual_skip_runtime_host.inc')==manifest['input_sha256']['runtime/src/srw_visual_skip_runtime_host.inc'],'host include')
 db=json.loads(subprocess.check_output([str(ROOT/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']))
 def command(source,obj,record_name):
  found=[r for r in db if r.get('file','').endswith(record_name)];require(len(found)==1,'compile record '+record_name)
  raw=shlex.split(found[0]['command']);result=[raw[0],'-I'+str(prepared/'runtime/include'),'-I'+str(prepared/'runtime/src'),'-I'+str(oldruntime/'runtime/include'),'-I'+str(oldruntime/'runtime/src'),'-I'+str(ROOT/'private/visual-game-admission-v3'),'-I'+str(ROOT/'private/project/generated')];i=1
  while i<len(raw):
   if raw[i] in ('-o','-c','-MF','-MT','-MQ'):i+=2;continue
   if raw[i] in ('-MD','-MMD','-MP') or raw[i].startswith('-O'):i+=1;continue
   result.append(raw[i]);i+=1
  if source.suffix=='.cpp':result+=['-DPSX_ENABLE_OPENGL=0']
  return result+['-O2','-MD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)]
 out.mkdir();(out/'objects').mkdir();link=list(p['link_command']);jobs=[];objectmap=[]
 replacements={'main.cpp':'runtime/src/main.cpp','SLPS_025.30_full_173.c':'generated/SLPS_025.30_full_173.c','SLPS_025.30_full_176.c':'generated/SLPS_025.30_full_176.c'}
 for row in oldmap:
  r=dict(row);r['action']='reuse';r['old_object']=row['object'];r['old_object_sha256']=row['object_sha256'];name=Path(row['source']).name
  if name in replacements:
   src=prepared/replacements[name];obj=out/'objects'/(name+'.o');jobs.append(command(src,obj,'/runtime/src/main.cpp' if name=='main.cpp' else name));link[link.index(row['object'])]=str(obj);r.update(source=str(src),object=str(obj),action='replace')
  objectmap.append(r)
 src=prepared/'runtime/src/visual_wait_survey.cpp';obj=out/'objects/visual_wait_survey.cpp.o';jobs.append(command(src,obj,'/runtime/src/main.cpp'));link.insert(1,str(obj));objectmap.append({'source':str(src),'object':str(obj),'action':'add'})
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 require(len(jobs)==4 and len([x for x in link if x.endswith('.o')])==461,'delta object count')
 plan={'schema':'srw-visual-wait-survey-o2-build-v2','base_binary_sha256':BASE_SHA,'base_plan_sha256':PLAN_SHA,'base_object_map_sha256':MAP_SHA,'historical_source_recovery':historical,'original_live_source_hashes':live,'historical_snapshot_hashes':preserved,'existing_header_hashes':headers,'original_object_hashes':oldhash,'protected_inputs':protected,'prepared_manifest_sha256':sha(prepared/'survey-manifest.json'),'compile_commands':jobs,'link_command':link,'object_map':objectmap}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 def compile_one(pair):
  i,c=pair
  with (out/f'compile-{i}.log').open('w') as f:subprocess.run(c,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',Path(c[c.index('-c')+1]).name,flush=True)
 with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(compile_one,enumerate(jobs)))
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for group in (protected,live,preserved,headers,oldhash):
  for n,h in group.items():require(sha(n)==h,'input changed '+n)
 for n,h in manifest['outputs'].items():require(sha(prepared/n)==h,'prepared changed '+n)
 for n in ('assets','bios','mods','psx_execution'):shutil.copytree(base/n,out/n)
 for n in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(base/n,out/n)
 for row in objectmap:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(objectmap,indent=2)+'\n')
 validation={'schema':'srw-visual-wait-survey-o2-build-validation-v2','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compile_count':4,'reused_objects':457,'replaced_objects':3,'added_objects':1,'linked_objects':461,'all_original_sources_objects_headers_binary_state_preserved':True,'historical_sfc_snapshot_preserved':True,'guest_execution':False,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(validation,indent=2)+'\n');print('LINK OK',json.dumps(validation),flush=True)
if __name__=='__main__':main()
