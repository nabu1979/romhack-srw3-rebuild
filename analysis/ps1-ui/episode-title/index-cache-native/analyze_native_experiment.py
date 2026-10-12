# SPDX-License-Identifier: MIT
"""Validate and compare one completed native media pair; no emulator launches.

Full traces, RAM, decoded bytes, sector buffers, audio and screenshots stay private.
Public summaries contain counts, bounded equivalence checks, measurements and hashes.
"""
import argparse,importlib.util,json,struct,sys
from pathlib import Path
from prepare_native_experiment import HERE,ROOT,PRIVATE,ARENA,ARENA_BYTES,HELPER,TAIL,TABLE,BIAS,digest,sha,need

def read_rows(path):return [json.loads(x)for x in Path(path).read_text().splitlines()]
def one(rows,kind):
 found=[r for r in rows if r['kind']==kind];need(len(found)==1,'Exactly one '+kind);return found[0]
def proj(rows,kind,fields):return [tuple(x[k]for k in fields)for x in rows if x['kind']==kind]
def word(ram,address):return struct.unpack_from('<I',ram,address&0x1fffff)[0]
def load_module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def baseline_contract(rows,reference):
 source=ROOT/'episode-title/fade-control/public/check_runtime.py';sys.path.insert(0,str(source.parent));module=load_module(source,'accepted_native_display_contract')
 module.check_events(rows,reference);complete=one(rows,'complete')
 need(complete['fade_word_write_operations']==44 and complete['fade_changed_byte_operations']==80 and complete['injected_write_bytes']==6,'Equal accepted geometry/fade patches')
 return True

