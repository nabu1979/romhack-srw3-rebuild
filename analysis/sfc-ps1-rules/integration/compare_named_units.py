# SPDX-License-Identifier: MIT
"""Compare only the consumer/font-verified Gundam and named weapon samples."""
import argparse,json,pathlib
p=argparse.ArgumentParser();p.add_argument('--sfc-names',required=True);p.add_argument('--ps1-names',required=True);p.add_argument('--ps1-weapons',required=True);p.add_argument('--upgrades',required=True);p.add_argument('--output',required=True);a=p.parse_args()
read=lambda path:json.loads(pathlib.Path(path).read_text())
s=read(a.sfc_names);ps=read(a.ps1_names);pw=read(a.ps1_weapons);up=read(a.upgrades)
assert s['source_sha256']==up['source_hashes']['sfc_rom']
assert ps['exe_sha256']==pw['exe_sha256']==up['source_hashes']['ps1_boot_exe']
snames={n['label']:n for n in s['selected_names']};pnames={(n['kind'],n['id']):n for n in ps['names']}
assert snames['gundam']['text']==ps['robot_sample']['name']=='ガンダム'
assert s['unit']['unit_id']==snames['gundam']['entry_id']==39
assert ps['robot_sample']['id']==pw['robot_stat_id']==1
rows=[];gains={r['field']:r for r in up['rows']}
for label,sk,pk,scale in [('HP','hp','hp',1),('EN','en','en',1),('limit','limit','limit',1),('armor','armor_raw','armor',10),('move','move','move',1)]:
 x=s['unit'][sk]*scale;y=ps['robot_sample'][pk]
 r={'field':label,'sfc_base':x,'ps1_base':y,'same_base':x==y}
 if label in gains:
  g=gains[label];r.update(sfc_after_5=x+g['sfc_gain_5'],ps1_after_5=y+g['ps1_gain_5'],sfc_cost_5=g['sfc_cost_5'],ps1_cost_5=g['ps1_cost_5'])
 rows.append(r)
weapons=[]
for slabel,sid,pid in [('beam_saber',52,1),('beam_rifle',56,2),('vulcan',362,3)]:
 sw=next(r for r in s['gundam_weapon_entries'] if r['weapon_id']==sid)
 w=next(r for r in pw['samples'] if r['weapon_id']==pid);name=snames[slabel];pn=pnames[('weapon',pid)]
 assert name['text']==w['name']==pn['name']
 assert int(name['key'],16)==0x1300+sid
 weapons.append({'name':w['name'],'sfc_stat_id':sid,'ps1_stat_id':pid,'sfc_base_power':sw['power'],'ps1_base_power':w['base_power'],'same_base_power':sw['power']==w['base_power'],'same_selected_encoded_name_with_terminator':name['string_with_terminator_sha256']==pn['sha256'],'sfc_stat_record_file':sw['stat_record_file'],'ps1_stat_record_ram':w['stat_address']})
result={'scope':'Only named Gundam and three linked weapon samples; no ID-equality assumption',
 'input_hashes':up['source_hashes'],'gundam':{'sfc_id':39,'ps1_id':1,'fields':rows,'same_selected_encoded_name_with_terminator':snames['gundam']['string_with_terminator_sha256']==pnames[('robot',1)]['sha256']},
 'weapons':weapons,'amuro':{'sfc_id':3,'sfc_full_name':snames['pilot_full']['text'],'ps1_named_candidates':[{'id':r['id'],'name':r['name']} for r in ps['pilot_samples']],'ps1_zero_base_same_name_slot':ps['duplicate_name_caveat']['zero_base_slot'],'one_to_one_scenario_variant_selected':False},
 'caveats':['After-5 results are arithmetic from verified tables below caps, not five menu purchases','Same weapon base power does not imply same range, ammunition, terrain or damage','Selected name byte equality does not establish full codec or archive compatibility','SFC armor uses raw times10 from battle consumer; numeric UI rendering separately unverified','PS1 mobility is not mapped to an equivalent independent SFC field','Limit has different formula consumers across versions; equal labels do not imply equal effects']}
pathlib.Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'gundam_ids':[39,1],'fields':rows,'matched_weapons':len(weapons),'amuro_variant_selected':False},ensure_ascii=False,indent=2))
