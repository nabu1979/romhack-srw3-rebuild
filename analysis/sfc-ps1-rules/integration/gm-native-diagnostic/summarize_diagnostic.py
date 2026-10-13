#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Aggregate existing fixed-diagnostic observations; never runs a guest or edits inputs."""
import argparse,collections,hashlib,json
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def analyze_display(display):
 trajectories={'enemy':{'address':'8015A428','initial':800,'expected_final':443,'steps':[]},'gm':{'address':'8015D948','initial':900,'expected_final':575,'steps':[]}}
 pending=None;display_pair_errors=[];nonstore_successor_visits=0;observed_hp={'enemy':800,'gm':900}
 for e in display:
  if e['label']=='display_hp_store_before':
   if pending is not None:display_pair_errors.append('unpaired_display_pre')
   pending=e
  elif e['label']=='display_hp_store_after':
   if pending is None:
    nonstore_successor_visits+=1
    for name,t in trajectories.items():
     if e['display'][t['address']]['hp']!=observed_hp[name]:display_pair_errors.append('unpaired_successor_hp_changed:'+name)
    continue
   for name,t in trajectories.items():
    before=pending['display'][t['address']]['hp'];after=e['display'][t['address']]['hp']
    if before!=observed_hp[name]:display_pair_errors.append('display_before_discontinuous:'+name)
    observed_hp[name]=after
    if before!=after:t['steps'].append({'before':before,'after':after,'frame':e['frame'],'slice':e['slice']})
   pending=None
 if pending is not None:display_pair_errors.append('missing_display_post')
 for t in trajectories.values():
  current=t['initial'];valid=bool(t['steps'])
  for step in t['steps']:
   valid=valid and step['before']==current and step['after']<current;current=step['after']
  t['final_observed']=current;t['total_decrement']=t['initial']-current;t['continuous']=valid and current==t['expected_final']
 return trajectories,display_pair_errors,nonstore_successor_visits

