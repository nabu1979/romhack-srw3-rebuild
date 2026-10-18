#!/usr/bin/env python3
"""One component TU replacement over the frozen six-TU v1 diagnostic."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
BASE='f37b80513b7a2a629f0b6b6db351c09464ed5a159ef876695cda98d68d4528d5'
PLAN='ed9b668f7e21418cca9cb79bf793d2c5deafe89c926686d013f6776155074c0e'
MAP='f03d0f850df93489cdad81069b97fd881c366434059cf572dd9fe3150cb5ac35'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(x,m):
 if not x:raise ValueError(m)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prepared=a.prepared.resolve();out=a.output.absolute();base=ROOT/'private/visual-component-sampling-native-o2-v1'
 require(ROOT/'private' in prepared.parents and ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output')
 require(prepared not in out.parents and out not in prepared.parents and prepared!=out,'separate output')
 require(sha(base/'SRW3_UI_Native_Prototype')==BASE and sha(base/'build-plan.json')==PLAN and sha(base/'object-map.json')==MAP,'base identity')
 p=json.loads((base/'build-plan.json').read_text());oldmap=json.loads((base/'object-map.json').read_text());m=json.loads((prepared/'manifest.json').read_text())
 require(len(oldmap)==463,'old object count');protected=dict(p['protected_inputs']);protected.update({str(base/'SRW3_UI_Native_Prototype'):BASE,str(base/'build-plan.json'):PLAN,str(base/'object-map.json'):MAP,str(prepared/'manifest.json'):sha(prepared/'manifest.json')})
 for r in oldmap:protected[r['object']]=r['object_sha256']
 for n,h in m['outputs'].items():protected[str(prepared/n)]=h
 require(sha(prepared/'runtime/include/srw_component_sampling.h')==sha(ROOT/'private/visual-component-sampling-v1/runtime/include/srw_component_sampling.h'),'unchanged C ABI')
 for n,h in protected.items():require(sha(n)==h,'input mismatch '+n)
 rows=[r for r in oldmap if Path(r['source']).name=='component_sampling.cpp'];require(len(rows)==1,'component object');old=rows[0]
 cmds=[c for c in p['compile_commands'] if Path(c[c.index('-c')+1]).name=='component_sampling.cpp'];require(len(cmds)==1,'compile command')
 out.mkdir();(out/'objects').mkdir();obj=out/'objects/component_sampling.cpp.o';source=prepared/'runtime/src/component_sampling.cpp';cmd=list(cmds[0]);cmd[1:1]=['-I'+str(prepared/'runtime/include'),'-I'+str(prepared/'runtime/src')];cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(obj)+'.d'
 link=list(p['link_command']);require(link.count(old['object'])==1,'link component');link[link.index(old['object'])]=str(obj);link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 plan={'schema':'srw-component-sampling-build-v2','base_binary_sha256':BASE,'protected_inputs':protected,'compile_commands':[cmd],'link_command':link,'base_object_map_sha256':MAP,'unchanged_hook_objects':5}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for name,c in [('compile',cmd),('link',link)]:
  with (out/(name+'.log')).open('w') as f:subprocess.run(c,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for n,h in protected.items():require(sha(n)==h,'input changed '+n)
 deps=Path(str(obj)+'.d').read_text();require(str(prepared/'runtime/include/sampling_core.hpp') in deps and str(prepared/'runtime/src/sampling_core.cpp') in deps,'new core dependencies')
 om=[]
 for r in oldmap:
  s=dict(r);s['action']='reuse'
  if r==old:s.update(source=str(source),object=str(obj),action='replace',object_sha256=sha(obj))
  om.append(s)
 (out/'object-map.json').write_text(json.dumps(om,indent=2)+'\n')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 result={'schema':'srw-component-sampling-build-validation-v2','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':1,'reused':462,'linked':463,'all_inputs_unchanged':True,'new_guest_logging':False,'existing_instrumented_objects_and_C_ABI_unchanged':True,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