def validate_run(directory,candidate):
 directory=Path(directory);manifest=json.loads((directory/'run.json').read_text());rows=read_rows(directory/'events.jsonl')
 need(manifest['schema']=='srw3-native-index-run-v1'and manifest['mode']==('candidate'if candidate else'control')and manifest['revision']in (1,2,3,4,5,6,7),'Native run identity/revision')
 revision=manifest['revision']
 need(manifest['returncode']==0 and not manifest['timed_out']and manifest['emulator_launch_count']==1 and not manifest['launch_error'],'One successful natural cold boot')
 need(manifest['inputs_unchanged']and manifest['source_freeze_unchanged']and all(manifest['card_copies_unchanged'].values()),'Frozen media/source/cards unchanged')
 need(manifest['pc_or_gpr_writes']==manifest['host_cache_code_or_data_writes']==0 and not manifest['snapshot_restore'],'No host native cache/register injection or snapshot')
 need(not any(x['kind']=='observer_error'for x in rows),'No observer failure')
 summary=one(rows,'cache_summary');start=one(rows,'cache_window_start');end=one(rows,'cache_window_end');armed=one(rows,'observer_armed');complete=one(rows,'complete')
 need(summary['candidate']==candidate and summary['window_ended']and summary['filled']==1,'One completed cache window/fill opportunity')
 need(summary['host_word_writes']==summary['global_table_writes']==0,'Zero cache host stores/global table stores')
 need(summary['mdec_epochs']==2 and summary['mdec_epoch_uploads']==summary['mdec_epoch_completions']==2 and summary['mdec_table_uploads']==summary['mdec_table_completions']==4,'Exactly two original MDEC reset transactions')
 need(not summary['mdec_pending_at_cleanup']and not summary['mdec_armed_at_cleanup'],'No pending MDEC table transaction')
 need(summary['successful_cache_jobs']==summary['attempts']==(3 if candidate else 0)and summary['pair_reads']==(24 if candidate else 0),'Three native jobs /24 original pair-byte reads or original control')
 need(summary['bios_system_reads']==summary['bios_header_reads']==summary['bios_payload_reads']==1 and summary['selected_tail_streams']==int(candidate),'Exact natural SYSTEM and BOOT read contracts')
 sys=one(rows,'cache_bios_system_verified');header=one(rows,'cache_bios_boot_header_verified');payload=one(rows,'cache_bios_boot_payload_verified')
 need(sys['lba']==(232455 if candidate else 230643)and sys['bytes']==61 and header['lba']==230042,'SYSTEM relocation and original BOOT extent')
 need(payload['lba']==230043 and payload['sectors']==(601 if candidate else 600)and payload['destination']==0x80010000,'Media-loader candidate added sector / original control extent')
 need(sys['seq']<header['seq']<payload['seq']<one(rows,'native_exe_verified')['seq'],'SYSTEM/header/text cold-loader order')
 heap=one(rows,'cache_heap_arguments');need(heap['base']==(ARENA+2048 if candidate else ARENA)and heap['size']==(0x99e90 if candidate else 0x9a690)and heap['base']+heap['size']==0x801f8004,'Actual bounded native/original heap')
 final=(directory/'final.ram').read_bytes();need(len(final)==0x200000,'Final whole RAM size');need(word(final,TABLE)==0xffffffff and word(final,0x800542c8)==(0x2484e170 if candidate else 0x2484d970),'Native/original heap instruction and unchanged global table')
 metrics=summary['helper_metrics'];markers=summary['bootstrap_markers'];overhead={}
 bios_reads=[x for x in rows if x['kind']=='cache_bios_epc_read_observed'];bios_admitted=[x for x in rows if x['kind']=='cache_bios_epc_read_admitted']
 if revision>=6:
  need(len(bios_reads)==len(bios_admitted)and(candidate or not bios_reads),'Every observed BIOS EPC read admitted only for candidate helper')
  irq_entries=[x for x in rows if x['kind']=='cache_helper_bios_irq_entry'];resume_loads=[x for x in rows if x['kind']=='cache_helper_bios_resume_load'];k0_updates=[x for x in rows if x['kind']=='cache_helper_bios_k0_update']
  need(len(irq_entries)==len(bios_reads)==len(resume_loads)==len(k0_updates),'Every helper BIOS exception has one complete fixed return path')
  for entry,read,load,update in zip(irq_entries,bios_reads,resume_loads,k0_updates):
   need(entry['seq']<read['seq']<load['seq']<update['seq']and entry['epc']==read['cp0_epc']==load['epc']==load['resume_pc']==update['resume_pc'],'Individually matched IRQ EPC/resume/k0 stages')
   need(entry['cause']==read['cp0_cause']and entry['active_helper']==bool(read['active_helpers'])and update['updated_active_helpers']==len(read['active_helpers']),'Exact active-helper BIOS k0 accounting')
   if revision>=7:
    known_paths={'normal':(0x2900,0x2988),'card_fast':(0x35d8,0x35e0)};path=load.get('return_path')
    need(path in known_paths and update.get('return_path')==path and(load['cpu_pc'],update['cpu_pc'])==known_paths[path],'Only exact normal or known card fast return path')
  need(sum(x['updated_active_helpers']for x in k0_updates)==sum(m['bios_k0_updates']for m in metrics.values()),'BIOS-owned k0 changes reconstruct from helper metrics')
  for read,admitted in zip(bios_reads,bios_admitted):
   need(read['seq']+1==admitted['seq']and read['reader_pc']==0x2708 and read['reader_word']==0x8c620000 and read['width']==admitted['width']==4,'Exact pinned BIOS reader instruction and word width')
   need(read['address']==read['live_v1']==read['cp0_epc']and read['address']%4==0 and read['cp0_cause']&0x7c==0,'Observed IRQ EPC equality and alignment')
 if candidate:
  need(summary['helper_intact']and summary['tail_guard_intact']and summary['bootstrap_copy_word_stores']==480,'Complete copied helper/padding and64B tail')
  build=json.loads((directory.parent/('frozen-%02d/native-build.json'%revision)).read_text());helper=build['helper'];raw=(directory/'native-helper-copied.bin').read_bytes()
  need(len(raw)==helper['bytes']and sha(raw)==helper['sha256']and raw==(directory/'native-helper-after-bss.bin').read_bytes(),'Media helper hash after copy and after BSS')
  need(raw==final[HELPER&0x1fffff:(HELPER&0x1fffff)+helper['bytes']],'Final helper code unchanged')
  for read in bios_reads:
   off=read['address']-HELPER;need(0<=off and off+4<=len(raw)and read['instruction_word']==struct.unpack_from('<I',raw,off)[0],'BIOS EPC reader remains inside exact helper instruction bytes')
  need(not any(final[(HELPER&0x1fffff)+helper['bytes']:TAIL&0x1fffff]),'Native unused helper padding remains zero')
  need(not any(final[TAIL&0x1fffff:(TAIL&0x1fffff)+64]),'Final tail64 remains zero')
  need(word(final,ARENA)==0x43495831 and word(final,ARENA+4)==2 and word(final,ARENA+24)==0 and word(final,ARENA+60)==0x5ac3a53c,'Final one-shot ended and invalid native state')
  need([x['index']for x in rows if x['kind']=='cache_local_pointer_selected']==[179,180,181],'Exactly three ordered native local pointers')
  need(all(x['wrapper']=='async'and x['global_table']==0xffffffff for x in rows if x['kind']=='cache_local_pointer_selected'),'Observed hits are async only; global table untouched')
  need(metrics['init']['calls']==1 and metrics['fill']['calls']>=1 and metrics['scope']['calls']>0,'Measured native initialization/fill/scope')
  for f in build['observer']['functions']:need(metrics[f['name']]['maximum_stack_bytes']<=f['max_stack_bytes'],'Observed helper stack bound')
  need(markers['bootstrap_entry']<=markers['copy_begin']<=markers['copy_end']==markers['flush_call']<markers['flush_stub']<markers['flush_return']<=markers['original_entry']<markers['init_entry']<=markers['init_return'],'Native copy/flush/original/init order')
  overhead={'bootstrap_to_original_entry_guest_cycles':markers['original_entry']-markers['bootstrap_entry'],'copy_guest_cycles':markers['copy_end']-markers['copy_begin'],'flush_guest_cycles':markers['flush_return']-markers['flush_call'],'post_heap_init_guest_cycles':markers['init_return']-markers['init_entry'],'helper_calls':{name:{k:value.get(k,0)for k in ['calls','guest_cycles','maximum_guest_cycles','maximum_stack_bytes','bios_k0_updates']}for name,value in metrics.items()},'helper_instruction_fetches':summary['helper_instruction_fetches'],'helper_bytes':helper['bytes'],'copy_bytes':helper['copy_bytes'],'bootstrap_bytes':summary['bootstrap_bytes']}
  if revision>=6:overhead['register_contract']='Declared native outputs permitted; remaining GPR/SP/HI/LO checked, with k0 changes restricted to individually observed pinned BIOS resume paths. No-IRQ k0 remains unchanged.'
 else:
  need(summary['control_region_is_original_heap']and not summary['helper_intact']and summary['helper_instruction_fetches']==summary['helper_reads']==summary['helper_writes']==summary['bootstrap_copy_word_stores']==0,'Control original heap/code; no cache/helper execution')
  need(all(v['calls']==0 for v in metrics.values()),'No native helper calls in control')
 reads=[x for x in rows if x['kind']=='cache_cd_read'];headers=[x for x in reads if x['lba']==212756 and x['sectors']==1 and x['return_pc']in [0x800589b0,0x8005a504]]
 need(len(headers)==(1 if candidate else 4)and sum(x['return_pc']==0x8005a504 for x in headers)==(0 if candidate else 3),'Header4to1 path')
 focus=[x for x in rows if x['kind']=='main_vm_fetch'and x['fetch_pc']==0x80010c46];need(len(focus)==1,'One black-focus boundary');focus=focus[0]
 need(armed['cycles']<start['cycles']<focus['cycles']<end['cycles']<complete['cycles'],'Ordered measured stages')
 before_focus=[x for x in reads if x['seq']<focus['seq']]
 cdDma=[x for x in rows if x['kind']=='cache_cd_dma'];need(len(cdDma)==summary['cd_dma_starts'],'All observed CD DMA starts reconstruct')
 if revision>=4:
  exactDma=[x for x in cdDma if x['actual_byte_count_verified']];unverifiedDma=[x for x in cdDma if not x['actual_byte_count_verified']]
  need(sum(x['requested_byte_upper_bound']for x in cdDma)==summary['cd_dma_requested_byte_upper_bound'],'Requested CD DMA upper bounds reconstruct')
  need(sum(x['bytes']for x in exactDma)==summary['cd_dma_verified_exact_bytes'],'Verified BIOS/target bytes reconstruct')
  need(len(unverifiedDma)==summary['cd_dma_unverified_starts']and sum(x['requested_byte_upper_bound']for x in unverifiedDma)==summary['cd_dma_unverified_requested_byte_upper_bound'],'Unverified non-target DMA upper bounds remain separate')
  need(all(x.get('bytes')is None and x.get('inferred_stream_lba')is None for x in unverifiedDma)and not summary['non_target_stream_progression_verified'],'No non-target actual-byte or sector-progression claim')
 else:
  exactDma=cdDma;unverifiedDma=[];need(sum(x['bytes']for x in cdDma)==summary['cd_dma_bytes'],'Historical exact DMA accounting')
 if revision>=3:
  payloadDma=[x for x in exactDma if x['transfer_kind']in ['firmware_payload','bios_payload','sdk_payload']];prefixDma=[x for x in exactDma if x['transfer_kind']=='sdk_prefix']
  if revision==3:need(summary['firmware_payload_sectors']==2,'Historical exact firmware pair')
  need(len(payloadDma)+len(prefixDma)==len(exactDma)and all(x['bytes']==2048 for x in payloadDma)and all(x['bytes']==12 for x in prefixDma),'Verified BIOS / target SDK prefix+payload classes')
  need(len(payloadDma)==summary['cd_payload_sectors']and len(payloadDma)*2048==summary['cd_payload_bytes'],'Verified payload-only sector accounting')
  need(len(prefixDma)==summary['sdk_prefix_starts']and len(prefixDma)*12==summary['sdk_prefix_bytes'],'Verified prefix bytes accounted separately')
  need(len(prefixDma)==len([x for x in payloadDma if x['transfer_kind']=='sdk_payload'])==len([x for x in rows if x['kind']=='cache_sdk_prefix_verified']),'One verified prefix per target SDK payload')
  if revision>=4:need(len([x for x in payloadDma if x['transfer_kind']=='sdk_payload'])==sum(x['sectors']for x in reads),'Exact target-window SDK sectors')
 else:payloadDma=cdDma;prefixDma=[]
 tail=[x for x in exactDma if 232455<=x['inferred_stream_lba']<232605]
 need(len(tail)==int(candidate)and all(x['inferred_stream_lba']==232455 and x['phase']=='boot_media'for x in tail),'One authorized BIOS tail-sector transfer within verified observations')
 return manifest,rows,summary,{'cold_boot_to_stop_guest_cycles':complete['cycles']-armed['cycles'],'cold_boot_to_stop_vsyncs':complete['frame']-armed['frame'],
  'bios_epc_instruction_reads':len(bios_reads),'bios_epc_reads_with_active_helper':sum(bool(x['active_helpers'])for x in bios_reads),'bios_epc_reads_at_unobserved_helper_entry':sum(bool(x.get('matches_helper_entry'))and not x['matching_entry_callback_active']for x in bios_reads),
  'bios_return_path_counts':{path:sum(x.get('return_path')==path for x in rows if x['kind']=='cache_helper_bios_k0_update')for path in ['normal','card_fast']},
  'cd_reads':len(reads),'sectors':sum(x['sectors']for x in reads),'effect_headers':len(headers),'window_guest_cycles':end['cycles']-start['cycles'],'window_vsyncs':end['frame']-start['frame'],
  'black_focus_guest_cycles':focus['cycles']-start['cycles'],'black_focus_vsyncs':focus['frame']-start['frame'],'black_focus_read_calls':len(before_focus),'black_focus_read_sectors':sum(x['sectors']for x in before_focus),
  'post_focus_sound_wait_guest_cycles':end['cycles']-focus['cycles'],'post_focus_sound_wait_vsyncs':end['frame']-focus['frame'],'observed_cd_dma_starts':summary['cd_dma_starts'],'requested_cd_dma_byte_upper_bound':sum(x.get('requested_byte_upper_bound',x.get('bytes',0))for x in cdDma),'verified_bios_and_target_payload_sectors':len(payloadDma),'verified_bios_and_target_exact_bytes':sum(x['bytes']for x in exactDma),'target_prefix_bytes':sum(x['bytes']for x in prefixDma),'unverified_non_target_dma_starts':len(unverifiedDma),'non_target_stream_progression_verified':not bool(unverifiedDma)if revision<4 else False,'cd_dma_by_phase':summary['dma_phases'],'cd_commands':summary['cd_commands'],'cd_commands_by_phase':summary['cd_command_phases'],'native_overhead':overhead}

