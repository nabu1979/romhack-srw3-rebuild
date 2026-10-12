# SPDX-License-Identifier: MIT
"""Independent aggregate-only audit of frozen revision 3 A/B artifacts.

Read-only inputs. Does not import the author's comparison implementation or
launch any emulator. Raw RAM, traces, per-call rows and input paths are private.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
from review_source_contract import need, digest

EXPECTED_HELPER='a9402615912ed4b27de6d666a653b2e62b69b87f7465b3bc81a1d35a9c564b69'
STEMS=['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']


def read_json(path):return json.loads(path.read_text())
def rows(path):return [json.loads(x) for x in path.read_text().splitlines()]
def one(events,kind):
 found=[e for e in events if e['kind']==kind];need(len(found)==1,'Unique '+kind);return found[0]
def project(events,kind,fields):return [tuple(e[k] for k in fields) for e in events if e['kind']==kind]
def file_digest(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def run_check(directory,candidate,freeze):
 manifest=read_json(directory/'run.json');events=rows(directory/'events.jsonl')
 need(manifest['revision']==3 and manifest['mode']==('candidate' if candidate else 'control'),'Run identity')
 need(manifest['returncode']==0 and not manifest['timed_out'] and manifest['emulator_launch_count']==1,'Successful single run')
 need(manifest['input_sha256']==manifest['after_sha256']==freeze['input_sha256'],'Frozen source/input hashes')
 need(manifest['frozen_source_sha256']==freeze['frozen_source_sha256'],'Paired frozen runtime')
 need(manifest['pc_or_gpr_writes']==0 and not manifest['snapshot_restore'] and not manifest['original_media_written'],'Natural execution manifest')
 need(all(manifest['card_copies_unchanged'].values()),'Card copies preserved')
 need([e['seq'] for e in events]==list(range(1,len(events)+1)),'Unbroken event numbering')
 need(all(x['cycles']<=y['cycles'] and x['frame']<=y['frame'] for x,y in zip(events,events[1:])),'Monotonic observation time')
 need(not any(e['kind']=='observer_error' for e in events),'No observer error')
 summary=one(events,'cache_summary');start=one(events,'cache_window_start');end=one(events,'cache_window_end')
 need(summary['candidate']==candidate and summary['filled']==1 and summary['window_ended'],'Full cache observation window')
 need(summary['arena_intact_before_cleanup'] and summary['arena_guest_writes']==0,'No observed foreign arena writer')
 need(all(summary[k] for k in ('startup_restored','pointer_restored','arena_restored')) and not summary['restoration_failures'],'Cleanup verified')
 need(summary['mdec_table_uploads']==summary['mdec_table_completions']==2*summary['mdec_epochs'],'Every MDEC transaction completed')
 need(summary['mdec_epoch_uploads']==summary['mdec_epoch_completions']==2 and not summary['mdec_pending_at_cleanup'] and not summary['mdec_armed_at_cleanup'],'No unfinished MDEC epoch')
 expected=3 if candidate else 0
 need(summary['attempts']==summary['successful_cache_jobs']==expected and summary['arena_guest_reads']==expected*8,'Exactly expected successful pair consumers')
 leases=[e for e in events if e['kind'] in ('cache_pointer_published','cache_pointer_restored')]
 need(len(leases)==expected*2,'Exact lease event count')
 for index,(published,restored) in zip(range(179,182),zip(leases[::2],leases[1::2])):
  need(published['kind']=='cache_pointer_published' and restored['kind']=='cache_pointer_restored','Lease ordering')
  need(published['index']==restored['index']==index and published['wrapper']==restored['wrapper']=='async','Single intended consumer')
  need(published['seq']+1==restored['seq'] and published['cpu_pc']==0x80058dfc and restored['cpu_pc']==0x80058e00,'Adjacent original table-load boundary')
  need(restored['reason']=='post load' and restored['original']==0xffffffff,'Exact pointer restoration')
 focus=[e for e in events if e['kind']=='main_vm_fetch' and e['fetch_pc']==0x80010c46];need(len(focus)==1,'Unique read-focused prefix boundary');focus=focus[0]
 focus_reads=[e for e in events if e['kind']=='cache_cd_read' and start['seq']<e['seq']<focus['seq']]
 complete=one(events,'complete');loop=one(events,'first_map_loop_setup');inp=one(events,'post_setup_input_sample')
 need(complete['reason']=='first map-loop setup plus one VSync' and complete['frame']==loop['frame']+1,'Requested stopping boundary')
 need(complete['injected_write_bytes']==6 and complete['fade_word_write_operations']==44 and complete['fade_changed_byte_operations']==80,'Same accepted display changes')
 need(inp['host_circle_override_cleared'],'Input override cleared')
 for kind,count in [('generated_placement',16),('existing_placement',9)]:
  pre=[e for e in events if e['kind']==kind];post=[e for e in events if e['kind']=='placement_committed' and e['placement_kind']==kind]
  need(len(pre)==len(post)==count,'Expected unit placements')
  need(all(x['slot']==y['slot'] and x['address']==y['address'] and x['value']==y['value']==y['actual'] for x,y in zip(pre,post)),'Placement commits match')
 for stem in STEMS:
  ram=(directory/(stem+'.ram')).read_bytes();need(len(ram)==0x200000,'Checkpoint RAM complete')
  for a,v in [(0x542c8,0x2484d970),(0x11d0fc,0xffffffff)]:need(struct.unpack_from('<I',ram,a)[0]==v,'Checkpoint startup/table restored')
 need((directory/'final.ram').read_bytes()[0x15d974:0x15d9b4]==bytes(64),'Final arena zero')
 return manifest,events,summary,{'load_guest_cycles':end['cycles']-start['cycles'],'load_vsyncs':end['frame']-start['frame'],'read_focused_guest_cycles':focus['cycles']-start['cycles'],'read_focused_vsyncs':focus['frame']-start['frame'],'read_focused_requests':len(focus_reads),'read_focused_sectors':sum(e['sectors']for e in focus_reads),'post_focus_vsyncs':end['frame']-focus['frame'],'final_frame':complete['frame'],'loop_frame':loop['frame'],'pad_pressed_after_setup':inp['pad_pressed'],'pad_held_after_setup':inp['pad_held']}


def compare(control,candidate):
 private=control.parent;freeze=read_json(private/'frozen-03/freeze.json')
 need(freeze['frozen_source_sha256']['observe_cache.lua']==EXPECTED_HELPER,'Reviewed helper identity')
 need(all(file_digest(private/'frozen-03'/name)==h for name,h in freeze['frozen_source_sha256'].items()),'Frozen bytes unchanged')
 need(all(file_digest(Path(freeze['paths'][name]))==h for name,h in freeze['input_sha256'].items()),'Current protected input hashes')
 ma,a,sa,ta=run_check(control,False,freeze);mb,b,sb,tb=run_check(candidate,True,freeze)
 need((control/'config.lua').read_text().replace('cache_candidate=false','cache_candidate=true',1)==(candidate/'config.lua').read_text(),'Only cache enable differs in configuration')
 need((control/'opening/config.lua').read_bytes()==(candidate/'opening/config.lua').read_bytes(),'Identical opening configuration')
 common_final=min(ta['final_frame'],tb['final_frame'])
 ia=project([e for e in a if e['frame']<=common_final],'controller',['button','down','frame']);ib=project([e for e in b if e['frame']<=common_final],'controller',['button','down','frame'])
 need(ia==ib,'Same input events through common observation interval')
 def is_removed_header(e):return e['lba']==212756 and e['sectors']==1 and e['sector_offset']==0 and e['return_pc']==0x8005a504
 ar=[e for e in a if e['kind']=='cache_cd_read'];br=[e for e in b if e['kind']=='cache_cd_read']
 removed=[e for e in ar if is_removed_header(e)];need(len(removed)==3 and not any(is_removed_header(e) for e in br),'Only target three headers removed')
 fields=['return_pc','destination','sectors','mode','lba','sector_offset']
 need([tuple(e[k] for k in fields)for e in ar if not is_removed_header(e)]==[tuple(e[k] for k in fields)for e in br],'Every remaining CD request identical and ordered')
 adecodes=[e for e in a if e['kind']=='cache_decode_complete'];bdecodes=[e for e in b if e['kind']=='cache_decode_complete']
 need(len(adecodes)==len(bdecodes)==12,'Twelve decoder outputs observed')
 need(project(a,'cache_decode_complete',['id','source','destination','input_bytes','output_bytes'])==project(b,'cache_decode_complete',['id','source','destination','input_bytes','output_bytes']),'Decoder arguments and extents identical')
 decoded_bytes=0
 for e in adecodes:
  name='decode-%02d.bin'%e['id'];x=(control/name).read_bytes();y=(candidate/name).read_bytes()
  need(len(x)==e['output_bytes'] and x==y,'Full decoded output equality');decoded_bytes+=len(x)
 jobs=[e for e in b if e['kind']=='cache_async_job_values']
 need([(e['index'],e['mode'],e['offset'],e['size'],e['used_cache'])for e in jobs]==[(179,17,2263351,24587,True),(180,17,2287938,15178,True),(181,17,2303116,3909,True)],'Numeric copied jobs match original source formula')
 for kind,fields in [('main_vm_fetch',['fetch_pc','opcode']),('selected_vm_fetch',['fetch_pc','opcode']),('title_job_node',['job_pc','opcode','argument','object_script','object']),('sound_enqueue',['command','a1','ra']),('generated_placement',['slot','address','before','value']),('existing_placement',['slot','address','before','value']),('placement_committed',['placement_kind','slot','address','actual'])]:
  need(project(a,kind,fields)==project(b,kind,fields),'Semantic event equality: '+kind)
 for kind in ['bgm_sequence_play','bgm_sequence_volume']:
  need([tuple(e['gpr'][k] for k in ('a0','a1','a2'))for e in a if e['kind']==kind]==[tuple(e['gpr'][k] for k in ('a0','a1','a2'))for e in b if e['kind']==kind],'BGM call arguments')
 # Preserve cross-domain event order without equating wall/frame arrival time.
 ordered={'main_vm_fetch','selected_vm_fetch','title_job_node','sound_enqueue','generated_placement','existing_placement','placement_committed','bgm_sequence_play','bgm_sequence_volume','signal_set','signal_clear'}
 need([e['kind'] for e in a if e['kind'] in ordered]==[e['kind'] for e in b if e['kind'] in ordered],'Cross-domain event ordering')
 diff_rows=[];state_differences=[]
 # These are membership bins, not masks or claims that every difference is explained.
 bins=[('pad_held_field',0x1557e4,0x1557e6),('cache_arena',0x15d974,0x15d9b4),('checked_gameplay_region',0x19a218,0x19c000),('nominal_stack_region',0x1f8000,0x200000),('loaded_image',0x10000,0x13c000)]
 for stem in STEMS:
  x=(control/(stem+'.ram')).read_bytes();y=(candidate/(stem+'.ram')).read_bytes();diff=[i for i,(j,k) in enumerate(zip(x,y)) if j!=k]
  counts=Counter()
  for i in diff:
   category=next((name for name,lo,hi in bins if lo<=i<hi),None)
   if category is None:
    if any((e['destination']&0x1fffff)<=i<(e['destination']&0x1fffff)+e['output_bytes']for e in adecodes):category='observed_decode_destination_extent'
    elif any((e['destination']&0x1fffff)<=i<(e['destination']&0x1fffff)+e['sectors']*2048 for e in ar):category='observed_cd_destination_extent'
    else:category='other_unclassified'
   counts[category]+=1
  need(sum(counts.values())==len(diff),'All RAM differences retained')
  ja=read_json(control/(stem+'.json'))['state'];jb=read_json(candidate/(stem+'.json'))['state']
  need(ja['bgm']==jb['bgm'],'Checkpoint BGM state equality')
  changed=[k for k in sorted(set(ja)|set(jb)) if ja.get(k)!=jb.get(k)]
  need(changed==(['pad_held'] if stem=='event-call' else []),'Explicit observed state difference budget')
  if stem=='event-call':
   ca=read_json(control/(stem+'.json'));cb=read_json(candidate/(stem+'.json'))
   need(ca['frame']%80==7 and cb['frame']%80==39 and ja['pad_held']==0 and jb['pad_held']==32,'Known held-input phase difference')
   need(x[0x1557e4:0x1557e6]==b'\x00\x00' and y[0x1557e4:0x1557e6]==b'\x20\x00','Input difference present in RAM')
  state_differences.append({'checkpoint':stem,'different_field_names':changed})
  if stem in ['event-call','event-return','loop-setup','final']:need(x[0x19a218:0x19c000]==y[0x19a218:0x19c000],'Gameplay region equality')
  need(counts['cache_arena']==0,'Same cache data/invalidation in both arms')
  diff_rows.append({'checkpoint':stem,'different_bytes':len(diff),'membership_counts':dict(sorted(counts.items()))})
 for name in ('loaded-exe.payload','loaded-job.bin','sprite-definitions-before.bin','sprite-definitions-after.bin'):
  need((control/name).read_bytes()==(candidate/name).read_bytes(),'Exact shared asset/patch output')
 audio=[]
 for d in (control,candidate):
  p=d/'game-audio.f32le';need(p.stat().st_size>0 and p.stat().st_size%8==0,'Private audio capture exists')
  audio.append({'sample_frames':p.stat().st_size//8,'sha256':file_digest(p)})
 initial=[]
 for revision in [1,2]:
  rr=read_json(private/('control-%02d/run.json'%revision));need(rr['returncode']==3,'Earlier blocked control retained')
  oldfreeze=read_json(private/('frozen-%02d/freeze.json'%revision))
  need(rr['input_sha256']==rr['after_sha256']==oldfreeze['input_sha256'],'Earlier input manifests retained')
  need(all(file_digest(private/('frozen-%02d'%revision)/name)==h for name,h in oldfreeze['frozen_source_sha256'].items()),'Earlier frozen runtime retained')
  for name,h in oldfreeze['input_sha256'].items():
   current=Path(oldfreeze['paths'][name]);saved=private/('executed-sources-%02d'%revision)/current.name
   need(file_digest(current)==h or (saved.is_file() and file_digest(saved)==h),'Earlier source and input content retained')
  need(not (private/('candidate-%02d'%revision)/'launch-once.marker').exists(),'Earlier candidates not launched')
  initial.append({'revision':revision,'control_launches':1,'candidate_launches':0,'status':'blocked_before_scene'})
 return {'schema':'srw3-index-cache-independent-completed-pair-review-v1','verdict':'PASS_BOUNDED_HOST_PROTOTYPE; NATIVE_PERMANENT_INTEGRATION_NOT_IMPLEMENTED','reviewer_emulator_launches':0,'total_author_emulator_launches':4,'retained_prior_attempts':initial,'frozen_helper_sha256':EXPECTED_HELPER,'evidence_sha256':{'control_events':file_digest(control/'events.jsonl'),'candidate_events':file_digest(candidate/'events.jsonl')},'control':ta,'candidate':tb,'load_interval_reduction':{'guest_cycles':ta['load_guest_cycles']-tb['load_guest_cycles'],'vsyncs':ta['load_vsyncs']-tb['load_vsyncs'],'read_focused_guest_cycles':ta['read_focused_guest_cycles']-tb['read_focused_guest_cycles'],'read_focused_vsyncs':ta['read_focused_vsyncs']-tb['read_focused_vsyncs']},'downstream_final_frame_reduction':ta['final_frame']-tb['final_frame'],'same_frame_input_events_through_common_interval':True,'common_input_interval_end_frame':common_final,'reads_control':len(ar),'reads_candidate':len(br),'header_requests_removed':3,'sectors_removed':sum(e['sectors']for e in ar)-sum(e['sectors']for e in br),'remaining_cd_requests_equal':True,'decoded_outputs_equal':12,'decoded_output_bytes_compared':decoded_bytes,'async_hits':3,'sync_hits_observed':0,'one_load_pointer_leases_verified':3,'covered_foreign_arena_writes':0,'native_numeric_job_copies_match_source':True,'semantic_event_order_equal':True,'unit_placements_equal':25,'bgm_calls_and_checkpoint_state_equal':True,'gameplay_ram_equal_at_four_checkpoints':True,'ram_differences_all_retained':diff_rows,'checkpoint_state_field_differences':state_differences,'event_call_held_input_difference_explained_by_fixed_input_phase':True,'other_ram_differences_causally_resolved':False,'private_audio_captures':audio,'audio_sample_exact_or_subjective_equivalence_claimed':False,'limits':['One completed A/B pair after two preserved monitor-definition failures; no statistical speed estimate.','Host guards and copies consume no guest instructions; measured gain does not include native-helper overhead.','Frame-periodic inputs can absorb or amplify downstream arrival changes; loader interval is reported separately.','Difference bins describe address membership, not proof that all transient/unknown RAM differences are harmless.','Actual emulator interrupts, reset/save-load and whole-game lifetimes are not proven by host mocks or this bounded scene.']}


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--control',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 root=Path(__file__).resolve().parent.parent;out=a.output.resolve();need(out.is_relative_to(root/'public') or out.is_relative_to(root/'private'),'Owned output only');need(not out.exists(),'Fresh output only')
 result=compare(a.control.resolve(),a.candidate.resolve());out.write_text(json.dumps(result,indent=2)+'\n');print('PASS: independent bounded pair audit; no emulator launched by reviewer')

if __name__=='__main__':main()
