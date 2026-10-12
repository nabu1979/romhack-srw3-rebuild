#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate only the first-episode RAM preview against the frozen native run."""
import argparse,json,hashlib,struct
from pathlib import Path
import numpy as np
from preview_contract import HERE,ROOT,BASE,need,digest
from check_runtime import check_events,rows,one,fetch
from render_av import rgb

def sha(b):return hashlib.sha256(b).hexdigest()
def check_definitions(a,b):
 need(len(a)==len(b)==65*14,'Whole title resource group')
 indices=[13,22,24];expected=[i*14+n for i in indices for n in [6,7]]
 changed=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
 need(changed==expected and all(b[i]==0 for i in changed),'Only three English dimensions zero')
 need(all(a[i*14:(i+1)*14]==b[i*14:(i+1)*14] for i in range(65) if i not in indices),'Japanese and every other resource definition unchanged')
 return indices,changed
def analyze(d,output):
 d=Path(d);reference=ROOT/'episode-title/native-map-overlay/private/native-01'
 r=json.loads((d/'run.json').read_text());original=json.loads((reference/'run.json').read_text())
 need(r['returncode']==0 and not r['timed_out'] and r['inputs_unchanged'],'Successful bounded runtime')
 need(r['input_sha256']==r['after_sha256'],'All protected input hashes unchanged')
 need(r['ram_injection'] and r['ram_write_bytes']==6 and r['prototype_only'],'RAM preview explicitly labeled')
 need(not r['snapshot_restore'] and r['pc_or_register_writes']==0 and not r['external_executable'],'No snapshot/CPU override/external EXE')
 for key in ['app','bios','cue','disc','exe','job','sce','build','original_disc','original_exe','base_disc','card1','card2','atlas','opening_observer']:
  need(r['input_sha256'][key]==original['input_sha256'][key],'Same native input '+key)
 for key,name in [('runner','run_preview.py'),('observer','observe_native.lua'),('entry_observer','observe_entry.lua')]:need(digest(HERE/name)==r['input_sha256'][key],'Executed source identity '+key)
 need((d/'loaded-exe.payload').read_bytes()==(BASE/'boot.exe').read_bytes()[2048:],'Whole naturally loaded EXE')
 need((d/'loaded-job.bin').read_bytes()==(BASE/'MAP_EFF.BIN').read_bytes(),'Whole naturally loaded job program')
 es=rows(d);ref=rows(reference);timeline=check_events(es,ref)
 ended=one(es,'title_root_ended');released=one(es,'english_resource_released');ret=fetch(es,0x80010c8c)
 need(ended['job_pc']==0x801c1adc and released['first']==65535 and released['count']==0 and ended['seq']<released['seq']<ret['seq'],'Resource guard bounded by title root completion; normal group release before original VM return')
 patched=one(es,'english_sprite_patch');need(patched['changed_bytes']==6 and not patched['job_program_changed'],'One exact geometry patch')
 a=(d/'sprite-definitions-before.bin').read_bytes();b=(d/'sprite-definitions-after.bin').read_bytes()
 indices,changed=check_definitions(a,b)
 jobs=lambda e:[(x['job_pc'],x['object'],x['object_script'],x['opcode'],x['argument']) for x in e if x['kind']=='title_job_node']
 need(jobs(es)==jobs(ref),'Exact title root and cleanup job node identities/order')
 enqueues=lambda e:[tuple(x['gpr'][k] for k in ['a0','a1','a2','a3','ra']) for x in e if x['kind']=='job_enqueue']
 need(enqueues(es)==enqueues(ref),'Exact child job enqueue identities/order')
 mains=lambda e:[x['fetch_pc'] for x in e if x['kind']=='main_vm_fetch']
 need(mains(es)==mains(ref),'Exact main script fetch order')
 states=[]
 for stem in ['event-call','event-return','loop-setup','final']:
  x=(d/(stem+'.ram')).read_bytes();y=(reference/(stem+'.ram')).read_bytes();lo,hi=0x19a218,0x19c000
  need(len(x)==len(y)==0x200000 and x[lo:hi]==y[lo:hi],'Equal gameplay state '+stem)
  states.append({'boundary':stem,'start':'0x8019a218','end_exclusive':'0x8019c000','bytes':hi-lo,'sha256':sha(x[lo:hi]),'equal':True})
 palette=(d/'background-entry.map-palette').read_bytes();need(len(palette)==512,'Map palette size')
 for p in [d/'before-title.map-palette',d/'title-return.map-palette',d/'event-return.map-palette',d/'final.map-palette',*d.glob('video-*.map-palette')]:need(p.read_bytes()==palette,'Map palette unchanged within title/map interval '+p.name)
 videos=sorted(d.glob('video-*.pixels'));need(len(videos)==len(list(reference.glob('video-*.pixels'))),'Same capture count')
 pixel_checks=[];global_bbox=None
 for p in videos:
  name=p.stem;x,m=rgb(d/name);y,n=rgb(reference/name);need(x.shape==y.shape and m['frame']==n['frame'],'Frame-aligned captures')
  mask=np.any(x!=y,axis=2);ys,xs=np.nonzero(mask);bbox=None
  if len(xs):
   bbox=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)]
   need(bbox[3]<=64,'Difference outside upper English animation band')
   if global_bbox is None:global_bbox=bbox[:]
   else:global_bbox=[min(global_bbox[0],bbox[0]),min(global_bbox[1],bbox[1]),max(global_bbox[2],bbox[2]),max(global_bbox[3],bbox[3])]
  need(np.array_equal(x[64:,:,:],y[64:,:,:]),'Japanese/lower screen pixels differ '+name)
  pixel_checks.append({'capture':name,'frame':m['frame'],'changed_pixels':int(mask.sum()),'bbox':bbox,'below_y64_identical':True})
 for stem in ['before-title','title-return','event-return','final']:
  need((d/(stem+'.pixels')).read_bytes()==(reference/(stem+'.pixels')).read_bytes(),'Identical boundary screen '+stem)
 oe=rows(d/'opening');end=one(oe,'complete');need(not any(e['kind']=='observer_error' for e in oe),'Opening observer error');one(oe,'boot_image_verified')
 result={'schema':1,'scope':'First episode only; six-byte English-sprite geometry RAM preview on unchanged native media','result':'PASS for bounded comparison; not a persistent/native media patch','provenance':r,'english_resources':{'group':2,'indices':indices,'labels':['Scenario number 1','Scenario label','English episode title THE OMEN'],'definition_stride':14,'changes':{'relative_offsets':changed,'replacement_value':0},'all_other_62_definitions_unchanged':True,'before_sha256':sha(a),'after_sha256':sha(b)},'timeline':timeline,'resource_lifetime':{'root_ended_frame':ended['frame'],'group_released_frame':released['frame'],'first_after_release':released['first'],'count_after_release':released['count'],'guard_active_until_root_end':True},'matching_root_cleanup_job_nodes':len(jobs(es)),'matching_job_enqueues':len(enqueues(es)),'state_comparisons':states,'map_palette_sha256':sha(palette),'pixels':{'frame_aligned_captures':len(pixel_checks),'changed_bounds_all_frames':global_bbox,'below_y64_equal_every_frame':True,'boundary_screens_equal':['before-title','title-return','event-return','final'],'samples':pixel_checks},'opening':{'complete_frame':end['frame'],'native_image_verified':True},'events_sha256':digest(d/'events.jsonl'),'limits':['Preview modifies runtime sprite dimensions, not media; must not be described as an adopted native patch','One episode, one controller schedule, no all-stage/skip/cancel/save/load/hardware coverage','Pixel equality outside the upper animation band is verified; readability remains a user decision','The existing 180-update delay and title/event scheduling are retained; no claim of exact F readable duration','This gameplay checker compares sound-command paths only; actual PCM and video are validated separately in av-validation.json; listening verification is not claimed']}
 need(not Path(output).exists(),'Fresh evidence');Path(output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('PASS: six-byte English-only RAM preview')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();analyze(a.run,a.output)
