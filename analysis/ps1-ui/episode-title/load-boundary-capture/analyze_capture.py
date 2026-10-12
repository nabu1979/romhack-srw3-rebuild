#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Rebuild aggregate timing from a private, bounded, nested observer trace."""
import argparse,collections,json
from pathlib import Path
from capture_contract import PRIVATE,need,digest

def category(name):
 if not name:return 'vm_scheduler_or_uninstrumented_remainder'
 if name=='decode':return 'decoder_inclusive_unobserved_interrupts'
 if name in ('sector_copy','sector_copy_alt'):return 'cd_sector_driver_call'
 if name.startswith('cd_'):return 'cd_command_read_or_completion_call'
 if name in ('gpu_draw_sync','gpu_low_sync'):return 'gpu_sync_call'
 if name.startswith('gpu_'):return 'gpu_upload_queue_or_other_api_call'
 if name:return 'loader_or_initializer_remainder'
 return 'vm_scheduler_or_uninstrumented_remainder'

def analyze_events(ev):
 need(ev and ev[-1]['kind']=='complete'and ev[-1]['success'],'Successful terminal event missing')
 need(ev[-1]['open_calls']==0 and ev[-1]['ram_writes']==0,'Read-only closed call boundary')
 for i,e in enumerate(ev):
  need(e['seq']==i+1,'Sequence gap')
  if i:need(e['cycles']>=ev[i-1]['cycles'] and e['frame']>=ev[i-1]['frame'],'Guest clock decreased')
 starts=[e for e in ev if e['kind']=='window_start'];stops=[e for e in ev if e['kind']=='load_window_complete']
 need(len(starts)==len(stops)==1,'One measurement window')
 start,run_stop=starts[0],stops[0]
 black=[e for e in ev if e['kind']=='black_tail_boundary']
 need(len(black)<=1,'Duplicate black-tail boundary')
 stop=black[0]if black else run_stop
 need(start['cycles']<stop['cycles'],'Empty window')
 calls={};active=[];bycat=collections.Counter();last=start['cycles'];inclusive=collections.defaultdict(lambda:{'calls':0,'guest_cycles':0,'vsync_delta_sum':0})
 for e in ev:
  if not start['seq']<=e['seq']<=stop['seq']:continue
  bycat[category(calls[active[-1]]['name']if active else None)]+=e['cycles']-last;last=e['cycles']
  if e['kind']=='enter':
   need(e['parent']==(active[-1]if active else 0),'Parent nesting mismatch')
   calls[e['id']]=dict(e);active.append(e['id'])
  elif e['kind']=='return':
   need(active and active[-1]==e['id'],'Return nesting mismatch');c=calls[e['id']];need(e['sp']==c['entry_sp'],'SP not restored')
   c['return']=e;c['guest_cycles']=e['cycles']-c['cycles'];c['vsync_delta']=e['frame']-c['frame'];active.pop()
   v=inclusive[c['name']];v['calls']+=1;v['guest_cycles']+=c['guest_cycles'];v['vsync_delta_sum']+=c['vsync_delta']
 need(not active,'Window has open calls');need(sum(bycat.values())==stop['cycles']-start['cycles'],'Category duration conservation')
 reads=[]
 for c in calls.values():
  if c['name']!='cd_read':continue
  committed=[e for e in ev if e.get('read_id')==c['id']and e['kind']in ('sector_committed','sector_committed_alt')]
  callback=[e for e in ev if e.get('read_id')==c['id']and e['kind']=='sector_callback']
  complete=[e for e in ev if e.get('read_id')==c['id']and e['kind']=='handshake_clear']
  waits=[w for w in calls.values()if w['name']=='cd_wait'and w.get('read_id')==c['id']]
  prior=max((r['seq']for r in calls.values()if r['name']=='cd_read'and r['seq']<c['seq']),default=0)
  lower=[r for r in calls.values()if r['name']=='cd_control'and r['parent']==c['parent']and prior<r['seq']<c['seq']]
  locs=[r for r in lower if r['command']==2 and r.get('location',{}).get('lba')==c['location']['lba']];seeks=[r for r in lower if r['command']==21 and locs and r['seq']>locs[-1]['seq']]
  setloc=locs[-1]if locs else None;seek=seeks[-1]if seeks else None
  need(len(committed)==c['sectors'],'Sector count does not match request')
  need(committed[-1]['state']['sync_remaining']==0,'Read did not consume every sector')
  need(len(complete)==1,'Read handshake identity')
  external_start=setloc or c
  def delta(a,z):return {'guest_cycles':z['cycles']-a['cycles'],'vsync_delta':z['frame']-a['frame']}
  row={k:c[k]for k in ('id','phase','sectors','destination','mode','location','byte_offset','resource_call','file_id','index','metadata_pointer')if k in c}
  row.update(frame_start=external_start['frame'],frame_read=c['frame'],frame_first_committed=committed[0]['frame'],frame_last_committed=committed[-1]['frame'],frame_handshake=complete[0]['frame'],bytes=c['sectors']*2048,
   committed_sectors=len(committed),sdk_word_count=committed[0]['state']['sync_words_per_sector'],
   request_to_first_committed=delta(c,committed[0]),first_to_last_committed=delta(committed[0],committed[-1]),last_to_handshake=delta(committed[-1],complete[0]),request_to_handshake=delta(c,complete[0]),setloc_to_handshake=delta(external_start,complete[0])if setloc else None,
   read_api=delta(c,c['return']),blocking_waits=[{'mode':w['a0'],**delta(w,w['return']),'return_value':w['return']['return_value']}for w in waits])
  if setloc:row['setloc']=dict(delta(setloc,setloc['return']),return_value=setloc['return']['return_value'],location=setloc.get('location'))
  if seek:row['seek_command']=dict(delta(seek,seek['return']),return_value=seek['return']['return_value'])
  reads.append(row)
 decodes=[{k:c[k]for k in ('id','a0','a1','return_pc','guest_cycles','vsync_delta')}|{'input_bytes':c['return']['input_bytes'],'output_bytes':c['return']['output_bytes']}for c in calls.values()if c['name']=='decode']
 gpu=[{'name':c['name'],'guest_cycles':c['guest_cycles'],'vsync_delta':c['vsync_delta'],'rectangle':c.get('rectangle'),'requested_transfer_bytes':c.get('requested_transfer_bytes')}for c in calls.values()if c['name']in ('gpu_load_image','gpu_store_image','gpu_move_image','gpu_draw_sync')]
 headers=[r for r in reads if r['phase']=='index_header'];payloads=[r for r in reads if r['phase']=='payload']
 metadata=[]
 for h in headers:
  body=[r for r in payloads if r.get('resource_call')==h.get('resource_call')]
  metadata.append({'file_id':h.get('file_id'),'index':h.get('index'),'metadata_pointer':h.get('metadata_pointer'),'header_sectors':h['sectors'],'header_bytes':h['bytes'],'payload_reads':len(body),'header_setloc_to_handshake':h['setloc_to_handshake'],
    'payload_lba_offsets_from_header_start':[r['location']['lba']-h['location']['lba']for r in body],
    'index_stride':None if h.get('resource_call')not in calls else (4 if calls[h['resource_call']]['a0']&0x2000 else 8),
    'index_minimum_prefix_bytes':None if h.get('index')is None else (h['index']+2)*(4 if calls[h['resource_call']]['a0']&0x2000 else 8)})
 return {'schema':'srw3-load-boundary-measurement-v1','success':True,'focus_stop_kind':stop['kind'],'full_run_window':{'start_frame':start['frame'],'stop_frame':run_stop['frame'],'vsync_delta':run_stop['frame']-start['frame'],'guest_cycles':run_stop['cycles']-start['cycles'],'stop_fetch':run_stop['fetch']},'window':{'start_fetch':start['fetch'],'stop_fetch':stop['fetch'],'start_frame':start['frame'],'stop_frame':stop['frame'],'guest_cycles':stop['cycles']-start['cycles'],'vsync_delta':stop['frame']-start['frame'],'host_seconds_including_observer':(stop['host_monotonic_ns']-start['host_monotonic_ns'])/1e9},
 'event_count':len(ev),'instrumented_calls':len(calls),'inclusive_function_timings_do_not_sum':dict(inclusive),'exclusive_instrumented_stack_partition_guest_cycles':dict(bycat),
 'read_count':len(reads),'read_sectors':sum(r['sectors']for r in reads),'read_bytes':sum(r['bytes']for r in reads),'reads':reads,'two_stage_reads':metadata,'decodes':decodes,'decoded_output_bytes':sum(d['output_bytes']for d in decodes),'gpu_api_calls':gpu,
 'observer_callback_seconds_whole_boot':ev[-1]['observer_callback_ns']/1e9,'observer_callback_count_whole_boot':ev[-1]['observer_callback_count'],
 'limits':['Guest cycles and VSync deltas are Redux measurements, not real PS1 time.','Read-call to first sector includes command/start/latency and is not pure mechanical seek.','Seek command wrapper elapsed time is not hardware seek-only time.','The disjoint timing partition follows instrumented calls, not a complete CPU/IO stall profile; unobserved interrupts remain inside their interrupted function.','Sector transfer overlaps device activity; sector-driver call time is not the whole CD transfer interval.','GPU API/queue/sync calls cover the checked functions, not every DMA/IRQ/GPU operation.','First approximately 0.06 seconds of previously observed full black precedes the measured first80; focus ends at the final91 display-preparation boundary. The full run additionally continued to pre-title load completion; those later calls are excluded here.','A single scene does not establish cross-scene cache lifetime, free RAM, or cache speedup.']}

def analyze(label,out):
 work=PRIVATE/label;paths=[work/'events.jsonl',work/'run.json',work/'prepared.json'];before={p.name:digest(p)for p in paths}
 run=json.loads(paths[1].read_text());need(run['returncode']==0 and not run['timed_out']and run['inputs_unchanged']and run['emulator_launch_count']==1,'Run guard')
 data=analyze_events([json.loads(l)for l in paths[0].read_text().splitlines()]);data['integrity']={'input_records_sha256':before,'protected_inputs_unchanged':True,'private_cards_unchanged':run['copy_cards_unchanged'],'ram_writes':0,'register_writes':0,'snapshot_restore':False,'emulator_launch_count':1}
 need(before=={p.name:digest(p)for p in paths},'Records changed while read')
 out=Path(out).resolve();need(out.is_relative_to(PRIVATE),'Detailed analysis must remain private');need(not out.exists(),'Fresh output required');out.write_text(json.dumps(data,indent=2)+'\n');return data
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('label');p.add_argument('--output',required=True);a=p.parse_args();r=analyze(a.label,a.output);print(json.dumps({'reads':r['read_count'],'headers':len(r['two_stage_reads']),'bytes':r['read_bytes'],'decoded_bytes':r['decoded_output_bytes']}))
