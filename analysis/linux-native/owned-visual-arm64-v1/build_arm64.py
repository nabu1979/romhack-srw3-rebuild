#!/usr/bin/env python3
"""Build the pinned fixed-GM combination using a minimal ARM64 O2 delta."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,concurrent.futures,time,shlex
ROOT=Path(__file__).resolve().parents[2]
ARM_SHA='eb7cb86cda0226d628cb9012389f86970738b79a27c4f3b7560dbe2796a9204f'
X86_SHA='19328a4b0ab3d847d6d7d24ba64b1e14bde0052a67c9deca9db8a8dc721cb9a2'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def key(s):
 if '/public/' in s:return 'public/'+s.split('/public/')[-1]
 for part in ['runtime/','recompiler/']:
  if '/'+part in s:return part+s.split('/'+part)[-1]
 return Path(s).name
def clean(args):
 out=[];i=0
 while i<len(args):
  v=args[i]
  if v in ('-c','-o','-MF','-MT','-MQ'):i+=2
  elif v in ('-MD','-MMD','-MP') or v.startswith('-O') or v.startswith('-g'):i+=1
  else:out.append(v);i+=1
 return out
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def finalize(out,elapsed=None):
 p=json.loads((out/'build-plan.json').read_text());records=json.loads((out/'object-map.json').read_text())
 require(p.get('schema')=='srw-owned-visual-arm64-build-v1' and p.get('base_binary_sha256')==ARM_SHA and p.get('desired_x86_binary_sha256')==X86_SHA,'wrong frozen build plan')
 for group in ['original_object_hashes','original_dependency_hashes','copied_input_hashes','protected_hashes']:
  for n,h in p[group].items():require(sha(n)==h,'post-link protected input changed '+n)
 for r in records:
  require(sha(r['object'])==r['object_sha256'],'post-link object changed')
  require(sha(r['source'])==r['source_sha256'],'post-link selected source changed')
 known=set(p['copied_input_hashes'].values())|set(p['original_dependency_hashes'].values());dep_report={}
 for f in (out/'objects').glob('*.o.d'):
  tokens=shlex.split(f.read_text().replace('\\\n','').split(':',1)[1]);values={}
  for n in tokens:
   q=Path(n) if Path(n).is_absolute() else ROOT/'private/project-bullseye/build'/n;h=sha(q)
   require(h in known,'unmatched new dependency '+str(q));values[str(q)]=h
  dep_report[f.name]=values
 require(len(dep_report)==21,'new dependency-file count')
 inc='runtime/src/srw_visual_skip_runtime_host.inc';ih='7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a'
 require(sha(out/'source-snapshot'/inc)==ih,'frozen host include changed')
 dump(out/'dependency-validation.json',{'schema':'srw-owned-visual-arm64-dependency-validation-v1','new_dependency_files':21,'all_new_dependencies_match_prebuild_source_or_header_bytes':True,'host_include_sha256':ih,'host_include_matches_frozen_wait_v2_manifest':True,'dependencies':dep_report})
 binary=out/'SRW3_UI_Native_Prototype';symbols=subprocess.check_output(['nm',str(binary)],text=True)
 require(' srw_sfc_lethal_' not in symbols,'lethal hooks remain')
 for name in ['srw_sfc_owned_commit_finish','srw_visual_game_note','srw_visual_wait_check_native','srw_visual_wait_note']:
  require(any(line.endswith(' T '+name) for line in symbols.splitlines()),'required exported symbol missing '+name)
 (out/'symbols.txt').write_text(symbols)
 require('AArch64' in (out/'elf-header.txt').read_text(),'wrong ELF target')
 v={'schema':'srw-owned-visual-arm64-build-validation-v1','architecture':'aarch64','optimization':'O2','compile_count':21,'reused_objects':439,'removed_objects':5,'linked_objects':460,'binary_sha256':sha(binary),'build_plan_sha256':sha(out/'build-plan.json'),'object_map_sha256':sha(out/'object-map.json'),'old_sources_headers_objects_binaries_unchanged':True,'existing_ARM_macros_ABI_and_library_tail_preserved':True,'old_kernel_snapshot_preserved':True,'game_execution':False,'elapsed_seconds':elapsed}
 dump(out/'build-validation.json',v);print('LINK_OK',json.dumps(v),flush=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--verify-existing',action='store_true');a=ap.parse_args();out=a.output.absolute()
 if a.verify_existing:
  require(ROOT/'private' in out.resolve().parents and out==out.resolve(),'private output required');finalize(out);return
 require(ROOT/'private' in out.resolve().parents and out==out.resolve() and not out.exists(),'absent private output required')
 base=ROOT/'private/lethal-native-arm64-v3-o2';xbase=ROOT/'private/owned-visual-native-o2-v1';seed=ROOT/'private/owned-visual-reproduction-v1';cwd=ROOT/'private/project-bullseye/build'
 p=json.loads((base/'build-plan.json').read_text());x=json.loads((xbase/'build-plan.json').read_text());xm=json.loads((xbase/'object-map.json').read_text())
 require(sha(base/'SRW3_UI_Native_Prototype')==ARM_SHA and sha(xbase/'SRW3_UI_Native_Prototype')==X86_SHA,'base binary identity')
 require(p['architecture']=='aarch64' and p['optimization']=='O2','wrong ARM base')
 records=p['baseline_records']+p['reused_o2_records'];bm={key(r['source']):r for r in records};dm={key(r['source']):r for r in xm}
 require(len(bm)==457 and len(dm)==460,'object/source ambiguity')
 protected={str(base/'SRW3_UI_Native_Prototype'):ARM_SHA,str(xbase/'SRW3_UI_Native_Prototype'):X86_SHA}
 protected.update(x['protected_inputs']);originals={};deps={}
 for r in records:
  obj=r.get('new_object',r.get('object'));h=r.get('new_object_sha256',r.get('object_sha256'));require(sha(obj)==h,'base object changed');originals[obj]=h
  deps.update(r.get('new_dependency_hashes',r.get('dependency_sha256',{})))
 for n,h in deps.items():require(sha(n)==h,'base dependency changed '+n)
 for n,h in protected.items():require(sha(n)==h,'protected input changed '+n)
 seedpins=json.loads((seed/'public/owned-visual-integration-v1/dependency-pins.json').read_text())
 for n,h in seedpins.items():require(sha(seed/n)==h,'old fixed source snapshot changed '+n)
 oldinc=ROOT/'private/psxrecomp-bullseye/runtime/include';newinc=ROOT/'private/psxrecomp-visual-wait-v3/runtime/include'
 for n,h in x['existing_header_hashes'].items():require(sha(n)==h,'desired runtime header changed '+n)
 oldsrc=ROOT/'private/psxrecomp-bullseye/runtime/src';newsrc=ROOT/'private/psxrecomp-visual-wait-v2/runtime/src'
 for f in oldsrc.rglob('*'):
  if f.is_file() and f.suffix in ('.h','.hpp','.inc'):
   q=newsrc/f.relative_to(oldsrc);require(q.is_file() and q.read_bytes()==f.read_bytes(),'existing source-adjacent header drift '+str(f))
 require(sha(ROOT/'private/psxrecomp-visual-wait-v2/runtime/src/srw_visual_skip_runtime_host.inc')=='7d6455a980d79d4307ef93a9a37ff78f0708dd37a5f68780d3ee802d1e56f12a','host include differs from frozen wait provenance')
 declaration=b'int debug_server_input_override_pending(void); /* Non-consuming, includes scheduled routes. */\n'
 for f in oldinc.rglob('*'):
  if not f.is_file():continue
  g=newinc/f.relative_to(oldinc);require(g.is_file(),'missing existing header')
  expected=g.read_bytes()
  if f.name=='debug_server.h':require(expected.count(declaration)==1,'peek declaration changed');expected=expected.replace(declaration,b'',1)
  require(expected==f.read_bytes(),'existing header ABI/inline drift '+str(f))
 selected={}
 for k,r in dm.items():
  q=seed/k if k.startswith('public/') else Path(r['source']);h=x['source_hashes'][r['source']]
  require(q.is_file() and sha(q)==h,'desired fixed source changed '+k);selected[k]=q
 removed=sorted(set(bm)-set(dm));added=sorted(set(dm)-set(bm));changed=sorted(k for k in dm.keys()&bm.keys() if x['source_hashes'][dm[k]['source']]!=bm[k]['source_sha256'])
 require(len(removed)==5 and all(k.startswith(('public/sfc-owned-lethal-trial/','public/sfc-lethal-contract/')) for k in removed),'unexpected removed components')
 require(len(changed)==13 and len(added)==8,'unexpected delta count')
 out.mkdir();(out/'objects').mkdir();snapshot=out/'source-snapshot';input_hashes={}
 def copy(src,dst):
  b=src.read_bytes();input_hashes[str(src)]=hashlib.sha256(b).hexdigest();dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
 for n in seedpins:copy(seed/n,snapshot/n)
 for f in newinc.rglob('*'):
  if f.is_file():copy(f,snapshot/'runtime/include'/f.relative_to(newinc))
 srcdir=ROOT/'private/psxrecomp-visual-wait-v2/runtime/src'
 for f in srcdir.rglob('*'):
  if f.is_file() and f.suffix in ('.h','.hpp','.inc'):copy(f,snapshot/'runtime/src'/f.relative_to(srcdir))
 generated=ROOT/'private/project-bullseye/generated'
 for f in generated.glob('*.h'):copy(f,snapshot/'generated'/f.name)
 visual=ROOT/'private/visual-game-admission-v3'
 for f in visual.glob('*.h'):copy(f,snapshot/'generated'/f.name)
 sources={}
 for k in changed+added:
  relative=k if k.startswith(('public/','runtime/')) else 'generated/'+k
  q=snapshot/relative;copy(selected[k],q);sources[k]=q
 includes=['-I'+str(snapshot/'runtime/include'),'-I'+str(snapshot/'runtime/src'),'-I'+str(snapshot/'generated')]
 includes+=['-I'+str(q) for q in sorted((snapshot/'public').iterdir()) if q.is_dir()]
 main=next(r for r in records if key(r['source'])=='runtime/src/main.cpp');commands=[];mapped={};output_records=[]
 for k in changed+added:
  template=bm[k] if k in bm else main;original=template['compile_command'];cmd=clean(original);cmd[1:1]=includes;obj=out/'objects'/f'delta{len(commands):02d}.o'
  cmd+=['-O2','-MMD','-MF',str(obj)+'.d','-c',str(sources[k]),'-o',str(obj)]
  require([v for v in cmd if v.startswith('-D')]==[v for v in original if v.startswith('-D')],'macro drift')
  commands.append(cmd);mapped[k]=str(obj)
 link=[]
 object_to_key={r.get('new_object',r.get('object')):k for k,r in bm.items()}
 for arg in p['link_command']:
  if arg in object_to_key:
   k=object_to_key[arg]
   if k in removed:continue
   link.append(mapped.get(k,arg))
  else:link.append(arg)
 link[1:1]=[mapped[k] for k in added];link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
 link=[('-Wl,--dependency-file='+str(out/'link.d')) if s.startswith('-Wl,--dependency-file=') else s for s in link]
 require(len([s for s in link if s.endswith('.o')])==460,'link count')
 require(link[link.index('-o')+2:]==p['link_command'][p['link_command'].index('-o')+2:],'ABI library tail drift')
 for k in dm:
  r=bm.get(k);obj=mapped[k] if k in mapped else r.get('new_object',r.get('object'))
  output_records.append({'key':k,'object':obj,'source':str(sources[k] if k in sources else selected[k]),'source_sha256':x['source_hashes'][dm[k]['source']],'action':'compile' if k in mapped else 'reuse'})
 for s in link:
  if s.endswith(('.a','.so')):
   q=Path(s) if Path(s).is_absolute() else cwd/s
   if q.is_file():protected[str(q)]=sha(q)
 for cmd in commands:protected[cmd[0]]=sha(cmd[0])
 env=os.environ.copy();env['LD_LIBRARY_PATH']=p['compiler_host_ld_library_path']
 plan={'schema':'srw-owned-visual-arm64-build-v1','base_binary_sha256':ARM_SHA,'desired_x86_binary_sha256':X86_SHA,'base_plan_sha256':sha(base/'build-plan.json'),'desired_plan_sha256':sha(xbase/'build-plan.json'),'compile_count':21,'reused_count':439,'removed':removed,'added':added,'changed':changed,'compile_commands':commands,'link_command':link,'object_map':output_records,'original_object_hashes':originals,'original_dependency_hashes':deps,'copied_input_hashes':input_hashes,'protected_hashes':protected,'compiler_host_ld_library_path':env['LD_LIBRARY_PATH'],'runtime_header_compatibility':'all existing bytes identical except one added non-consuming debug getter declaration','compiler_version':subprocess.check_output([commands[0][0],'--version'],env=env,text=True).splitlines()[0]}
 dump(out/'build-plan.json',plan)
 def verify():
  for group in (originals,deps,input_hashes,protected):
   for n,h in group.items():require(sha(n)==h,'input changed during build '+n)
 verify();print('PLAN_READY compile=21 reuse=439 remove=5 total=460',flush=True);start=time.monotonic()
 def run(pair):
  i,cmd=pair
  with (out/f'compile-{i:02d}.log').open('w') as log:subprocess.run(cmd,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
  print('COMPILED',i,Path(cmd[cmd.index('-c')+1]).name,round(time.monotonic()-start,1),flush=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,enumerate(commands)))
 verify()
 with (out/'link.log').open('w') as log:subprocess.run(link,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 verify()
 for r in output_records:r['object_sha256']=sha(r['object'])
 dump(out/'object-map.json',output_records)
 for n in ['assets','bios','mods','psx_execution']:shutil.copytree(base/n,out/n)
 for n in ['game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json']:shutil.copy2(base/n,out/n)
 binary=out/'SRW3_UI_Native_Prototype'
 for flag,name in [('-h','elf-header.txt'),('-V','elf-versions.txt'),('-d','elf-dynamic.txt')]:
  with (out/name).open('w') as log:subprocess.run(['readelf',flag,str(binary)],stdout=log,check=True)
 finalize(out,round(time.monotonic()-start,2))
if __name__=='__main__':main()
