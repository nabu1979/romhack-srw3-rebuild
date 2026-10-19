#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Compose the bounded ordinary manual-counter saber owner with the frozen production card binary; never run."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;PUBLIC=ROOT/'public'
BASE=ROOT/'private/sfc-production-card-native-o2-v1';BUILD=ROOT/'private/project/build'
OUTPUT_PREFIX='sfc-production-ordinary-saber-native-o2-v3'
BASE_SHA='809e540a1c7d1b34d6ac65fe9e6d832bd09f4a5a6cc02f97e4235cb66f0757d8'
FORBIDDEN=('sfc-ordinary-saber-producer-receipt-v2','sfc-ordinary-saber-owner-v2','sfc-production-ordinary-saber-runtime-v2','sfc-ordinary-saber-producer-receipt','sfc-ordinary-saber-owner','sfc-production-ordinary-saber-runtime','sfc-profile-session-v2','sfc-profile-neutral-runtime','sfc-profile-card-neutral','sfc-profile-rifle-neutral','sfc-profile-saber-neutral','sfc-profile-rifle-adapter','sfc-profile-session','sfc-card-owner-bridge','sfc-gundam-rifle-runtime')
ADDED=[
 'sfc-ordinary-saber-owner-v3/saber_endpoint.cpp','sfc-ordinary-saber-owner-v3/saber_session_adapter.cpp',
 'sfc-ordinary-saber-owner-v3/runtime_owner.cpp','sfc-ordinary-saber-owner-v3/trial_model.cpp','sfc-ordinary-saber-owner-v3/cleanup_guard.cpp',
 'sfc-ordinary-saber-producer-receipt-v3/producer_receipt.cpp',
 'sfc-gm-saber-trial/saber_source.cpp','sfc-gm-saber-trial/saber_packet_contract.cpp',
 'sfc-owned-packet/sfc_owned_packet.cpp','sfc-fixed-exchange/fixed_exchange.cpp',
 'sfc-growth-input/sfc_growth_input.cpp','sfc-mech-input/sfc_mech_input.cpp',
 'sfc-prepared-input/sfc_prepared_input.cpp','sfc-core/sfc_core.cpp']

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(ok,why):
 if not ok:raise ValueError(why)
def module(path,name):
 raw=path.read_bytes();spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
 exec(compile(raw,str(path),'exec'),m.__dict__);require(path.read_bytes()==raw,'import source unchanged');return m

def clean(command):
 out=[];i=0
 while i<len(command):
  word=command[i]
  if word in ('-o','-c','-MF','-MT','-MQ'):i+=2;continue
  if word in ('-MD','-MMD','-MP') or word.startswith('-O'):i+=1;continue
  require(not ('SRW_SFC_' in word and '_TEST' in word),'test macro in native command')
  if word=='-I' and i+1<len(command) and PUBLIC in Path(command[i+1]).parents:i+=2;continue
  if word.startswith('-I') and PUBLIC in Path(word[2:]).parents:i+=1;continue
  out.append(word);i+=1
 return out

def verify_protected(protected):
 for path,digest in protected.items():require(sha(path)==digest,'changed input '+path)

