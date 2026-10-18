#!/usr/bin/env python3
"""Fresh neutral-v2 host objects and pinned additive game copies, never game run.

New authored prototype; no new license grant. All pre-existing files preserved.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASE=ROOT/'private/sfc-profile-card-native-o2-v1';PUBLIC=ROOT/'public'
BASE_SHA='c7c54b37da56f0566e5a74038c18f8722dbd5846295a5e95c38069285d1e1f04'
ANCESTORS=[BASE,ROOT/'private/sfc-profile-session-native-o2-v1',ROOT/'private/sfc-gundam-rifle-native-o2-v3']
OLD_DIRS=('sfc-profile-session','sfc-profile-rifle-adapter','sfc-card-owner-bridge')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def module(path,name):
 data=path.read_bytes();spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
 previous=sys.dont_write_bytecode
 try:sys.dont_write_bytecode=True;exec(compile(data,str(path),'exec'),m.__dict__)
 finally:sys.dont_write_bytecode=previous
 require(path.read_bytes()==data,'recipe changed during import');return m

def clean(cmd):
 result=[];i=0
 while i<len(cmd):
  word=cmd[i]
  if word in ('-o','-c','-MF','-MT','-MQ'):i+=2;continue
  if word in ('-MD','-MMD','-MP') or word.startswith('-O'):i+=1;continue
  if word=='-I' and i+1<len(cmd):
   if cmd[i+1] in [str(PUBLIC/d) for d in OLD_DIRS]:i+=2;continue
  if word.startswith('-I') and word[2:] in [str(PUBLIC/d) for d in OLD_DIRS]:i+=1;continue
  result.append(word);i+=1
 return result

def read_context():
 pins=json.loads((HERE/'input-pins.json').read_text())['files']
 for name,expected in pins.items():require(sha(ROOT/name)==expected,'frozen build input '+name)
 require(sha(BASE/'SRW3_UI_Native_Prototype')==BASE_SHA,'base binary')
 neutral=PUBLIC/'sfc-profile-neutral-runtime'
 component=module(neutral/'verify_components.py','neutral_components');component.verify()
 seam=module(neutral/'verify_source_recipes.py','neutral_seams');evidence=seam.verify()
 rifle=seam.module(Path('sfc-gundam-rifle-runtime/prepare_runtime.py'));card=seam.module(Path('sfc-card-owner-bridge/prepare_card_seams.py'));main=seam.module(Path('sfc-profile-session-build/build_o2.py'))
 _,proposed=rifle.verify(ROOT/'private/project/disc/SLPS_025.30',ROOT/'private/project/generated',ROOT/'psxrecomp/runtime/src')
 derived={('SLPS_025.30_full_'+k[5:]+'.c') if k.startswith('shard') else k+'.c':v.encode() for k,v in proposed.items()}
 derived['SLPS_025.30_full_122.c'],_=card.transform(derived['SLPS_025.30_full_122.c'])
 derived['main.cpp']=main.main_source((main.BASE/'main.cpp').read_bytes())
 require(len(derived)==8,'eight freshly rebuilt native copy inputs')
 plans=[json.loads((b/'build-plan.json').read_text()) for b in ANCESTORS]
 rows=json.loads((BASE/'object-map.json').read_text());require(len(rows)==470,'base object set')
 protected={str(ROOT/p):h for p,h in pins.items()};protected[str(BASE/'SRW3_UI_Native_Prototype')]=BASE_SHA
 for plan in plans:
  for group in ('source_hashes','protected','headers','author_headers'):
   for path,value in plan.get(group,{}).items():
    require(sha(path)==value,'unchanged base dependency '+path);protected[path]=value
 for row in rows:
  require(sha(row['object'])==row['object_sha256'],'base object identity');protected[row['object']]=row['object_sha256']
  require(sha(row['source'])==plans[0]['source_hashes'][row['source']],'base source identity')
 # Retained private runtime assets/configuration and linked library inputs are
 # also frozen. No existing source/object/asset/card is rewritten.
 for name in ('assets','bios','mods','psx_execution'):
  require((BASE/name).is_dir(),'base runtime asset directory')
  for path in (BASE/name).rglob('*'):
   if path.is_file():protected[str(path)]=sha(path)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):
  protected[str(BASE/name)]=sha(BASE/name)
 for word in plans[0]['link_command']:
  if word.endswith('.a') or '.so' in Path(word).name:
   path=Path(word);path=path if path.is_absolute() else ROOT/'private/project/build'/path
   require(path.is_file(),'link library input');protected[str(path.resolve())]=sha(path)
   if word.endswith('.a'):
    symbols=subprocess.check_output(['nm','-g','--defined-only',str(path)],text=True,stderr=subprocess.DEVNULL)
    require('profile_session' not in symbols and 'srw_sfc_' not in symbols,'hidden SFC owner in reused archive')
 for name,h in json.loads((neutral/'dependency_pins.json').read_text())['files'].items():protected[str(ROOT/name)]=h
 # Every old SFC host TU is removed, including old common arithmetic objects;
 # only unrelated frozen visual-skip-scope remains among public base objects.
 old=[r for r in rows if PUBLIC in Path(r['source']).parents and 'visual-skip-scope' not in Path(r['source']).parts]
 require(len(old)==21,'exact old host removal set')
 host_sources=[PUBLIC/p for p in component.sources()]
 old_source_set={str(p) for p in host_sources}|{str(PUBLIC/d/f) for d,f in [('sfc-profile-session','profile_session.cpp'),('sfc-profile-rifle-adapter','runtime_bridge.cpp'),('sfc-profile-rifle-adapter','rifle_session_adapter.cpp'),('sfc-card-owner-bridge','card_owner_bridge.cpp'),('sfc-card-owner-bridge','card_native_bridge.cpp')]}
 require(all(r['source'] in old_source_set for r in old),'unknown old host TU; do not silently strip')
 for name,data in derived.items():
  match=[r for r in rows if Path(r['source']).name==name];require(len(match)==1,'unique native copy '+name)
  require(Path(match[0]['source']).read_bytes()==data,'base derived copy differs from exact recipe: '+name)
 def command(source):
  found=[c for p in plans for c in p['compile_commands'] if '-c' in c and c[c.index('-c')+1]==str(source)]
  require(len(found)==1,'unique original compdb command '+str(source));return clean(found[0])
 return rows,plans,protected,old,host_sources,derived,command,evidence

def make_plan(context,out):
 rows,plans,protected,old,host_sources,derived,command,evidence=context
 old_objects={r['object'] for r in old};link=list(plans[0]['link_command'])
 require(len({r['object'] for r in rows})==470,'duplicate base object')
 for r in rows:require(link.count(r['object'])==1,'base link identity')
 require({x for x in link if x.endswith('.o')}=={r['object'] for r in rows},'untracked base link object')
 link=[x for x in link if x not in old_objects]
 commands=[];newrows=[];closure_sources=[]
 for row in rows:
  if row['object'] in old_objects:continue
  r=dict(row);r['action']='reuse';name=Path(r['source']).name
  if name in derived:
   source=out/name;obj=out/'objects'/('native-'+name+'.o');cmd=command(r['source'])
   # Explicitly retain the old main's local include directory for .inc files.
   cmd[1:1]=['-I'+str(Path(r['source']).parent)]
   cmd+=['-O2','-c',str(source),'-o',str(obj)];commands.append(cmd)
   closure_sources.append((cmd,Path(r['source'])))
   link[link.index(r['object'])]=str(obj);r.update(source=str(source),object=str(obj),action='replace')
  newrows.append(r)
 template=command(PUBLIC/'sfc-profile-rifle-adapter/runtime_bridge.cpp')
 for i,source in enumerate(host_sources):
  obj=out/'objects'/('host-'+str(i)+'.o');cmd=template+['-O2','-std=c++17','-c',str(source),'-o',str(obj)]
  commands.append(cmd);closure_sources.append((cmd,source));link.insert(1,str(obj))
  newrows.append({'source':str(source),'object':str(obj),'action':'add'})
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
 link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 require(len(commands)==39 and len(newrows)==480,'fresh/reuse object counts')
 require(not old_objects.intersection(link),'old host object survived link')
 require({x for x in link if x.endswith('.o')}=={r['object'] for r in newrows},'link/object-map disagreement')
 return commands,newrows,link,closure_sources

def dependency_closure(closure_sources):
 result={}
 for command,existing_source in closure_sources:
  # Existing source is byte-identical to the planned private copy. Run the
  # actual source-specific compdb flags, with no compile or generated outputs.
  cmd=clean(command)+['-MM',str(existing_source)]
  raw=subprocess.check_output(cmd,cwd=ROOT/'private/project/build',text=True)
  for word in raw.replace('\\\n',' ').split(':',1)[1].split():
   path=Path(word);path=path if path.is_absolute() else ROOT/'private/project/build'/path;path=path.resolve()
   require(not any(PUBLIC/d in path.parents for d in OLD_DIRS),'old v1-dependent header in fresh TU')
   require(path.is_file(),'dependency does not resolve');result[str(path)]=sha(path)
 return result

def verify_unchanged(protected):
 for path,digest in protected.items():require(sha(path)==digest,'input changed '+path)

def run(output=None):
 context=read_context();out=(ROOT/'private/neutral-build-verify-only') if output is None else output.absolute()
 if output is not None:require(out==out.resolve() and ROOT/'private' in out.parents and not out.exists() and out.parent.is_dir(),'new private output required')
 commands,rows,link,closure_sources=make_plan(context,out)
 protected=context[2];headers=dependency_closure(closure_sources);protected.update(headers);verify_unchanged(protected)
 if output is None:
  return {'schema':'neutral-build-read-only-preflight-v1','compiled_when_run':39,'fresh_host_tus':31,'old_host_tus_removed':21,'linked_when_run':480,'reused':441,'headers_verified':len(headers),'whole_shared_shards_normalized_equal':4,'source_copies_exact':8,'inputs_unchanged':True,'output_written':False,'game_execution':False}
 out.mkdir();(out/'objects').mkdir()
 for name,data in context[5].items():
  with (out/name).open('xb') as f:f.write(data)
  require((out/name).read_bytes()==data,'derived copy readback')
 report={'schema':'neutral-profile-native-build-plan-v1','base_binary_sha256':BASE_SHA,'source_hashes':{r['source']:sha(r['source']) for r in rows},'protected':protected,'headers':headers,'compile_commands':commands,'link_command':link,'object_map':rows,'seam_evidence':context[7],'test_bootstrap_only':True}
 (out/'build-plan.json').write_text(json.dumps(report,indent=2)+'\n')
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for i,command in enumerate(commands):
  with (out/f'compile-{i}.log').open('x') as log:subprocess.run(command,cwd=ROOT/'private/project/build',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
  print('compiled',i+1,'of',len(commands),flush=True)
 with (out/'link.log').open('x') as log:subprocess.run(link,cwd=ROOT/'private/project/build',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 verify_unchanged(protected)
 for name in ('assets','bios','mods','psx_execution'):shutil.copytree(BASE/name,out/name)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(BASE/name,out/name)
 for path,digest in protected.items():
  source=Path(path)
  if BASE in source.parents and source.parts[len(BASE.parts)] in ('assets','bios','mods','psx_execution','game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):
   require(sha(out/source.relative_to(BASE))==digest,'runtime asset copy readback')
 verify_unchanged(protected)
 for row in rows:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(rows,indent=2)+'\n')
 validation={'schema':'neutral-profile-native-build-validation-v1','binary_sha256':sha(out/'SRW3_UI_Native_Prototype'),'compiled':39,'fresh_host_tus':31,'old_host_tus_removed':21,'linked':480,'reused':441,'header_closure':len(headers),'inputs_unchanged':True,'test_bootstrap_only':True,'native_game_verified':False,'game_execution':False}
 (out/'build-validation.json').write_text(json.dumps(validation,indent=2)+'\n');return validation

def main():
 parser=argparse.ArgumentParser(description=__doc__);g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--verify-only',action='store_true');g.add_argument('--output',type=Path);args=parser.parse_args()
 print(json.dumps(run(args.output),indent=2))
if __name__=='__main__':main()
