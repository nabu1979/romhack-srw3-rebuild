#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Build a bounded ordinary-card candidate runtime; no battle profile, never run."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
PUBLIC=ROOT/'public';BASE=ROOT/'private/sfc-profile-neutral-native-o2-v1';BUILD=ROOT/'private/project/build'
BASE_SHA='786b936dd2c80732a210d513894d8f027ce116fcc43a5699c4e76af64e04b259'
FORBIDDEN=('sfc-profile-session-v2','sfc-profile-neutral-runtime','sfc-profile-card-neutral','sfc-profile-rifle-neutral','sfc-profile-saber-neutral','sfc-profile-rifle-adapter','sfc-profile-session','sfc-card-owner-bridge','sfc-gundam-rifle-runtime','sfc-gm-saber-trial')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(value,message):
 if not value:raise ValueError(message)
def module(path,name):
 raw=path.read_bytes();spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
 old=sys.dont_write_bytecode
 try:sys.dont_write_bytecode=True;exec(compile(raw,str(path),'exec'),m.__dict__)
 finally:sys.dont_write_bytecode=old
 require(path.read_bytes()==raw,'recipe import changed');return m

def transform_shard(original):
 card=module(PUBLIC/'sfc-card-owner-bridge/prepare_card_seams.py','card_source_recipe')
 text=original.decode();require(text.count(card.DECL)==1 and text.count(card.PRE)==2 and text.count(card.POST)==2,'exact four card calls and declarations')
 stripped=text.replace(card.DECL,'',1).replace(card.PRE,'').replace(card.POST,'').encode()
 rebuilt,report=card.transform(stripped);require(rebuilt==original,'card removal exact reverse')
 require(b'srw_sfc_card_' not in stripped,'card symbol remains');return stripped,report

def clean(command):
 out=[];i=0
 while i<len(command):
  word=command[i]
  if word in ('-o','-c','-MF','-MT','-MQ'):i+=2;continue
  if word in ('-MD','-MMD','-MP') or word.startswith('-O'):i+=1;continue
  if word=='-I' and i+1<len(command) and PUBLIC in Path(command[i+1]).parents:i+=2;continue
  if word.startswith('-I') and PUBLIC in Path(word[2:]).parents:i+=1;continue
  require('SRW_SFC_TITLE_PROBE_TEST' not in word and 'SRW_SFC_CARD_RUNTIME_TEST' not in word,'synthetic entropy cannot enter native build')
  out.append(word);i+=1
 return out

def verify_protected(protected):
 for path,digest in protected.items():require(sha(path)==digest,'source/object input changed: '+path)