def classify_ram(x,y,rows,patches):
 native_stack=[]
 for summary in [e for e in rows if e['kind']=='cache_summary'and e['candidate']]:
  for metric in summary['helper_metrics'].values():
   for r in metric.get('observed_stack_ranges',{}).values():native_stack.append((r['first']&0x1fffff,r['last_exclusive']&0x1fffff))
 spans={
  'native_media_hook_words':[(int(a)&0x1fffff,(int(a)&0x1fffff)+4)for a in patches],
  'native_metadata64':[(ARENA&0x1fffff,(ARENA&0x1fffff)+64)],
  'native_code_and_padding1920':[(HELPER&0x1fffff,TAIL&0x1fffff)],
  'native_tail_guard64':[(TAIL&0x1fffff,(TAIL&0x1fffff)+64)],
  'checked_gameplay_region':[(0x19a218,0x19c000)],
  'observed_cd_destinations':[(e['destination']&0x1fffff,(e['destination']&0x1fffff)+e['sectors']*2048)for e in rows if e['kind']in ['cache_cd_read','cache_outside_window_cd_read']],
  'observed_decoder_outputs':[(e['destination']&0x1fffff,(e['destination']&0x1fffff)+e['output_bytes'])for e in rows if e['kind']=='cache_decode_complete'],
  'observed_native_extra_stack_frames':native_stack,
  'prior_observed_main_stack_extent_unproven_boundary':[(0x1f7f28,0x200000)],
  'registered_heap_remainder_owner_unclassified':[(0x15e174,0x1f8004)],
 }
 counts={k:0 for k in spans};counts['other_unclassified']=0;runs=[];start=None;last=-2
 for i,(a,b)in enumerate(zip(x,y)):
  if a==b:continue
  key=next((name for name,ranges in spans.items()if any(lo<=i<hi for lo,hi in ranges)),'other_unclassified');counts[key]+=1
  if i!=last+1:
   if start is not None:runs.append([start,last+1])
   start=i
  last=i
 if start is not None:runs.append([start,last+1])
 need(sum(counts.values())==sum(a!=b for a,b in zip(x,y)),'All RAM differences retained')
 return {'counts':counts,'contiguous_difference_ranges':runs,'difference_ranges_are_physical_offsets':True}