def read_context():
 module(HERE/'verify_sources.py','ordinary_sources').verify()
 protected={str(ROOT/name):digest for name,digest in json.loads((HERE/'input-pins.json').read_text())['files'].items()};verify_protected(protected)
 for directory in ('sfc-ordinary-saber-owner-v3','sfc-ordinary-saber-producer-receipt-v3'):
  protected.update({str(ROOT/name):digest for name,digest in json.loads((PUBLIC/directory/'source-pins.json').read_text())['files'].items()})
 verify_protected(protected)
 plan=json.loads((BASE/'build-plan.json').read_text());rows=json.loads((BASE/'object-map.json').read_text())
 require(len(rows)==458 and sha(BASE/'SRW3_UI_Native_Prototype')==BASE_SHA,'production base identity')
 protected[str(BASE/'SRW3_UI_Native_Prototype')]=BASE_SHA
 for group in ('source_hashes','protected','headers'):protected.update(plan.get(group,{}))
 for row in rows:protected[row['object']]=row['object_sha256']
 for directory in ('sfc-production-card-runtime','sfc-ordinary-saber-owner-v3','sfc-ordinary-saber-producer-receipt-v3'):
  manifest=PUBLIC/directory/('manifest.json' if directory=='sfc-ordinary-saber-producer-receipt-v3' else 'artifact-manifest.json')
  for name,entry in json.loads(manifest.read_text())['files'].items():protected[str(manifest.parent/name)]=entry['sha256'] if isinstance(entry,dict) else entry
 # Existing main and original before/after calls remain byte-for-byte identical.
 prior=module(PUBLIC/'sfc-production-card-runtime/build_o2.py','prior_card_builder')
 proposal=module(PUBLIC/'sfc-production-host/propose_build.py','prior_host_proposal')
 neutral=ROOT/'private/sfc-profile-neutral-native-o2-v1'
 require((BASE/'main.cpp').read_bytes()==proposal.transform_main((neutral/'main.cpp').read_bytes()),'main exact source recipe')
 _,seams=prior.transform_shard((neutral/'SLPS_025.30_full_122.c').read_bytes());require(seams['exact_reverse'],'unchanged four card callbacks')
 replace={str(PUBLIC/'sfc-production-card-runtime'/name):HERE/name for name in ('runtime_bridge.cpp','card_backend.cpp')}
 replace[str(PUBLIC/'sfc-production-host/production_host.cpp')]=HERE/'production_host.cpp'
 old=[row for row in rows if row['source'] in replace];require(len(old)==3,'exact three replaced Host/wrapper objects')
 sources=[replace[row['source']] for row in old]+[PUBLIC/name for name in ADDED]
 require(len(sources)==17 and not ({str(p) for p in sources}&{row['source'] for row in rows if row not in old}),'unique new source closure')
 for source in sources:protected[str(source)]=sha(source)
 for name in ('assets','bios','mods','psx_execution'):
  require((BASE/name).is_dir(),'base asset directory')
  for path in (BASE/name).rglob('*'):
   if path.is_file():protected[str(path)]=sha(path)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):protected[str(BASE/name)]=sha(BASE/name)
 for word in plan['link_command']:
  if word.endswith('.a') or '.so' in Path(word).name:
   path=Path(word);path=(path if path.is_absolute() else BUILD/path).resolve();protected[str(path)]=sha(path)
 verify_protected(protected)
 return rows,plan,old,sources,protected

def make_plan(context,out):
 rows,plan,old,sources,protected=context;old_objects={row['object'] for row in old}
 link=list(plan['link_command']);require({x for x in link if x.endswith('.o')}=={row['object'] for row in rows},'base link closure')
 for row in rows:require(link.count(row['object'])==1,'unique object')
 link=[x for x in link if x not in old_objects]
 newrows=[dict(row,action='reuse') for row in rows if row not in old]
 candidates=[cmd for cmd in plan['compile_commands'] if '-c' in cmd and cmd[cmd.index('-c')+1]==str(PUBLIC/'sfc-production-card-runtime/runtime_bridge.cpp')]
 require(len(candidates)==1,'original C++ compiler flags');template=clean(candidates[0])+['-I'+str(PUBLIC/name) for name in ('sfc-core','sfc-prepared-input','sfc-growth-input','sfc-mech-input')];commands=[]
 for index,source in enumerate(sources):
  obj=out/'objects'/('host-'+str(index)+'.o');command=template+['-O2','-std=c++17','-c',str(source),'-o',str(obj)]
  commands.append(command);link.insert(1,str(obj));newrows.append({'source':str(source),'object':str(obj),'action':'add'})
 link[link.index('-o')+1]=str(out/'SRW3_UI_Native_Prototype')
 link=[('-Wl,--dependency-file='+str(out/'link.d')) if x.startswith('-Wl,--dependency-file=') else x for x in link]
 require(len(commands)==17 and len(newrows)==472 and not old_objects.intersection(link),'new object closure')
 require({x for x in link if x.endswith('.o')}=={row['object'] for row in newrows},'final link closure')
 return commands,newrows,link

def validate_output(out):
 require(out==out.resolve() and ((ROOT/'private' in out.parents) or (out.parent==Path('/tmp') and (out.name==OUTPUT_PREFIX or out.name.startswith(OUTPUT_PREFIX+'-')))) and out.parent.is_dir() and not out.exists(),'new private output only')

