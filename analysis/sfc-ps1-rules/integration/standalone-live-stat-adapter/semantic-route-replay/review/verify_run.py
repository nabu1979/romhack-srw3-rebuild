#!/usr/bin/env python3
"""Independent, read-only replay evidence verifier; never imports or runs game/runner code.
Phase81 narrow/stage extension of the preserved phase80 read-only verifier.
Only writes aggregate reports under this script's private review directory.
Explicit checks remain active under python -O. Unfinished replay returns 2, not a verdict.
"""
import collections, hashlib, json, pathlib, re, sys
from verify_prelaunch import predicted_fields, compare
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=pathlib.Path(__file__).resolve().parent
RUN=ROOT/'private/phase81-semantic-route-gate/prepared-01'
HERE=RUN.parent
FREEZE='8c61675ca288588c75c3010a43d78254f1d7078c0b6cbf61c485feaebe041a92'
MEDIA='772f130a1c5d66c5ef1d83e77f8242fad6ef43b27a9227f0c47350c875257a73'
BIN='50f9a6e7a094bda3de8fd350eaf609e6f4988a32798e1e758171e86447fe8060'
GETTER='8e0e8f4388f8b5174a193a2028e40e21407464de6a284c7f0e49be9395c37ffe'
OWNER='fbf4ec7a99849ca7e17a015b3a25e2eb40731c4c23d2b44a316472899353b926'
BIOS='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'
def need(ok,message):
 if not ok: raise ValueError(message)
def sha(path):
 with pathlib.Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):return json.loads(pathlib.Path(path).read_text())
def array(v):return [v[str(i)] for i in range(1,len(v)+1)] if isinstance(v,dict) else v
class Literals:
 """Parse generated Lua literals without executing Lua or loading target modules."""
 def __init__(self,s):self.s=s;self.i=0
 def skip(self):
  while self.i<len(self.s) and self.s[self.i].isspace():self.i+=1
 def take(self,t):
  self.skip();need(self.s.startswith(t,self.i),f'Literal expected {t} at {self.i}');self.i+=len(t)
 def value(self):
  self.skip();need(self.i<len(self.s),'Unexpected literal end');c=self.s[self.i]
  if c=='"':v,n=json.JSONDecoder().raw_decode(self.s[self.i:]);self.i+=n;return v
  if c=='{':
   self.i+=1;items=[];mapping={};self.skip()
   while self.i<len(self.s) and self.s[self.i]!='}':
    if self.s[self.i]=='[':
     self.i+=1;k=self.value();self.take(']');self.take('=');need(k not in mapping,'Duplicate literal key');mapping[k]=self.value()
    else:items.append(self.value())
    self.skip()
    if self.i==len(self.s) or self.s[self.i]!=',':break
    self.i+=1;self.skip()
   self.take('}');need(not(items and mapping),'Mixed generated table');return items or mapping
  for token,val in [('true',True),('false',False),('nil',None)]:
   if self.s.startswith(token,self.i):self.i+=len(token);return val
  m=re.match(r'-?\d+',self.s[self.i:]);need(m is not None,f'Unknown literal at {self.i}');self.i+=len(m[0]);return int(m[0])
 def parse(self):
  self.take('return');v=self.value();self.skip();need(self.i==len(self.s),'Trailing literal content');return v

