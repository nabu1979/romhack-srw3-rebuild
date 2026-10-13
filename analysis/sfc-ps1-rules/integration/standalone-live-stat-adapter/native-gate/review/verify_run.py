#!/usr/bin/env python3
"""Read-only independent validation of the one phase76 run; never imports game/runner code."""
import collections, datetime, hashlib, json, pathlib, re
if not __debug__: raise RuntimeError('This independent audit requires Python assertions; do not use -O')
ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=pathlib.Path(__file__).resolve().parent
RUN=ROOT/'private/phase76-continuous-battle/prepared-02'
def sha(path):
 with pathlib.Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):return json.loads(pathlib.Path(path).read_text())
# Parse only the frozen, generated Lua literals. No Lua execution/import.
class Literals:
 def __init__(self,s):self.s=s;self.i=0
 def skip(self):
  while self.i<len(self.s) and self.s[self.i].isspace():self.i+=1
 def take(self,t):
  self.skip();assert self.s.startswith(t,self.i),(self.i,t);self.i+=len(t)
 def value(self):
  self.skip();c=self.s[self.i]
  if c=='"':v,n=json.JSONDecoder().raw_decode(self.s[self.i:]);self.i+=n;return v
  if c=='{':
   self.i+=1;array=[];mapping={};self.skip()
   while self.s[self.i]!='}':
    if self.s[self.i]=='[':
     self.i+=1;k=self.value();self.take(']');self.take('=');mapping[k]=self.value()
    else:array.append(self.value())
    self.skip()
    if self.s[self.i]!=',':break
    self.i+=1;self.skip()
   self.take('}');assert not (array and mapping);return array or mapping
  for token,val in [('true',True),('false',False),('nil',None)]:
   if self.s.startswith(token,self.i):self.i+=len(token);return val
  m=re.match(r'-?\d+',self.s[self.i:]);assert m,self.i
  self.i+=len(m[0]);return int(m[0])
 def parse(self):
  self.take('return');v=self.value();self.skip();assert self.i==len(self.s);return v