def read_context():
 module(HERE/'verify_sources.py','card_source_verifier').verify()
 pins=json.loads((HERE/'input-pins.json').read_text())['files'];protected={str(ROOT/name):value for name,value in pins.items()};verify_protected(protected)
 for directory in ('sfc-production-host','sfc-profile-boot-posix','sfc-profile-session-production'):
  manifest=json.loads((PUBLIC/directory/'artifact-manifest.json').read_text())
  for name,value in manifest['files'].items():protected[str(PUBLIC/directory/name)]=value
 verify_protected(protected)
 proposal=module(PUBLIC/'sfc-production-host/propose_build.py','card_host_proposal');evidence=proposal.verify()
 require(evidence['old_host_tus_remove']==31 and evidence['unchanged_base_objects_verified']==480,'base host closure')
 plan=json.loads((BASE/'build-plan.json').read_text());rows=json.loads((BASE/'object-map.json').read_text());require(sha(BASE/'SRW3_UI_Native_Prototype')==BASE_SHA,'base binary')
 protected[str(BASE/'SRW3_UI_Native_Prototype')]=BASE_SHA
 for group in ('source_hashes','protected','headers'):
  protected.update(plan.get(group,{}))
 for row in rows:protected[row['object']]=row['object_sha256']
 old=[row for row in rows if str(Path(row['source']).relative_to(ROOT)) in evidence['old_host_sources']]
 require(len(old)==31,'exact old host objects')
 stripped,card_report=transform_shard((BASE/'SLPS_025.30_full_122.c').read_bytes())
 derived={'main.cpp':proposal.transform_main((BASE/'main.cpp').read_bytes())}
 require(stripped!= (BASE/'SLPS_025.30_full_122.c').read_bytes(),'ordinary-card callbacks remain in reused shard122')
 sources=[PUBLIC/source for source in evidence['fresh_existing_host_sources']]+[HERE/'runtime_bridge.cpp',HERE/'card_backend.cpp'];require(len(sources)==9,'fresh host TUs')
 for name in ('assets','bios','mods','psx_execution'):
  require((BASE/name).is_dir(),'base runtime assets')
  for path in (BASE/name).rglob('*'):
   if path.is_file():protected[str(path)]=sha(path)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):protected[str(BASE/name)]=sha(BASE/name)
 archives=[]
 for word in plan['link_command']:
  if word.endswith('.a') or '.so' in Path(word).name:
   path=Path(word);path=path if path.is_absolute() else BUILD/path;path=path.resolve();require(path.is_file(),'linked library identity');protected[str(path)]=sha(path)
   if word.endswith('.a'):archives.append(str(path))
 retained=[row for row in rows if row not in old and Path(row['source']).name not in derived]
 symbols=subprocess.check_output(['nm','-C','-g']+[row['object'] for row in retained]+archives,text=True,stderr=subprocess.DEVNULL)
 for forbidden in ('srw3::profile_session::','srw3::profile_neutral::','srw3::profile_rifle_neutral::','srw3::profile_saber_neutral::','srw_sfc_profile_','srw_sfc_card_test_'):
  require(forbidden not in symbols,'prototype/card/test symbol in reused objects or archives: '+forbidden)
 # No old runtime supplies any owner ABI implementation; only undefined hooks
 # from the pinned generated copies may remain until the new bridge is linked.
 for line in symbols.splitlines():
  if 'srw_sfc_' in line:require((line.strip().startswith('U srw_sfc_rifle_') or line.strip() in ('U srw_sfc_card_before','U srw_sfc_card_after')),'hidden owner definition/reference')
 verify_protected(protected)
 return rows,plan,protected,old,sources,derived,card_report

def make_plan(context,out):
 rows,plan,protected,old,sources,derived,card_report=context
 old_objects={row['object'] for row in old};link=list(plan['link_command'])
 require({x for x in link if x.endswith('.o')}=={row['object'] for row in rows},'base link closure')
 for row in rows:require(link.count(row['object'])==1,'unique base object')
 link=[word for word in link if word not in old_objects]
 def command(source):
  found=[cmd for cmd in plan['compile_commands'] if '-c' in cmd and cmd[cmd.index('-c')+1]==source]
  require(len(found)==1,'unique original compile command');return clean(found[0])
 commands=[];newrows=[];closure=[]
 for row in rows:
  if row['object'] in old_objects:continue
  next=dict(row);next.pop('object_sha256',None);next['action']='reuse';name=Path(row['source']).name
  if name in derived:
   source=out/name;obj=out/'objects'/('native-'+name+'.o');cmd=command(row['source']);cmd[1:1]=['-I'+str(Path(row['source']).parent)]
   cmd+=['-O2','-c',str(source),'-o',str(obj)];commands.append(cmd);closure.append((cmd,Path(row['source'])))
   link[link.index(row['object'])]=str(obj);next.update(source=str(source),object=str(obj),action='replace')
  newrows.append(next)
 template=command(str(PUBLIC/'sfc-profile-neutral-runtime/runtime_bridge.cpp'))
 for index,source in enumerate(sources):
  obj=out/'objects'/('host-'+str(index)+'.o');cmd=template+['-O2','-std=c++17','-c',str(source),'-o',str(obj)];commands.append(cmd);closure.append((cmd,source));link.insert(1,str(obj));newrows.append({'source':str(source),'object':str(obj),'action':'add'})
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
 link=[('-Wl,--dependency-file='+str(out/'link.d')) if word.startswith('-Wl,--dependency-file=') else word for word in link]
 require(len(commands)==10 and len(newrows)==458,'new native object count')
 require(not old_objects.intersection(link),'old host object retained')
 require({word for word in link if word.endswith('.o')}=={row['object'] for row in newrows},'planned link closure')
 return commands,newrows,link,closure