def verify():
 if not (RUN/'result.json').is_file():
  print(json.dumps({'status':'PENDING_NO_TERMINAL_RESULT','semantic_verdict':None}));return 2
 cfg=Literals((RUN/'config.lua').read_text()).parse();freeze=read(RUN/'freeze.json')
 authpath=HERE/'parent-authorization.json';auth=read(authpath)
 owner=read(ROOT/'private/phase78-owner-observer/owner_manifest.json')
 result=read(RUN/'result.json');success=(RUN/'complete.json').is_file();stop=read(RUN/'stop.json') if (RUN/'stop.json').is_file() else None
 state=read(RUN/'complete.json') if success else stop['state'] if stop else {}
 checks={};details={};limits=[]
 def check(key,ok,detail=None):
  need(key not in checks,'Duplicate verifier check '+key);checks[key]=bool(ok)
  if not ok and detail is not None:details[key]=detail
 def by(kind):return [e for e in events if e['kind']==kind]
 raw=(RUN/'events.jsonl').read_bytes();check('log_terminal_newline',raw.endswith(b'\n'))
 events=[json.loads(l) for l in raw.splitlines()];counts=collections.Counter(e['kind'] for e in events)
 check('event_sequence_unbroken',[e['seq'] for e in events]==list(range(1,len(events)+1)))
 check('event_cycles_monotonic',all(a['cycles']<=b['cycles'] for a,b in zip(events,events[1:])))
 check('event_frames_monotonic',all(a['frame']<=b['frame'] for a,b in zip(events,events[1:])))
 check('parent_authorization_pinned',sha(authpath)=='2ba82311f0b7c9e0274ec208a91bb4c2efe418f9aaa00b0ad730b5c6700e55eb')
 check('parent_authorization_schema',auth['schema']=='phase81-parent-native-authorization-v1')
 check('parent_all_gates_true',all(auth.get(k) is True for k in ('authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase80_save_readback_pass')))
 saved=read(ROOT/'private/phase80-complete.json')
 check('phase80_save_readback',saved['commit']=='a4b50b0f6843fa3728ff48e8eec157cd4abd89c3' and saved['final_ref_matches'] is True and saved['full_commit_readback']==saved['full_main_readback']==21 and all(x['exact'] is True for x in saved['readback_files']))
 check('exact_frozen_authorization',sha(RUN/'freeze.json')==auth['freeze_sha256']==FREEZE)
 check('media_manifest_identity',sha(ROOT/'private/phase76-standalone-media/build-01/build-manifest-final.json')==auth['media_manifest_sha256']==freeze['media_manifest_sha256']==MEDIA)
 check('candidate_binary_identity',sha(ROOT/'private/phase76-standalone-media/build-01/srw3-standalone-adapter.bin')==BIN)
 check('getter_binary_identity',sha(ROOT/'private/phase77-redux-fifo-build/getter-source/pcsx-redux')==auth['getter_binary_sha256']==freeze['getter_binary_sha256']==GETTER)
 check('bios_identity',sha(ROOT/'private/redux-396/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin')==BIOS)
 check('owner_module_identity',sha(ROOT/'private/phase78-owner-observer/owner_observer.lua')==auth['owner_module_sha256']==freeze['owner_module_sha256']==OWNER)
 protected=[]
 for p,want in freeze['protected_sha256'].items():
  actual=sha(p) if pathlib.Path(p).is_file() else None;protected.append({'path':p,'expected':want,'actual':actual})
 check('protected_2235_paths',len(protected)==2235)
 check('all_protected_rehashed_equal',all(p['expected']==p['actual'] for p in protected),[p['path'] for p in protected if p['expected']!=p['actual']])
 for p,want in read(HERE/'runner-source-freeze.json').items():check('runner_source_'+p,sha(ROOT/p)==want)
 for k in ('owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase80_save_readback_report','independent_prelaunch_report'):check('parent_gate_evidence_'+k,sha(auth[k]['path'])==auth[k]['sha256'])
 launch=read(RUN/'launch.json');started=read(RUN/'launch-started.json');argv=launch['argv']
 check('launch_authorization_identity',started['authorization_sha256']==sha(authpath))
 check('one_recorded_attempt',started['native_attempt']==result['native_attempts']==1)
 check('launch_fixed_route',argv[0]==str(ROOT/'private/phase77-redux-fifo-build/getter-source/pcsx-redux') and argv[-1]=='dofile('+json.dumps(str(HERE/'continuous_glue.lua'))+')' and '-run' not in argv)
 check('launch_coldboot_no_load',launch['single_process'] is True and launch['snapshot_load'] is False and launch['explicit_run_flag'] is False and cfg['coldboot'] is True and not cfg.get('snapshot') and not cfg['native'].get('previous_state'))
 check('fresh_cards_preparation_gate',read(HERE/'host-gate.json')['fresh_cards_absent'] is True)
 check('pre_reset_four_observers',[(e['kind'],e['pc'],e['cycles'],e['frame']) for e in events[:4]]==[(k,0xBFC00000,0,0) for k in ['owner_armed','native_observer_armed','resource_observer_armed','continuous_armed']])
 check('exactly_once_arming',all(len(by(k))==1 for k in ['owner_armed','native_observer_armed','resource_observer_armed','continuous_armed']))
 check('no_snapshot_reload_event',not any('snapshot' in e['kind'] or 'reset' in e['kind'] for e in events))
 check('no_parent_stop_in_current_run',not any((RUN/n).exists() for n in ['parent-stop.pending','parent-stop-request.json']))
 check('terminal_kind_exclusive',success != (stop is not None))
 check('terminal_state_exists',bool(state))
 need(state,'No terminal state to review')
 terminal_frame=state['frame'];check('terminal_frame_range',0<=terminal_frame<=36900)
 check('terminal_state_event_frame',terminal_frame==events[-1]['frame'])
 if success:
  check('success_runtime_state',result['passed_runtime_gates'] is True and result['failure'] is None and result['returncode']==0 and state['finished'] is True and state['stopped'] is False)
 else:
  check('failure_runtime_state',result['passed_runtime_gates'] is False and result['semantic_review_pending'] is False and state['stopped'] is True and state['finished'] is False)
  check('failure_marker_reason',stop['stop_requested'] is True and bool(stop['reason']))
 # Independently reproduce exact fixed input route from immutable plan, not from counts of the old truncated run.
 plan=read(ROOT/'private/resource-replay-plan.json');rows=[];edges=[];offset=0
 for i,row in enumerate(plan['phase']+plan['battle'],1):
  for a in row['actions']:edges.append({**a,'frame':offset+a['frame'],'local_frame':a['frame'],'row':i})
  expected=row.get('expected_final_pixel_sha256') or next(x['pixels_sha256'] for x in row['expected_captures'] if x['label']=='final')
  if 42<=i<=48:expected={42:'0c5cc90b079d0d9c1ded1376357d23a9782a704a83e01731f50ccd162e246492',43:'877d92638ea00c9259c39d6159aa116bbe78956b7bb32cbeb306f1e962b0cf1d',44:'739aa7f7b8dd6bed86ef3fd82768126073a18b4dd2ca532215267b44d2bb56ee',45:'df46e22bef7b7763900a1eae4bf4ca0ae335d049a150adf20492fa0677128971',46:'ca103fb6d907979cc7caf8827ae48a11230cc0d884e43dbb09ba16d5c2ab7d12',47:'e5369929929258c3c85a087b948eff7e7f40e3c59c28f1362f86c3294bacb236',48:'0c5cc90b079d0d9c1ded1376357d23a9782a704a83e01731f50ccd162e246492'}[i]
  r={'index':i,'label':row['label'],'start_frame':offset,'end_frame':offset+row['frames'],'frames':row['frames'],'reference_sha256':expected}
  r['reference_pixels']=str(ROOT/'private/phase66-gm-native-diagnostic/run-01'/row['label']/'final.pixels')
  r['reference_state_dir']=str(HERE/'reference-ranges'/row['label'])
  rows.append(r);offset+=row['frames']
 check('fixed_rows_exact',cfg['rows']==rows and len(rows)==49 and offset==36900)
 check('fixed_actions_exact',cfg['actions']==edges and len(edges)==224)
 actual_edges=[{k:e[k] for k in ('button','down','frame','local_frame','row')} for e in by('controller')]
 expected_prefix=[e for e in edges if e['frame']<=terminal_frame]
 check('executed_controller_prefix_exact',actual_edges==expected_prefix)
 held=set()
 for i,e in enumerate(actual_edges):
  check('input_edge_pair_'+str(i),(e['button'] not in held) if e['down'] else (e['button'] in held))
  if e['down']:held.add(e['button'])
  else:held.discard(e['button'])
 if success:check('terminal_inputs_released',not held)
 # Independently reproduce every image measurement and original selected range comparison.
 # No target module is imported, and no reference is changed or exception learned.
 ranges=[('pointer_unit',0x8013bd28,4),('pointer_state',0x8013bd3c,4),('pointer_scenario',0x8013bd40,4),('main_pool',0x8019141c,0x2ebe4),('save_input',0x801c0000,0x1e80),('save_output',0x801c6000,0x1e80),('result_side0_d4',0x8013c114,2),('result_side1_d4',0x8013c10c,2),('result_special',0x80157428,4)]
 check('all49_range_observations',[r['index'] for r in rows if 'reference_state_dir' in r]==list(range(1,50)))
 policy=read(HERE/'state-route-policy.json')
 check('policy_fixed_ranges',policy['selected_ranges']==[{'name':n,'address':a,'bytes':z} for n,a,z in ranges] and policy['selected_state_total_bytes']==207096 and policy['selected_range_count']==9)
 check('policy_fixed_counts',policy['state_boundary_count']==42 and policy['observation_boundary_count']==7 and len(policy['rows'])==49)
 gate_evidence=[];pixels=[]
 for r in rows:
  i=r['index'];label=r['label'];receiptpath=RUN/(label+'.state-route-gate.json');required=i<=41 or i==49
  if not receiptpath.exists():continue
  receipt=read(receiptpath);refdir=ROOT/'private/phase66-gm-native-diagnostic/run-01'/label
  pixelpath=RUN/(label+'.pixels');actual=pixelpath.read_bytes();reference=(refdir/'final.pixels').read_bytes()
  height=240 if 42<=i<=48 else 232;geometry_ok=(receipt.get('width'),receipt.get('height'),receipt.get('bpp'))==(320,height,0)
  size_ok=len(actual)==len(reference)==320*height*2
  check('gate_identity_'+str(i),receipt['schema']=='phase81-semantic-route-gate-v1' and receipt['row']==i and receipt['label']==label and receipt['frame']==r['end_frame'] and receipt['state_required'] is required)
  check('gate_reference_pin_'+str(i),sha(refdir/'final.pixels')==r['reference_sha256'])
  check('gate_no_visual_claim_'+str(i),receipt['visual_equivalence_claim'] is False and receipt['difference_cause']=='unproven' and receipt['stored_bytes_per_pixel']==2)
  positions=[off//2 for off in range(0,min(len(actual),len(reference)),2) if actual[off:off+2]!=reference[off:off+2]]
  different_bytes=sum(a!=b for a,b in zip(actual,reference))+abs(len(actual)-len(reference))
  bbox={'x_min':min(p%320 for p in positions),'y_min':min(p//320 for p in positions),'x_max':max(p%320 for p in positions),'y_max':max(p//320 for p in positions)} if positions else False
  selected=[]
  if geometry_ok and size_ok:
   check('gate_pixels_recomputed_'+str(i),receipt['reference_equal']==(actual==reference) and receipt['different_bytes']==different_bytes and receipt['different_pixels']==len(positions) and receipt['difference_bbox']==bbox)
  ram=(refdir/'final.ram').read_bytes() if i>18 else None
  if ram is not None:check('reference_ram_size_'+str(i),len(ram)==2097152)
  reported=array(receipt.get('selected_ranges',{}));capture_ranges=[]
  for n,address,length in ranges:
   path=RUN/(label+'-'+n+'.range');a=path.read_bytes()
   b=ram[address-0x80000000:address-0x80000000+length] if ram is not None else (refdir/('final-'+n+'.range')).read_bytes()
   derived=HERE/'reference-ranges'/label/('final-'+n+'.range')
   check('reference_original_derived_'+str(i)+'_'+n,derived.read_bytes()==b and len(b)==length)
   check('state_range_size_'+str(i)+'_'+n,len(a)==length)
   intervals=compare(a,b,address);hard=required and n not in ('main_pool','save_input','save_output')
   selected.append({'name':n,'address':address,'bytes':length,'equal':a==b,'different_bytes':sum(x!=y for x,y in zip(a,b))+abs(len(a)-len(b)),'hard_required':hard,'difference_spans':intervals})
   capture_ranges.append((address,length,a))
  equal=all(z['equal'] for z in selected);hard_equal=all(z['equal'] for z in selected if z['hard_required'])
  reported=[{**z,'difference_spans':array(z['difference_spans'])} for z in reported]
  if geometry_ok and size_ok:
   check('gate_state_receipts_'+str(i),reported==selected and receipt['selected_state_checked'] is True and receipt['selected_state_total_bytes']==207096 and receipt['selected_state_all_equal']==equal)
   check('gate_narrow_receipts_'+str(i),receipt['hard_state_all_equal']==hard_equal and receipt['hard_range_count']==(6 if required else 0) and receipt['hard_state_total_bytes']==(20 if required else 0))
  stage_ok=True;stage_detail=None
  if i in (41,49):
   stage=receipt.get('stage_fields',{});fields=array(stage.get('fields',{}));expected=predicted_fields(i,cfg['native']['selected_table_spans'])
   check('stage_definition_'+str(i),[(f['address'],f['bytes'],f['expected'],f.get('modulo'),f.get('divisor')) for f in fields]==expected)
   stage_ok=bool(fields) and len(fields)==len(expected);covered=0
   for j,f in enumerate(fields):
    value=f['raw'];check('stage_raw_width_'+str(i)+'_'+str(j),type(value)is int and 0<=value<2**(8*f['bytes']))
    if f.get('modulo'):value%=f['modulo']
    if f.get('divisor'):value//=f['divisor']
    matches=value==f['expected'];stage_ok=stage_ok and matches
    check('stage_field_recompute_'+str(i)+'_'+str(j),f['actual']==value and f['equal']==matches)
    for address,length,data in capture_ranges:
     if address<=f['address'] and f['address']+f['bytes']<=address+length:
      off=f['address']-address;check('stage_capture_raw_'+str(i)+'_'+str(j),f['raw']==int.from_bytes(data[off:off+f['bytes']],'little'));covered+=1;break
   stage_reason='semantic_stage_exact' if stage_ok else 'semantic_stage_field_mismatch'
   check('stage_receipt_'+str(i),stage.get('row')==i and stage.get('stage')==('prebattle_readiness' if i==41 else 'terminal_map') and stage.get('field_count')==len(expected) and stage.get('all_equal')==stage_ok and stage.get('accepted')==stage_ok and stage.get('reason')==stage_reason)
   stage_detail={'row':i,'fields':len(fields),'captured_range_crosschecks':covered,'accepted':stage_ok,'reason':stage_reason}
  else:check('no_stage_promoted_early_'+str(i),'stage_fields' not in receipt)
  reason='state_route_geometry_mismatch' if not geometry_ok else 'state_route_pixel_size_mismatch' if not size_ok else 'state_route_narrow_state_mismatch' if not hard_equal else 'semantic_stage_field_mismatch' if not stage_ok else 'state_route_narrow_and_stage_exact' if required else 'state_route_observation_only'
  accepted=geometry_ok and size_ok and hard_equal and stage_ok
  check('gate_decision_recomputed_'+str(i),receipt['accepted'] is accepted and receipt['reason']==reason)
  ge=[e for e in by('state_route_gate') if e['row']==i]
  check('gate_event_matches_'+str(i),len(ge)==1 and all(ge[0].get(k)==v for k,v in receipt.items()))
  be=[e for e in by('route_boundary') if e['row']==i]
  check('gate_boundary_publication_'+str(i),(RUN/(label+'.json')).exists()==accepted and len(be)==int(accepted))
  if accepted:
   capture=read(RUN/(label+'.json'))
   check('boundary_capture_matches_'+str(i),capture['frame']==r['end_frame'] and capture['row']==i and capture['label']==label and all(be[0].get(k)==v for k,v in capture.items()) and capture['state_route_gate_pass'] is True and capture['reference_equal']==(actual==reference) and capture['different_pixels']==len(positions) and capture['different_bytes']==different_bytes and capture['difference_bbox']==bbox and capture['state_required'] is required and capture['selected_state_checked'] is True)
   check('boundary_state_flag_'+str(i),capture['selected_state_all_equal']==equal and capture['hard_state_all_equal']==hard_equal)
   if i in (41,49):check('boundary_stage_flag_'+str(i),capture.get('stage_fields')==receipt.get('stage_fields'))
   pixels.append({'row':i,'frame':r['end_frame'],'sha256':sha(pixelpath),'reference_sha256':sha(refdir/'final.pixels'),'reference_equal':actual==reference,'different_pixels':len(positions),'different_bytes':different_bytes,'difference_bbox':bbox,'state_required':required})
  gate_evidence.append({'row':i,'label':label,'frame':r['end_frame'],'accepted':accepted,'reason':reason,'width':320,'height':height,'actual_sha256':sha(pixelpath),'reference_sha256':sha(refdir/'final.pixels'),'reference_equal':actual==reference,'different_pixels':len(positions),'different_bytes':different_bytes,'difference_bbox':bbox,'state_required':required,'selected_state_all_equal':equal,'hard_state_all_equal':hard_equal,'stage':stage_detail,'selected_ranges':selected,'receipt_sha256':sha(receiptpath)})
 check('gate_events_and_files_reconcile',[e['row'] for e in by('state_route_gate')]==[r['row'] for r in gate_evidence])
 expected_boundaries=[r['index'] for r in rows if r['end_frame']<=terminal_frame]
 actual_boundaries=[e['row'] for e in by('route_boundary')]
 check('boundaries_contiguous',actual_boundaries==list(range(1,len(actual_boundaries)+1)) and state['boundaries']==len(actual_boundaries))
 if success:
  check('all_boundaries_complete',actual_boundaries==expected_boundaries==list(range(1,50)))
  check('all49_gate_receipts',len(gate_evidence)==49 and all(e['accepted'] for e in gate_evidence))
  check('all42_narrow_state_gates',sum(e['hard_state_all_equal'] is True and e['state_required'] for e in gate_evidence)==42)
  check('readiness_and_terminal_stages',[e['stage']['row'] for e in gate_evidence if e['stage'] and e['stage']['accepted']]==[41,49])
 elif 'route_boundary_state_gate_rejected:' in str(stop):
  failed=[e for e in gate_evidence if not e['accepted']]
  check('failed_route_gate_terminal',len(failed)==1 and failed[0]['row']==len(actual_boundaries)+1 and failed[0]['frame']==terminal_frame and [e['row'] for e in gate_evidence]==expected_boundaries and (RUN/'stop.pixels').read_bytes()==(RUN/(failed[0]['label']+'.pixels')).read_bytes())
 else:check('completed_boundary_prefix_exact',actual_boundaries==expected_boundaries)
 # Owner copy, direction-specific access, CPU read/exec allowlist, startup lifetime.
 o=state['owner'];access=by('owner_access');copy_access=[e for e in access if e['epoch'] and e['access_kind']=='Write']
 check('owner_copy_exact_208_words',len(copy_access)==208 and all(e['stage']=='copy' and e['cause']=='Lua Breakpoint' and e['width']==4 and e['pc']==owner['bootstrap_labels']['copy_begin']+8 and e['raw_address']==owner['owner_start']+4*i and e['normalized_address']==owner['owner_start']%0x200000+4*i for i,e in enumerate(copy_access)))
 check('owner_access_direction_explicit',all(e.get('access_kind') in ('Read','Write','Exec') for e in access))
 ac=collections.Counter(e['access_kind'] for e in access if e['epoch']);preac=collections.Counter(e['access_kind'] for e in access if not e['epoch'])
 check('owner_access_count_reconciliation',all(ac[k]==o['owner'][k] and preac[k]==o['pre_epoch'][k] for k in ('Read','Write','Exec')))
 check('owner_startup_copy_clear_heap',o['reads']==o['stores']==208 and o['clear_stores']==512 and o['flush_calls']==1 and o['heap_seen'] and o['heap_returned'] and not o['source_live'])
 checkpoints=array(o['checkpoints']);check('owner_startup_checkpoint_order',checkpoints[:4]==['copy_end','flush_return','original_clear_done','heap_return'])
 check('owner_logged_checkpoints',[e['name'] for e in by('owner_checkpoint')]==checkpoints[1:] and all(e['bytes']==832 for e in by('owner_checkpoint')))
 check('owner_flush_once',len(by('owner_flush_entered'))==1 and by('owner_flush_entered')[0]['calls']==1)
 check('owner_heap_bounds',len(by('owner_heap_entry'))==1 and by('owner_heap_entry')[0]['base']==owner['owner_start']+832 and by('owner_heap_entry')[0]['size']==0x9a350)
 check('no_owner_dma_callbacks',o['dma_native_callbacks']==0 and all(e['cause']=='Lua Breakpoint' for e in access if e['epoch']))
 for e in access:
  if not e['epoch'] or e['access_kind']=='Write':continue
  if e['access_kind']=='Exec':check('owner_exec_'+str(e['seq']),e['stage']=='live' and e['width']==4 and e['pc']%0x200000==e['normalized_address'] and str(0x80000000+e['normalized_address']) in owner['owner_exec_words'])
  else:check('owner_read_'+str(e['seq']),e['stage']=='live' and any(e['pc']==r['pc'] and e['width']==r['width'] and 0x80000000+e['normalized_address'] in r['addresses'] for r in owner['read_rules']))
 # Pair and reconcile all aggregate DMA counts; source retains first/last samples only.
 dma=state['dma_logging'];groups=by('owner_dma_log_aggregate')+list(dma['groups'].values());group_counts=collections.Counter();admitted_channels=collections.Counter();reg_total=adm_total=0
 preflights=by('owner_gpu_readback_preflight');preflight_keys={(e['frame'],e['cycles'],e['pc'],e['madr'],e['words'],e['fifo_bytes']) for e in preflights}
 readback_total=0;readback_samples=[]
 def normalized(a,n):
  segments=[s for s in (0,0x80000000,0xA0000000) if s<=a<s+0x800000]
  if not segments:return None
  p=(a-segments[0])%0x200000
  return p if 0<n<=0x200000 and p+n<=0x200000 else None
 def disjoint(a,n,b,m):return a+n<=b or b+m<=a
 for i,g in enumerate(groups):
  check('dma_group_positive_'+str(i),type(g['count'])is int and g['count']>0)
  kind=g['event_kind'];check('dma_group_kind_'+str(i),kind in ('owner_dma_register','owner_dma_admitted'))
  key=(g['channel'],g['mode'],g['epoch'],g['stage'],kind);group_counts[key]+=g['count']
  for end in ('first','last'):
   z=g[end];d=z['data'];mode=d.get('pending_chcr',d.get('chcr'))
   check('dma_group_fields_'+str(i)+'_'+end,d['channel']==g['channel'] and mode==g['mode'] and d['epoch']==g['epoch'] and d['stage']==g['stage'] and z['frame']<=terminal_frame and z['cycles']<=events[-1]['cycles'])
  check('dma_group_order_'+str(i),g['first']['frame']<=g['last']['frame'] and g['first']['cycles']<=g['last']['cycles'])
  if kind=='owner_dma_register':reg_total+=g['count']
  else:adm_total+=g['count'];admitted_channels[str(g['channel'])]+=g['count']
  if kind=='owner_dma_register' and g['channel']==2 and g['mode']==0x01000200:
   readback_total+=g['count']
   for end in ('first','last'):
    z=g[end];d=z['data'];p=z.get('readback_preflight',{});w=(d['bcr']%65536)*(d['bcr']//65536);n=4*w
    check('readback_pair_'+str(i)+'_'+end,bool(p) and p.get('madr')==d['madr'] and p.get('words')==w and p.get('bytes_upper_bound')==n and p.get('pre_start') is True and (z['frame'],z['cycles'],z['pc'],d['madr'],w,p.get('fifo_bytes')) in preflight_keys)
    readback_samples.append({'frame':z['frame'],'cycles':z['cycles'],'pc':z['pc'],'madr':d['madr'],'bcr':d['bcr'],'fifo_bytes':p.get('fifo_bytes'),'requested_bytes':n})
 for key,n in list(group_counts.items()):
  ch,mode,epoch,stage,kind=key
  if kind=='owner_dma_register':check('dma_register_admitted_count_'+str(key),group_counts[ch,mode,epoch,stage,'owner_dma_admitted']==n)
 # Compare matching first/last register/admission fields independently within each flush batch.
 batches=[];batch=[]
 for e in by('owner_dma_log_aggregate'):
  if batch and (e['frame'],e['cycles'])!=(batch[-1]['frame'],batch[-1]['cycles']):batches.append(batch);batch=[]
  batch.append(e)
 if batch:batches.append(batch)
 if dma['groups']:batches.append(list(dma['groups'].values()))
 for bi,batch in enumerate(batches):
  lookup={(g['channel'],g['mode'],g['epoch'],g['stage'],g['event_kind']):g for g in batch}
  for key,g in lookup.items():
   if key[-1]!='owner_dma_register':continue
   a=lookup.get(key[:-1]+('owner_dma_admitted',));ok=bool(a) and a['count']==g['count']
   if a:
    for end in ('first','last'):
     x,y=g[end],a[end];ok=ok and all(x[k]==y[k] for k in ('frame','cycles','pc')) and all(x['data'][k]==y['data'][k] for k in ('channel','madr','bcr','epoch','stage'))
   check('dma_sample_pair_'+str(bi)+'_'+str(key),ok)
 rawregs=by('owner_dma_register');pending=dma.get('pending_register');pending_n=int(pending is not None)
 check('dma_admitted_total',adm_total==reg_total==dma['total_admitted'])
 check('dma_register_total',len(rawregs)+reg_total+pending_n==dma['total_register'])
 check('dma_observed_total',dma['total_observed']==dma['total_admitted']+dma['total_register'])
 check('dma_channel_totals',dict(admitted_channels)==o['dma_counts'])
 check('dma_aggregate_line_count',len(by('owner_dma_log_aggregate'))==dma['aggregate_lines'])
 check('dma_open_group_count',len(dma['groups'])==dma['group_count'])
 if stop:check('dma_terminal_state_identical',dma==stop['dma_pending'])
 for e in rawregs:
  z=e.get('observed_context');check('raw_dma_observed_context_'+str(e['seq']),bool(z) and z['frame']<=e['frame'] and z['cycles']<=e['cycles'])
 unadmitted=[e for e in rawregs if e['pending_chcr']&(1<<24)]
 if pending and pending['data']['pending_chcr']&(1<<24):unadmitted.append(pending)
 if success:check('no_unadmitted_dma_starts',not unadmitted)
 elif unadmitted:check('unadmitted_start_at_terminal',len(unadmitted)==1 and unadmitted[0]['frame']==terminal_frame)
 for e in preflights:
  n=e['bytes_upper_bound'];f=e['fifo_bytes'];p=normalized(e['madr'],n)
  check('gpu_preflight_'+str(e['seq']),type(f)is int and f>=0 and f%4==0 and f<=n==4*e['words'] and e['pre_start'] is True and e['madr']%4==0 and p is not None and (not e['epoch'] or disjoint(p,n,owner['owner_start']%0x200000,832)) and (e['stage'] not in ('copy','copied','flushing','flushed','clearing') or disjoint(p,n,owner['carrier_start']%0x200000,2048)))
 check('gpu_preflight_aggregate_count',len(preflights)==readback_total+sum(1 for x in unadmitted if (x.get('data') or x).get('channel')==2 and (x.get('data') or x).get('pending_chcr')==0x01000200 and any(e['frame']==x['frame'] and e['cycles']==x['cycles'] for e in preflights)))
 # Reconstruct native call semantics from event ordering, fresh source coefficients, guest return and original stores.
 native=state['native'];native_kinds={'native_entry':'entry_count','native_sfc':'sfc_count','native_fallback':'fallback_count','native_result_stored':'completed_count','native_original_commit_accepted':'commit_count'}
 for kind,key in native_kinds.items():check('native_count_'+key,len(by(kind))==native[key])
 check('native_actual_count',sum(bool(e['actual']) for e in by('native_entry'))==native['actual_count'])
 native_calls=[];active=None;outer=None;stages=['after_spirit','after_critical','after_defend','after_special_gates','after_positive_minimum','after_mercy']
 for e in events:
  kind=e['kind']
  if kind=='native_entry':
   check('native_entry_context_'+str(e['seq']),active is None and outer is None);active={'actual':e['actual'],'side':e.get('side'),'caller':e['caller'],'entry_sp':e['entry_sp'],'guard':False,'sfc':False,'fallback':False,'tail':False,'zero':[],'stages':[],'special':[],'pending_special':None};native_calls.append(active)
  elif kind in ('native_guard','native_sfc','native_fallback','native_tail','native_tail_zero_return','native_return'):
   check('native_active_'+str(e['seq']),active is not None)
   if active is None:continue
   c=active;expected=(325,357)[c['side']] if c['actual'] else None
   if kind=='native_guard':check('native_guard_order_'+str(e['seq']),not c['guard']);c['guard']=True
   elif kind=='native_sfc':
    ss=e['source_stats'];ac=(ss['attack_byte']*10+ss['power'])*ss['attack_joint'];dc=ss['defense_value']*ss['defense_joint'];computed=max(0,ac*e['attack_morale']-dc*e['defense_morale'])//10000
    check('native_source_computation_'+str(e['seq']),c['actual'] and c['guard'] and not c['sfc'] and not c['fallback'] and ac==e['attack_coef']==ss['attack_coef'] and dc==e['defense_coef']==ss['defense_coef'] and computed==expected and ss['enemy_level']==4 and ss['gm_level']==2 and e['attack_morale']==e['defense_morale']==100)
    c['sfc']=True;c['computed']=computed
   elif kind=='native_fallback':check('native_fallback_scope_'+str(e['seq']),not c['actual'] and c['guard'] and not c['sfc'] and not c['fallback']);c['fallback']=True
   elif kind=='native_tail':check('native_tail_value_'+str(e['seq']),not c['tail'] and (c['sfc'] or c['fallback']) and (not c['actual'] or e['core']==expected and e['reciprocal']==0x51EB851F));c['tail']=True
   elif kind=='native_tail_zero_return':check('native_zero_order_'+str(e['seq']),c['tail'] and e['ordinal']==len(c['zero'])+1 and (not c['actual'] or e['value']==0));c['zero'].append(e['value'])
   elif kind=='native_return':
    check('native_return_value_'+str(e['seq']),c['tail'] and len(c['zero'])==2 and e['caller']==c['caller'] and (not c['actual'] or e['value']==expected));c['returned']=e['value'];active=None
    if c['actual']:outer=c
  elif kind in ('native_outer_stage','native_special_call','native_special_neutral','native_result_accepted_before_store','native_result_stored'):
   check('native_outer_context_'+str(e['seq']),outer is not None)
   if outer is None:continue
   c=outer;expected=(325,357)[c['side']];check('native_outer_side_'+str(e['seq']),e['side']==c['side'])
   if kind=='native_outer_stage':check('native_outer_stage_'+str(e['seq']),e['stage']==stages[len(c['stages'])] and e['damage']==expected);c['stages'].append(e['stage'])
   elif kind=='native_special_call':check('native_special_call_'+str(e['seq']),c['pending_special'] is None and len(c['stages'])==3);c['pending_special']=e['helper']
   elif kind=='native_special_neutral':check('native_special_return_'+str(e['seq']),c['pending_special']==e['helper'] and e['value']==0);c['special'].append(e['helper']);c['pending_special']=None
   else:
    check('native_result_value_'+str(e['seq']),c['stages']==stages and c['special']==['barrier','shield','evasion'] and e['amount']==expected and e['flags']==(3,2)[c['side']] and e['address']==(0x8013C110,0x8013C108)[c['side']])
    if kind=='native_result_accepted_before_store':c['prestore']=True
    else:check('native_result_pair_'+str(e['seq']),c.get('prestore') is True);c['stored']=True;outer=None
 # Resource-store pairing independently recomputes pre/post values from serialized raw observations.
 resource=state['resource'];resource_events=[e for e in events if e['kind'].startswith('resource_')]
 check('resource_sequence_unbroken',[e['resource_seq'] for e in resource_events]==list(range(1,len(resource_events)+1)))
 resource_pairs=[];resource_pending=None
 for e in resource_events:
  if e['kind']=='resource_pre_store':
   check('resource_pre_pair_'+str(e['seq']),resource_pending is None);resource_pending=e
  elif e['kind']=='resource_post_store':
   check('resource_post_pair_'+str(e['seq']),resource_pending is not None)
   if resource_pending is not None:resource_pairs.append((resource_pending,e));resource_pending=None
  elif e['kind'] in ('resource_exec_point','resource_skip_store_join'):check('resource_no_intervening_point_'+str(e['seq']),resource_pending is None)
 if success:check('resource_no_pending_pair',resource_pending is None and resource['pending_pair'] is False)
 # Independently validate each original writer pair and expected resource effect.
 expected_writers={('commit_hp',1):(0x8019AD4C,900,575,2,0x80095A64),('commit_hp',2):(0x8019AED2,800,443,2,0x80095A64),('primary_en',1):(0x8019AD4E,80,80,2,0x80095C0C),('primary_en',2):(0x8019AED4,91,91,2,0x80095C0C),('secondary_en',1):(0x8019AD4E,80,80,2,0x80095C4C),('secondary_en',2):(0x8019AED4,91,91,2,0x80095C4C),('ammo',2):(0x8019BB49,8,7,1,0x8007A068)}
 writer_results=[];writer_keys=[]
 for pre,post in resource_pairs:
  a,b=pre['store'],post['store'];key=(a['label'],pre['iteration']);want=expected_writers.get(key)
  check('writer_expected_scope_'+str(pre['seq']),want is not None and key not in writer_keys and pre['commit_id']==post['commit_id']==1)
  writer_keys.append(key)
  if want is None:continue
  address,before,after,width,pc=want
  check('writer_exact_pre_'+str(pre['seq']),(a['address'],a['before'],a['expected'],a['width'],a['pc'])==want and a['source_register']%(2**(8*width))==after and pre['pc']==pc and a['post_pc']==pc+4)
  check('writer_exact_post_'+str(post['seq']),b['address']==address and b['before']==before and b['after']==b['expected']==after and b['width']==width and b['pre_pc']==pc and b['post_pc']==post['pc']==pc+4 and b['id']==a['id'] and b['context']==a['context'] and b['expected_matches'] is True)
  check('writer_adjacent_pair_'+str(post['seq']),post['resource_seq']==pre['resource_seq']+1 and post['point_tick']==pre['point_tick']+1 and post['resource_frame']==pre['resource_frame'] and post['iteration']==pre['iteration'] and post['frame']==pre['frame'])
  check('writer_classification_'+str(post['seq']),b['delta']==after-before and b['classification']==('same_value' if before==after else 'changing') and b['changed']==(before!=after) and b['same_value_write']==(before==after))
  writer_results.append({'label':a['label'],'iteration':pre['iteration'],'address':address,'before':before,'after':after,'width':width,'original_writer_pc':pc,'pre_event':pre['seq'],'post_event':post['seq']})
 if success:check('all_seven_expected_writer_identities',set(writer_keys)==set(expected_writers) and len(writer_keys)==7)
 # Captured terminal RAM is compared only at preselected owner/carrier/resource locations; no disassembly or new fields.
 capture_summary=None
 if stop and (RUN/'stop.capture.json').exists():
  cap=read(RUN/'stop.capture.json');regs=read(RUN/'stop.registers.json');ram=(RUN/'stop.ram').read_bytes()
  check('terminal_capture_all_reads_succeeded',cap['pause_call_ok'] is True and cap['no_resume'] is True and all(cap[k]['ok'] is True for k in ('before','after','registers','ram','ch2')))
  check('terminal_capture_stable',cap['before']['result']==cap['after']['result']=={'pc':regs['pc'],'cycles':regs['cycles']} and cap['stable_pc_cycles'] is True)
  check('terminal_capture_register_counts',len(regs['gpr'])==34 and len(regs['cp0'])==32)
  check('terminal_capture_full_ram',len(ram)==2097152==cap['ram']['result']['bytes'])
  for gate_row in gate_evidence:
   if gate_row['frame']!=terminal_frame:continue
   for name,address,length in ranges:
    check('terminal_range_matches_gate_'+name,ram[address-0x80000000:address-0x80000000+length]==(RUN/(gate_row['label']+'-'+name+'.range')).read_bytes())
  check('terminal_capture_event_alignment',regs['pc']==events[-1]['pc'] and regs['cycles']==events[-1]['cycles'])
  check('terminal_owner_bytes_equal',ram[owner['owner_start']%0x200000:owner['owner_start']%0x200000+832]==bytes(owner['owner_expected']))
  # Carrier is intentionally retired/reusable after its clear checkpoint; later nonzero bytes are permitted.
  check('carrier_lifetime_retired',not o['source_live'] and 'original_clear_done' in checkpoints)
  capture_summary={'stable_pc_cycles':cap['stable_pc_cycles'],'pc':regs['pc'],'cycles':regs['cycles'],'ram_bytes':len(ram),'ram_sha256':sha(RUN/'stop.ram'),'registers_sha256':sha(RUN/'stop.registers.json'),'ch2':cap['ch2']['result']}
 # Historical parent-aborted attempt remains separately classified and byte-preserved.
 prior=ROOT/'private/phase78-continuous-battle/prepared-01';receipt=read(prior/'parent-stop-causal-receipt.json');request=read(prior/'parent-stop-request.json')
 check('prior_parent_marker_identity',sha(prior/'parent-stop.pending')==sha(prior/'parent-stop-request.json'))
 check('prior_parent_cause',request['origin']=='host_control_marker_not_guest_observer' and receipt['conclusion']=='PARENT_REQUESTED_EARLY_HOST_STOP_NOT_GAME_FAILURE' and receipt['last_frame']==3340 and receipt['preflight_events_seen']==0)
 check('prior_receipt_preserved',all(sha(prior/p)==want for p,want in receipt['evidence_sha256'].items()))
 if success:
  check('native_final_semantics',native['actual_count']==native['sfc_count']==native['completed_count']==2 and native['commit_count']==1 and active is None and outer is None and not native['stopped'])
  check('owner_final_checkpoints',checkpoints==['copy_end','flush_return','original_clear_done','heap_return','first_use','commit','map'] and o['first_use'] and o['commit_count']==1 and o['finished'] and not o['stopped'])
  check('resource_final_semantics',resource['ready'] and not resource['done'] and resource['commit_count']==1 and not resource['in_commit'] and resource['rejection_count']==0)
  check('continuous_complete_last',events[-1]['kind']=='continuous_complete' and terminal_frame==36900)
  final=by('continuous_complete')[-1]['final_values']
  check('final_resource_values',{k:final[k] for k in ('gm_hp','enemy_hp','gm_en','enemy_en','gm_ammo','queue')}=={'gm_hp':575,'enemy_hp':443,'gm_en':80,'enemy_en':91,'gm_ammo':7,'queue':0})
  check('final_map_reference_truthful',pixels[-1]['row']==49 and by('continuous_complete')[-1]['reference_map_equal']==pixels[-1]['reference_equal'] and by('continuous_complete')[-1]['reference_map_different_pixels']==pixels[-1]['different_pixels'] and by('continuous_complete')[-1]['reference_map_different_bytes']==pixels[-1]['different_bytes'] and by('continuous_complete')[-1]['reference_map_difference_bbox']==pixels[-1]['difference_bbox'])
  check('seven_original_writer_pairs',len(resource_pairs)==7)
 else:
  final=None
 mismatch=next((e for e in gate_evidence if not e['accepted']),None)
 # Required evidence limits are explicit; aggregate logs cannot recreate omitted intermediate RAM.
 limits.extend([
  'DMA groups retain count and first/last register/admission samples. Intermediate admitted transfer ranges and linked-list payload bytes are checked by the frozen observer but are not independently reconstructible from raw events.',
  'Copy source reads, per-word values, cache synchronization, and clear-store bytes are not logged individually. They are source-checked observer predicates plus exact ordered 208 destination writes, checkpoints, counters, and available terminal byte comparison.',
  'Two FIFO getter reads and their unchanged PC/cycles/register checks are enforced in frozen owner source. Each event contains the agreed F value, not two separately timestamped getter returns.',
  'Retired carrier memory is reusable after original_clear_done. Its later contents are not required to remain zero and are not a failure condition.',
  'Image differences are diagnostic observations without visual equivalence or cosmetic-normality claims. Hard route identity covers six narrow ranges totaling20bytes at42boundaries, plus independently reconstructed row41/49 predicates. All49 images and nine ranges are measured. Broad differences are not equivalent-state claims; seven animation boundaries retain unchanged execution-point guards.',
  'Stage fields within the nine capture ranges are crosschecked directly against captured bytes. Original/current source and descriptor fields outside those ranges retain frozen read-only observer predicates and serialized raw receipts; a boundary-wide full-RAM snapshot is not available there.',
  'No new original-code/TIM analysis, emulator execution, guest mutation, or snapshot reload is performed by this verifier.',
  'Scope is one finite fixed exchange on the selected emulator/getter build, not all hardware, actors, weapons, encounters, or physical-bus behavior.'
 ])
 process=ROOT/'private/phase81-root-review/process-identity.json'
 process_evidence=read(process) if process.is_file() else None
 if process_evidence is None:limits.append('Current OS process/PID is not exposed in this verifier shell. Single launch is established by exclusive launch marker, fixed source single Popen/no-restart path, reset-vector arming, monotonic cycles, and no resume/reset/reload rejection; no independent PID receipt is available in this report.')
 semantic_reached={'live_actual_calls':native['actual_count'],'sfc_paths':native['sfc_count'],'guest_results_stored':native['completed_count'],'native_commits':native['commit_count'],'resource_commits':resource['commit_count'],'resource_store_pairs':len(resource_pairs),'display_points':len(by('display_point')),'map_return':success}
 status=('PASS_SEMANTIC_ROUTE_FIXED_EXCHANGE' if success else 'FAILED_CLOSED_FIXED_EXCHANGE_NOT_COMPLETED') if all(checks.values()) else 'INDEPENDENT_EVIDENCE_RECONCILIATION_FAILED'
 report={'schema':'phase81-independent-replay-review-v1','status':status,'run':'private/phase81-semantic-route-gate/prepared-01','checks_passed':sum(checks.values()),'checks_total':len(checks),'checks':checks,'failed_check_details':details,'runtime_result':result,'terminal':{'reason':stop['reason'] if stop else None,'detail':stop.get('detail') if stop else None,'frame':terminal_frame,'last_event_kind':events[-1]['kind'],'pc':events[-1]['pc'],'cycles':events[-1]['cycles'],'completed_boundaries':state['boundaries'],'pixel_mismatch':'pixel_mismatch' in str(stop),'capture':capture_summary},'events':{'lines':len(events),'sha256':sha(RUN/'events.jsonl'),'kinds':dict(counts)},'fixed_input':{'expected_edges':224,'executed_edges':len(actual_edges),'prefix_equal':actual_edges==expected_prefix,'held_at_terminal':sorted(held),'full_route_executed':actual_edges==edges},'pixels':pixels,'owner':{'reads':o['reads'],'stores':o['stores'],'clear_stores':o['clear_stores'],'flush_calls':o['flush_calls'],'checkpoints':checkpoints,'first_use':o['first_use'],'owner_access_counts':o['owner'],'pre_epoch_access_counts':o['pre_epoch'],'dma_native_callbacks':o['dma_native_callbacks']},'dma':{'raw_register_lines':len(rawregs),'aggregate_lines':dma['aggregate_lines'],'open_groups':dma['group_count'],'total_register':dma['total_register'],'total_admitted':dma['total_admitted'],'per_channel':dict(admitted_channels),'readback_preflights':len(preflights),'readback_admitted':readback_total,'readback_aggregate_samples':readback_samples,'unadmitted_start_count':len(unadmitted)},'semantic_reached':semantic_reached,'state_route_gates':gate_evidence,'original_writer_pairs':writer_results,'authority_evidence_sha256':{'parent_authorization':sha(authpath),'phase80_save_readback':sha(ROOT/'private/phase80-complete.json')},'failed_state_route_gate':mismatch,'final_values':final,'prior_attempt':{'classification':receipt['conclusion'],'frame':receipt['last_frame'],'preserved':checks['prior_receipt_preserved'],'not_merged_with_current_semantics':True},'process_evidence':process_evidence,'evidence_limits':limits,'protected_sha256_count':len(protected),'protected_changed':[p for p in protected if p['expected']!=p['actual']]}
 suffix='optimized' if sys.flags.optimize else 'normal'
 (OUT/('independent-review-'+suffix+'.json')).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 hashes={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(RUN.iterdir()) if p.is_file()}
 (OUT/('evidence-hashes-'+suffix+'.json')).write_text(json.dumps(hashes,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:report[k] for k in ('status','checks_passed','checks_total','terminal','semantic_reached')},indent=2))
 print('failed_checks',json.dumps([k for k,v in checks.items() if not v]))
 return 0 if all(checks.values()) else 1
if __name__=='__main__':
 try:sys.exit(verify())
 except Exception as exc:
  print(json.dumps({'status':'VERIFIER_EXCEPTION_NO_SEMANTIC_VERDICT','type':type(exc).__name__,'error':str(exc)}));raise
