# SPDX-License-Identifier: MIT
"""Recompute the five bounded comparisons from eight completed private runs."""
import json,os,struct
from pathlib import Path
from analyze import compare,read_run
from contract import require,sha
HERE=Path(__file__).resolve().parent
PAIRS=[('natural','baseline-r1-held','candidate-natural'),('held','baseline-r1-held','candidate-r1-held'),('toggle','baseline-r1-held','candidate-r1-toggle'),('start','baseline-start-conflict','candidate-start-conflict'),('circle','baseline-circle-conflict','candidate-circle-conflict')]
def body_observations():
 p=HERE/'private/candidate-r1-held';raw=(p/'draws.bin').read_bytes();out=[]
 for shape,frame,tick,logical in [(53,591,480,929),(54,1311,1200,2369),(55,1791,1680,3329),(56,2031,1920,3809),(57,2631,2520,5009)]:
  matches=[]
  for o in range(0,len(raw),64):
   f,t,l,idx=struct.unpack_from('<4I',raw,o);b=raw[o+16:o+64]
   if t==tick and struct.unpack_from('<H',b,22)[0]==shape:matches.append((f,l,idx,b))
  require(len(matches)==1,'Unique body geometry sample')
  f,l,idx,b=matches[0];x,y=struct.unpack_from('<hh',b,8);w,h=struct.unpack_from('<hh',b,16);flags=struct.unpack_from('<I',b)[0];scale=struct.unpack_from('<II',b,36)
  require(f==frame-1 and l==logical and flags==0 and scale==(4096,4096) and 0<w<=256 and h>0 and 0<=x<x+w<=320 and 0<=y<y+h<=232,'Established in-screen plain sprite')
  name='frame-%05d'%frame;meta=json.loads((p/(name+'.json')).read_text());require(meta['tick']==tick and meta['frame']==frame,'Body capture correspondence')
  out.append({'shape':shape,'object':idx,'draw_frame_counter':f,'capture_vsync':frame,'callback':tick,'logical':logical,'rectangle':[x,y,w,h],'flags':flags,'scale':list(scale),'capture_pixel_sha256':sha((p/(name+'.pixels')).read_bytes())})
 return {'samples':out,'sprite_path':'EE318 hidden flag passed; EE350..EE3E8 plain sprite path calls EEACC; EEB50/60 link primitive into ordering table','independent_visual_inspection':'Five saved captures were independently viewed, one for each body shape53..57','limit':'Representative body-block pixels and in-screen geometry; not every GPU output frame, occlusion, glyph correctness or continuous readability'}

def finalize():
 rows={name:compare(a,b)for name,a,b in PAIRS}
 require(all(x['passed']for x in rows.values()),'A bounded comparison failed')
 runs={x:read_run(x)['summary']for _,a,b in PAIRS for x in (a,b)}
 # The actual pad mapping is observed, not inferred from generic PS1 tables.
 held=read_run('baseline-r1-held')
 presses=[e for e in held['events']if e['kind']=='frame_state' and 31<=e['frame']<=5495]
 require(presses and all(e['pad_held']==8 for e in presses),'R1 held mask was not established')
 require(held['summary']['input_consumers']=={'6:15:2080:pressed':5495},'Unexpected opening input consumer')
 toggle=read_run('candidate-r1-toggle');groups={}
 for e in toggle['steps']:groups.setdefault(e['tick'],[]).append(e)
 neutral=[es for es in groups.values()if es[0]['pad_held']==0]
 holding=[es for es in groups.values()if es[0]['pad_held']==8 and es[0]['signal']==0]
 require(neutral and holding and all(len(es)==1 for es in neutral) and all(len(es)==2 for es in holding),'Hold/release speed contract')
 return {'status':'PASS WITH LIMITS','schema':1,'run_count':len(runs),'comparison_count':len(rows),'checks':{'all_five_comparisons_pass':True,'r1_game_mask_8_observed':True,'only_thread15_pressed_mask_0820_consumed':True,'hold_release_returns_one_update':True,'each_run_single_cleanup_chain':all(x['single_cleanup_chain']for x in runs.values()),'original_inputs_unchanged':all(x['inputs_unchanged']for x in runs.values())},'runs':runs,'comparisons':{name:{'passed':r['passed'],'checks':r['checks']}for name,r in rows.items()},'body_display_evidence':body_observations(),'source_sha256':{name:sha((HERE/name).read_bytes())for name in ('observe.lua','run_probe.py','contract.py','policy.py','analyze.py','finalize.py')},'hold_release_counts':{'normal_callbacks':len(neutral),'held_non_signal_callbacks':len(holding)},'limits':['Debugger PC redirect only; no permanent MIPS hook or ROM patch','Only opening world-situation telop on fixed Redux/OpenBIOS','Logical state and renderer-candidate order preserve all progression; not full-pixel or complete readability proof','No audio audition or proof narration XA has no mixed music/effects','No all-input/all-episode/hardware compatibility claim','Natural acceleration changes BGM real-time position; BGM control is not accelerated']}
if __name__=='__main__':
 dst=HERE/'results/runtime-validation.json';require(not os.path.lexists(dst),'Refuse replacement of final result')
 r=finalize();dst.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'status':r['status'],'run_count':r['run_count'],'comparison_count':r['comparison_count'],'checks':r['checks']},indent=2))