cfg=Literals((RUN/'config.lua').read_text()).parse()
freeze=read(RUN/'freeze.json');rootg=read(ROOT/'private/phase76-root-gates.json');auth=read(ROOT/'private/phase76-native-authorization.json')
owner=read(ROOT/'private/phase76-owner-observer/owner_manifest.json')
result=read(RUN/'result.json');stop=read(RUN/'stop.json');state=stop['state']
log=(RUN/'events.jsonl').read_bytes();assert log.endswith(b'\n')
events=[json.loads(l) for l in log.splitlines()];counts=collections.Counter(e['kind'] for e in events)
by=lambda kind:[e for e in events if e['kind']==kind]
checks={}
def check(key,value):checks[key]=bool(value);assert checks[key],key
check('event_sequence_unbroken',[e['seq'] for e in events]==list(range(1,len(events)+1)))
check('event_cycles_monotonic',all(a['cycles']<=b['cycles'] for a,b in zip(events,events[1:])))
check('event_frames_monotonic',all(a['frame']<=b['frame'] for a,b in zip(events,events[1:])))
check('exact_freeze_authorized',sha(RUN/'freeze.json')==auth['freeze_sha256']=='7e54125bcfe15aad46b3e76e5492782325420fe4d76ce68cc6b31e228daa02d1')
check('media_manifest_identity',sha(ROOT/'private/phase76-standalone-media/build-01/build-manifest-final.json')==auth['media_manifest_sha256']==rootg['media_manifest_sha256']==freeze['media_manifest_sha256']=='772f130a1c5d66c5ef1d83e77f8242fad6ef43b27a9227f0c47350c875257a73')
check('owner_module_identity',sha(ROOT/'private/phase76-owner-observer/owner_observer.lua')==rootg['owner_module_sha256']==freeze['owner_module_sha256']=='d3c77996a1201f84e012fa25531c5f259dfd97af165b8bba6726a74f7df50eaf')
protected=[{'path':p,'expected':want,'actual':sha(p)} for p,want in freeze['protected_sha256'].items()]
check('all_protected_rehashed_equal',all(p['expected']==p['actual'] for p in protected))
check('authorization_launch_identity',read(RUN/'launch-started.json')['authorization_sha256']==sha(ROOT/'private/phase76-native-authorization.json')==rootg['authorization_sha256'])
check('one_attempt',read(RUN/'launch-started.json')['native_attempt']==result['native_attempts']==1)
check('stopped_terminal',result['failure']=='observer_stop' and result['passed_runtime_gates'] is False and result['semantic_review_pending'] is False and not (RUN/'complete.json').exists() and state['stopped'] and not state['finished'])
check('pre_reset_armed',[(e['kind'],e['pc'],e['cycles'],e['frame']) for e in events[:4]]==[(k,0xBFC00000,0,0) for k in ['owner_armed','native_observer_armed','resource_observer_armed','continuous_armed']])
check('owner_stop_is_last',events[-1]['kind']=='owner_reject' and events[-1]['reason']==stop['reason']==state['owner']['rejection']=='unsupported_gpu_to_ram')
check('stop_cycle_frame',state['frame']==events[-1]['frame']==11876 and state['owner']['last_cycle']==events[-1]['cycles'])
# Recreate the fixed replay from the existing, previously authorized plan.
plan=read(ROOT/'private/resource-replay-plan.json');rows=[];edges=[];offset=0
for i,row in enumerate(plan['phase']+plan['battle'],1):
 for a in row['actions']:edges.append({**a,'frame':offset+a['frame'],'local_frame':a['frame'],'row':i})
 expected=row.get('expected_final_pixel_sha256') or next(x['pixels_sha256'] for x in row['expected_captures'] if x['label']=='final')
 rr={'index':i,'label':row['label'],'start_frame':offset,'end_frame':offset+row['frames'],'frames':row['frames'],'reference_sha256':expected}
 if i<=41 or i==49:rr['reference_pixels']=str(ROOT/'private/phase66-gm-native-diagnostic/run-01'/row['label']/'final.pixels')
 rows.append(rr);offset+=row['frames']
check('fixed_config_rows_exact',cfg['rows']==rows and len(rows)==49 and offset==36900)
check('fixed_config_actions_exact',cfg['actions']==edges and len(edges)==224)
actual_edges=[{k:e[k] for k in ('button','down','frame','local_frame','row')} for e in by('controller')]
expected_prefix=[e for e in edges if e['frame']<=state['frame']]
check('executed_input_prefix_exact',actual_edges==expected_prefix)
held=set()
for e in actual_edges:
 if e['down']:check('input_no_duplicate_down_'+str(e['frame']),e['button'] not in held);held.add(e['button'])
 else:check('input_release_matched_'+str(e['frame']),e['button'] in held);held.remove(e['button'])
check('no_held_input_at_stop',not held)
pixels=[]
for e in by('route_boundary'):
 r=rows[e['row']-1];capture=read(RUN/(r['label']+'.json'));actual=sha(RUN/(r['label']+'.pixels'));ref=sha(r['reference_pixels'])
 check('boundary_'+str(e['row']),e['frame']==r['end_frame'] and actual==ref==r['reference_sha256'] and capture['frame']==e['frame'] and capture['reference_equal'] is True)
 pixels.append({'row':e['row'],'label':r['label'],'frame':e['frame'],'sha256':actual,'equal':True})