def main():
 p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--visual-review',type=Path);a=p.parse_args()
 if a.output.exists():raise ValueError('Fresh summary output required')
 run=a.run.resolve(strict=True);result=json.loads((run/'result.json').read_text());native=[];stores=[];windows=[];stops=[];display=[];source=[];controller=[]
 for rec in result['records']:
  d=run/rec['label']
  for filename,kind in [('native-events.jsonl','native'),('events.jsonl','base')]:
   f=d/filename
   if not f.exists():continue
   source.append({'slice':rec['label'],'file':filename,'sha256':sha(f)})
   for line in f.read_text().splitlines():
    e=json.loads(line);e['slice']=rec['label']
    if kind=='native':
     if e['kind'] in ('native_entry','native_guard','native_sfc','native_tail','native_return','native_outer_stage','native_special_neutral','native_result_accepted_before_store','native_result_stored','native_original_commit_accepted','native_reject','diagnostic_stop'):native.append(e)
     if e['kind']=='display_point':display.append(e)
    else:
     if e['kind']=='controller':controller.append({'slice':e['slice'],'frame':e['frame'],'button':e['button'],'down':e['down']})
     if e['kind']=='post_store' and rec['stage']=='resource':stores.append({'slice':e['slice'],'frame':e['frame'],'iteration':e['iteration'],**{k:e['store'][k]for k in ['label','address','before','after','expected_matches','changed']}})
     if e['kind']=='window_complete':windows.append({'slice':e['slice'],'rejection_count':e['rejection_count'],'commit_count':e['commit_id'],'store_counts':e['store_counts']})
     if e['kind']=='contract_reject':stops.append({'slice':e['slice'],'where':e['where'],'error':e['error'],'frame':e['frame'],'pc':e['pc']})
  if(d/'stop.json').exists():
   e=json.loads((d/'stop.json').read_text());stops.append({'slice':rec['label'],'reason':e['reason'],'frame':e['frame'],'pc':e['pc']})
 counts=collections.Counter(e['kind']for e in native)
 callers=collections.Counter(e['caller']for e in native if e['kind']=='native_entry')
 cores=[{'side':e['side'],'value':e['core'],'frame':e['frame'],'slice':e['slice']}for e in native if e['kind']=='native_tail'and e.get('actual')]
 results=[{'side':e['side'],'amount':e['amount'],'flags':e['flags'],'frame':e['frame'],'slice':e['slice']}for e in native if e['kind']=='native_result_stored']
 special=[{'side':e['side'],'helper':e['helper'],'value':e['value']}for e in native if e['kind']=='native_special_neutral']
 expected_stores=collections.Counter({('commit_hp',0x8019AD4C,900,575):1,('commit_hp',0x8019AED2,800,443):1,('ammo',0x8019BB49,8,7):1,('primary_en',0x8019AD4E,80,80):1,('secondary_en',0x8019AD4E,80,80):1,('primary_en',0x8019AED4,91,91):1,('secondary_en',0x8019AED4,91,91):1})
 observed_stores=collections.Counter((s['label'],s['address'],s['before'],s['after'])for s in stores)
 trajectories,display_pair_errors,nonstore_successor_visits=analyze_display(display)
 plan=json.loads(a.plan.read_text());expected_controller=[{'slice':row['label'],**action}for row in plan['phase']+plan['battle']for action in row['actions']]
 checks={'controller_replay_exact':controller==expected_controller,'process_route_complete':result['passed_process_route'],'inputs_unchanged':result['inputs_unchanged'],'no_rejections':not stops and counts['native_reject']==0,'native_cores':[(x['side'],x['value'])for x in cores]==[(0,325),(1,357)],'native_results':[(x['side'],x['amount'],x['flags'])for x in results]==[(0,325,3),(1,357,2)],'neutral_special_returns':collections.Counter((x['side'],x['helper'],x['value'])for x in special)==collections.Counter((side,name,0)for side in (0,1)for name in ('barrier','shield','evasion')),'single_commit':counts['native_original_commit_accepted']==1,'original_writer_values_counts':observed_stores==expected_stores and all(x['expected_matches']for x in stores),'display_hp_transitions':not display_pair_errors and all(t['continuous']for t in trajectories.values())}
 out={'scope':'One fixed GM diagnostic, original PS1 selection/RNG/writers; no broad gameplay acceptance','phase65_readback_commit':result['phase65_readback_commit'],'candidate_function_sha256':result['candidate_function_sha256'],'route_slices_completed':result['completed_slices'],'route_frames_planned':36900,'failure':result['failure'],'checks':checks,'automated_checks_passed':all(checks.values()),'map_visual_verification':'pending'if result['passed_process_route']else'not_reached','native_cores':cores,'native_results':results,'neutral_special_returns':special,'original_writer_observations':stores,'display_hp_trajectories':trajectories,'display_pair_errors':display_pair_errors,'display_nonstore_successor_visits':nonstore_successor_visits,'display_post_classification':'A visit to the shared successor is an after-store proof only when paired to an immediately preceding observed store; unpaired visits retained and verified not to change either tracked descriptor HP','display_point_count':len(display),'display_last':display[-1]['display']if display else None,'stops':stops,'native_event_counts':dict(counts),'native_caller_counts':{f'{pc:08X}':callers[pc]for pc in (0x8007C69C,0x8008D5A8,0x80093F0C,0x80094034,0x80095284)},'native_caller_scope':'This run exercised one prediction caller47 times and the actual caller2 times. The other three callers were host-tested, not native-observed here.','source_log_count':len(source),'source_log_chain_sha256':hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'source_log_hashes':[row for row in source if (row['file']=='native-events.jsonl' and row['slice']in('battle24-start-one-battle','battle26-animation','battle27-counter-animation','battle29-counter-hit','battle31-map-return'))or(row['file']=='events.jsonl'and row['slice']=='battle31-map-return')],'private_result_sha256':sha(run/'result.json'),'controller_plan_sha256':sha(a.plan),'controller_actions_observed':len(controller),'controller_actions_expected':len(expected_controller),'generated_media_distributable':False}
 final_dir=run/result['records'][-1]['label']
 out['native_run_count']=1;out['emulator_processes']=len(result['records']);out['native_fallback_count']=result['native_state'].get('fallback_count',0);out['native_sfc_count']=result['native_state'].get('sfc_count',0);out['observer_rejection_count']=len(stops)+counts['native_reject']
 if (final_dir/'final.ram').exists():
  import struct
  ram=(final_dir/'final.ram').read_bytes()
  if len(ram)!=2097152:raise ValueError('Invalid final RAM capture')
  out['final_fixed_resources']={k:struct.unpack_from('<'+fmt,ram,addr-0x80000000)[0]for k,addr,fmt in [('enemy_hp',0x8019AED2,'H'),('gm_hp',0x8019AD4C,'H'),('enemy_en',0x8019AED4,'H'),('gm_en',0x8019AD4E,'H'),('gm_ammo',0x8019BB49,'B')]}
  checks['fixed_final_resources']=out['final_fixed_resources']=={'enemy_hp':443,'gm_hp':575,'enemy_en':91,'gm_en':80,'gm_ammo':7}
 if a.visual_review:
  review=json.loads(a.visual_review.read_text())
  for row in review['screens']:
   if sha(run/row['slice']/'final.pixels')!=row['pixel_sha256']:raise ValueError('Visual review source mismatch')
  out['visual_confirmation']=review;out['map_visual_verification']='verified_from_final_pixels'
  checks['visual_review']=review['map_return_verified'] is True
 out['automated_checks_passed']=all(checks.values());out['diagnostic_accepted']=out['automated_checks_passed']and out['map_visual_verification']=='verified_from_final_pixels'
 out['postprocessing_correction']='Initial aggregate incorrectly treated every shared-successor visit as paired. Corrected analysis accepts only observed before/after pairs and separately checks unchanged descriptor HP on unmatched successor visits. No guest rerun or observer changes.'
 a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'automated_checks_passed':out['automated_checks_passed'],'checks':checks,'stops':stops},indent=2))
if __name__=='__main__':main()
