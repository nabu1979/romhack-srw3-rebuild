# SPDX-License-Identifier: MIT
"""Aggregate a completed frozen pair; never launches or edits the emulator/game.

Detailed traces, decoded bytes, audio and RAM remain private. Reports contain
counts, semantic equality, stage totals and hashes only.
"""
import argparse,hashlib,importlib.util,json,struct,sys
from pathlib import Path
from cache_contract import need,sha,ARENA,ARENA_BYTES,TABLE,BIAS
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def read_rows(path):return [json.loads(x)for x in path.read_text().splitlines()]
def one(rows,kind):
 values=[x for x in rows if x['kind']==kind];need(len(values)==1,'Exactly one '+kind);return values[0]
def proj(rows,kind,fields):return [tuple(x[f]for f in fields)for x in rows if x['kind']==kind]
def load_module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def baseline_contract(rows,reference):
 source=ROOT/'episode-title/fade-control/public/check_runtime.py'
 sys.path.insert(0,str(source.parent))
 module=load_module(source,'accepted_cache_display_contract')
 module.check_events(rows,reference)
 complete=one(rows,'complete')
 need(complete['fade_word_write_operations']==44 and complete['fade_changed_byte_operations']==80,'Same accepted fade writes')
 need(complete['injected_write_bytes']==6,'Same six geometry writes')
 return True

def validate_run(directory,candidate):
 manifest=json.loads((directory/'run.json').read_text());rows=read_rows(directory/'events.jsonl')
 need(manifest['returncode']==0 and not manifest['timed_out'],'Successful full run')
 need(manifest['inputs_unchanged']and manifest['source_freeze_unchanged']and all(manifest['card_copies_unchanged'].values()),'Inputs/cards frozen')
 need(manifest['pc_or_gpr_writes']==0 and not manifest['snapshot_restore'],'Natural CPU execution')
 need(not any(x['kind']=='observer_error'for x in rows),'No observer error')
 summary=one(rows,'cache_summary');start=one(rows,'cache_window_start');end=one(rows,'cache_window_end')
 need(summary['candidate']==candidate and summary['window_ended']and summary['filled']==1,'Cache run scope/fill')
 need(summary['arena_guest_writes']==0 and summary['arena_intact_before_cleanup'],'No covered foreign arena write')
 need(all(summary[k]for k in ['startup_restored','pointer_restored','arena_restored']),'All disclosed RAM restorations')
 need(not summary['restoration_failures'],'No restoration error')
 need(summary['mdec_table_uploads']==summary['mdec_table_completions']==summary['mdec_epochs']*2 and summary['mdec_epoch_uploads']==summary['mdec_epoch_completions']==2,'Complete bounded MDEC table epochs')
 need(not summary['mdec_pending_at_cleanup']and not summary['mdec_armed_at_cleanup'],'No pending MDEC transfer')
 need(summary['successful_cache_jobs']==(3 if candidate else 0),'Expected successful hits')
 need(summary['attempts']==(3 if candidate else 0),'No hidden retry attempts')
 need(summary['arena_guest_reads']==(24 if candidate else 0),'Eight original byte reads per admitted pair')
 publishes=[x for x in rows if x['kind']=='cache_pointer_published'];restores=[x for x in rows if x['kind']=='cache_pointer_restored']
 need(len(publishes)==len(restores)==(3 if candidate else 0),'One publish/restore per hit')
 need(all(x['reason']=='post load'for x in restores),'Pointer visible for one original load only in observed run')
 need([x['index']for x in publishes]==([179,180,181]if candidate else []),'Target index order')
 final=(directory/'final.ram').read_bytes();need(len(final)==0x200000,'Final RAM length')
 word=lambda a:struct.unpack_from('<I',final,a&0x1fffff)[0]
 need(word(0x800542c8)==0x2484d970 and word(TABLE)==0xffffffff,'Final original instruction/table')
 reads=[x for x in rows if x['kind']=='cache_cd_read']
 headers=[x for x in reads if x['lba']==212756 and x['sectors']==1 and x['return_pc']in [0x800589b0,0x8005a504]]
 need(len(headers)==(1 if candidate else 4),'One original fill header plus expected misses')
 need(sum(x['return_pc']==0x8005a504 for x in headers)==(0 if candidate else 3),'Async header count')
 duration=end['cycles']-start['cycles'];vsync=end['frame']-start['frame'];need(duration>0 and vsync>0,'Positive load interval')
 focus=[x for x in rows if x['kind']=='main_vm_fetch'and x['fetch_pc']==0x80010c46]
 need(len(focus)==1,'Exactly one black-focus source boundary');focus=focus[0]
 focus_reads=[x for x in reads if x['seq']<focus['seq']]
 return manifest,rows,summary,{'cd_reads':len(reads),'sectors':sum(x['sectors']for x in reads),'effect_headers':len(headers),'window_guest_cycles':duration,'window_vsyncs':vsync,
  'black_focus_guest_cycles':focus['cycles']-start['cycles'],'black_focus_vsyncs':focus['frame']-start['frame'],
  'black_focus_read_calls':len(focus_reads),'black_focus_read_sectors':sum(x['sectors']for x in focus_reads),
  'post_focus_sound_wait_guest_cycles':end['cycles']-focus['cycles'],'post_focus_sound_wait_vsyncs':end['frame']-focus['frame']}