def run(output=None):
 context=read_context();out=ROOT/'private/ordinary-saber-runtime-verify-only' if output is None else output.absolute()
 if output is not None:validate_output(out)
 commands,rows,link=make_plan(context,out);protected=context[4];headers={}
 for cmd in commands:
  source=cmd[cmd.index('-c')+1];raw=subprocess.check_output(clean(cmd)+['-I'+str(PUBLIC/name) for name in ('sfc-core','sfc-prepared-input','sfc-growth-input','sfc-mech-input')]+['-MM',source],cwd=BUILD,text=True)
  for word in raw.replace('\\\n',' ').split(':',1)[1].split():
   path=Path(word);path=(path if path.is_absolute() else BUILD/path).resolve()
   require(not any(part in path.parts for part in FORBIDDEN) and not any(part.startswith('sfc-normal-attack-token') or part.startswith('sfc-normal-move-lease') for part in path.parts),'prototype dependency')
   if 'sfc-gm-saber-trial' in path.parts:require(path.name in ('saber_source.hpp','saber_source.cpp','saber_packet_contract.hpp','saber_packet_contract.cpp'),'old private owner dependency')
   headers[str(path)]=sha(path)
 protected.update(headers);verify_protected(protected)
 summary={'schema':'production-ordinary-saber-runtime-build-v3','native_ready':False,'bounded_counter_battle':True,'ordinary_card_connected':True,'game_execution':False,'real_entropy':False,'compiled':17,'linked':472,'reused':455,'replaced_host_tus':3,'headers_verified':len(headers),'main_unchanged_exact_recipe':True,'card_seam_unchanged_exact_reverse':True,'new_generated_callbacks':0,'inputs_unchanged':True,'output_written':output is not None}
 if output is None:return summary
 out.mkdir();(out/'objects').mkdir()
 report={'schema':'production-ordinary-saber-runtime-plan-v3','base_binary_sha256':BASE_SHA,'source_hashes':{row['source']:sha(row['source']) for row in rows},'protected':protected,'headers':headers,'compile_commands':commands,'link_command':link,'object_map':rows,'native_ready':False}
 (out/'build-plan.json').write_text(json.dumps(report,indent=2)+'\n')
 env=os.environ.copy();env['LD_LIBRARY_PATH']=str(ROOT/'sysroot/usr/lib/x86_64-linux-gnu')
 for index,cmd in enumerate(commands):
  with (out/f'compile-{index}.log').open('x') as log:subprocess.run(cmd,cwd=BUILD,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
  print('compiled',index+1,'of',len(commands),flush=True)
 with (out/'link.log').open('x') as log:subprocess.run(link,cwd=BUILD,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 verify_protected(protected)
 symbols=subprocess.check_output(['nm','-C','-g',str(out/'SRW3_UI_Native_Prototype')],text=True,stderr=subprocess.DEVNULL)
 for forbidden in ('srw3::ordinary_saber_host_v2::','srw3::ordinary_saber_endpoint_v2::','srw3::ordinary_saber_producer_v2::','srw3::ordinary_saber_owner_v2::','srw_ordinary_saber_runtime_v2::','srw3::ordinary_gm_saber_v2::','srw3::ordinary_saber_host::','srw3::ordinary_saber_endpoint::','srw3::ordinary_saber_producer::','srw3::ordinary_saber_owner::','srw_ordinary_saber_runtime::','srw3::ordinary_gm_saber::','srw3::normal_move_lease','srw3::normal_attack_token','srw3::profile_session::','srw3::profile_neutral::','srw3::profile_rifle_neutral::','srw3::profile_saber_neutral::','srw3::production_host::','srw3::sfc_gm_saber_trial::','srw_saber_runtime::','srw_sfc_card_test_','srw_sfc_saber_test_','srw_sfc_profile_lifetime','srw_sfc_profile_validate_backend','srw_sfc_profile_invalidate_progress'):
  require(forbidden not in symbols,'prototype/test symbol in final binary')
 for required in ('srw3::ordinary_saber_host_v3::','srw3::ordinary_saber_endpoint_v3::','srw3::ordinary_saber_producer_v3::','srw3::ordinary_saber_owner_v3::','srw_ordinary_saber_runtime_v3::','srw3::profile_session_production::',' T srw_sfc_card_before',' T srw_sfc_card_after'):
  require(required in symbols,'missing integrated symbol')
 for name in ('assets','bios','mods','psx_execution'):shutil.copytree(BASE/name,out/name)
 for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):shutil.copy2(BASE/name,out/name)
 for path,digest in protected.items():
  p=Path(path)
  if BASE in p.parents and p.parts[len(BASE.parts)] in ('assets','bios','mods','psx_execution','game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):require(sha(out/p.relative_to(BASE))==digest,'asset readback')
 verify_protected(protected)
 for row in rows:row['object_sha256']=sha(row['object'])
 (out/'object-map.json').write_text(json.dumps(rows,indent=2)+'\n');summary.update(binary_sha256=sha(out/'SRW3_UI_Native_Prototype'),native_game_verified=False)
 (out/'build-validation.json').write_text(json.dumps(summary,indent=2)+'\n');return summary
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--verify-only',action='store_true');group.add_argument('--output',type=Path);args=parser.parse_args();print(json.dumps(run(args.output),indent=2))
