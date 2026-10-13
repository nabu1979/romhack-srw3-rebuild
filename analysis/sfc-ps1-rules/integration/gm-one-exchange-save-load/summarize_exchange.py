#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only scalar audit of the single fallback exchange and ordinary card reload."""
import argparse,collections,hashlib,importlib.util,json,os,struct
from pathlib import Path
FUNCTION='8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1'
CARD1_BEFORE='e57d3c36f43cb5ddec8d43177e57c0a3becaefc9f0679a3a78a8a4bcc2cce6d4'
CARD1_SAVED='77a92435f5d795aa9a8a0f8ede9da35c961848703709a0dbc73504d4d0184ed6'
CARD2='ac0dbcb89e54bcddf7c698fb6fe52cb0ca71977dba2d28e521d6ed556c7a11b5'
SOURCE_SNAPSHOT='79ee2398a1b1192a4a1eadfd92980c009f80a6c9d5da652bdd6509d9e2f42df6'
EXPECTED={'7':{'raw_index':9,'robot_id':211,'hp':240,'en':80,'ammo':6},'62':{'raw_index':22,'robot_id':224,'hp':443,'en':96},'63':{'raw_index':21,'robot_id':224,'hp':470,'en':94}}
STORES=[('commit_hp',0x8019AD4C,575,240),('commit_hp',0x8019AEB4,800,470),('ammo',0x8019BB49,7,6),('primary_en',0x8019AD4E,80,80),('secondary_en',0x8019AD4E,80,80),('primary_en',0x8019AEB6,89,89),('secondary_en',0x8019AEB6,89,89)]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_json(p):return json.loads(Path(p).read_text())
def events(p):return [json.loads(x)for x in Path(p).read_text().splitlines()]
def rows(ram):
 if len(ram)!=2097152:raise ValueError('Full private RAM boundary required')
 def u(a,f='I'):return struct.unpack_from('<'+f,ram,a&0x1fffff)[0]
 if [u(x)for x in [0x8013BD28,0x8013BD34,0x8013BD3C]]!=[0x8019A218,0x8019AC28,0x8019B9C0]:raise ValueError('Fixed-row pointer mismatch')
 out={}
 for n,expected in [(7,9),(62,22),(63,21)]:
  i=u(0x8019A218+16*n+2,'B')
  if i!=expected:raise ValueError('Fixed raw row changed')
  a=0x8019AC28+30*i;out[str(n)]={'raw_index':i,'robot_id':u(a,'H'),'hp':u(a+22,'H'),'en':u(a+24,'H')}
 out['7']['ammo']=u(0x8019BB49,'B');return out

def audit_stores(resource_events):
 posts=[e['store']for e in resource_events if e['kind']=='post_store']
 observed=collections.Counter((s['label'],s['address'],s['before'],s['after'])for s in posts)
 if observed!=collections.Counter(STORES)or not all(s['expected_matches']is True and s['after']==s['expected']for s in posts):return False
 pre=[e for e in resource_events if e['kind']=='pre_store'];post=[e for e in resource_events if e['kind']=='post_store']
 if len(pre)!=len(post)or len({e['store']['id']for e in pre})!=len(pre):return False
 by_id={e['store']['id']:e for e in pre}
 for e in post:
  s=e['store'];p=by_id.get(s['id'])
  if not p or e['point_tick']!=p['point_tick']+1 or e['frame']!=p['frame']:return False
  if any(s[k]!=p['store'][k]for k in ['label','address','width','context','before','expected']):return False
 ammo=next(s for s in posts if s['label']=='ammo');owner=ammo.get('owner',{});helper=owner.get('helper',{})
 return owner.get('mapping_valid')is True and all(helper.get(k)==v for k,v in {'unit_index':7,'weapon_slot':2,'mapped_index':1,'ammo_address':0x8019BB49}.items())

