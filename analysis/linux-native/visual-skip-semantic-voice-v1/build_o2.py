#!/usr/bin/env python3
"""Four-TU original-XA delta, frozen timer-only v10 binary/source preserved."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE=ROOT/'private/visual-skip-semantic-native-o2-v10'
PINS={'SRW3_UI_Native_Prototype':'5643f667b0ba55d983a10d0ec453cdffad067b486f72f9e6ec0a118a9286e0d6','build-plan.json':'f1e65eb7ec1750c43af474525427ce8939989912a8f12c501782544401474355','object-map.json':'c21e5a39eb71d0b49eca16a338379a6c846260ce2a5009cca8908b0df7e8967f'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,s):
 if not v:raise ValueError(s)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prep=a.prepared.resolve();out=a.output.absolute()
 for d in (prep,out):req(ROOT/'private' in d.parents and d==d.resolve(),'private paths')
 req(not out.exists() and prep!=out and prep not in out.parents and out not in prep.parents,'separate fresh output')
 protected={str(BASE/n):h for n,h in PINS.items()}
 for p,h in protected.items():req(sha(p)==h,'base identity '+p)
 oldplan=json.loads((BASE/'build-plan.json').read_text());om=json.loads((BASE/'object-map.json').read_text());m=json.loads((prep/'manifest.json').read_text())
 req(len(om)==468 and m['schema']=='srw-semantic-original-xa-source-v1','exact original-XA recipe')
 protected.update(oldplan['protected_inputs']);protected.update(m['protected_inputs']);protected[str(prep/'manifest.json')]=sha(prep/'manifest.json');protected[str(__file__)]=sha(__file__)
 for n,h in m['outputs'].items():protected[str(prep/n)]=h
 for row in om:protected[row['object']]=row['object_sha256']
 for n in ['assets','bios','mods','psx_execution']:
  for p in (BASE/n).rglob('*'):
   if p.is_file():protected[str(p)]=sha(p)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:protected[str(BASE/n)]=sha(BASE/n)
 for p,h in protected.items():req(sha(p)==h,'input identity '+p)
 rows=[r for r in om if Path(r['source']).name=='semantic_runtime.cpp'];req(len(rows)==1,'one semantic adapter')
 oldprep=Path(rows[0]['source']).parents[1]
 templates=[c for c in oldplan['compile_commands'] if '-c' in c and Path(c[c.index('-c')+1]).name=='semantic_runtime.cpp'];req(len(templates)==1,'pinned adapter command')
 template=[s.replace(str(oldprep),str(prep)) for s in templates[0]]
 req('-O2' in template and not any(s.startswith('-O') and s!='-O2' for s in template),'ordinary O2 flags only')
 req('-I'+str(prep/'runtime') in template and template.index('-I'+str(prep/'runtime'))<next(i for i,s in enumerate(template) if s.startswith('-I') and 'psxrecomp' in s),'private includes first')
 out.mkdir();(out/'objects').mkdir();commands=[];link=list(oldplan['link_command']);replacements={}
 for name in ['semantic_runtime.cpp','audio_guard.cpp','resource_guard.cpp','voice_guard.cpp']:
  src=prep/'runtime'/name;req(src.is_file(),'source missing '+name);obj=out/'objects'/name.replace('.cpp','.o');cmd=list(template);cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);commands.append(cmd)
  existing=[r for r in om if Path(r['source']).name==name]
  if name=='voice_guard.cpp':
   req(not existing,'voice already linked');link[1:1]=[str(obj)];om.append({'source':str(src),'object':str(obj),'action':'add'})
  else:
   req(len(existing)==1,'one replacement '+name);row=existing[0];req(link.count(row['object'])==1,'one old link');link[link.index(row['object'])]=str(obj);replacements[row['object']]=(src,obj)
 for row in om:
  if row.get('action')=='add' and Path(row['source']).name=='voice_guard.cpp':continue
  row['action']='reuse'
  if row['object'] in replacements:
   src,obj=replacements[row['object']];row.update(source=str(src),object=str(obj),action='replace')
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if s.startswith('-Wl,--dependency-file=') else s for s in link]
 plan={'schema':'srw-semantic-original-xa-o2-v1','protected_inputs':protected,'compile_commands':commands,'link_command':link,'base_binary_sha256':PINS['SRW3_UI_Native_Prototype'],'source_shards_unchanged':True,'header_recompile_reason':'audio Proofs gained one explicit bool; only adapter/audio/resource TUs include this header'}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 def compile_one(pair):
  i,cmd=pair
  with (out/f'compile-{i:02}.log').open('w') as f:subprocess.run(cmd,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',Path(cmd[cmd.index('-c')+1]).name,flush=True)
 with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(compile_one,enumerate(commands)))
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for row in om:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(om,indent=2)+'\n')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(BASE/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(BASE/n,out/n)
 for p,h in protected.items():req(sha(p)==h,'input changed '+p)
 result={'schema':'srw-semantic-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':4,'replaced':3,'added':1,'reused':465,'linked':len(om),'O2':True,'explicit_protected_inputs_unchanged':True,'hermetic_build':False,'new_guest_logging':False,'original_voice_settings_preserved':True,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
