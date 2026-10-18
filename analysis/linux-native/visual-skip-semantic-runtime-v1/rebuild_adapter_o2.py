#!/usr/bin/env python3
"""One adapter-TU revision; all other prepared files and linked objects identical."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,s):
 if not v:raise ValueError(s)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,required=True);ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 base=a.base.resolve();prep=a.prepared.resolve();out=a.output.absolute()
 for d in (base,prep,out):req(ROOT/'private' in d.parents and d==d.resolve(),'private paths')
 req(not out.exists(),'fresh output')
 plan=json.loads((base/'build-plan.json').read_text());om=json.loads((base/'object-map.json').read_text());validation=json.loads((base/'build-validation.json').read_text())
 pins={
 '335a35a31c681e729d5ffac0614d06909422f7a02ae7677eaf6de95f19aefa62':('f27dac63f5893dca2f12b3d5cac4ae96548a9225a2186bd49d69934ed4e85dd6','e0434c44a58602a7b00bc0aedceb710438e27c6a88252d57b75a7518abb4dfd3'),
 '347da279f41be48b992179ae50d4661709d16cc34be438a0340c2ad89abd12c2':('974a4658fe9c2bc435c08846456f441e24692614b0cb0f8bdc739b8709528d54','8c69417534c8bd2b193aa4ccc273dc34a967d840a4f9e0ee3689e0eed1f7a1b2'),
 '1b4cf69ff398323cee1310e812d702c896db554b2a4413a95ae83ee686ae0aeb':('6d965b55148db01126afa56d1224757d78c68d67e9f32bbad1f91b46334ce54e','584f0604c2f70099ae0f14925f462871b878df8730c80d55e171799d0542c4ea'),
 '430a8b777af20ffe81fb3cfc9754161b1dfc87cf174d79e609e97ed8ed4b8a31':('6aa8bbe217093e4193d5537474924ac0d8d7ecdbd9474463c5db895d04a37b6c','a092a644db6407fed1e3928305aa50d39c8abbd1b0af8c6ad169f8395d85f1e1')}
 req(validation['binary_sha256'] in pins,'unapproved base revision')
 bp,mp=pins[validation['binary_sha256']]
 req(sha(base/'build-plan.json')==bp and sha(base/'object-map.json')==mp,'pinned base provenance')
 req(sha(base/'SRW3_UI_Native_Prototype')==validation['binary_sha256'],'base binary')
 req(sha(base/'build-plan.json')==validation['build_plan_sha256'] and sha(base/'object-map.json')==validation['object_map_sha256'],'base metadata')
 rows=[r for r in om if Path(r['source']).name=='semantic_runtime.cpp'];req(len(rows)==1,'one adapter');row=rows[0]
 oldprep=Path(row['source']).parents[1];old=json.loads((oldprep/'manifest.json').read_text());new=json.loads((prep/'manifest.json').read_text())
 req(old['outputs'].keys()==new['outputs'].keys(),'same files')
 changes={n for n in old['outputs'] if old['outputs'][n]!=new['outputs'][n]}
 req(changes in ({'runtime/semantic_runtime.cpp'},{'runtime/semantic_runtime.cpp','runtime/expected_metadata.hpp'}),'only adapter and private metadata additions')
 if 'runtime/expected_metadata.hpp' in changes:
  req((prep/'runtime/expected_metadata.hpp').read_bytes().startswith((oldprep/'runtime/expected_metadata.hpp').read_bytes()),'existing metadata identity retained')
  users=[n for n in new['outputs'] if n.endswith(('.cpp','.c','.h','.hpp','.inc')) and b'#include "expected_metadata.hpp"' in (prep/n).read_bytes()]
  req(users==['runtime/semantic_runtime.cpp'],'changed metadata has only rebuilt TU consumer')
 protected={}
 for p,h in plan['protected_inputs'].items():
  if p==str(ROOT/'public/visual-skip-semantic-runtime-v1/semantic_runtime.cpp'):continue
  req(sha(p)==h,'old input mismatch '+p);protected[p]=h
 for n,h in old['outputs'].items():req(sha(oldprep/n)==h,'old prepared source');protected[str(oldprep/n)]=h
 protected.update(new['protected_inputs']);protected[str(prep/'manifest.json')]=sha(prep/'manifest.json')
 for n,h in new['outputs'].items():protected[str(prep/n)]=h
 for r in om:protected[r['object']]=r['object_sha256']
 for n in ['SRW3_UI_Native_Prototype','build-plan.json','object-map.json','build-validation.json']:protected[str(base/n)]=sha(base/n)
 for n in ['assets','bios','mods','psx_execution']:
  for p in (base/n).rglob('*'):
   if p.is_file():protected[str(p)]=sha(p)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:protected[str(base/n)]=sha(base/n)
 for p,h in protected.items():req(sha(p)==h,'input mismatch '+p)
 out.mkdir();(out/'objects').mkdir();obj=out/'objects/semantic_runtime.o'
 commands=[c for c in plan['compile_commands'] if '-c' in c and Path(c[c.index('-c')+1]).name=='semantic_runtime.cpp'];req(len(commands)==1,'old compile command')
 cmd=[s.replace(str(oldprep),str(prep)) for s in commands[0]];cmd[cmd.index('-o')+1]=str(obj)
 link=list(plan['link_command']);req(link.count(row['object'])==1,'one old object');link[link.index(row['object'])]=str(obj);link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
 link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for name,c in [('compile.log',cmd),('link.log',link)]:
  with (out/name).open('w') as f:subprocess.run(c,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for r in om:
  r['action']='reuse'
  if r['object']==row['object']:r.update(source=str(prep/'runtime/semantic_runtime.cpp'),object=str(obj),object_sha256=sha(obj),action='replace')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 for p,h in protected.items():req(sha(p)==h,'input changed '+p)
 (out/'build-plan.json').write_text(json.dumps({'schema':'srw-semantic-adapter-delta-v1','protected_inputs':protected,'compile_commands':[cmd],'link_command':link,'base_binary_sha256':validation['binary_sha256']},indent=2)+'\n')
 (out/'object-map.json').write_text(json.dumps(om,indent=2)+'\n')
 result={'schema':'srw-semantic-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':1,'replaced':1,'added':0,'reused':len(om)-1,'linked':len(om),'O2':True,'explicit_protected_inputs_unchanged':True,'hermetic_build':False,'new_guest_logging':False,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
