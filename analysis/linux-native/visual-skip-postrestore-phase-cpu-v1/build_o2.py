#!/usr/bin/env python3
"""Two-TU five-clock phase companion rebuild; previous binary/objects preserved."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
BASE=ROOT/'private/visual-skip-semantic-voice-native-o2-v1'
PINS={'SRW3_UI_Native_Prototype':'098341973ed5a702039f0f35f56fe017516cb7fbdc4a388c8cbe837984258aa2','build-plan.json':'bef7bf23b94acc01e5ac046d3afbeacf6310e4a0f0afb6b921676f50e7eef918','object-map.json':'fa8eb86f945093989fb682a57f6cbf2c799a58e76ce696cd468de06627d56633'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,s):
 if not v:raise ValueError(s)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();prep=a.prepared.resolve();out=a.output.absolute()
 for d in (prep,out):req(ROOT/'private' in d.parents and d==d.resolve(),'private paths')
 req(not out.exists() and prep!=out and prep not in out.parents and out not in prep.parents,'fresh isolated output')
 protected={str(BASE/n):h for n,h in PINS.items()}
 for p,h in protected.items():req(sha(p)==h,'base identity '+p)
 old=json.loads((BASE/'build-plan.json').read_text());om=json.loads((BASE/'object-map.json').read_text());m=json.loads((prep/'manifest.json').read_text())
 req(len(om)==469 and m['schema']=='srw-postrestore-phase-cpu-source-v1','base/source schema')
 protected.update(old['protected_inputs']);protected.update(m['protected_inputs']);protected[str(prep/'manifest.json')]=sha(prep/'manifest.json');protected[str(__file__)]=sha(__file__)
 for n,h in m['outputs'].items():protected[str(prep/n)]=h
 for row in om:protected[row['object']]=row['object_sha256']
 for n in ['assets','bios','mods','psx_execution']:
  for p in (BASE/n).rglob('*'):
   if p.is_file():protected[str(p)]=sha(p)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:protected[str(BASE/n)]=sha(BASE/n)
 for p,h in protected.items():req(sha(p)==h,'input identity '+p)
 oldcommands=ROOT/'private/visual-skip-semantic-native-o2-v7/build-plan.json'
 req(sha(oldcommands)=='f27dac63f5893dca2f12b3d5cac4ae96548a9225a2186bd49d69934ed4e85dd6','command source identity')
 protected[str(oldcommands)]=sha(oldcommands)
 template=[c for c in json.loads(oldcommands.read_text())['compile_commands'] if Path(c[c.index('-c')+1]).name=='srw_visual_runtime_bridge.cpp'];req(len(template)==1,'one bridge template')
 out.mkdir();(out/'objects').mkdir();jobs=[];link=list(old['link_command'])
 for r in om:r['action']='reuse'
 for name in ['srw_visual_title_decoder.cpp','srw_visual_runtime_bridge.cpp']:
  rows=[r for r in om if Path(r['source']).name==name];req(len(rows)==1,'one source '+name);row=rows[0]
  cmd=list(template[0]);cmd.insert(1,'-I'+str(prep))
  req('-O2' in cmd and not any(s.startswith('-O') and s!='-O2' for s in cmd),'O2 only')
  obj=out/'objects'/(name+'.o');cmd[cmd.index('-c')+1]=str(prep/name);cmd[cmd.index('-o')+1]=str(obj)
  req(link.count(row['object'])==1,'one link replacement');link[link.index(row['object'])]=str(obj)
  row.update(source=str(prep/name),object=str(obj),action='replace');jobs.append(cmd)
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if s.startswith('-Wl,--dependency-file=') else s for s in link]
 plan={'schema':'srw-postrestore-phase-cpu-o2-v1','protected_inputs':protected,'compile_commands':jobs,'link_command':link,'base_binary_sha256':PINS['SRW3_UI_Native_Prototype'],'source_shards_unchanged':True,'new_guest_reads':False,'new_guest_hooks':False,'private_headers_first':True}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for n,cmd in enumerate(jobs):
  with (out/f'compile-{n}.log').open('w') as f:subprocess.run(cmd,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=ROOT/'private/project/build',env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for r in om:r['object_sha256']=sha(r['object'])
 (out/'object-map.json').write_text(json.dumps(om,indent=2)+'\n')
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(BASE/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(BASE/n,out/n)
 for p,h in protected.items():req(sha(p)==h,'input changed '+p)
 result={'schema':'srw-postrestore-phase-cpu-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':2,'replaced':2,'reused':467,'linked':469,'O2':True,'protected_inputs':len(protected),'protected_inputs_unchanged':True,'hermetic_build':False,'new_guest_logging':False,'original_voice_settings_preserved':True,'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json')}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
