#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare fixed one-process coldboot replay. --execute additionally needs parent gate file.
No game process is started by preparation or the test suite.
"""
import argparse,hashlib,importlib.util,json,os,resource,struct,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PRIVATE=ROOT/'private';REPO=ROOT/'repo-candidate'
SRC=REPO/'analysis/sfc-ps1-rules/integration/gm-native-diagnostic'
ADAPTER=REPO/'analysis/sfc-ps1-rules/integration/standalone-live-stat-adapter'
MEDIA=PRIVATE/'phase76-standalone-media/build-01';OWNER=PRIVATE/'phase82-owner-observer'
BUILD=PRIVATE/'phase77-redux-fifo-build';APP=BUILD/'getter-source/pcsx-redux'
LIBRARY_DIR=BUILD/'dependencies/sysroot/usr/lib/x86_64-linux-gnu'
MEDIA_SHA256='772f130a1c5d66c5ef1d83e77f8242fad6ef43b27a9227f0c47350c875257a73'
CANDIDATE_SHA256={'bin':'50f9a6e7a094bda3de8fd350eaf609e6f4988a32798e1e758171e86447fe8060','cue':'0d9aec2e4385d99f58842e2b0751f0c83b37dd844f9d74be482cade9a948db5d'}
PINS={'sfc':'1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34','exe':'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','bin':'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7','cue':'20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090','bios':'23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f','app':'8e0e8f4388f8b5174a193a2028e40e21407464de6a284c7f0e49be9395c37ffe','ram':'80b650dc73976f26c4b113fcafabd72c03f2ed916a2227f4718c4bddbd512878','plan':'a1b50661621098b8c280d76b2861832aabfac813381bd9bef1cffba7c5f5a851'}
LAYOUT='12dfe8958b997130c998a51b4b76ad5ccabff977dda543a2cf5ce59b8bd5066c'
ANIMATION_PIXEL_PINS={42: '0c5cc90b079d0d9c1ded1376357d23a9782a704a83e01731f50ccd162e246492', 43: '877d92638ea00c9259c39d6159aa116bbe78956b7bb32cbeb306f1e962b0cf1d', 44: '739aa7f7b8dd6bed86ef3fd82768126073a18b4dd2ca532215267b44d2bb56ee', 45: 'df46e22bef7b7763900a1eae4bf4ca0ae335d049a150adf20492fa0677128971', 46: 'ca103fb6d907979cc7caf8827ae48a11230cc0d884e43dbb09ba16d5c2ab7d12', 47: 'e5369929929258c3c85a087b948eff7e7f40e3c59c28f1362f86c3294bacb236', 48: '0c5cc90b079d0d9c1ded1376357d23a9782a704a83e01731f50ccd162e246492'}
LABELS={'guard':0x8015D974,'sfc':0x8007B8B4,'fallback':0x8007B930,'tail':0x8007BA68,'bridge':0x8007B8AC,'accept_thunk':0x8015DC70,'reject_thunk':0x8015DC78}
def need(ok,msg):
 if not ok: raise ValueError(msg)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,value):
 with Path(p).open('x') as f:json.dump(value,f,indent=2,sort_keys=True);f.write('\n')
def lua(v):
 if v is None:return 'nil'
 if type(v)is bool:return str(v).lower()
 if type(v)is int:return str(v)
 if type(v)is str:return json.dumps(v,ensure_ascii=True)
 if type(v)is list:return '{'+','.join(map(lua,v))+'}'
 if type(v)is dict:return '{'+','.join('['+lua(k)+']='+lua(x) for k,x in v.items())+'}'
 raise ValueError('Unsupported Lua configuration value')
def load_module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def flatten_plan(plan,reference_root):
 source=plan['phase']+plan['battle'];need(len(plan['phase'])==18 and len(source)==49,'Fixed 18+31 rows required')
 rows=[];actions=[];offset=0
 for i,row in enumerate(source,1):
  need(type(row['frames'])is int and row['frames']>0,'Invalid row frame count');held=set();last=0
  for a in row['actions']:
   need(type(a['frame'])is int and last<=a['frame']<=row['frames'] and a['frame']>=1,'Input ordering/frame changed');last=a['frame']
   need(type(a['down'])is bool and a['button'] in {'START','CIRCLE','CROSS','UP','DOWN','LEFT','RIGHT'},'Input type/button changed')
   if a['down']:need(a['button'] not in held,'Duplicate down');held.add(a['button'])
   else:need(a['button'] in held,'Release not held');held.remove(a['button'])
   actions.append({**a,'frame':offset+a['frame'],'local_frame':a['frame'],'row':i})
  need(not held,'Original process boundary holds input; cannot concatenate without new input')
  expected=row.get('expected_final_pixel_sha256') or next(x['pixels_sha256'] for x in row['expected_captures'] if x['label']=='final')
  if 42<=i<=48:expected=ANIMATION_PIXEL_PINS[i]
  result={'index':i,'label':row['label'],'start_frame':offset,'end_frame':offset+row['frames'],'frames':row['frames'],'reference_sha256':expected}
  # Every image and all nine ranges are measured; only six narrow ranges are route hard gates.
  result['reference_pixels']=str(reference_root/row['label']/'final.pixels')
  result['reference_state_dir']=str(HERE/'reference-ranges'/row['label'])
  rows.append(result);offset+=row['frames']
 need(offset==36900 and len(actions)==224,'Fixed route totals changed')
 return rows,actions

SELECTED_RANGES=[{'name':n,'address':a,'bytes':b} for n,a,b in [
 ('pointer_unit',0x8013BD28,4),('pointer_state',0x8013BD3C,4),('pointer_scenario',0x8013BD40,4),
 ('main_pool',0x8019141C,0x2EBE4),('save_input',0x801C0000,0x1E80),('save_output',0x801C6000,0x1E80),
 ('result_side0_d4',0x8013C114,2),('result_side1_d4',0x8013C10C,2),('result_special',0x80157428,4)]]
def validate_state_policy(rows,policy):
 need(policy.get('schema')=='phase81-semantic-route-policy-v1','Wrong state policy schema')
 need(policy['selected_ranges']==SELECTED_RANGES and policy['selected_range_count']==9 and policy['selected_state_total_bytes']==207096,'Existing nine state ranges changed')
 need(policy.get('hard_ranges')==['pointer_unit','pointer_state','pointer_scenario','result_side0_d4','result_side1_d4','result_special'] and policy.get('hard_state_total_bytes')==20 and policy.get('all_row_range_observations') is True,'Fixed six narrow gate changed')
 need(policy['state_boundary_count']==42 and policy['observation_boundary_count']==7 and len(policy['rows'])==49,'Fixed 42/7 route selection changed')
 pins={};used_sources=set();ref=PRIVATE/'phase66-gm-native-diagnostic/run-01'
 for path,v in policy['source_inputs'].items():
  p=Path(path);need(p.is_file() and p.is_relative_to(ref),'State/image source outside existing reference')
  need(sha(p)==v['sha256'] and p.stat().st_size==v['bytes'],'Reference source identity changed');pins[path]=v['sha256']
 for row,r in zip(rows,policy['rows']):
  i=row['index'];required=i<=41 or i==49;d=ref/row['label']
  need(all(r[k]==row[k] for k in ['index','label','end_frame','reference_pixels','reference_sha256']),'Reference route identity changed')
  need(r['state_required'] is required,'State route selection changed')
  metadata=d/('final.json' if i<=41 else 'final.screen.json');j=json.loads(metadata.read_text())
  geometry={'width':320,'height':240 if 42<=i<=48 else 232,'bpp':0}
  need(r['reference_metadata_path']==str(metadata) and {k:j[k] for k in geometry}==r['geometry']==geometry,'Reference geometry identity changed')
  need(r['pixel_bytes']==geometry['width']*geometry['height']*2==(d/'final.pixels').stat().st_size,'Reference pixel size changed')
  used_sources.update([str(metadata),str(d/'final.pixels')])
  need(len(r['selected_ranges'])==9,'Reference range count changed')
  for selected,span in zip(r['selected_ranges'],SELECTED_RANGES):
   need(all(selected[k]==span[k] for k in span),'Reference range identity changed')
   target=HERE/'reference-ranges'/row['label']/('final-'+span['name']+'.range')
   origin=d/('final-'+span['name']+'.range' if i<=18 else 'final.ram');offset=0 if i<=18 else span['address']-0x80000000
   need(selected['path']==str(target) and selected['source_path']==str(origin) and selected['source_offset']==offset,'Reference range provenance changed')
   original=origin.read_bytes();need(len(original)==(span['bytes'] if i<=18 else 2097152),'Reference RAM/range length changed')
   data=target.read_bytes();need(len(data)==span['bytes'] and data==original[offset:offset+span['bytes']],'Derived range differs from saved reference')
   need(sha(target)==selected['sha256'],'Derived range hash changed');pins[str(target)]=selected['sha256'];used_sources.add(str(origin))
 need(used_sources==set(policy['source_inputs']),'Reference source coverage changed')
 return pins

def validate_media(m):
 need(m.get('schema')=='srw3-standalone-media-build-v1' and m.get('status')=='MEDIA_INTEGRITY_PASS_NATIVE_NOT_RUN','Media not verified')
 need(m['gates']['media_integrity_pass'] is True and m['gates']['protected_inputs_unchanged'] is True,'Media gate failed')
 need(m['observer']['adapter_labels']==LABELS,'Media adapter labels changed')
 need(m['observer']['owner_range']==[0x8015D974,0x8015DCB4] and m['observer']['copy_words']==208,'Wrong owner/copy')
 need([s['sha256'] for s in m['spans']]==['7c77648f34915a330c09fa999e98a4c304a7a33f4034014311872a576c1749e3','b9dbab6c6ef50dfb4a435adf6dab1a6cae8b962596c9754691e0808b1e3f220c'],'Span hashes changed')
 need(m['verification']['passed']is True and m['exe_verification']['passed']is True,'Independent media verification failed')
 need(m['scope']['title_cache_ui_changes'] is False and m['scope']['original_startup_beyond_heap_operand_modified'] is False,'Scope expanded')
 for row in m['candidate'].values():
  p=Path(row['path']);need(p.is_file() and p.is_relative_to(MEDIA),'Candidate path outside media output')
  need(sha(p)==row['sha256'] and p.stat().st_size==row['size'],'Candidate integrity changed')
 return {k:Path(v['path']) for k,v in m['candidate'].items()}

def build_config():
 need(sys.dont_write_bytecode,'Run with -B to avoid source tree writes')
 os.environ['PHASE65_REPO']=str(REPO);os.environ['PHASE65_PRIVATE']=str(PRIVATE)
 gmod=load_module('phase76_adapter',ADAPTER/'generate_candidate.py');g=gmod.generate()
 need(g['layout_digest']==LAYOUT and g['labels']==LABELS,'Adapter generation changed')
 exe=(PRIVATE/'inputs/ps1-original.exe').read_bytes();load=struct.unpack_from('<I',exe,24)[0]
 words={}
 for span in g['spans']:
  for i in range(0,span['reserved_bytes'],4):words[span['start']+i]=struct.unpack_from('<I',span['payload'],i)[0]
 contract=json.loads((SRC/'native-contract.json').read_text())
 external=set(contract['required_external_pcs'])|{0x80064578,0x8006468C,0x800D0CE0,0x800D0CE8}
 external.update(row['address'] for row in json.loads((PRIVATE/'resource-private-instruction-gates.json').read_text()))
 for pc in external:words[pc]=struct.unpack_from('<I',exe,2048+pc-load)[0]
 # Existing selected-static schema only; no rediscovery or new RAM fields.
 ram=(PRIVATE/'resource-natural-battle/battle24-start-one-battle/initial.ram').read_bytes();spans=[]
 for r in contract['required_table_ranges']:
  a,n=r['address'],r['length'];bs=ram[a-0x80000000:a-0x80000000+n]
  need(len(bs)==n and bs==exe[2048+a-load:2048+a-load+n],'Selected static source changed')
  spans.append({'address':a,'expected':list(bs)})
 return {'natural':True,'previous_state':None,'code_words':words,'mapping':g['mapping'],'labels':g['labels'],'selected_table_spans':spans,'source_stat_bytes':list(g['table_bytes']),'external_identity':{'start':0x8015D974,'bytes':832,'code_bytes':780,'table_address':0x8015DC80}},g

def prepare(output):
 output=output.absolute();need(output.resolve()==output and output.is_relative_to(HERE) and not os.path.lexists(output),'Fresh private phase82 output required')
 app=PRIVATE/'redux-396/squashfs-root'
 paths={k:PRIVATE/('inputs/ps1-original.'+k) for k in ('exe','bin','cue')}
 paths.update(sfc=PRIVATE/'inputs/sfc-original.sfc',app=APP,bios=app/'usr/share/pcsx-redux/resources/openbios.bin',ram=PRIVATE/'resource-natural-battle/battle24-start-one-battle/initial.ram',plan=PRIVATE/'resource-replay-plan.json')
 need({k:sha(p) for k,p in paths.items()}==PINS,'Original/tool/plan pin mismatch')
 for name,want in json.loads((HERE/'source-freeze.json').read_text()).items():need(sha(ROOT/name)==want,'Existing source freeze changed')
 media_manifest=MEDIA/'build-manifest-final.json';need(sha(media_manifest)==MEDIA_SHA256,'Immutable media manifest changed');media=json.loads(media_manifest.read_text());candidate=validate_media(media)
 need(all(sha(candidate[k])==v for k,v in CANDIDATE_SHA256.items()),'Same-media binary/CUE pins changed')
 native,g=build_config();owner=json.loads((OWNER/'owner_manifest.json').read_text())
 need({int(k):v for k,v in media['observer']['code_words'].items()}==g['code'] and {int(k):v for k,v in media['observer']['original_to_relocated_pc'].items()}==g['mapping'],'Generated code/mapping differ from verified media manifest')
 need(owner['owner_sha256']==media['spans'][1]['sha256'] and owner['layout_digest']==LAYOUT and owner['labels']==LABELS,'Owner/media manifest mismatch')
 need(bytes(owner['owner_expected'])==g['spans'][1]['payload'],'Owner bytes differ')
 rows,actions=flatten_plan(json.loads(paths['plan'].read_text()),PRIVATE/'phase66-gm-native-diagnostic/run-01')
 references={}
 for r in rows:
  if 'reference_pixels' in r:
   p=Path(r['reference_pixels']);need(sha(p)==r['reference_sha256'],'Reference pixel pin mismatch');references[str(p)]=sha(p)
 policy=json.loads((HERE/'state-route-policy.json').read_text())
 references.update(validate_state_policy(rows,policy))
 code={r['address']:r['word'] for r in json.loads((PRIVATE/'resource-private-instruction-gates.json').read_text())}
 cfg={'coldboot':True,'frames':36900,'rows':rows,'actions':actions,'output':str(output),'event_cap':100000,'log_byte_cap':67108864,'fixed_launch_verified':True,'no_guest_mutation':True,
 'state_route_module':str(HERE/'state_route_gate.lua'),
 'owner_module':str(OWNER/'owner_observer.lua'),'owner_manifest':str(OWNER/'owner_manifest.lua'),'native_module':str(HERE/'native_observer.lua'),'resource_module':str(HERE/'resource_observer.lua'),'native':native,
 'resource':{'coldboot':True,'frames':2400,'expected_commit_count':1,'event_cap':10000,'raw_index_width':1,'code_words':code,'contract_path':str(SRC/'resource_contract.lua'),'provenance':{'redux_build':'396','bios':'OpenBIOS'}}}
 protected={str(p):sha(p) for p in paths.values()};protected.update(references)
 preserved=json.loads((HERE/'prior-preserved-inputs.json').read_text())
 for name,want in preserved.items():
  need(sha(name)==want,'Preserved prior evidence changed');protected[name]=want
 protected[str(HERE/'prior-preserved-inputs.json')]=sha(HERE/'prior-preserved-inputs.json')
 protected[str(HERE/'state-route-policy.json')]=sha(HERE/'state-route-policy.json')
 old=json.loads((HERE/'phase76-protected-before.json').read_text())
 for name,want in old.items():
  p=ROOT/name;need(sha(p)==want,'Preserved phase76 evidence changed');protected[str(p)]=want
 closure_path=BUILD/'elf-getter-closure.json';closure=json.loads(closure_path.read_text())
 need(closure['status']=='pass' and not closure['missing'] and closure['binary']==str(APP) and closure['binary_sha256']==PINS['app'] and closure['ld_library_path']==str(LIBRARY_DIR),'Verified getter library closure changed')
 for name,row in closure['libraries'].items():
  need(sha(name)==row['sha256'],'Getter dependency pin changed');protected[name]=row['sha256']
 protected[str(closure_path)]=sha(closure_path)
 protected[str(HERE/'phase76-protected-before.json')]=sha(HERE/'phase76-protected-before.json')
 protected.update({str(p):sha(p) for p in candidate.values()})
 for p in [media_manifest,OWNER/'owner_manifest.json',OWNER/'owner_manifest.lua',OWNER/'owner_observer.lua',PRIVATE/'resource-private-instruction-gates.json',SRC/'resource_contract.lua',HERE/'source-freeze.json',HERE/'reference-resource-compatibility.json',HERE/'stage-field-evidence.json',HERE/'offline-replay-normal.json',HERE/'offline-replay-optimized.json']+list(HERE.glob('*.py'))+list(HERE.glob('*.lua')):
  protected[str(p)]=sha(p)
 # All imported self source dependencies are frozen; no hidden source reload.
 for module in tuple(sys.modules.values()):
  path=getattr(module,'__file__',None)
  if path and str(path).endswith('.py'):
   p=Path(path).resolve()
   if p.is_relative_to(ROOT):protected[str(p)]=sha(p)
 output.mkdir();(output/'config.lua').write_text('return '+lua(cfg)+'\n')
 protected[str(output/'config.lua')]=sha(output/'config.lua')
 freeze={'schema':'phase82-continuous-freeze-v1','native_executed':False,'frames':36900,'rows':49,'actions':224,'layout_digest':LAYOUT,'protected_sha256':protected,'media_manifest_sha256':sha(media_manifest),'owner_module_sha256':sha(OWNER/'owner_observer.lua'),'getter_binary_sha256':PINS['app'],'library_dir':str(LIBRARY_DIR),'prior_prepared_run_consumed':True,'state_route_policy':policy,'state_route_policy_sha256':sha(HERE/'state-route-policy.json'),'semantic_stage_evidence_sha256':sha(HERE/'stage-field-evidence.json'),'hard_route_bytes':20,'hard_route_ranges':6,'all_row_observed_ranges':9,'prior_protected_files':len(preserved)}
 command=[str(paths['app']),'-cli','-interpreter','-debugger','-no-gdb','-no-webserver','-no-pcdrv','-noupdate','-softgpu','-2mb','-no-fastboot','-portable',str(output),'-memcard1',str(output/'new-card1.mcd'),'-memcard2',str(output/'new-card2.mcd'),'-bios',str(paths['bios']),'-iso',str(candidate['cue']),'-exec','dofile('+json.dumps(str(HERE/'continuous_glue.lua'))+')']
 dump(output/'launch.json',{'argv':command,'explicit_run_flag':False,'resume_owner':'continuous_glue after all observers armed','snapshot_load':False,'single_process':True,'env':{'LD_LIBRARY_PATH':str(LIBRARY_DIR),'PHASE82_RUN':str(output)}})
 freeze['protected_sha256'][str(output/'launch.json')]=sha(output/'launch.json')
 dump(output/'freeze.json',freeze)
 return cfg,freeze,command

def verify_authorization(path,freeze,output):
 need(path is not None and path.is_file(),'Parent gate file required; execution remains blocked')
 a=json.loads(path.read_text());need(a.get('schema')=='phase82-parent-native-authorization-v1','Wrong parent authorization schema')
 for key in ('authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase81_save_readback_pass'):
  need(a.get(key)is True,'Missing explicit parent gate:'+key)
 need(a.get('freeze_sha256')==sha(output/'freeze.json'),'Parent must authorize this exact prepared freeze')
 for key in ('owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase81_save_readback_report'):
  row=a.get(key);need(type(row)is dict and Path(row.get('path','')).is_file(),'Missing gate evidence:'+key)
  need(sha(row['path'])==row.get('sha256'),'Gate evidence changed:'+key)
 need(a.get('media_manifest_sha256')==freeze['media_manifest_sha256'],'Parent media gate identity mismatch')
 need(a.get('getter_binary_sha256')==PINS['app'],'Parent must authorize exact getter binary')
 need(a.get('owner_module_sha256')==freeze['owner_module_sha256'],'Parent must authorize exact owner module')
 return a

def execute(output,freeze,command,authorization):
 verify_authorization(authorization,freeze,output)
 need(all(sha(p)==want for p,want in freeze['protected_sha256'].items()),'Frozen source/input changed')
 need(command[0]==str(APP) and sha(APP)==PINS['app'],'Exact getter source-root binary required')
 need(not (output/'new-card1.mcd').exists() and not (output/'new-card2.mcd').exists(),'Fresh disposable memory cards required')
 need(not (output/'launch-started.json').exists(),'This prepared replay already attempted; no restart')
 dump(output/'launch-started.json',{'native_attempt':1,'authorization_sha256':sha(authorization),'single_process':True})
 env=os.environ.copy();env.pop('PHASE76_RUN',None);env.pop('PHASE78_RUN',None);env.pop('PHASE79_RUN',None);env.pop('PHASE80_RUN',None);env.pop('PHASE81_RUN',None);env.update(HOME=str(output/'home'),XDG_CONFIG_HOME=str(output/'config'),XDG_CACHE_HOME=str(output/'cache'),XDG_DATA_HOME=str(output/'data'),PHASE82_RUN=str(output),MALLOC_ARENA_MAX='2',LD_LIBRARY_PATH=str(LIBRARY_DIR))
 def limits():
  os.nice(10);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024**2,64*1024**2))
 failure=None;rc=None;start=time.monotonic();proc=None
 try:
  with (output/'runtime.log').open('xb') as log:
   proc=subprocess.Popen(command,cwd=output,env=env,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,preexec_fn=limits)
   while proc.poll() is None:
    elapsed=time.monotonic()-start
    if elapsed>3000:failure='wall_timeout'
    elif elapsed>30 and not (output/'armed.json').is_file():failure='not_armed_before_resume'
    elif (output/'runtime.log').stat().st_size>63*1024**2:failure='runtime_log_cap'
    elif (output/'stop.json').is_file():failure='observer_stop'
    if failure:proc.terminate();break
    time.sleep(.1)
   try:rc=proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
   finally:proc.stdin.close()
 except Exception as exc:
  failure='host_exception:'+str(exc)
  if proc is not None and proc.poll()is None:proc.kill();proc.wait()
 finally:
  unchanged=all(Path(p).is_file() and sha(p)==want for p,want in freeze['protected_sha256'].items())
  if not unchanged:failure='protected_input_or_observer_changed'
  passed=not failure and rc==0 and (output/'complete.json').is_file() and not (output/'stop.json').exists()
  dump(output/'result.json',{'schema':'phase82-continuous-run-v1','native_attempts':1,'passed_runtime_gates':passed,'failure':failure,'returncode':rc,'protected_inputs_unchanged':unchanged,'wall_seconds':time.monotonic()-start,'frames_limit':36900,'semantic_review_pending':passed})
 need(passed,'Native diagnostic not accepted: '+str(failure or rc))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--execute',action='store_true');p.add_argument('--parent-authorization',type=Path);p.add_argument('--execute-prepared',action='store_true');a=p.parse_args()
 output=a.output.absolute()
 if a.execute_prepared:
  need(a.execute,'Prepared execution requires explicit --execute');need(output.is_relative_to(HERE) and output.resolve()==output,'Private prepared output required')
  freeze=json.loads((output/'freeze.json').read_text());command=json.loads((output/'launch.json').read_text())['argv']
 else:_,freeze,command=prepare(output)
 if not a.execute:
  print(json.dumps({'prepared':True,'native_executed':False,'frames':36900,'rows':49,'actions':224,'freeze_sha256':sha(output/'freeze.json')}));return
 execute(output,freeze,command,a.parent_authorization)
if __name__=='__main__':main()