def classify_ram(x,y,rows):
 ranges={
  'reserved_cache_arena':[(0x15d974,0x15d9b4)],
  'checked_gameplay_region':[(0x19a218,0x19c000)],
  'observed_cd_destinations':[(e['destination']&0x1fffff,(e['destination']&0x1fffff)+e['sectors']*2048)for e in rows if e['kind']=='cache_cd_read'],
  'observed_decoder_outputs':[(e['destination']&0x1fffff,(e['destination']&0x1fffff)+e['output_bytes'])for e in rows if e['kind']=='cache_decode_complete'],
  'prior_observed_main_stack_extent':[(0x1f7f28,0x200000)],
  'registered_heap_remainder_owner_unclassified':[(0x15d9b4,0x1f8004)],
 }
 counts={k:0 for k in ranges};counts['other_unclassified']=0
 for i,(a,b)in enumerate(zip(x,y)):
  if a==b:continue
  key=next((k for k,spans in ranges.items()if any(lo<=i<hi for lo,hi in spans)),'other_unclassified')
  counts[key]+=1
 need(sum(counts.values())==sum(a!=b for a,b in zip(x,y)),'All RAM differences retained in classification')
 return counts

def analyze(control,candidate,reference):
 ma,a,sa,pa=validate_run(control,False);mb,b,sb,pb=validate_run(candidate,True)
 ref=read_rows(reference/'events.jsonl');baseline_contract(a,ref);baseline_contract(b,a)
 need(ma['input_sha256']==mb['input_sha256']and ma['frozen_source_sha256']==mb['frozen_source_sha256'],'Paired inputs/source identical')
 def payloads(rows):
  return [tuple(x[k]for k in ['return_pc','sectors','destination','mode','lba','sector_offset'])for x in rows if x['kind']=='cache_cd_read'and not(x['lba']==212756 and x['sectors']==1 and x['return_pc']==0x8005a504)]
 need(payloads(a)==payloads(b),'All non-removed read identities/order')
 ad=sorted(control.glob('decode-*.bin'));bd=sorted(candidate.glob('decode-*.bin'))
 need(len(ad)==len(bd)>0 and all(x.read_bytes()==y.read_bytes()for x,y in zip(ad,bd)),'All captured decode outputs identical')
 need(proj(a,'cache_decode_complete',['source','destination','input_bytes','output_bytes'])==proj(b,'cache_decode_complete',['source','destination','input_bytes','output_bytes']),'Decoder argument and length identities')
 # Async control resolves after the header; the candidate resolves in its wrapper.
 jobs=[x for x in b if x['kind']=='cache_async_job_values'and x['mode']==17 and x['index']in [179,180,181]]
 need([(x['index'],x['offset'],x['size'])for x in jobs]==[(179,2263351,24587),(180,2287938,15178),(181,2303116,3909)],'Candidate jobs equal independently resolved source indices')
 need(all(x['used_cache']for x in jobs),'Target jobs use admitted cache')
 need(proj(a,'main_vm_fetch',['fetch_pc','opcode'])==proj(b,'main_vm_fetch',['fetch_pc','opcode']),'Main VM fetch order')
 need(proj(a,'title_job_node',['job_pc','object','object_script','opcode','argument'])==proj(b,'title_job_node',['job_pc','object','object_script','opcode','argument']),'Title job nodes/order')
 for kind in ['bgm_sequence_play','bgm_sequence_volume']:
  project=lambda rs:[tuple(x['gpr'][k]for k in ['a0','a1','a2'])for x in rs if x['kind']==kind]
  need(project(a)==project(b),'BGM dispatch '+kind)
 need(proj(a,'sound_enqueue',['command','a1','ra'])==proj(b,'sound_enqueue',['command','a1','ra']),'Sound dispatch/order')
 for kind in ['generated_placement','existing_placement']:
  need(proj(a,kind,['ordinal','slot','address','before','value'])==proj(b,kind,['ordinal','slot','address','before','value']),'Unit placement '+kind)
 common=min(one(a,'complete')['frame'],one(b,'complete')['frame'])
 need(proj([x for x in a if x['frame']<=common],'controller',['button','down','frame'])==proj([x for x in b if x['frame']<=common],'controller',['button','down','frame']),'Same frame input events throughout common interval')
 need((control/'config.lua').read_text().replace('cache_candidate=false','cache_candidate=true',1)==(candidate/'config.lua').read_text(),'Only hit enable differs in configuration')
 gameplay=[];allram=[];bgm_equal=[];ram_classifications=[];state_differences=[]
 for stem in ['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']:
  x=(control/(stem+'.ram')).read_bytes();y=(candidate/(stem+'.ram')).read_bytes()
  need(len(x)==len(y)==0x200000,'RAM checkpoint size')
  allram.append(sum(i!=j for i,j in zip(x,y)))
  ram_classifications.append({'boundary':stem,'different_bytes':allram[-1],'classification':classify_ram(x,y,a+b)})
  for addr,word in [(0x800542c8,0x2484d970),(TABLE,0xffffffff),(0x800d99b8,0x10400004),(0x800d99d8,0x34822000),(0x800d99e0,0x24020100),(0x800d9c28,0x90430001),(0x800d9c58,0x2403fffe)]:
   need(struct.unpack_from('<I',x,addr&0x1fffff)[0]==struct.unpack_from('<I',y,addr&0x1fffff)[0]==word,'Boundary restoration word')
  ja=json.loads((control/(stem+'.json')).read_text());jb=json.loads((candidate/(stem+'.json')).read_text())
  bgm_equal.append(ja['state']['bgm']==jb['state']['bgm'])
  state_differences.append({'boundary':stem,'different_field_names':[k for k in sorted(set(ja['state'])|set(jb['state']))if ja['state'].get(k)!=jb['state'].get(k)]})
  if stem in ['event-call','event-return','loop-setup','final']:
   need(x[0x19a218:0x19c000]==y[0x19a218:0x19c000],'Gameplay RAM semantic checkpoint')
   gameplay.append(sha(x[0x19a218:0x19c000]))
 need(all(bgm_equal),'BGM state semantic checkpoints')
 need((control/'sprite-definitions-before.bin').read_bytes()==(candidate/'sprite-definitions-before.bin').read_bytes(),'Same original sprite definitions')
 need((control/'sprite-definitions-after.bin').read_bytes()==(candidate/'sprite-definitions-after.bin').read_bytes(),'Same modified sprite definitions')
 audio=[];screens=[]
 for directory in [control,candidate]:
  p=directory/'game-audio.f32le';raw=p.read_bytes();need(len(raw)>0 and len(raw)%8==0,'Audio PCM presence/alignment')
  need(any(raw),'Audio signal not all zero');audio.append({'bytes':len(raw),'sha256':sha(raw),'pcm_frames':len(raw)//8})
  captures=sorted(directory.glob('continuous-*.pixels'));need(len(captures)>0,'Actual VRAM screen captures exist')
  sizes=[]
  for p in captures:
   meta=json.loads(p.with_suffix('.json').read_text());need(meta['bpp']==0,'Observed 16-bit VRAM capture')
   need(p.stat().st_size==meta['width']*meta['height']*2,'Complete captured screen bytes');sizes.append(p.stat().st_size)
  screens.append({'capture_count':len(captures),'total_pixel_bytes':sum(sizes)})
 return {'schema':'srw3-cache-ab-comparison-v1','verdict':'PASS bounded host-script experiment; native implementation remains unbuilt',
  'control':pa,'candidate':pb,'load_interval_reduction':{'guest_cycles':pa['window_guest_cycles']-pb['window_guest_cycles'],'vsyncs':pa['window_vsyncs']-pb['window_vsyncs'],'black_focus_guest_cycles':pa['black_focus_guest_cycles']-pb['black_focus_guest_cycles'],'black_focus_vsyncs':pa['black_focus_vsyncs']-pb['black_focus_vsyncs'],'post_focus_sound_wait_guest_cycles':pa['post_focus_sound_wait_guest_cycles']-pb['post_focus_sound_wait_guest_cycles'],'post_focus_sound_wait_vsyncs':pa['post_focus_sound_wait_vsyncs']-pb['post_focus_sound_wait_vsyncs'],'read_requests':pa['cd_reads']-pb['cd_reads'],'sectors':pa['sectors']-pb['sectors']},
  'safety':{'covered_foreign_arena_writes':0,'all_three_restorations_verified':True,'control_arena_reads':sa['arena_guest_reads'],'candidate_arena_reads':sb['arena_guest_reads'],'mdec_table_epochs_equal':sa['mdec_epochs']==sb['mdec_epochs'],'control_mdec_epochs':sa['mdec_epochs'],'candidate_mdec_epochs':sb['mdec_epochs'],'pointer_leases':3,'native_guest_register_writes':0,'original_inputs_cards_unchanged':True},
  'equivalence':{'all_nonremoved_cd_reads_equal':True,'decode_output_count':len(ad),'decode_output_total_bytes':sum(x.stat().st_size for x in ad),'decode_outputs_equal':True,'original_vm_order_equal':True,'sound_and_bgm_dispatch_equal':True,'bgm_state_equal_at_all_semantic_checkpoints':True,'unit_placements_equal':25,'gameplay_ram_bytes_per_checkpoint':0x19c000-0x19a218,'gameplay_checkpoint_count':len(gameplay),'gameplay_hashes':gameplay,'restored_instruction_and_pointer_checkpoint_count':7,'full_ram_equal':not any(allram),'full_ram_different_bytes_min':min(allram),'full_ram_different_bytes_max':max(allram),'full_ram_difference_classifications':ram_classifications,'heap_metadata_layout_identified':False,'classification_is_not_a_mask_or_safety_exemption':True},
  'audio':{'captures':audio,'format':'44100Hz f32le stereo','subjective_listening_claimed':False,'sample_exact_equivalence_claimed':False},
  'observation':{'same_frame_input_events_through_common_interval':True,'only_cache_hit_enable_differs':True,'checkpoint_state_field_differences':state_differences,'private_vram_captures':screens},
  'runtime_accounting':{'control_host_word_writes':sa['host_word_writes'],'candidate_host_word_writes':sb['host_word_writes'],'control_fallback_counts':sa['fallback'],'candidate_fallback_counts':sb['fallback'],'control_dma_starts_by_channel':sa['dma_counts'],'candidate_dma_starts_by_channel':sb['dma_counts'],'control_checked_gpu_chain_nodes':sa['dma_chain_nodes'],'candidate_checked_gpu_chain_nodes':sb['dma_chain_nodes'],'maximum_gpu_chain_nodes_per_transfer':max(sa['dma_maximum_chain_nodes'],sb['dma_maximum_chain_nodes'])},
  'source_sha256':ma['frozen_source_sha256'],'trace_sha256':{'control':sha((control/'events.jsonl').read_bytes()),'candidate':sha((candidate/'events.jsonl').read_bytes())},
  'limits':['Host guard/copy bookkeeping costs zero guest instructions; this is not native helper timing.','Frame-periodic input can change downstream arrival times; the speed metric is the loader interval only.','No all-game DMA/ownership, save-load/reset/scene compatibility or real-hardware claim.','Full RAM/transient rendering state may differ with timing; gameplay regions and semantic events are separately checked.']}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--control',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 need(not a.output.exists(),'Fresh report');r=analyze(a.control,a.candidate,a.reference);a.output.write_text(json.dumps(r,indent=2)+'\n');print(r['verdict'])