check('only_three_completed_boundaries',[e['row'] for e in by('route_boundary')]==[1,2,3] and state['boundaries']==3)
# Owner CPU/access log independently establishes exact 832B ordered destination coverage.
access=by('owner_access');copy_access=[e for e in access if e['epoch']]
check('owner_copy_access_exact',len(copy_access)==208 and all(e['stage']=='copy' and e['cause']=='Lua Breakpoint' and e['width']==4 and e['pc']==owner['bootstrap_labels']['copy_begin']+8 and e['raw_address']==owner['owner_start']+4*i and e['normalized_address']==owner['owner_start']%0x200000+4*i for i,e in enumerate(copy_access)))
o=state['owner'];check('owner_copy_clear_flush_heap',o['reads']==o['stores']==208 and o['clear_stores']==512 and o['flush_calls']==1 and o['heap_seen'] and o['heap_returned'] and not o['source_live'])
check('owner_checkpoints',[o['checkpoints'][str(i)] for i in range(1,5)]==['copy_end','flush_return','original_clear_done','heap_return'])
check('owner_logged_checkpoints',[e['name'] for e in by('owner_checkpoint')]==['flush_return','original_clear_done','heap_return'] and all(e['bytes']==832 for e in by('owner_checkpoint')))
check('flush_event_once',len(by('owner_flush_entered'))==1 and by('owner_flush_entered')[0]['calls']==1)
check('heap_event_bounds',len(by('owner_heap_entry'))==1 and by('owner_heap_entry')[0]['base']==owner['owner_start']+832 and by('owner_heap_entry')[0]['size']==0x9A350)
check('no_runtime_owner_use',o['owner']=={'Exec':0,'Read':0,'Write':208} and o['first_use'] is False and o['dma_native_callbacks']==0)
check('pre_epoch_access_counts',len([e for e in access if not e['epoch']])==o['pre_epoch']['Write']==208 and o['pre_epoch']['Exec']==o['pre_epoch']['Read']==0)
# Reconcile admitted DMA aggregates, including still-open groups retained in stop.
agg=by('owner_dma_log_aggregate')+list(state['dma_logging']['groups'].values())
reg_tot=adm_tot=0;admitted_channels=collections.Counter();group_counts=collections.Counter()
for g in agg:
 check('aggregate_positive_'+str(len(group_counts))+'_'+str(adm_tot),g['count']>0)
 for end in ('first','last'):
  z=g[end];d=z['data'];mode=d.get('pending_chcr',d.get('chcr'))
  check('aggregate_fields_'+str(len(group_counts))+'_'+str(adm_tot)+'_'+end,d['channel']==g['channel'] and mode==g['mode'] and d['epoch']==g['epoch'] and d['stage']==g['stage'] and z['frame']<=state['frame'])
 key=(g['channel'],g['mode'],g['epoch'],g['stage'],g['event_kind']);group_counts[key]+=g['count']
 if g['event_kind']=='owner_dma_register':reg_tot+=g['count']
 else:
  check('admitted_group_kind_'+str(adm_tot),g['event_kind']=='owner_dma_admitted');adm_tot+=g['count'];admitted_channels[str(g['channel'])]+=g['count']
for key,n in list(group_counts.items()):
 ch,mode,epoch,stage,kind=key
 if kind=='owner_dma_register':check('aggregate_register_admission_count_'+str(key),group_counts[ch,mode,epoch,stage,'owner_dma_admitted']==n)
