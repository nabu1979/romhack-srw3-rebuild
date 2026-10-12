#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Review the one native cold boot without starting or modifying the game."""
import argparse,json,struct
from pathlib import Path
from build_native import HERE,ROOT,digest,need,sha,load

def rows(d):return [json.loads(x)for x in(Path(d)/'events.jsonl').read_text().splitlines()]
def one(es,k,p=lambda e:True):
 r=[e for e in es if e['kind']==k and p(e)];need(len(r)==1,'Exactly one '+k);return r[0]
def fetch(es,p):return one(es,'selected_vm_fetch',lambda e:e['fetch_pc']==p)
def project_placements(es,kind):
 return [(e['ordinal'],e['slot'],e['address'],e['before'],e['value'],e['state']['vm_argument'])for e in es if e['kind']==kind and'gpr'in e]
def check_events(es,reference):
 need([e['seq']for e in es]==list(range(1,len(es)+1)),'Event sequence')
 need(all(a['frame']<=b['frame']for a,b in zip(es,es[1:])),'Frame order')
 need(not any(e['kind']=='observer_error'for e in es),'Observer error')
 final=one(es,'complete');need(final is es[-1]and final['reason']=='first map-loop setup plus one VSync','Terminal boundary')
 need(final['injected_write_bytes']==0 and final['native_exe_verified']and final['native_job_verified'],'No injection / natural load')
 one(es,'native_exe_verified');job=one(es,'title_job_handler');need(job['whole_job_bytes']==53889 and job['hold']==180,'Natural whole job')
 need(not any(e['kind']=='sound_enqueue'and e['command']==0x0d017001 for e in es),'No dedicated title voice command')
 need(one(es,'title_voice_return')['return_value']==0x6001,'Voice VM return');one(es,'title_voice_handler')
 idle=one(es,'title_audio_wait_pass')['state'];need([idle[k]for k in ['queue_count','cd_pending','cd_state']]==[0,0,2],'Shared audio idle')
 load_event=one(es,'title_hold_loaded');committed=one(es,'title_hold_load_committed');held=one(es,'title_hold_complete')
 need(load_event['delay_operand']==180 and load_event['counter_value']==committed['actual']==179,'180 immediate counter')
 dec=[e for e in es if e['kind']=='title_hold_decrement'];need(len(dec)==179,'179 subsequent countdown updates')
 need([e['ordinal']for e in dec]==list(range(1,180))and[e['before']for e in dec]==list(range(179,0,-1))and[e['after']for e in dec]==list(range(178,-1,-1)),'Countdown exact order')
 need(held['decrement_steps']==179 and held['object']==load_event['object'],'One root hold completion')
 nodes=[0x801c1818,0x801c1824,0x801c1826,0x801c1828,0x801c182a,0x801c182c,0x801c182e,0x801c1831,0x80010c8c];n=[fetch(es,p)for p in nodes];need([e['seq']for e in n]==sorted(e['seq']for e in n),'Title VM order')
 start=fetch(es,0x80010c87);ret=fetch(es,0x80010c8c);background=fetch(es,0x80010c77)
 need(background['state']['overlay_enable0']==background['state']['overlay_enable1']==0,'Pre-entry overlay gate')
 need(all(e['state']['map_flags']&1 and e['state']['overlay_enable0']==e['state']['overlay_enable1']==0 for e in es if start['seq']<=e['seq']<=ret['seq']),'Map remains visible in title')
 signals=[one(es,'signal_set',lambda e:e['signal_argument']==v)for v in [20,21,0]];need([e['seq']for e in signals]==sorted(e['seq']for e in signals),'Signal14/15/0 order')
 cleanup=one(es,'signal_set',lambda e:e['signal_argument']==4 and e['seq']>signals[1]['seq']);need(cleanup['seq']<signals[2]['seq'],'Cleanup4 before0')
 for kind,count in [('generated_placement',16),('existing_placement',9)]:
  pre=project_placements(es,kind);need(len(pre)==count and pre==project_placements(reference,kind),'Same placement identities '+kind)
  post=[e for e in es if e['kind']=='placement_committed'and e['placement_kind']==kind];need(len(post)==count and[e['ordinal']for e in post]==list(range(1,count+1)),'Committed placement count')
  need(all(e['actual']==e['value']==pre[i][4]and e['address']==pre[i][2]for i,e in enumerate(post)),'Committed placement values')
 call=fetch(es,0x80010cc8);er=fetch(es,0x80010ccd);loop=one(es,'first_map_loop_setup');entrance=one(es,'selected_vm_fetch',lambda e:e['fetch_pc']==0x8001710f and call['seq']<e['seq']<er['seq'])
 need(entrance['state']['vm_stack'].get('0')==0x80010ccd,'Event continuation')
 need(ret['seq']<call['seq']<entrance['seq']<er['seq']<loop['seq']<final['seq'],'Original event boundary order')
 need(loop['state']['vm_argument']==0x80010d03 and loop['state']['vm_opcode']==0x84 and final['frame']==loop['frame']+1,'Setup plus one VSync')
 inp=one(es,'post_setup_input_sample');need(inp['host_circle_override_cleared']and inp['pad_held']==0,'Host released and game latched held zero')
 need(final['state']['vm_depth']==0,'VM stack returned')
 # Compare the same title/map interval, excluding unrelated earlier cold-boot audio.
 ref_bg=fetch(reference,0x80010c77)
 sound=lambda e,lo:[x['command']for x in e if x['seq']>=lo and x['kind']=='sound_enqueue']
 need(sound(es,background['seq'])==sound(reference,ref_bg['seq']),'Same non-title sound commands after map boundary')
 for k in ['bgm_sequence_play','bgm_sequence_volume']:need(any(e['kind']==k and e['seq']>ret['seq']for e in es),'Post-title BGM '+k)
 need(final['atlas_loads']>=2 and any(e['kind']=='native_ui_map_verified'and e.get('template')==4 for e in es)and any(e['kind']=='native_ui_map_verified'and e.get('template')==5 for e in es),'Native F-style frame asset paths')
 return {'title_start':start['frame'],'title_return':ret['frame'],'hold_loaded':load_event['frame'],'hold_complete':held['frame'],'hold_elapsed_vsyncs':held['elapsed_vsyncs'],'hold_subsequent_decrements':len(dec),'signals':{str(e['signal_argument']):e['frame']for e in signals},'cleanup4':cleanup['frame'],'event_call':call['frame'],'event_return':er['frame'],'loop_setup':loop['frame'],'complete':final['frame'],'post_setup_input':{k:inp[k]for k in ['host_circle_override_cleared','pad_pressed','pad_held','circle_override_constant']},'counts':final['counts']}
