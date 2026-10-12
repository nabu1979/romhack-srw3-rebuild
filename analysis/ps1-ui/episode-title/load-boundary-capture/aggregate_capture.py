#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Publish only stage/resource aggregate scalars, never raw events or per-call rows."""
import argparse,collections,json
from pathlib import Path
from capture_contract import HERE,PRIVATE,ROOT,need,digest,inspect
from analyze_capture import analyze_events

def aggregate(label):
 work=PRIVATE/label;ep=work/'events.jsonl';rp=work/'run.json';records=[ep,rp,work/'prepared.json'];before={p.name:digest(p)for p in records};ev=[json.loads(l)for l in ep.read_text().splitlines()];run=json.loads(rp.read_text())
 need(run['returncode']==0 and not run['timed_out']and run['inputs_unchanged'],'Successful unchanged run')
 core=analyze_events(ev);entry={x['id']:x for x in ev if x['kind']=='enter'};ret={x['id']:x for x in ev if x['kind']=='return'}
 mark=lambda kind:next(x for x in ev if x['kind']==kind)
 a=mark('window_start');m=next(x for x in ev if x['kind']=='return'and x['name']=='map_init');b=mark('black_tail_boundary');z=mark('load_window_complete')
 def stats(name,l,r):
  calls=[x for x in entry.values()if l['seq']<=x['seq']<r['seq']and x['id']in ret and ret[x['id']]['seq']<=r['seq']]
  reads=[x for x in calls if x['name']=='cd_read'];decs=[x for x in calls if x['name']=='decode']
  return {'name':name,'start_frame':l['frame'],'end_frame':r['frame'],'vsync_delta':r['frame']-l['frame'],'guest_cycles':r['cycles']-l['cycles'],
   'read_calls':len(reads),'read_sectors':sum(x['sectors']for x in reads),'read_bytes':sum(x['sectors']*2048 for x in reads),
   'decoder_calls':len(decs),'decoder_input_bytes':sum(ret[x['id']]['input_bytes']for x in decs),'decoder_output_bytes':sum(ret[x['id']]['output_bytes']for x in decs),'decoder_guest_cycles_inclusive':sum(ret[x['id']]['cycles']-x['cycles']for x in decs)}
 stages=[stats('main_resource_loading',a,m),stats('display_preparation_tail',m,b),stats('post_map_sound_wait_excluded_from_black_focus',b,z)]
 sync_resources=[];names={17:'EFFECT.BIN',2:'P_KOM.PAC',1:'3_MAP.BIN',0:'3_BANK.BIN'}
 for x in entry.values():
  if x['name']not in ['indexed_read','whole_read']:continue
  reads=[r for r in core['reads']if r.get('resource_call')==x['id']]
  if not reads:continue
  finish=ret[x['id']];row={'file_id':x['file_id'],'resource':names[x['file_id']],'index':x.get('index'),'whole_file':x['name']=='whole_read',
   'metadata_pointer':x.get('metadata_pointer'),'call_guest_cycles':finish['cycles']-x['cycles'],'call_vsync_delta':finish['frame']-x['frame'],
   'read_operations':len(reads),'read_sectors':sum(y['sectors']for y in reads),'work_buffer':x.get('work_buffer'),'output_buffer':x.get('output_buffer')}
  for phase in ['index_header','payload']:
   rr=[y for y in reads if y['phase']==phase];need(len(rr)<=1,'Repeated phase within resource wrapper')
   if rr:
    y=rr[0];row[phase]={'lba':y['location']['lba'],'sectors':y['sectors'],'bytes':y['bytes'],'mode':y['mode'],'setloc_to_handshake':y['setloc_to_handshake'],
     'seek_command_wrapper':y.get('seek_command'),'read_request_to_first_committed':y['request_to_first_committed'],'first_to_last_committed':y['first_to_last_committed'],'last_committed_to_handshake':y['last_to_handshake']}
  sync_resources.append(row)
 headers=core['two_stage_reads'];prefix=sum(h['index_minimum_prefix_bytes']for h in headers)
 async_reads=[r for r in core['reads']if r['phase']=='other'];lbas=collections.Counter(r['location']['lba']for r in async_reads)
 gpu={}
 for name in ['gpu_load_image','gpu_store_image','gpu_move_image','gpu_draw_sync']:
  rows=[g for g in core['gpu_api_calls']if g['name']==name]
  gpu[name]={'calls':len(rows),'guest_cycles_inclusive':sum(g['guest_cycles']for g in rows),'vsync_delta_sum':sum(g['vsync_delta']for g in rows),'requested_transfer_bytes_sum':sum(g.get('requested_transfer_bytes')or 0 for g in rows)}
 prepared=json.loads((work/'prepared.json').read_text());verified=inspect();need(json.loads(json.dumps(verified))==prepared['plan'],'Static plan regenerated')
 result={'schema':'srw3-load-resource-aggregate-v1','runtime_executed':True,'emulator_launch_count':1,
 'measurement':{'unit':'Redux guest cycles and GPU VSync counts','focus_cycles':core['window']['guest_cycles'],'focus_vsyncs':core['window']['vsync_delta'],'focus_start_fetch':a['fetch'],'focus_end_fetch':b['fetch'],'terminal_fetch':z['fetch'],'live_black_pixel_edges_measured':False,'source_video_alignment':'VM and frame boundaries aligned with previous A/V observations; approximately 0.06 seconds before first80 is excluded.'},
 'stages':stages,'synchronous_resources':sync_resources,
 'asynchronous_read_group':{'read_calls':len(async_reads),'sectors':sum(r['sectors']for r in async_reads),'bytes':sum(r['bytes']for r in async_reads),'effect_first_lba_repeated_read_calls':lbas[212756],'effect_first_lba':212756,'header_semantics_of_async_repeats_proven_in_this_report':False,'mode_values':sorted(set(r['mode']for r in async_reads))},
 'header_candidate_budget':{'confirmed_sync_header_reads':len(headers),'header_sectors_total':sum(h['header_sectors']for h in headers),'header_bytes_total':sum(h['header_bytes']for h in headers),'header_setloc_to_handshake_guest_cycles_sum':sum(h['header_setloc_to_handshake']['guest_cycles']for h in headers),'header_vsync_deltas_sum':sum(h['header_setloc_to_handshake']['vsync_delta']for h in headers),'index_reader_prefix_request_bytes_by_resource':{str(h['file_id']):h['index_minimum_prefix_bytes']for h in headers},'prefix_request_bytes_total':prefix,'safe_free_memory_identified':False,'cache_lifetime_proven':False,'predicted_speedup':None},
 'core_totals':{'read_calls':core['read_count'],'read_sectors':core['read_sectors'],'read_bytes':core['read_bytes'],'decoder_calls':len(core['decodes']),'decoder_input_bytes':sum(d['input_bytes']for d in core['decodes']),'decoder_output_bytes':core['decoded_output_bytes'],'decoder_guest_cycles_inclusive':core['inclusive_function_timings_do_not_sum']['decode']['guest_cycles'],'gpu_api':gpu},
 'disjoint_instrumented_stack_partition_guest_cycles':core['exclusive_instrumented_stack_partition_guest_cycles'],
 'host_observer':{'focus_wall_seconds_including_overhead':core['window']['host_seconds_including_observer'],'whole_boot_measured_callback_seconds':core['observer_callback_seconds_whole_boot'],'whole_boot_callback_count':core['observer_callback_count_whole_boot'],'not_emulated_time':True,'not_all_host_overhead_measured':True},
 'validation':{'static_span_count':len(verified['spans']),'instruction_gates':len(verified['gates']),'cycle_decreases':0,'all_recorded_sector_counts_match_requests':True,'decoder_pointer_lengths_match_return':True,'call_stack_closed_at_focus_and_stop':True,'call_entry_and_return_sp_match':True,'timing_partition_conserves_focus_duration':True,'original_and_native_inputs_unchanged':run['inputs_unchanged'],'private_cards_unchanged':run['copy_cards_unchanged'],'ram_writes':0,'register_writes':0,'snapshot_restore':False,'observer_sha256':run['input_sha256']['observer'],'events_sha256':digest(ep),'run_sha256':digest(rp)},
 'limits':core['limits']+['Async state transitions and low-level async command lifecycle were not exhaustively instrumented; unclassified scheduler time is not pure CPU time.','Index metadata buffers share resource scratch space in the current loader; a cache requires dedicated lifetime and invalidation analysis.','The optional prefix sizes are the original first-read request before sector rounding, not a proven ready-to-install cache layout.']}
 need(before=={p.name:digest(p)for p in records},'Input records changed during aggregation')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('label');p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output).resolve();need(out.is_relative_to(HERE.parent)and not out.exists(),'Fresh owned output');out.write_text(json.dumps(aggregate(a.label),indent=2)+'\n');print('PASS: stage/resource aggregate only')
