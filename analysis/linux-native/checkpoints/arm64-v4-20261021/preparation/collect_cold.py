"""Sanitized ARM suspend-save and cold Continue evidence, only after explicit UI checks."""
from pathlib import Path
import hashlib,json,importlib.util
R=Path(__file__).resolve().parents[2];C=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('compare',R/'public/ps1-map-presentation-v1/compare_states.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=R/'private/arm-hp11-normal';c=R/'private/arm-cold-continue-final'
files={'saved':s/'saved-map.pst','cold':c/'cold-map.pst','continued':c/'cold-continued.pst'}
v={k:m.metrics(m.ram(p),[0,1,6,8,9,10,58,59,60,61,62,63,64,65,66,67,68])for k,p in files.items()}
for k,p in files.items():assert v[k]==json.loads(p.with_suffix('.json').read_text())
ui=json.loads((c/'UI_VERIFIED.json').read_text());assert ui['continue_selected']and ui['map_controls_verified']
checks={k:v['saved'][k]==v['cold'][k]for k in ['action_resource_byte','money','money_aggregate','experience_aggregate']}
checks['actor_fields_except_ammo']={i:all(x==v['cold']['actors'][i][k]for k,x in row.items()if k!='ammo_resource_row_sha256')for i,row in v['saved']['actors'].items()}
checks['ammo_rows']={i:row['ammo_resource_row_sha256']==v['cold']['actors'][i]['ammo_resource_row_sha256']for i,row in v['saved']['actors'].items()}
assert all(checks[k]for k in ['action_resource_byte','money','money_aggregate','experience_aggregate'])
checks['actor_persistent_fields_except_ammo_and_rawactor']={i:all(x==v['cold']['actors'][i][k]for k,x in row.items()if k not in ['ammo_resource_row_sha256','actor_row_sha256'])for i,row in v['saved']['actors'].items()}
assert all(checks['actor_persistent_fields_except_ammo_and_rawactor'].values())
rams={k:m.ram(p)for k,p in files.items()}
def actor_bytes(k,i):return m.block(rams[k],m.u(rams[k],0x8013bd28)+16*i,16)
raw_actor_diffs={}
for pair in [('saved','cold'),('cold','continued'),('saved','continued')]:
 changes={}
 for i in map(int,v['saved']['actors']):
  a=actor_bytes(pair[0],i);b=actor_bytes(pair[1],i);d=[{'offset':n,'before':x,'after':y}for n,(x,y)in enumerate(zip(a,b))if x!=y]
  if d:changes[str(i)]=d
 assert not changes or list(changes)==['0']and len(changes['0'])==1 and changes['0'][0]['offset']==3 and changes['0'][0]['before']^changes['0'][0]['after']==2
 raw_actor_diffs['->'.join(pair)]=changes
assert not raw_actor_diffs['saved->continued']
assert [i for i,ok in checks['ammo_rows'].items()if not ok]==['9']
for label in ['saved','cold','continued']:
 r=rams[label];assert m.u(r,m.u(r,0x8013bd28)+16*9+4)&0x10000000
for label in ['cold','continued']:
 r=rams[label];assert m.block(r,m.u(r,0x8013bd3c)+0x10a+18*9,18)==bytes(18)

checks['saved_to_continued_actor_fields_except_ammo']={i:all(x==v['continued']['actors'][i][k]for k,x in row.items()if k!='ammo_resource_row_sha256')for i,row in v['saved']['actors'].items()}
assert all(checks['saved_to_continued_actor_fields_except_ammo'].values())
for label in ['cold','continued']:assert v[label]['vm']['operand']==0x80010D03 and v[label]['vm']['depth']==0
checks['cold_to_continued_persistent']={k:v['cold'][k]==v['continued'][k]for k in ['action_resource_byte','money','money_aggregate','experience_aggregate']}
assert all(checks['cold_to_continued_persistent'].values())
runs={}
for name,r in [('save',s),('cold',c)]:
 ex=json.loads((r/'exit.json').read_text());end=json.loads((r/'trial-end.json').read_text());assert ex['returncode']==end['launcher_exit']==0;assert end['binary_unchanged'];assert name!='cold'or end['seed_unchanged']
 rec=json.loads((r/'normal-control-receipts.json').read_text());loads=[q for q in rec if q['command']=='savestate'and q['arguments'].get('op')=='load'];assert name!='cold'or not loads
 runs[name]={'runtime_exit':0,'launcher_exit':0,'load_count':len(loads),'control_receipts_sha256':sha(r/'normal-control-receipts.json'),'runtime_log_sha256':sha(r/'runtime.log'),'card_sha256':sha(r/'saves/card1.mcd'),'launch':json.loads((r/'launch.json').read_text()),'preservation':end}
assert runs['save']['card_sha256']==json.loads((c/'seed-card.json').read_text())['sha256']
out={'schema':'arm64-v4-suspend-cold-continue-v1','status':'verified_bounded_UI_and_persistent_fields_with_raw_differences_retained','metrics':v,'equal':checks,'raw_actor_differences_retained':raw_actor_diffs,'state_sha256':{k:sha(p)for k,p in files.items()},'runs':runs,'ui':ui,'prior_attempts':[json.loads((R/'private/arm-cold-continue/INTERRUPTED.json').read_text()),json.loads((R/'private/arm-cold-continue-recovery/HARNESS_FAILURE.json').read_text())],'limits':['Suspend Save / title Continue, not numbered scenario save','Physical device, audio, full ARM enemy phase/campaign and wholeRAM/RNG unverified','Battle scratch, participants and transient actor bytes are not silently normalized','Source and binary unchanged; fresh private card copy, no cold PSTload']}
out['source_consistent_differences']={'status':'independent static source and snapshot verification; not dynamic last-writer proof','actor0':{'byte3':[15,13,15],'selected_actor_byte':[255,0,255],'blink_counter':[0,164,0],'source':'80076284..800762E8 selected actor word bit25/byte3 mask02 toggles with counter; existing renderer consumer and disable restoration'},'actor9':{'word4':'30FFFF10','save_omission':'8006CD5C..8006CD68 word4 bit10000000; ammo row omitted','load_reconstruction':'8006C888 zero-init plus FF row skip','ammo_difference':'05 08 then zero -> all18zero','raw_ammo_equal':False}}
(C/'ARM_SAVE_COLD.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(checks,indent=2))
