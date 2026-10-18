#!/usr/bin/env python3
"""Five replacements and one added host-only sampling TU over frozen CD wait v3."""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,os,shutil,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE='a3cda537b7ccd06b977bc9c5b2e991426185c80befdefd271d464f470658330f'
PLAN='6fc574ef029c5d581767dd00a50a01160b7844eb390f3979821803e92c126043'
MAP='b76d4aec4b7e062c05690371992584dccb10e57300e7fe94ad19e56990e4e84f'
TEMPLATES='2534f06b7aea120fdfc487a599b03e6310b7bf179b770fafd3ecc4ff440ea356'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prepared=a.prepared.resolve();out=a.output.absolute();base=ROOT/'private/visual-cd-wait-native-o2-v3'
 require(ROOT/'private' in prepared.parents and ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output')
 require(prepared not in out.parents and out not in prepared.parents and prepared!=out,'separate output')
 require(sha(base/'SRW3_UI_Native_Prototype')==BASE and sha(base/'build-plan.json')==PLAN and sha(base/'object-map.json')==MAP,'base identity')
 require(sha(HERE/'compile_templates.json')==TEMPLATES,'compile templates')
 p=json.loads((base/'build-plan.json').read_text());oldmap=json.loads((base/'object-map.json').read_text());m=json.loads((prepared/'manifest.json').read_text());templates=json.loads((HERE/'compile_templates.json').read_text())
 require(len(oldmap)==462 and m['base_binary_sha256']==BASE,'base contract')
 protected=dict(p['protected_inputs']);protected.update({str(base/'SRW3_UI_Native_Prototype'):BASE,str(base/'build-plan.json'):PLAN,str(base/'object-map.json'):MAP,str(HERE/'compile_templates.json'):TEMPLATES,str(prepared/'manifest.json'):sha(prepared/'manifest.json')})
 for r in oldmap:protected[r['object']]=r['object_sha256']
 for n,h in m['outputs'].items():protected[str(prepared/n)]=h
 for name,info in m['sources'].items():
  rows=[r for r in oldmap if Path(r['source']).name==name];require(len(rows)==1,'one source '+name);protected[rows[0]['source']]=info['source_sha256']
 # Preserve all existing headers/includes used by the historical delta and normal
 # runtime. New headers are separate and placed first, never overwritten.
 roots=[ROOT/'private/psxrecomp-visual-wait-v2/runtime',ROOT/'psxrecomp/runtime',ROOT/'private/visual-cd-wait-native-v1/runtime',ROOT/'private/psxrecomp-visual-wait-v3/runtime']
 for root in roots:
  for f in root.rglob('*'):
   if f.is_file() and f.suffix in ('.h','.hpp','.inc'):
    h=sha(f)
    if str(f) in protected:require(protected[str(f)]==h,'known header changed '+str(f))
    protected[str(f)]=h
 for n,h in protected.items():require(sha(n)==h,'input mismatch '+n)
 out.mkdir();(out/'objects').mkdir();jobs=[];link=list(p['link_command']);mapping=[]
 includes=['-I'+str(prepared/'runtime/include'),'-I'+str(prepared/'runtime/src'),'-I'+str(ROOT/'private/psxrecomp-visual-wait-v2/runtime/include'),'-I'+str(ROOT/'private/psxrecomp-visual-wait-v2/runtime/src'),'-I'+str(ROOT/'private/visual-game-admission-v3'),'-I'+str(ROOT/'private/project/generated')]
 def command(template,source,obj):
  c=[template[0]]+includes;i=1
  while i<len(template):
   x=template[i]
   if x in ['-o','-c','-MF','-MT','-MQ']:i+=2;continue
   if x in ['-MD','-MMD','-MP'] or x.startswith('-O'):i+=1;continue
   c.append(x);i+=1
  return c+['-O2','-MD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)]
 for old in oldmap:
  row=dict(old);row['action']='reuse';name=Path(old['source']).name
  if name in templates:
   source=prepared/'runtime/src'/name;obj=out/'objects'/(name+'.o');jobs.append(command(templates[name],source,obj));require(link.count(old['object'])==1,'link unique '+name);link[link.index(old['object'])]=str(obj);row.update(source=str(source),object=str(obj),action='replace')
  mapping.append(row)
 source=prepared/'runtime/src/component_sampling.cpp';obj=out/'objects/component_sampling.cpp.o';jobs.append(command(templates['main.cpp'],source,obj));link.insert(1,str(obj));mapping.append({'source':str(source),'object':str(obj),'action':'add'})
 require(len(jobs)==6 and len(mapping)==463 and sum(r['action']=='reuse' for r in mapping)==457,'delta count')
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 plan={'schema':'srw-component-sampling-build-v1','base_binary_sha256':BASE,'protected_inputs':protected,'compile_commands':jobs,'link_command':link,'base_object_map_sha256':MAP,'new_header_precedence':includes,'existing_shared_header_changes':False}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 def run(pair):
  i,c=pair
  with (out/f'compile-{i}.log').open('w') as f:subprocess.run(c,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',Path(c[c.index('-c')+1]).name,flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(run,enumerate(jobs)))
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for n,h in protected.items():require(sha(n)==h,'input changed '+n)
 for r in mapping:r['object_sha256']=sha(r['object'])
 (out/'object-map.json').write_text(json.dumps(mapping,indent=2)+'\n')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 result={'schema':'srw-component-sampling-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':6,'replaced':5,'added':1,'reused':457,'linked':463,'all_inputs_unchanged':True,'new_guest_logging':False,'existing_shared_headers_unchanged':True,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