dma=state['dma_logging'];rawregs=by('owner_dma_register')
check('dma_aggregate_counts',adm_tot==reg_tot==dma['total_admitted']==39780)
check('dma_register_counts',len(rawregs)+reg_tot==dma['total_register']==48161)
check('dma_total_counts',dma['total_observed']==dma['total_admitted']+dma['total_register']==87941)
check('dma_channel_counts',dict(admitted_channels)==o['dma_counts'])
check('dma_stop_state_copies',state['dma_logging']==stop['dma_pending'])
check('dma_aggregate_line_count',len(by('owner_dma_log_aggregate'))==dma['aggregate_lines']==32)
starts=[e for e in rawregs if e['pending_chcr']&(1<<24)]
check('only_unadmitted_start_is_terminal',len(starts)==1 and starts[0]['seq']==events[-1]['seq']-1)
bad=starts[0];check('terminal_dma_identity',bad['pc']==0x80106804 and bad['raw_address']==0x1F8010A8 and bad['channel']==2 and bad['pending_chcr']==0x01000200 and bad['old_chcr']==0x401 and bad['madr']==0x1C0000 and bad['bcr']==0x03500010)
check('terminal_dma_same_cycle',bad['cycles']==events[-1]['cycles']==o['last_cycle'] and dma['last_register']['cycles']==bad['cycles'])
check('no_native_semantics',all(state['native'][k]==0 for k in ('actual_count','sfc_count','completed_count','commit_count','entry_count','fallback_count')) and not any(e['kind'].startswith('native_') and e['kind']!='native_observer_armed' for e in events))
check('no_resource_semantics',state['resource']['ready'] is False and state['resource']['commit_count']==0 and state['resource']['store_counts']=={} and not any(e['kind'].startswith('resource_') and e['kind']!='resource_observer_armed' for e in events))
check('no_display_semantics',not by('display_point'))
summary={
 'schema':'phase76-independent-native-run-review-v1','status':'FAILED_CLOSED_FIXED_EXCHANGE_NOT_REACHED',
 'review_scope':'Read-only frozen custom observer/runner source and this single run logs/receipts; existing fixed plan/reference pixels; protected files hashed without original-code analysis.',
 'single_run':'private/phase76-continuous-battle/prepared-02','checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'checks_passed':len(checks),'checks':checks,'runtime_result':result,'event_lines':len(events),'event_kinds':dict(counts),
 'terminal':{'reason':stop['reason'],'frame':state['frame'],'completed_boundaries':3,'cycles':bad['cycles'],'pc':hex(bad['pc']),'channel':2,'pending_chcr':hex(bad['pending_chcr']),'old_chcr':hex(bad['old_chcr']),'madr':hex(bad['madr']),'bcr':hex(bad['bcr']),'raw_mmio_address':hex(bad['raw_address']),'pixel_mismatch':False},
 'fixed_input':{'expected_edges':224,'executed_edges':len(actual_edges),'prefix_equal':True,'held_at_stop':[],'full_route_executed':False},
 'pixels':pixels,'owner':o,'dma_reconciliation':{'raw_register_lines':len(rawregs),'aggregate_lines':32,'open_groups':dma['group_count'],'admitted_total':adm_tot,'per_channel':dict(admitted_channels),'sole_unadmitted_start':bad},
 'native':state['native'],'resource':state['resource'],'protected_hashes':protected,
 'not_reached':['remaining 46 boundaries','owner first_use/commit/map checkpoints','2 actual SFC native directions and 325/357 results','original HP/EN/ammo writers and one commit','display enqueue/store and consumed queue','final map'],
 'evidence_limits':[
  'owner_access payload kind is overwritten by the central event kind. Copy writes are independently classified by exact stage/PC/address/width; other direction totals use the source-checked owner state.',
  'Individual source reads and byte values are not included in raw event lines. Counts and all-byte checkpoint acceptance are evidenced by immutable observer predicates plus stop state; there is no full memory snapshot at stop.',
  'Successful DMA logs retain counts and first/last raw observations; intermediate transfer validation is source-checked observer evidence, not independently reconstructible raw RAM for every transfer.',
  'The rejected CHCR start is logged before the instruction and matches a frozen explicit rejection predicate. Runtime pause is reported at the write PC, but no post-pause full-register snapshot was emitted by this run.',
  'Failure is an unsupported DMA mode under the bounded observer contract. This establishes neither owner overlap nor game damage.'
 ]}
(OUT/'independent-review.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:summary[k] for k in ('status','checks_passed','event_lines','terminal','fixed_input','dma_reconciliation')},indent=2))
print('protected_entries',len(protected),'report_sha256',sha(OUT/'independent-review.json'))