def analyze(run_dir):
 d=Path(run_dir);r=json.loads((d/'run.json').read_text());build=d.parent/'build-01';m=json.loads((build/'build.json').read_text())
 need(r['returncode']==0 and not r['timed_out']and r['inputs_unchanged']and r['input_sha256']==r['after_sha256'],'Native run success/protected hashes')
 need(not any(r[k]for k in ['ram_injection','pc_or_register_writes','snapshot_restore','external_executable'])and r['emulator_launch_count']==1,'One natural cold boot')
 for k,p in [('runner',HERE/'run_native.py'),('observer',HERE/'observe_native.lua'),('entry_observer',HERE/'observe_entry.lua'),('opening_observer',ROOT/'ui-integrated/opening-frames/public/observe_opening.lua')]:need(digest(p)==r['input_sha256'][k],'Executed source '+k)
 need(digest(build/'build.json')==r['input_sha256']['build']and digest(build/'srw3.bin')==m['disc_verification']['output_sha256'],'Built-disc identity')
 need((d/'loaded-exe.payload').read_bytes()==(build/'boot.exe').read_bytes()[2048:],'Naturally loaded whole EXE')
 need((d/'loaded-job.bin').read_bytes()==(build/'MAP_EFF.BIN').read_bytes(),'Naturally loaded whole MAP_EFF')
 es=rows(d);refdir=ROOT/'episode-title/map-overlay-prototype/private/candidate-01';reference=rows(refdir);timeline=check_events(es,reference)
 comparisons=[]
 for stem in ['event-call','event-return','loop-setup','final']:
  a=(d/(stem+'.ram')).read_bytes();b=(refdir/(stem+'.ram')).read_bytes();need(len(a)==len(b)==0x200000,'RAM size')
  lo,hi=0x19a218,0x19c000;need(a[lo:hi]==b[lo:hi],'Unit/raw/state window '+stem)
  comparisons.append({'boundary':stem,'start':'0x8019a218','end_exclusive':'0x8019c000','bytes':hi-lo,'sha256':sha(a[lo:hi]),'equal_to_original_gameplay_ram_trial':True})
 palette=(d/'background-entry.map-palette').read_bytes();need(len(palette)==512,'Palette size')
 for p in [d/'before-title.map-palette',d/'title-return.map-palette',d/'event-return.map-palette',d/'final.map-palette',*d.glob('video-*.map-palette')]:need(p.read_bytes()==palette,'Map palette '+p.name)
 videos=sorted(d.glob('video-*.json'));metas=[json.loads(p.read_text())for p in videos];need(len(metas)>2 and all(b['frame']-a['frame']==2 for a,b in zip(metas,metas[1:])),'Exact two-VSync sampling')
 oe=rows(d/'opening');end=one(oe,'complete');need(not any(e['kind']=='observer_error'for e in oe)and end['reason']=='task15 cleared and 600 frames of episode introduction','Opening observer completion');one(oe,'boot_image_verified')
 entries=[e for e in oe if e['kind']=='native_entry'];returns=[e for e in oe if e['kind']=='native_return'];need(len(entries)==len(returns)>0,'Opening callback returns')
 need(any(e['kind']=='native_return'and e['update_entries']==2 for e in oe),'Opening native R1 double-update path')
 need(any(e['kind']=='input_match'for e in oe),'Opening existing skip input path')
 return {'schema':1,'scope':'One naturally cold-booted native first-episode title candidate integrated with existing opening and F-style frames','result':'PASS within bounded first-episode coverage','native_provenance':r,'build_summary':{k:m[k]for k in ['logical_payload_changes','changed_exe_bytes','changed_job_bytes','delay_updates','font_bytes_preserved','opening_callback_bytes_preserved','all_71_ui_maps_preserved','disc_verification','all_other_sectors_identical_to_base']},'timeline':timeline,'state_comparisons':comparisons,'map_palette_sha256':sha(palette),'opening':{'callback_entries_and_returns':len(entries),'complete_frame':end['frame'],'native_double_update_observed':True,'existing_skip_input_observed':True,'naturally_loaded_callback_and_scene_verified':True},'video_sampling':{'frames':len(metas),'vsyncs_per_image':2,'first_vsync':metas[0]['frame'],'last_vsync':metas[-1]['frame'],'playback_fps':30,'assumption':'60 emulated VSync updates per playback second; sampled actual captures, no audio and no real-hardware timing claim'},'events_sha256':digest(d/'events.jsonl'),'opening_events_sha256':digest(d/'opening/events.jsonl'),'limits':['One episode, one fixed controller schedule, one cold boot; no all-stage/skip/cancel/save-load or hardware compatibility proof','180 is the original F delay operand value and was counted through the Third consumer; not a proof of equal readable title duration','First84/00 is cursor/scroll setup; not an exact hardware input-permission flag','Host override release and game held state are logged separately; pressed edge is frame-dependent','No audio waveform/listening verification; command path and BGM functions only','The compared state window covers selected unit/raw/state storage; full RAM is not identical','Readability requires review of actual video or title captures']}
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();need(not a.output.exists(),'Fresh report');v=analyze(a.run);a.output.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');print('PASS: bounded native title integration')
if __name__=='__main__':main()