def headers_for(closure):
 result={}
 for command,source in closure:
  raw=subprocess.check_output(clean(command)+['-MM',str(source)],cwd=BUILD,text=True)
  for word in raw.replace('\\\n',' ').split(':',1)[1].split():
   path=Path(word);path=path if path.is_absolute() else BUILD/path;path=path.resolve()
   require(not any(part in path.parts for part in FORBIDDEN),'prototype header in fresh TU')
   require(path.is_file(),'header resolves');result[str(path)]=sha(path)
 return result

def run(output=None):
 context=read_context();out=ROOT/'private/card-runtime-verify-only' if output is None else output.absolute()
 if output is not None:require(out==out.resolve() and ROOT/'private' in out.parents and out.parent.is_dir() and not out.exists(),'new private output only')
 commands,rows,link,closure=make_plan(context,out);protected=context[2];headers=headers_for(closure);protected.update(headers);verify_protected(protected)
 summary={'schema':'production-card-runtime-build-v1','native_ready':False,'ordinary_sys_probe_only':True,'ordinary_card_connected':True,'game_execution':False,'real_entropy':False,'compiled':10,'fresh_host_tus':9,'old_host_tus_removed':31,'linked':458,'reused':448,'headers_verified':len(headers),'main_exact_reverse':True,'retained_card_seam_exact_reverse':True,'source_copies':1,'inputs_unchanged':True,'output_written':output is not None}
 if output is None:return summary
 out.mkdir();(out/'objects').mkdir()
 for name,data in context[5].items():
  with (out/name).open('xb') as stream:stream.write(data)
  require((out/name).read_bytes()==data,'new source readback')
 report={'schema':'production-card-runtime-plan-v1','base_binary_sha256':BASE_SHA,'source_hashes':{row['source']:sha(row['source']) for row in rows},'protected':protected,'headers':headers,'compile_commands':commands,'link_command':link,'object_map':rows,'retained_card_source_evidence':context[6],'ordinary_sys_probe_only':True,'native_ready':False}
 (out/'build-plan.json').write_text(json.dumps(report,indent=2)+'\n')
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for index,cmd in enumerate(commands):
  with (out/f'compile-{index}.log').open('x') as log:subprocess.run(cmd,cwd=BUILD,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
  print('compiled',index+1,'of',len(commands),flush=True)
 with (out/'link.log').open('x') as log:subprocess.run(link,cwd=BUILD,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 verify_protected(protected)
 symbols=subprocess.check_output(['nm','-C','-g',str(out/'SRW3_UI_Native_Prototype')],text=True,stderr=subprocess.DEVNULL)
 for forbidden in ('srw3::profile_session::','srw3::profile_neutral::','srw3::profile_rifle_neutral::','srw3::profile_saber_neutral::','srw_sfc_card_test_','srw_sfc_profile_lifetime','srw_sfc_profile_validate_backend','srw_sfc_profile_invalidate_progress'):
  require(forbidden not in symbols,'prototype/card/test symbol in final binary: '+forbidden)
 require('srw3::profile_session_production::' in symbols and 'srw_sfc_production_prepare_and_start' in symbols,'new sole production boot namespace present')
 require(' T srw_sfc_card_before' in symbols and ' T srw_sfc_card_after' in symbols,'ordinary-card exports present')
 for name in ('assets','bios','mods','psx_execution'):shutil.copytree(BASE/name,out/name)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(BASE/name,out/name)
 for path,digest in protected.items():
  p=Path(path)
  if BASE in p.parents and p.parts[len(BASE.parts)] in ('assets','bios','mods','psx_execution','game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):require(sha(out/p.relative_to(BASE))==digest,'asset copy readback')
 verify_protected(protected)
 for row in rows:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(rows,indent=2)+'\n')
 summary.update(binary_sha256=sha(out/'SRW3_UI_Native_Prototype'),native_game_verified=False)
 (out/'build-validation.json').write_text(json.dumps(summary,indent=2)+'\n');return summary

def main():
 parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--verify-only',action='store_true');group.add_argument('--output',type=Path);args=parser.parse_args();print(json.dumps(run(args.output),indent=2))
if __name__=='__main__':main()
