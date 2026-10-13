#!/usr/bin/env python3
"""Read-only reconciliation of a failed run with incomplete terminal serialization.
No inferred module summary, game invocation, guest mutation, or exception expansion.
"""
import collections,hashlib,importlib.util,json,pathlib,sys
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[1];P=ROOT/'private';HERE=P/'phase82-semantic-replay';RUN=HERE/'prepared-01'
sys.path.insert(0,str(P/'phase81-independent-review'))
spec=importlib.util.spec_from_file_location('phase81_review_definitions',P/'phase81-independent-review/verify_run.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
AUTH='b16cc4c7aa92101e48011a99170bf84fc68b1f6463acab22f06b7d335a078dc7';FREEZE='c1cd62e61d84505e884f49fe25410363821a6eb69777f5dbbda5cc0f5906d63b';OWNER='0bb8ba96e699943bc6354243105c1ac33a0740deb73f306a34e5137b2e1cfcc9'
checks={}
def check(ok,name):
 if name in checks:raise ValueError('duplicate check:'+name)
 checks[name]=bool(ok)
 if not ok:raise ValueError(name)
def read(p):return json.loads(pathlib.Path(p).read_text())
def sha(p):
 with pathlib.Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def arr(x):return [x[str(i)] for i in range(1,len(x)+1)] if isinstance(x,dict) else x
def main():
 cfg=old.Literals((RUN/'config.lua').read_text()).parse();freeze=read(RUN/'freeze.json');auth=read(HERE/'parent-authorization.json');result=read(RUN/'result.json');manifest=read(P/'phase82-owner-observer/owner_manifest.json')
 check(sha(HERE/'parent-authorization.json')==AUTH,'exact_root_authorization');check(sha(RUN/'freeze.json')==FREEZE==auth['freeze_sha256'],'exact_freeze')
 check(sha(P/'phase82-owner-observer/owner_observer.lua')==OWNER==freeze['owner_module_sha256']==auth['owner_module_sha256'],'exact_owner_source')
 for key in ['owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase81_save_readback_report','independent_prelaunch_report']:check(sha(auth[key]['path'])==auth[key]['sha256'],'authority_evidence:'+key)
 for p,h in freeze['protected_sha256'].items():check(sha(p)==h,'protected:'+p)
 check(len(freeze['protected_sha256'])==2929,'exact_protected_count')
 check(read(RUN/'launch-started.json')=={'authorization_sha256':AUTH,'native_attempt':1,'single_process':True},'single_attempt_identity')
 check(result['native_attempts']==1 and result['returncode']==71 and result['failure'] is None and result['passed_runtime_gates'] is False and result['semantic_review_pending'] is False and result['protected_inputs_unchanged'] is True,'nonzero_process_exit_no_runtime_success')
 raw=(RUN/'events.jsonl').read_bytes();check(raw.endswith(b'\n'),'event_file_complete_last_line');events=[json.loads(l) for l in raw.splitlines()];kinds=collections.Counter(x['kind'] for x in events)
 def by(k):return [x for x in events if x['kind']==k]
 seqs=[e['seq'] for e in events];missing=sorted(set(range(1,seqs[-1]+1))-set(seqs))
 check(all(a<b for a,b in zip(seqs,seqs[1:])),'retained_event_sequences_strictly_increasing');check(missing==[11212] and len(events)==11213 and seqs[-1]==11214,'known_single_terminal_sequence_gap_preserved')
 check(all(a['cycles']<=b['cycles'] and a['frame']<=b['frame'] for a,b in zip(events,events[1:])),'retained_time_monotonic')
 check([(e['kind'],e['pc'],e['cycles'],e['frame']) for e in events[:4]]==[(k,0xBFC00000,0,0) for k in ['owner_armed','native_observer_armed','resource_observer_armed','continuous_armed']],'all_observers_armed_at_reset_vector')
 terminal=events[-1];frame=terminal['frame'];check(len(by('owner_reject'))==1 and terminal['kind']=='owner_reject' and terminal['reason']=='stack overflow' and terminal['pc']==0x801060D4 and frame==21791,'terminal_owner_protected_call_error')
 absent=['stop.json','stop.json.pending','complete.json','observer-state.json','final.snapshot'];check(all(not (RUN/n).exists() for n in absent),'missing_terminal_summaries_explicit')
 cap=read(RUN/'stop.capture.json');regs=read(RUN/'stop.registers.json');ram=(RUN/'stop.ram').read_bytes()
 check(cap['pause_call_ok'] is True and cap['no_resume'] is True and all(cap[k]['ok'] is True for k in ['before','after','ch2','registers','ram']),'terminal_capture_read_steps_succeeded')
 check(cap['stable_pc_cycles'] is True and cap['before']['result']==cap['after']['result']=={'pc':regs['pc'],'cycles':regs['cycles']}=={'pc':terminal['pc'],'cycles':terminal['cycles']},'terminal_capture_pause_stable_and_event_aligned')
 check(len(regs['gpr'])==34 and len(regs['cp0'])==32 and len(ram)==2097152==cap['ram']['result']['bytes'],'complete_ram_register_capture')
 start=manifest['owner_start']%0x200000;check(ram[start:start+832]==bytes(manifest['owner_expected']),'full_owner832_preserved_at_stop')
 log=(RUN/'runtime.log').read_text();check('Breakpoint triggered: PC=0x801060d4 - Cause: 1f8010e8::Write::4 (Lua Breakpoint)' in log,'runtime_breakpoint_matches_owner_callback')
 # Exact fixed inputs are checked against the immutable original replay plan.
 plan=read(P/'resource-replay-plan.json');edges=[];offset=0
 for i,row in enumerate(plan['phase']+plan['battle'],1):
  for a in row['actions']:edges.append({**a,'frame':offset+a['frame'],'local_frame':a['frame'],'row':i})
  offset+=row['frames']
 check(cfg['actions']==edges and len(edges)==224 and offset==36900==cfg['frames'],'fixed_full_input_plan')
 actual=[{k:e[k] for k in ('button','down','frame','local_frame','row')} for e in by('controller')]
 check(actual==[e for e in edges if e['frame']<=frame] and len(actual)==106,'executed_input_prefix_exact')
 held=set()
 for i,e in enumerate(actual):
  check(e['button'] not in held if e['down'] else e['button'] in held,'input_pair:'+str(i))
  (held.add if e['down'] else held.remove)(e['button'])
 boundaries=by('route_boundary');check([e['row'] for e in boundaries]==list(range(1,14)),'thirteen_contiguous_boundaries')
 check([r['index'] for r in cfg['rows'] if r['end_frame']<=frame]==list(range(1,14)),'no_missing_due_boundary')
 # Recompute all preserved narrow decisions and complete image/range observations.
 ranges=[('pointer_unit',0x8013BD28,4),('pointer_state',0x8013BD3C,4),('pointer_scenario',0x8013BD40,4),('main_pool',0x8019141C,191460),('save_input',0x801C0000,7808),('save_output',0x801C6000,7808),('result_side0_d4',0x8013C114,2),('result_side1_d4',0x8013C10C,2),('result_special',0x80157428,4)]
 receipts=[]
 for i,event in enumerate(boundaries,1):
  row=cfg['rows'][i-1];label=row['label'];receipt=read(RUN/(label+'.state-route-gate.json'));capture=read(RUN/(label+'.json'))
  check(event['row']==i and event['frame']==row['end_frame'] and all(event.get(k)==v for k,v in capture.items()),'boundary_capture:'+str(i))
  gates=[x for x in by('state_route_gate') if x['row']==i];check(len(gates)==1 and all(gates[0].get(k)==v for k,v in receipt.items()),'gate_event:'+str(i))
  a=(RUN/(label+'.pixels')).read_bytes();b=pathlib.Path(row['reference_pixels']).read_bytes();positions=[j//2 for j in range(0,len(a),2) if a[j:j+2]!=b[j:j+2]]
  bbox={k:fn(v) for k,fn,v in [('x_min',min,[x%320 for x in positions]),('x_max',max,[x%320 for x in positions]),('y_min',min,[x//320 for x in positions]),('y_max',max,[x//320 for x in positions])]} if positions else False
  check(len(a)==len(b)==148480 and (receipt['width'],receipt['height'],receipt['bpp'])==(320,232,0),'pixel_geometry:'+str(i))
  check(receipt['reference_equal']==(a==b) and receipt['different_pixels']==len(positions) and receipt['different_bytes']==sum(x!=y for x,y in zip(a,b)) and receipt['difference_bbox']==bbox,'image_comparison:'+str(i))
  selected=[]
  for n,address,length in ranges:
   a=(RUN/(label+'-'+n+'.range')).read_bytes();b=(pathlib.Path(row['reference_state_dir'])/('final-'+n+'.range')).read_bytes();original=P/'phase66-gm-native-diagnostic/run-01'/label/('final-'+n+'.range')
   check(len(a)==len(b)==length and b==original.read_bytes(),'selected_reference_and_extent:'+str(i)+':'+n)
   spans=old.compare(a,b,address);selected.append({'name':n,'address':address,'bytes':length,'equal':a==b,'different_bytes':sum(s['bytes'] for s in spans),'hard_required':n not in ('main_pool','save_input','save_output'),'difference_spans':spans})
  got=[{**x,'difference_spans':arr(x['difference_spans'])} for x in arr(receipt['selected_ranges'])]
  check(got==selected,'all_nine_range_measurements:'+str(i));hard=all(x['equal'] for x in selected if x['hard_required'])
  check(hard and receipt['hard_state_all_equal'] is True and receipt['accepted'] is True and receipt['hard_state_total_bytes']==20 and receipt['hard_range_count']==6 and receipt['reason']=='state_route_narrow_and_stage_exact','narrow_decision:'+str(i))
  check(receipt['selected_state_all_equal']==all(x['equal'] for x in selected) and receipt['visual_equivalence_claim'] is False and receipt['difference_cause']=='unproven' and 'stage_fields' not in receipt,'bounded_claims:'+str(i))
  receipts.append({'row':i,'frame':row['end_frame'],'different_pixels':receipt['different_pixels'],'different_bytes':receipt['different_bytes'],'broad_range_differences':{x['name']:x['different_bytes'] for x in selected if not x['equal']},'accepted':True,'receipt_sha256':sha(RUN/(label+'.state-route-gate.json'))})
 # No terminal summary is reconstructed; each surviving MDEC event is checked directly.
 mdec=[];uploads=0;current=None
 for e in events:
  if e['kind']=='owner_mdec_epoch_started':
   check(current is None or current['uploads']==2,'prior_mdec_complete:'+str(e['seq']));current={'epoch':len(mdec)+1,'frame':e['frame'],'uploads':0,'events':[e['seq']]};mdec.append(current)
   check(e['pc']==0x80109C20 and e['mdec_epoch']==len(mdec) and e['mdec_uploads']==0 and e['mdec_total']==uploads and e['epoch'] is True,'mdec_reset_event:'+str(e['seq']))
  elif e['kind']=='owner_mdec_table_uploaded':
   check(current is not None,'mdec_epoch_exists:'+str(e['seq']));current['uploads']+=1;uploads+=1;index=current['uploads'];current['events'].append(e['seq']);check(1<=index<=2,'per_epoch_upload_limit:'+str(e['seq']))
   table=manifest['mdec_tables'][index-1];check(e['mdec_epoch']==current['epoch'] and e['mdec_uploads']==index and e['mdec_total']==uploads and e['madr']%0x200000==table['address']%0x200000 and e['madr']%4==0 and e['bytes_upper_bound']==128 and e['pre_start'] is True and e['pc']==0x80109D58 and e['epoch'] is True and e['stage']=='live','mdec_known_128B_admission:'+str(e['seq']))
 check(len(mdec)==3 and uploads==6 and all(e['uploads']==2 for e in mdec) and mdec[-1]['frame']==20744<frame,'prior_stop_passed_third_epoch_observed')
 access=by('owner_access');copies=[e for e in access if e['epoch'] and e['access_kind']=='Write']
 check(len(copies)==208 and all(e['stage']=='copy' and e['cause']=='Lua Breakpoint' and e['width']==4 and e['pc']==manifest['bootstrap_labels']['copy_begin']+8 and e['raw_address']==manifest['owner_start']+4*i for i,e in enumerate(copies)),'observed_copy208')
 check([e['name'] for e in by('owner_checkpoint')]==['flush_return','original_clear_done','heap_return'],'observed_startup_checkpoints')
 check(not any(e['kind'].startswith('native_') and e['kind']!='native_observer_armed' for e in events),'no_logged_native_battle_activity')
 check(not any(e['kind'].startswith('resource_') and e['kind']!='resource_observer_armed' for e in events),'no_logged_resource_commit_activity')
 check(not any(e['row'] in (41,49) for e in by('state_route_gate')),'readiness_terminal_not_reached')
 # Preserved aggregate groups only cover boundary flushes through frame20700.
 groups=by('owner_dma_log_aggregate');group_counts=collections.Counter();admitted=collections.Counter()
 for i,g in enumerate(groups):
  check(type(g['count']) is int and g['count']>0,'aggregate_count:'+str(i));key=(g['channel'],g['mode'],g['epoch'],g['stage'],g['event_kind']);group_counts[key]+=g['count']
  if g['event_kind']=='owner_dma_admitted':admitted[str(g['channel'])]+=g['count']
 for key,n in group_counts.items():
  if key[-1]=='owner_dma_register':check(group_counts[key[:-1]+('owner_dma_admitted',)]==n,'persisted_aggregate_pair:'+str(key))
 check(max(e['frame'] for e in groups)==20700 and admitted['0']==4,'aggregate_tail_explicitly_incomplete')
 facts={'status':'FAILED_CLOSED_PARTIAL_TERMINAL_EVIDENCE','fixed_exchange_completed':False,'evidence_checks_passed':sum(checks.values()),'evidence_checks_total':len(checks),'runtime_result':result,'terminal':{'frame':frame,'pc':terminal['pc'],'pc_hex':hex(terminal['pc']),'cycles':terminal['cycles'],'recorded_error':terminal['reason'],'guest_sp_observed':regs['gpr']['29'],'guest_sp_hex':hex(regs['gpr']['29']),'stable_paused_capture':True,'ram_bytes':len(ram),'full_owner832_equal':True,'completed_boundaries':13,'next_boundary_frame':cfg['rows'][13]['end_frame']},'events':{'retained_lines':len(events),'last_sequence':seqs[-1],'missing_sequences':missing,'counts':dict(kinds),'sha256':sha(RUN/'events.jsonl')},'mdec':{'epochs':mdec,'logged_prestart_admissions':uploads,'prior_frame20744_stop_passed':True,'dma_completion_claim':False},'fixed_input':{'full_edges':224,'executed_prefix_edges':len(actual),'prefix_exact':True,'held_at_stop':sorted(held)},'route_receipts':receipts,'semantic_reached':{'readiness_row41':False,'logged_actual_calls':0,'logged_sfc_paths':0,'logged_result_stores':0,'logged_native_commits':0,'logged_resource_store_pairs':0,'map_return':False},'persisted_dma_aggregates':{'groups':len(groups),'last_flush_frame':20700,'admitted_channels':dict(admitted),'complete_terminal_reconciliation':False},'missing_terminal_artifacts':absent,'exception_analysis':{'domain':'host-side Lua protected callback / diagnostic logging path; not evidence of guest stack overflow','narrowed_initial_path':'owner safe callback -> dma register event -> glue emit -> flush_pending_dma -> raw_emit, after sequence increment and before durable event publication','self_authored_locations':{'owner_protected_callback':'owner_observer.lua:73-79','owner_error_record_and_pause':'owner_observer.lua:60-63','dma_register_before_admission_checks':'owner_observer.lua:166-169','raw_emit_allocates_sequence_before_copy_json_io':'continuous_glue.lua:28-38','pending_register_flush_in_dma_emit':'continuous_glue.lua:64-67','stop_capture_and_suppressed_terminal_serialization':'continuous_glue.lua:111-126'},'exact_leaf_operation':'unresolved: no traceback was captured; copy, field/API access, JSON formatting or file operation within that emission cannot be uniquely selected','stop_receipt_failure':'The stop routine protected-calls terminal summary/copy/JSON/write/rename and suppresses its exception. Paused capture succeeded, but neither pending nor final stop receipt exists; the exact second failing operation was not preserved.','guest_stack_diagnosis':'none; saved SP is an observation only','run_failure_field':'result.failure is null because the host process exited before the polling loop observed a stop marker; returncode71 and passed_runtime_gates=false remain explicit'},'protected_sha256_count':len(freeze['protected_sha256']),'protected_unchanged':True,'freeze_sha256':FREEZE,'authorization_sha256':AUTH,'owner_sha256':OWNER,'reviewer_launched_game':False,'reviewer_guest_mutation':False,'limitations':['Missing stop/module summary prevents reconciliation of cumulative owner/native/resource counters and unflushed DMA groups after frame20700. No substitute state is fabricated.','The known event gap and missing stop receipt mean this is partial failure evidence, not a full independent runtime pass.','MDEC log rows are pre-start admissions. Frozen code still validates command/caller/register/source bytes and extent; those raw values were not individually logged.','All retained images/ranges are measured; broad state/image differences remain unclassified. No visual or full-state equivalence claim.','No new original-code/TIM research, emulator rerun, state exception, guard relaxation or external write occurred.']}
 suffix='optimized' if sys.flags.optimize else 'normal';(OUT/('partial-terminal-'+suffix+'.json')).write_text(json.dumps(facts,indent=2,sort_keys=True)+'\n')
 inventory={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(RUN.iterdir()) if p.is_file()};(OUT/('evidence-hashes-'+suffix+'.json')).write_text(json.dumps(inventory,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:facts[k] for k in ['status','evidence_checks_passed','evidence_checks_total','terminal','mdec','semantic_reached','missing_terminal_artifacts']},indent=2))
if __name__=='__main__':main()
