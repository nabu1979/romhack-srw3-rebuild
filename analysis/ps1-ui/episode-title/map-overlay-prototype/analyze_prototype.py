#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fail-closed review of the single first-episode RAM pair. Exports facts/hashes only."""
import argparse, copy, hashlib, json, re, struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
VOICE=0x0d017001
TITLE_NODES=[0x801c1818,0x801c1824,0x801c1826,0x801c1828,0x801c182a,0x801c182c,0x801c182e,0x801c1831,0x80010c8c]
JOB_ENDS=[0x801c1ac6,0x801c1ac8,0x801c1ad8,0x801c1b07,0x801c1b09,0x801c1ada,0x801c1adc]
def need(v,s):
 if not v:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def readj(p):return json.loads(Path(p).read_text())
def one(es,kind,predicate=lambda e:True):
 a=[e for e in es if e['kind']==kind and predicate(e)];need(len(a)==1,'Expected exactly one '+kind);return a[0]
def fetch(es,p):return one(es,'selected_vm_fetch',lambda e:e['fetch_pc']==p)
def placements(es,kind):return [e for e in es if e['kind']==kind and 'gpr'in e]
def event_checks(es,mode):
 need([e['seq']for e in es]==list(range(1,len(es)+1)),'Event ordinals')
 need(all(a['frame']<=b['frame']for a,b in zip(es,es[1:])),'Frame order')
 end=one(es,'complete');need(es[-1]is end and end['reason']=='first map-loop setup plus one VSync','Terminal boundary')
 need(not any(e['kind']=='observer_error'for e in es),'Observer error')
 need(end['injected_write_bytes']==(8 if mode=='candidate'else 0),'Injected write budget')
 patches=[e for e in es if e['kind']=='patch_applied'];need([(e['address'],e['length'])for e in patches]==([(0x80010c77,3),(0x80010c7c,1),(0x800a5c08,4)]if mode=='candidate'else []),'Patch sites')
 one(es,'snapshot_restored');one(es,'patch_gate_pass');one(es,'map_loader');one(es,'title_job_handler')
 need(len([e for e in es if e['kind']=='fullscreen_background_loader'])==(0 if mode=='candidate'else 1),'Fullscreen loader count')
 start=fetch(es,0x80010c87);ret=fetch(es,0x80010c8c)
 nodes=[fetch(es,p)for p in TITLE_NODES];need([e['seq']for e in nodes]==sorted(e['seq']for e in nodes),'Title VM order')
 need(ret['state']['vm_depth']==0,'Title return stack depth')
 voice=one(es,'title_voice_handler');vr=one(es,'title_voice_return');need(vr['return_value']==0x6001,'Voice VM return value')
 audio=one(es,'title_audio_wait_pass');need([audio['state'][k]for k in ('queue_count','cd_pending','cd_state')]==[0,0,2],'Shared queue idle')
 sound=[e['command']for e in es if e['kind']=='sound_enqueue'];need(sound.count(VOICE)==(0 if mode=='candidate'else 1),'Title voice command')
 for k in ['bgm_sequence_play','bgm_sequence_volume']:need(len([e for e in es if e['kind']==k])==2,'BGM path '+k)
 jobs=[one(es,'title_job_node',lambda e:e['job_pc']==p)for p in JOB_ENDS]
 need([e['seq']for e in jobs]==sorted(e['seq']for e in jobs),'Job cleanup order')
 for n in [0x14,0x15,0]:one(es,'signal_set',lambda e:e['signal_argument']==n)
 cleanup4=one(es,'signal_set',lambda e:e['signal_argument']==4 and e['seq']>fetch(es,0x801c182a)['seq'])
 need(cleanup4['seq']<one(es,'signal_set',lambda e:e['signal_argument']==0)['seq'],'Cleanup4 before completion0')
 for kind,count in [('generated_placement',16),('existing_placement',9)]:
  pre=placements(es,kind);post=[e for e in es if e['kind']==kind and'actual'in e]
  need(len(pre)==len(post)==count,'Placement count '+kind)
  need([e['ordinal']for e in pre]==[e['ordinal']for e in post]==list(range(1,count+1)),'Placement ordinals')
  need(len({e['slot']for e in pre})==count,'Duplicate placement slot')
  for a,b in zip(pre,post):
   need(all(a[k]==b[k]for k in ['ordinal','slot','address','value']),'Placement correspondence')
   need(b['actual']==a['value'] and a['address']==a['state']['unit_pointer']+16*a['slot'],'Committed placement')
   need(a['before']&0xfeffffff==a['value'],'Placement clears only bit24')
 call=fetch(es,0x80010cc8);er=fetch(es,0x80010ccd);loop=one(es,'first_map_loop_setup')
 entrances=[e for e in es if e['kind']=='selected_vm_fetch'and e['fetch_pc']==0x8001710f and call['seq']<e['seq']<er['seq']]
 need(len(entrances)==1 and entrances[0]['state']['vm_stack'].get('0')==0x80010ccd,'Opening event entry/continuation')
 need(ret['seq']<call['seq']<entrances[0]['seq']<er['seq']<loop['seq']<end['seq'],'Map event order')
 need(loop['state']['vm_argument']==0x80010d03 and loop['state']['vm_opcode']==0x84,'Map-loop setup identity')
 need(end['frame']==loop['frame']+1 and end['state']['vm_depth']==0,'One VSync after setup')
 if mode=='candidate':
  need(all(e['state']['map_flags']&1 and e['state']['overlay_enable0']==e['state']['overlay_enable1']==0 for e in es if start['seq']<=e['seq']<=ret['seq']),'Map/title visibility')
 return {'title_entry_frame':start['frame'],'title_return_frame':ret['frame'],'title_vm_milestones':[{'pc':hex(p),'frame':fetch(es,p)['frame']}for p in TITLE_NODES],'job_endpoints':[{'pc':hex(p),'frame':e['frame']}for p,e in zip(JOB_ENDS,jobs)],'signal14_frame':jobs[0]['frame'],'signal15_frame':fetch(es,0x801c182a)['frame'],'cleanup_start_frame':jobs[2]['frame'],'event_call_frame':call['frame'],'event_return_frame':er['frame'],'map_loop_setup_frame':loop['frame'],'end_frame':end['frame'],'counts':end['counts']}
