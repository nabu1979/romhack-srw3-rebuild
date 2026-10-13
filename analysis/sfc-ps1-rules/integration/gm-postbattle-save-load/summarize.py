#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize the finite postbattle attempt. Never equates snapshot with card load."""
import argparse,hashlib,json,struct,os
from pathlib import Path
SOURCE_SNAPSHOT='52d2dcbfe163350b0d1a71249e35efc60ae953a504761f5a9d46b45df523e30e'
CARDS={'1':'e57d3c36f43cb5ddec8d43177e57c0a3becaefc9f0679a3a78a8a4bcc2cce6d4','2':'ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5'}
FUNCTION_SHA='8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1'
FIXED={'7':{'unit_index':7,'raw_index':9,'robot_id':211,'hp':575,'en':80,'ammo':7},'62':{'unit_index':62,'raw_index':22,'robot_id':224,'hp':443,'en':91}}
ACTIONS=[{'frame':30,'button':'CROSS','down':True},{'frame':40,'button':'CROSS','down':False}]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fixed_from_ram(ram):
 def u(a,f='I'):return struct.unpack_from('<'+f,ram,a&0x1fffff)[0]
 units,raw,state=[u(a)for a in [0x8013BD28,0x8013BD34,0x8013BD3C]]
 if(units,raw,state)!=(0x8019A218,0x8019AC28,0x8019B9C0):raise ValueError('pointer mismatch')
 out={}
 for n in [7,62]:
  i=u(units+n*16+2,'B');a=raw+30*i
  out[str(n)]={'unit_index':n,'raw_index':i,'robot_id':u(a,'H'),'hp':u(a+22,'H'),'en':u(a+24,'H')}
 out['7']['ammo']=u(state+266+7*18+1,'B')
 return out

def evaluate(run,provenance,initial,final,events,private):
 observed=[{k:e[k]for k in ['frame','button','down']}for e in events if e['kind']=='controller']
 save_counts={k:sum(e['kind']==k for e in events)for k in ['save_pack','load_read','unpack']}
 checks={
 'one_bounded_snapshot_slice':run['returncode']==0 and run['timed_out'] is False and run['cold_boot'] is False and run['snapshot_loaded'] is True and provenance['frames']==300,
 'source_snapshot_pinned':provenance['source']['snapshot']['sha256']==SOURCE_SNAPSHOT,
 'source_cards_pinned':all(provenance['source']['card'+n]['sha256']==v for n,v in CARDS.items()),
 'copy_cards_unchanged':run['card_sha256']==CARDS,
 'protected_inputs_unchanged':run['protected_inputs_unchanged'] is True and run['continuity_inputs_unchanged'] is True,
 'observer_sources_unchanged':run['source_code_unchanged'] is True,
 'only_cross_input':provenance['actions']==ACTIONS and observed==ACTIONS,
 'snapshot_initial_fixed_rows':initial['fixed']==FIXED,
 'final_fixed_rows':final['fixed']==FIXED,
 'fixed_row_ram_independently_confirmed':private['initial_ram_fixed']==FIXED and private['final_ram_fixed']==FIXED,
 'candidate_guest_code_identical':initial['code_mismatch_count']==0 and final['code_mismatch_count']==0 and private['initial_function_sha256']==FUNCTION_SHA and private['final_function_sha256']==FUNCTION_SHA,
 'no_actual_or_commit':final['counts']['actual_entries']==0 and final['counts']['commit_entries']==0,
 'prediction_only_observed':final['counts']=={'damage_entries':15,'prediction_entries':15,'actual_entries':0,'commit_entries':0},
 'no_game_save_or_load':save_counts=={'save_pack':0,'load_read':0,'unpack':0},
 'not_cold_boot':provenance['cold_boot'] is False,
 'source_snapshot_copy_exact':private['input_snapshot_sha256']==SOURCE_SNAPSHOT,
 'card_bytes_independently_confirmed':private['card_sha256']==CARDS,
 'private_visual_review':private['visual_review_confirmed'] is True,
 }
 return {'schema':'gm-postbattle-save-load-finite-v1','status':'BLOCKED_NEXT_ENEMY_REACTION_PROMPT','finite_observation_valid':all(checks.values()),'postbattle_game_save_completed':False,'cold_gamecard_load_executed':False,'postload_resource_check_executed':False,'postload_map_cursor_check_executed':False,'game_processes':1,'frames':300,'controller_actions':ACTIONS,'counts':final['counts'],'save_load_exec_counts':save_counts,'fixed_rows':final['fixed'],'candidate_function_sha256':FUNCTION_SHA,'source_snapshot_sha256':SOURCE_SNAPSHOT,'source_cards_sha256':CARDS,'source_card_origin':'Phase66 disposable cards previously saved before the diagnostic battle; no Phase67 game save occurred.','visual_result':'Enemy reaction-choice prompt: counterattack start / weapon / evade / defend. No map system-save menu reached.','stopping_reason':'Continuing this prompt would start another battle beyond this finite task scope; stopped without confirmation input.','checks':checks,'artifacts_distributable':False}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=a.run
 if os.path.lexists(a.output):raise ValueError('Fresh aggregate output required')
 if a.output.resolve().is_relative_to(r.resolve()):raise ValueError('Aggregate output must not be inside runtime evidence')
 j=lambda n:json.loads((r/n).read_text())
 private={};evidence={}
 for tag in ['initial','final']:
  ram=(r/(tag+'.ram')).read_bytes();private[tag+'_ram_fixed']=fixed_from_ram(ram);private[tag+'_function_sha256']=hashlib.sha256(ram[0x7B598:0x7BC0C]).hexdigest()
 private['card_sha256']={n:sha(r/('new-card'+n+'.mcd'))for n in ['1','2']};private['input_snapshot_sha256']=sha(r/'input.snapshot')
 v=j('visual-review.json');private['visual_review_confirmed']=v['reaction_prompt_confirmed'] is True and v['pixel_sha256']==sha(r/'final.pixels') and v['decoded_png_sha256']==sha(r/'final.png')
 out=evaluate(j('run.json'),j('provenance.json'),j('initial-resources.json'),j('final-resources.json'),[json.loads(x)for x in(r/'events.jsonl').read_text().splitlines()],private)
 names=['run.json','provenance.json','initial-resources.json','final-resources.json','events.jsonl','visual-review.json','final.pixels','final.png','initial.ram','final.ram','input.snapshot','new-card1.mcd','new-card2.mcd']
 out['private_evidence_sha256']={n:sha(r/n)for n in names}
 a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'finite_observation_valid':out['finite_observation_valid'],'status':out['status'],'postbattle_game_save_completed':False}))
 if not out['finite_observation_valid']:raise SystemExit(1)
if __name__=='__main__':main()
