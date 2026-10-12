#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Review a six-geometry-byte RAM comparison without starting or modifying the game."""
import argparse,json,struct
from pathlib import Path
from preview_contract import HERE,ROOT,digest,need
import hashlib
def sha(b):return hashlib.sha256(b).hexdigest()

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
 need(final['injected_write_bytes']==6 and final['native_exe_verified']and final['native_job_verified'],'Exactly six geometry writes / natural EXE and job load')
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