def pair_checks(a,b):
 summaries={n:event_checks(e,n)for n,e in [('baseline',a),('candidate',b)]}
 sound=lambda es:[e['command']for e in es if e['kind']=='sound_enqueue']
 need([v for v in sound(a)if v!=VOICE]==sound(b),'Other sound queue sequence')
 jobs=lambda es:[(e['job_pc'],e['opcode'],e['argument'])for e in es if e['kind']=='title_job_node']
 need(jobs(a)==jobs(b),'Unique title job-node sequence')
 mains=lambda es:[(e['fetch_pc'],3 if e['fetch_pc']==0x80010c77 else e['opcode'])for e in es if e['kind']=='main_vm_fetch']
 need(mains(a)==mains(b),'Main-script node order')
 for kind in ['generated_placement','existing_placement']:
  project=lambda es:[tuple(e[k]for k in ['ordinal','slot','address','value','before'])+(e['state']['vm_argument'],)for e in placements(es,kind)]
  need(project(a)==project(b),'Placement identities/state '+kind)
 controls=lambda es:[(e['frame'],e['button'],e['down'])for e in es if e['kind']=='controller']
 ca,cb=controls(a),controls(b);need(ca[:len(cb)]==cb,'Matched controller policy prefix')
 return summaries

def analyze(base,candidate):
 dirs={'baseline':Path(base),'candidate':Path(candidate)};events={};runs={}
 for n,d in dirs.items():
  runs[n]=readj(d/'run.json');r=runs[n]
  need(r['mode']==n and r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Run success '+n)
  need(r['input_sha256']==r['after_sha256'],'Protected before/after '+n)
  for k,p in [('observer',HERE/'observe_prototype.lua'),('runner',HERE/'run_prototype.py')]:need(sha(p.read_bytes())==r['input_sha256'][k],'Executed source identity '+k)
  need(r['snapshot_restore'] and not r['disc_patch'] and r['pc_or_register_writes']==0,'RAM experiment provenance')
  events[n]=[json.loads(x)for x in(d/'events.jsonl').read_text().splitlines()]
 need(runs['baseline']['input_sha256']==runs['candidate']['input_sha256'],'Matched pair inputs')
 summaries=pair_checks(events['baseline'],events['candidate'])
 ranges=[]
 for stem in ['event-call','event-return','loop-setup','final']:
  a=(dirs['baseline']/(stem+'.ram')).read_bytes();b=(dirs['candidate']/(stem+'.ram')).read_bytes();need(len(a)==len(b)==0x200000,'Captured RAM size')
  lo,hi=0x19141c,0x19c000;need(a[lo:hi]==b[lo:hi],'Pre-palette gameplay pool '+stem)
  ranges.append({'boundary':stem,'start':'0x8019141c','end_exclusive':'0x8019c000','bytes':hi-lo,'sha256':sha(a[lo:hi]),'equal':True})
 palette=dirs['baseline'].joinpath('background-entry.map-palette').read_bytes();need(len(palette)==512,'Map palette size')
 for n,d in dirs.items():
  for p in [d/'background-entry.map-palette',d/'before-title.map-palette',*d.glob('title-*.map-palette'),d/'event-return.map-palette',d/'final.map-palette']:
   need(p.read_bytes()==palette,'Map palette preservation '+n+'/'+p.name)
  for p in d.glob('title-*.json'):
   st=readj(p)['state'];need(st['palette_pointer']==0x8019c000,'Palette address')
   if n=='candidate':need(st['map_flags']&1 and st['overlay_enable0']==st['overlay_enable1']==0,'Capture visibility')
 for stem in ['initial','event-return']:
  need((dirs['baseline']/(stem+'.pixels')).read_bytes()==(dirs['candidate']/(stem+'.pixels')).read_bytes(),'Matching image '+stem)
 visuals=[]
 for n,stem,note in [('baseline','title-0270','Standalone background, full title'),('candidate','title-0240','Full title over map, no visible moving surplus glyphs'),('candidate','title-0270','Full title over map, no visible moving surplus glyphs'),('candidate','title-0300','Title fading; text visibly darker')]:
  d=dirs[n];meta=readj(d/(stem+'.json'));visuals.append({'arm':n,'capture':stem,'frame':meta['frame'],'pixels_sha256':sha((d/(stem+'.pixels')).read_bytes()),'manual_observation':note})
 return {'schema':1,'scope':'First episode only; one paired isolated RAM candidate','result':'PASS for title-over-map boundary, targeted voice enqueue removal, and selected gameplay-state preservation','candidate':{'write_bytes':8,'sites':[{'address':'0x80010c77','length':3,'purpose':'Same-length local branch over standalone background call'},{'address':'0x80010c7c','length':1,'purpose':'Keep map renderer bit0 enabled'},{'address':'0x800a5c08','length':4,'purpose':'NOP only dedicated title handler shared-enqueue JAL; retain delay/return'}]},'source_sha256':runs['baseline']['input_sha256'],'runtime':summaries,'event_sha256':{n:sha((d/'events.jsonl').read_bytes())for n,d in dirs.items()},'checks':{'protected_inputs_unchanged':True,'same_original_snapshot':True,'no_pc_gpr_edits':True,'same_non_title_sound_commands':True,'same_unique_title_job_nodes':True,'same_main_vm_node_order':True,'same_25_placement_identities_and_committed_state':True,'original_title_vm_return_once':True,'same_opening_event_entry_exit':True,'matched_controller_prefix':True,'map_palette_unchanged':True,'same_event_return_pixels':True},'gameplay_range_comparisons':ranges,'map_palette_sha256':sha(palette),'visuals':visuals,'visible_title_sample_window':{'first_clean_sample_offset_frames':240,'last_clean_sample_offset_frames':270,'sample_separation_frames':30,'interpretation':'Two clean full-title samples 30 frames apart; not exact appearance/vanish times or a readability approval. Signal14 is later than the first clean sample.'},'limits':['RAM-injected snapshot boundary proof, not native-disc cold-boot integration','One episode and one controller policy; no all-stage, cancellation, save/load, or hardware proof','84/00 sets cursor/scroll state; no exact input-enable flag or post-boundary gameplay claim','Sound command-path and BGM routine checks only; no waveform/audibility proof','Entire 2 MiB RAM and broad main pool are not identical; palette/scratch/render state and timing differ','Unique job-node trace de-duplicates repeated waits; signal sets and main-VM return have independent counts','Placement post-store records reuse pre-store kind labels because payload kind overrides emitter label; actual versus gpr fields distinguish them','Opening-event major boundaries and placements are compared, not every interior VM opcode','Observed title animation/readability still needs user review; no added title hold was tested']}
def main():
 p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();need(not a.output.exists(),'Output must be new');report=analyze(a.baseline,a.candidate);a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print('PASS: one paired title/map RAM experiment; facts/hashes only')
if __name__=='__main__':main()
