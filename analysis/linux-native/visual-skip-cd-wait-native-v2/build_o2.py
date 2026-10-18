#!/usr/bin/env python3
"""One-TU isolated sample-bound correction over frozen CD-native v1a."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
BASE='bedab46e792bc7bcb96bcdd0b739daa25bb8fcf8c40b67cec416883800d1e843'
PLAN='d9ad048a7b4aed80231f069e1b21c986c9cf177c04c57e8d5120cf01f20409bd'
MAP='33699efcf3a082661c9f8de72ac219b0f8c661c887efe0db43aa8510f5ac01ae'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(x,m):
 if not x:raise ValueError(m)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prepared=a.prepared.resolve();out=a.output.absolute();base=ROOT/'private/visual-cd-wait-native-o2-v1a'
 require(ROOT/'private' in prepared.parents and ROOT/'private' in out.parents and out==out.resolve() and not out.exists(),'new private output')
 require(prepared not in out.parents and out not in prepared.parents and prepared!=out,'separate output')
 require(sha(base/'SRW3_UI_Native_Prototype')==BASE and sha(base/'build-plan.json')==PLAN and sha(base/'object-map.json')==MAP,'base identity')
 p=json.loads((base/'build-plan.json').read_text());oldmap=json.loads((base/'object-map.json').read_text());m=json.loads((prepared/'manifest.json').read_text())
 protected={str(base/'SRW3_UI_Native_Prototype'):BASE,str(base/'build-plan.json'):PLAN,str(base/'object-map.json'):MAP}
 for key in ['protected_inputs','original_live_source_hashes','historical_snapshot_hashes','existing_header_hashes','original_object_hashes']:protected.update(p[key])
 for r in oldmap:protected[r['object']]=r['object_sha256']
 oldsrc=ROOT/'private/visual-cd-wait-native-v1';oldmanifest=json.loads((oldsrc/'manifest.json').read_text());protected[str(oldsrc/'manifest.json')]=p['prepared_manifest_sha256']
 for n,h in oldmanifest['outputs'].items():protected[str(oldsrc/n)]=h
 protected[str(prepared/'manifest.json')]=sha(prepared/'manifest.json')
 for n,h in m['outputs'].items():protected[str(prepared/n)]=h
 for n,h in protected.items():require(sha(n)==h,'input mismatch '+n)
 rows=[r for r in oldmap if Path(r['source']).name=='psx_cycles.c'];require(len(rows)==1,'adapter object');old=rows[0]
 cmds=[c for c in p['compile_commands'] if Path(c[c.index('-c')+1]).name=='psx_cycles.c'];require(len(cmds)==1,'compile command')
 out.mkdir();(out/'objects').mkdir();obj=out/'objects/psx_cycles.c.o';source=prepared/'runtime/src/psx_cycles.c';cmd=list(cmds[0]);cmd[cmd.index('-c')+1]=str(source);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(obj)+'.d'
 link=list(p['link_command']);require(link.count(old['object'])==1,'link adapter');link[link.index(old['object'])]=str(obj);link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 plan={'schema':'srw-cd-sample-bound-build-v1','base_binary_sha256':BASE,'protected_inputs':protected,'compile_commands':[cmd],'link_command':link,'base_object_map_sha256':MAP}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for name,c in [('compile',cmd),('link',link)]:
  with (out/(name+'.log')).open('w') as f:subprocess.run(c,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for n,h in protected.items():require(sha(n)==h,'input changed '+n)
 om=[]
 for r in oldmap:
  s=dict(r);s['action']='reuse'
  if r==old:s.update(source=str(source),object=str(obj),action='replace',object_sha256=sha(obj))
  om.append(s)
 (out/'object-map.json').write_text(json.dumps(om,indent=2)+'\n')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 result={'schema':'srw-cd-sample-bound-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':1,'reused':461,'linked':462,'all_inputs_unchanged':True,'new_guest_logging':False,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