def original_core(i):
 # Same ordered truncations as the already validated original native model.
 a=i['weapon_power']
 for k in ['weapon_percent','pilot_attack','attack_morale','attack_percent']:a=a*i[k]//100
 d=i['armor']*i['defense_morale']//100;d=d*i['defense_percent']//100
 delta=a-d;return max(0,(abs(delta)*i['tile_percent']//100)*(1 if delta>=0 else-1))

def audit_exchange(native_state,resource_events):
 results=native_state.get('results',{})
 return (native_state.get('actual_count')==2 and native_state.get('completed_count')==2 and native_state.get('fallback_count')==2 and native_state.get('sfc_count')==0 and native_state.get('commit_count')==1 and native_state.get('stopped')is False and set(results)=={'0','1'} and [(results[s]['attacker'],results[s]['defender'],results[s]['core'],results[s]['amount'],results[s]['flags'])for s in ['0','1']]==[(63,7,335,335,3),(7,63,330,330,2)] and all(original_core(v['inputs'])==v['core']for v in results.values())and audit_stores(resource_events))

def audit_chain(records):
 previous='run-01'
 for r in records:
  if any(x['label']!=previous for x in r['source'].values()):return False
  if ('snapshot'in r['source'])==r['cold_boot']:return False
  previous=r['label']
 return True

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--loaded-label',required=True);p.add_argument('--cursor-label',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=a.root.resolve()
 if os.path.lexists(a.output):raise ValueError('Fresh aggregate output required')
 if a.output.resolve().is_relative_to(root/'run-01'):raise ValueError('Cannot write inside raw run')
 native=read_json(root/'run-01/observer-state.json');r_events=events(root/'run-01/events.jsonl');n_events=events(root/'run-01/native-events.jsonl')
 run=read_json(root/'run-01/run.json');checks={}
 checks['single_bounded_original_fallback_exchange']=audit_exchange(native,r_events)
 checks['actual_neutral_special_returns']=len([e for e in n_events if e['kind']=='native_special_neutral'])==6 and all(e['value']==0 for e in n_events if e['kind']=='native_special_neutral')
 checks['one_way_phase67_origin']=sha(root/'run-01/input.snapshot')==SOURCE_SNAPSHOT
 checks['original_inputs_and_native_sources_unchanged']=all(run[k]is True for k in ['protected_inputs_unchanged','source_snapshot_cards_unchanged','observer_sources_unchanged'])and run['returncode']==0 and run['timed_out']is False
 final_native=(root/'run-01/final.ram').read_bytes();checks['postexchange_boundary_rows']=rows(final_native)==EXPECTED
 stage_dirs=sorted(p.parent for p in root.glob('[0-9][0-9]-*/run.json'))
 records=[];all_save_load=[]
 for d in stage_dirs:
  record=read_json(d/'run.json');prov=read_json(d/'provenance.json');ev=events(d/'events.jsonl');all_save_load.extend((d.name,e['kind'])for e in ev if e['kind']in ['save_pack','load_read','unpack'])
  ok=record['returncode']==0 and not record['timed_out']and all(record[k]is True for k in ['protected_inputs_unchanged','continuity_inputs_unchanged','source_code_unchanged'])
  ok=ok and record['final-resources.json']['counts']=={'actual_entries':0,'commit_entries':0,'damage_entries':0,'prediction_entries':0}
  ok=ok and hashlib.sha256((d/'final.ram').read_bytes()[0x7B598:0x7BC0C]).hexdigest()==FUNCTION
  for name,item in prov['source'].items():
   source=Path(item['path']);ok=ok and source.is_relative_to(root)and sha(source)==item['sha256']
   if name=='snapshot':ok=ok and sha(d/'input.snapshot')==item['sha256']
  observed=[{k:e[k]for k in ['frame','button','down']}for e in ev if e['kind']=='controller'];ok=ok and observed==prov['actions']
  checks['stage_'+d.name]=ok
  records.append({'label':d.name,'frames':prov['frames'],'cold_boot':record['cold_boot'],'controller_actions':prov['actions'],'card_sha256':record['card_sha256'],'source':{k:{'label':Path(v['path']).parent.name,'sha256':v['sha256']}for k,v in prov['source'].items()}})
 checks['linear_snapshot_card_source_chain']=audit_chain(records)
 saved=root/'11-save-confirm';cold=root/'12-cold-boot';loaded=root/a.loaded_label;cursor=root/a.cursor_label
 presave_rows=rows((root/'10-save-enter/final.ram').read_bytes());save_rows=rows((saved/'final.ram').read_bytes());loaded_rows=rows((loaded/'final.ram').read_bytes());cursor_rows=rows((cursor/'final.ram').read_bytes())
 checks['save_before_after_rows']=presave_rows==EXPECTED and save_rows==EXPECTED
 checks['game_save_pack_executed']=('11-save-confirm','save_pack')in all_save_load
 checks['game_save_card_changed']=sha(root/'10-save-enter/new-card1.mcd')==CARD1_BEFORE and sha(saved/'new-card1.mcd')==CARD1_SAVED and sha(saved/'new-card2.mcd')==CARD2
 cprov=read_json(cold/'provenance.json');cev=events(cold/'events.jsonl')
 checks['cold_process_without_snapshot']=cprov['cold_boot']is True and set(cprov['source'])=={'card1','card2'}and not(cold/'input.snapshot').exists()and not any(e['kind']=='snapshot_restored'for e in cev)
 checks['cold_boot_copied_saved_cards']=cprov['source']['card1']['sha256']==CARD1_SAVED and cprov['source']['card2']['sha256']==CARD2
 lev=events(loaded/'events.jsonl');checks['game_card_load_read_and_unpack']=all(any(e['kind']==k for e in lev)for k in ['load_read','unpack'])
 checks['postload_fixed_rows']=loaded_rows==save_rows and cursor_rows==save_rows
 checks['loaded_cards_preserved']=all(sha(d/'new-card1.mcd')==CARD1_SAVED and sha(d/'new-card2.mcd')==CARD2 for d in [cold,loaded,cursor])
 visual=read_json(root/'visual-review.json');checks['visual_review_complete']=all(visual.get(k)is True for k in ['save_complete_screen','cold_title_seen','loaded_map_seen','cursor_movement_seen'])
 for row in visual['captures']:
  d=root/row['label'];checks['visual_'+row['label']]=sha(d/'final.pixels')==row['pixels_sha256']and sha(d/'final.png')==row['png_sha256']
 all_files={}
 for d in [root/'run-01',*stage_dirs]:
  for n in ['run.json','provenance.json','events.jsonl','native-events.jsonl','observer-state.json','initial.ram','final.ram','final.snapshot','new-card1.mcd','new-card2.mcd']:
   if(d/n).is_file():all_files[str((d/n).relative_to(root))]=sha(d/n)
 out={'schema':'gm-one-exchange-save-load-v1','complete':all(checks.values()),'historical_phase67_save_load':'Not reached; separate frozen record remains unchanged.','additional_exchange':{'actual_calls':2,'original_fallback_calls':2,'sfc_calls':0,'commit_count':1,'damage':[335,330],'result_flags':[3,2],'initial_tracked_rows':rows((root/'run-01/initial.ram').read_bytes()),'postexchange_tracked_rows':rows(final_native)},'save_load':{'ordinary_save':checks['game_save_pack_executed']and checks['game_save_card_changed'],'cold_boot_without_snapshot':checks['cold_process_without_snapshot'],'gamecard_read_unpack':checks['game_card_load_read_and_unpack'],'cold_chain_description':'12 boots in a fresh process with saved cards and no snapshot; 13 and14 continue only snapshots originating from that cold title, then the game reads/unpacks the card. This is not a single-process snapshot-free run.','save_before':presave_rows,'saved':save_rows,'loaded':loaded_rows,'after_cursor':cursor_rows,'card1_before_sha256':CARD1_BEFORE,'card1_saved_sha256':CARD1_SAVED,'card2_sha256':CARD2},'candidate_function_sha256':FUNCTION,'checks':checks,'stages':records,'save_load_exec_events':all_save_load,'preexecution_gate_limit':'New wrapper accepted any positive mapped ammo decrement; the reused original resource observer checked live helper mapping and paired after-store value. Post-run exact audit verifies the sole address 0x8019BB49, 7 to 6. This is not claimed as an advance address/before literal gate.','phase_boundary_note':'Unit62 EN91 to96 and unit63 EN89 to94 were observed between battle and turn3. No new semantic explanation is asserted.','guest_result_injection':False,'raw_artifacts_distributable':False,'private_evidence_sha256':all_files}
 a.output.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'complete':out['complete'],'failed':[k for k,v in checks.items()if not v]}))
 if not out['complete']:raise SystemExit(1)
if __name__=='__main__':main()
