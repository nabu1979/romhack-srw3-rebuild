#!/usr/bin/env python3
"""Private fixed-fixture rifle build; no new license grant or game redistribution."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shlex,shutil,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
MAIN_SHA='f6b255e9542074814fc6d070ecb82145a1346692db0fb86671c34163304e1213'
BASE_SHA='40eac7d0d0f393a5812ba07ba6b5925697840f20fe76d28d40528da4879a9a76'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,s):
 if not v:raise ValueError(s)
def main_source(data):
 require(hashlib.sha256(data).hexdigest()==MAIN_SHA,'main identity')
 text=data.decode(); additions=[('#include "drc_output_reset.h"\n','extern "C" void srw_sfc_rifle_reset(void) noexcept;\n'),('extern "C" void psx_frontend_on_rb_snap_loaded(void) {\n','    srw_sfc_rifle_reset();\n'),('    psx_cycles_reset_for_boot();\n','    srw_sfc_rifle_reset();\n')]
 out=text
 for anchor,addition in additions:
  require(out.count(anchor)==1,'main seam ambiguity')
  out=out.replace(anchor,(addition+anchor) if 'psx_cycles_reset' in anchor else anchor+addition,1)
 restored=out
 restored=restored.replace(additions[0][1],'',1)
 require(restored.count(additions[1][1])==2,'reset count')
 restored=restored.replace(additions[1][1],'')
 require(restored==text,'main original roundtrip')
 return out.encode()
def clean(args):
 out=[];i=0
 while i<len(args):
  if args[i] in ('-o','-c','-MF','-MT'):i+=2;continue
  if args[i]=='-MD' or args[i].startswith('-O'):i+=1;continue
  out.append(args[i]);i+=1
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--prepared',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 prep=a.prepared.resolve();out=a.output.absolute();base=ROOT/'private/visual-wait-native-o2-v3';normal=ROOT/'private/project/build'
 require(ROOT/'private' in prep.parents and ROOT/'private' in out.resolve().parents and out==out.resolve() and not out.exists(),'new private output')
 require(prep!=out and prep not in out.parents and out not in prep.parents,'overlap')
 spec=importlib.util.spec_from_file_location('rifle_prep',ROOT/'public/sfc-gundam-rifle-runtime/prepare_runtime.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 report,expected=mod.verify(ROOT/'private/project/disc/SLPS_025.30',ROOT/'private/project/generated',ROOT/'psxrecomp/runtime/src');mod.verify_components()
 for key,text in expected.items():
  name='SLPS_025.30_full_'+key[5:]+'.c' if key.startswith('shard') else key+'.c'
  require((prep/name).read_text()==text,'prepared copy '+name)
 p=json.loads((base/'build-plan.json').read_text());fm=json.loads((base/'object-map.json').read_text())
 require(sha(base/'SRW3_UI_Native_Prototype')==BASE_SHA,'base binary')
 protected={str(base/'SRW3_UI_Native_Prototype'):BASE_SHA,**p['source_hashes']}
 for row in fm:protected[row['object']]=row['object_sha256']
 for n,h in protected.items():require(sha(n)==h,'base changed '+n)
 oldmap=p['object_map']; require(len(oldmap)==449,'base objects')
 runtime=ROOT/'private/psxrecomp-visual-wait-v3/runtime/include';headers={str(q):sha(q) for q in runtime.rglob('*') if q.is_file()}
 db=json.loads(subprocess.check_output([str(ROOT/'sysroot/usr/bin/ninja'),'-C',str(normal),'-t','compdb']))
 def record(name):
  rows=[r for r in db if Path(r.get('file','')).name==name];require(len(rows)==1,'compile ambiguity '+name);return rows[0]
 out.mkdir();(out/'objects').mkdir()
 mainrow=next(r for r in oldmap if Path(r['source']).name=='main.cpp');(out/'main.cpp').write_bytes(main_source(Path(mainrow['source']).read_bytes()))
 main_dir=Path(mainrow['source']).parent
 for name,h in {'gl_postfx.inc':'7e2f489b6ac944e18b33fc08188bda4d72fe318fbefbc0d6c7623c3c08e72b18','srw_visual_skip_runtime_host.inc':'7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a'}.items():
  require(sha(main_dir/name)==h,'main inline include pin');protected[str(main_dir/name)]=h
 includes=['-I'+str(main_dir),'-I'+str(runtime),'-I'+str(prep),'-I'+str(ROOT/'private/visual-game-admission-v3'),'-I'+str(ROOT/'private/project/generated'),'-I'+str(ROOT/'psxrecomp/runtime/src')]+['-I'+str(ROOT/'public'/n) for n in mod.INCLUDES]
 sources={'main.cpp':out/'main.cpp',**{f'SLPS_025.30_full_{i}.c':prep/f'SLPS_025.30_full_{i}.c' for i in (122,123,133,136,137)},'boot_state.c':prep/'boot_state.c','savestate.c':prep/'savestate.c'}
 commands=[];replacement={};newrows=[]
 for name,src in sources.items():
  old=next(r for r in oldmap if Path(r['source']).name==name);obj=out/'objects'/(name+'.o')
  cmd=clean(shlex.split(record(name)['command']));cmd[1:1]=includes;cmd+=['-O2','-c',str(src),'-o',str(obj)];commands.append(cmd);replacement[old['object']]=(src,obj)
 cpp=clean(p['compile_commands'][0])
 for i,n in enumerate(mod.SOURCES):
  src=ROOT/'public'/n;obj=out/'objects'/f'rifle{i}.o';cmd=list(cpp);cmd[1:1]=includes;cmd+=['-O2','-std=c++17','-c',str(src),'-o',str(obj)];commands.append(cmd);newrows.append({'source':str(src),'object':str(obj),'action':'add'})
 link=list(p['link_command']);omap=[]
 for row in oldmap:
  n=dict(row);n['old_object']=row['object'];n['old_object_sha256']=sha(row['object'])
  if row['object'] in replacement:
   src,obj=replacement[row['object']];link[link.index(row['object'])]=str(obj);n.update(source=str(src),object=str(obj),action='replace')
  else:n['action']='reuse'
  omap.append(n)
 omap+=newrows;link[1:1]=[r['object'] for r in newrows];link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype');link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 sh={r['source']:sha(r['source']) for r in omap}
 author_headers={str(q):sha(q) for d in {Path(n).parts[0] for n in mod.SOURCES} for q in (ROOT/'public'/d).glob('*.h*') if q.is_file()}
 plan={'schema':'srw-rifle-o2-build-v1','base_binary_sha256':BASE_SHA,'source_hashes':sh,'protected':protected,'headers':headers,'author_headers':author_headers,'compile_commands':commands,'link_command':link,'object_map':omap}
 (out/'build-plan.json').write_text(json.dumps(plan,indent=2)+'\n');env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 def one(pair):
  i,cmd=pair
  with (out/f'compile-{i:02}.log').open('w') as f:subprocess.run(cmd,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
  print('compiled',i,Path(cmd[cmd.index('-c')+1]).name,flush=True)
 with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(one,enumerate(commands)))
 with (out/'link.log').open('w') as f:subprocess.run(link,cwd=normal,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
 for group in (protected,sh,headers,author_headers):
  for n,h in group.items():require(sha(n)==h,'input changed '+n)
 mod.verify_components()
 for n in ('assets','bios','mods','psx_execution'):shutil.copytree(base/n,out/n)
 for n in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(base/n,out/n)
 for row in omap:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(omap,indent=2)+'\n')
 result={'schema':'srw-rifle-o2-build-validation-v1','compile_count':len(commands),'linked_objects':len(omap),'reused_objects':len(oldmap)-len(replacement),'replaced_objects':len(replacement),'added_objects':len(newrows),'tracked_inputs_unchanged':True,'binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'game_executed':False,'square_feature_supported':False,'purpose':'dedicated normal Circle rifle trial; visual hooks in replaced shards are not composed'}
 (out/'build-validation.json').write_text(json.dumps(result,indent=2)+'\n');print('LINK OK',json.dumps(result),flush=True)
if __name__=='__main__':main()