def analyze(control,candidate,reference,details_output=None):
 control=Path(control);candidate=Path(candidate);reference=Path(reference)
 ma,a,sa,pa=validate_run(control,False);mb,b,sb,pb=validate_run(candidate,True)
 baseline_contract(a,read_rows(reference/'events.jsonl'));baseline_contract(b,a)
 need(ma['revision']==mb['revision']and ma['input_sha256']==mb['input_sha256']and ma['frozen_source_sha256']==mb['frozen_source_sha256'],'One frozen pair includes both distinct media, identical environment/display sources')
 need((control/'config.lua').read_text().replace('native_cache_candidate=false','native_cache_candidate=true',1)==(candidate/'config.lua').read_text(),'Only observation flag differs in display/input configuration')
 need((control/'bios-loaded-system.cnf').read_bytes()==(candidate/'bios-loaded-system.cnf').read_bytes(),'Exactly unchanged SYSTEM.CNF text after relocation')
 def payloads(rows):return [tuple(x[k]for k in ['return_pc','sectors','destination','mode','lba','sector_offset'])for x in rows if x['kind']=='cache_cd_read'and not(x['lba']==212756 and x['sectors']==1 and x['return_pc']==0x8005a504)]
 need(payloads(a)==payloads(b),'All non-removed load-window payload requests/ranges/order')
 outside=lambda rs:[tuple(e[k]for k in ['return_pc','sectors','destination','mode','lba','sector_offset'])for e in rs if e['kind']=='cache_outside_window_cd_read']
 need(outside(a)==outside(b),'All SDK requests outside cache window unchanged')
 need(pa['cd_reads']-pb['cd_reads']==pa['sectors']-pb['sectors']==3,'Exactly three header requests/sectors removed')
 ad=sorted(control.glob('decode-*.bin'));bd=sorted(candidate.glob('decode-*.bin'))
 need(len(ad)==len(bd)==12 and sum(p.stat().st_size for p in ad)==sum(p.stat().st_size for p in bd)==277353,'Exactly12 decodes and277353 bytes')
 need(all(x.read_bytes()==y.read_bytes()for x,y in zip(ad,bd)),'Every captured decoded byte identical')
 need(proj(a,'cache_decode_complete',['source','destination','input_bytes','output_bytes'])==proj(b,'cache_decode_complete',['source','destination','input_bytes','output_bytes']),'Decoder arguments and lengths unchanged')
 jobs=[x for x in b if x['kind']=='cache_async_job_values'and x['mode']==17 and x['index']in [179,180,181]]
 need([(x['index'],x['offset'],x['size'])for x in jobs]==[(179,2263351,24587),(180,2287938,15178),(181,2303116,3909)]and all(x['used_cache']for x in jobs),'Native jobs equal source resolved offsets/sizes')
 for kind,fields in [('main_vm_fetch',['fetch_pc','opcode']),('title_job_node',['job_pc','object','object_script','opcode','argument']),('sound_enqueue',['command','a1','ra']),('generated_placement',['ordinal','slot','address','before','value']),('existing_placement',['ordinal','slot','address','before','value'])]:need(proj(a,kind,fields)==proj(b,kind,fields),'Semantic order/identity '+kind)
 for kind in ['bgm_sequence_play','bgm_sequence_volume']:
  project=lambda rs:[tuple(x['gpr'][k]for k in ['a0','a1','a2'])for x in rs if x['kind']==kind]
  need(project(a)==project(b),'BGM dispatch '+kind)
 need(len([e for e in a if e['kind']in ['generated_placement','existing_placement']])==25,'Exactly25 unit placements')
 common=min(one(a,'complete')['frame'],one(b,'complete')['frame']);need(proj([x for x in a if x['frame']<=common],'controller',['button','down','frame'])==proj([x for x in b if x['frame']<=common],'controller',['button','down','frame']),'Equal scheduled input through common interval')
 build=json.loads((candidate.parent/('frozen-%02d/native-build.json'%mb['revision'])).read_text());patches=build['patch_words'];ram=[];ram_details=[];gameplay=[];state_diffs=[]
 fades=[(0x800d99b8,0x10400004),(0x800d99d8,0x34822000),(0x800d99e0,0x24020100),(0x800d9c28,0x90430001),(0x800d9c58,0x2403fffe)]
 for stem in ['background-entry','before-title','title-return','event-call','event-return','loop-setup','final']:
  x=(control/(stem+'.ram')).read_bytes();y=(candidate/(stem+'.ram')).read_bytes();need(len(x)==len(y)==0x200000,'Whole RAM checkpoint size')
  need(word(x,TABLE)==word(y,TABLE)==0xffffffff,'Global table unchanged at semantic boundary')
  for addr,w in fades:need(word(x,addr)==word(y,addr)==w,'Equal restored display instructions')
  need(word(x,0x800542c8)==0x2484d970 and word(y,0x800542c8)==0x2484e170,'Original control and native reserved heap remain distinct')
  for addr,w in patches.items():need(word(y,int(addr))==w,'Native media hook word remains unchanged')
  classification=classify_ram(x,y,a+b,patches);ram_details.append({'boundary':stem,**classification});ram.append({'boundary':stem,'different_bytes':sum(classification['counts'].values()),'control_sha256':sha(x),'candidate_sha256':sha(y),'category_counts':classification['counts']})
  ja=json.loads((control/(stem+'.json')).read_text());jb=json.loads((candidate/(stem+'.json')).read_text());need(ja['state']['bgm']==jb['state']['bgm'],'BGM state equal at semantic boundary')
  state_diffs.append({'boundary':stem,'different_field_names':[k for k in sorted(set(ja['state'])|set(jb['state']))if ja['state'].get(k)!=jb['state'].get(k)]})
  if stem in ['event-call','event-return','loop-setup','final']:
   need(x[0x19a218:0x19c000]==y[0x19a218:0x19c000],'Gameplay semantic RAM');gameplay.append(sha(x[0x19a218:0x19c000]))
 for name in ['sprite-definitions-before.bin','sprite-definitions-after.bin']:need((control/name).read_bytes()==(candidate/name).read_bytes(),'Equal display geometry '+name)
 audio=[];screens=[]
 for directory in [control,candidate]:
  raw=(directory/'game-audio.f32le').read_bytes();need(raw and len(raw)%8==0 and any(raw),'Aligned nonzero stereo audio');audio.append({'bytes':len(raw),'sha256':sha(raw),'pcm_frames':len(raw)//8})
  captures=sorted(directory.glob('continuous-*.pixels'));need(captures,'Captured continuous rendered screens');total=0
  for p in captures:
   meta=json.loads(p.with_suffix('.json').read_text());need(meta['bpp']==0 and p.stat().st_size==meta['width']*meta['height']*2,'Complete16-bit rendered screen');total+=p.stat().st_size
  screens.append({'capture_count':len(captures),'pixel_bytes':total})
 difference={k:pa[k]-pb[k]for k in ['cold_boot_to_stop_guest_cycles','cold_boot_to_stop_vsyncs','window_guest_cycles','window_vsyncs','black_focus_guest_cycles','black_focus_vsyncs','post_focus_sound_wait_guest_cycles','post_focus_sound_wait_vsyncs','cd_reads','sectors']}
 details={'schema':'srw3-native-index-private-ram-differences-v1','boundaries':ram_details,'candidate_helper_stack_provenance':sb['helper_metrics']}
 details_bytes=(json.dumps(details,indent=2)+'\n').encode();details_output=Path(details_output)if details_output else candidate/'native-ram-difference-details.json'
 need(details_output.resolve().is_relative_to(PRIVATE.resolve()),'Concrete RAM ranges stay inside private output')
 if details_output.exists():need(details_output.read_bytes()==details_bytes,'Existing private difference report must be identical')
 else:
  with details_output.open('xb')as f:f.write(details_bytes)
 return {'schema':'srw3-native-index-ab-comparison-v1','verdict':'PASS bounded native media A/B observation','control':pa,'candidate':pb,'control_minus_candidate':difference,'observed_end_to_end_guest_cycle_reduction':difference['cold_boot_to_stop_guest_cycles']>0,
  'safety':{'host_cache_code_or_data_writes':0,'global_table_writes':0,'native_owner_bytes':2048,'helper_execution_and_access_whitelist_pass':True,'media_helper_copy_hash_flush_bss_preservation_pass':True,'actual_heap_arguments_pass':True,'tail64_unchanged':True,'exact_two_mdec_epochs_each':True,'source_media_and_cards_unchanged':True,'original_control_region_is_unmodified_heap':True,'no_global_pointer_lease':True},
  'media_observation':{'system_cnf_text_unchanged':True,'authorized_bios_tail_sector':232455,'candidate_boot_added_sector':230643,'no_unknown_tail_in_observed_sdk_requests_or_setloc_starts':True,'non_target_xa_and_stream_continuation_verified':False,'exact_sector_accounting_scope':'Verified BIOS requests and target load-window SDK requests only','speculative_physical_read_ahead_is_not_counted_as_guest_data':True},
  'equivalence':{'load_window_nonremoved_payload_ranges_equal':True,'outside_window_sdk_requests_equal':True,'decode_count':12,'decode_bytes':277353,'decode_bytes_equal':True,'vm_sound_bgm_unit_order_equal':True,'unit_placements':25,'semantic_gameplay_bytes_per_checkpoint':0x19c000-0x19a218,'semantic_gameplay_checkpoints':len(gameplay),'gameplay_sha256':gameplay,'bgm_state_equal_at_all_checkpoints':True,'full_ram_equal':False,'full_ram_differences':ram,'private_difference_detail_sha256':sha(details_bytes),'classification_is_not_a_mask_or_safety_exemption':True},
  'audio':{'format':'44100Hz f32le stereo','captures':audio,'sample_exact_equivalence_claimed':False,'subjective_listening_claimed':False},'observation':{'same_display_and_input_configuration':True,'same_frame_inputs_through_common_interval':True,'private_vram_capture_summary':screens,'semantic_state_field_differences':state_diffs},
  'source_sha256':ma['frozen_source_sha256'],'trace_sha256':{'control':digest(control/'events.jsonl'),'candidate':digest(candidate/'events.jsonl')},
  'limits':['Guest cycles include native bootstrap, copy, FlushCache, init, guard, fill and invalidation; helper call metrics are inclusive counters, not a substitute for end-to-end difference.','Scheduled frame inputs can change arrival timing, so loader, black-focus, sound-wait and cold-boot totals remain separate.','Non-target XA/stream sector continuation and clamped actual DMA byte counts are unverified; requested DMA sizes are owner-check upper bounds, not measured byte savings.','No all-game/reset/reload/save-state/retail-BIOS/real-hardware guarantee.','Whole RAM differences are retained and classified, including unclassified heap/other owners; semantic equality is separately bounded.','Rendered captures and nonzero audio prove capture presence, not subjective audio/visual equivalence.']}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--control',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();need(not a.output.exists(),'Fresh report required');r=analyze(a.control,a.candidate,a.reference);a.output.write_text(json.dumps(r,indent=2)+'\n');print(r['verdict'])
