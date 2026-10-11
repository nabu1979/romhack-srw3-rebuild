# SPDX-License-Identifier: MIT
"""Compare verified upgrade arithmetic, never assume equal unit IDs across ports."""
import argparse,json,pathlib
p=argparse.ArgumentParser();p.add_argument('--sfc-evidence',type=pathlib.Path,required=True);p.add_argument('--ps1-evidence',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);a=p.parse_args()
s=json.loads(a.sfc_evidence.read_text());p1=json.loads(a.ps1_evidence.read_text())
assert s['rom_sha256']=='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
assert p1['exe_sha256']=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
rows=[]
for label,skey,pkey,increment in [('HP','hp','hp',300),('EN','en','en',10),('limit','limit','limit',10),('armor','armor_raw','armor',50)]:
 ps=p1['upgrades']['summary'][pkey]
 rows.append(dict(field=label,sfc_gain_5=increment*5,ps1_gain_5=ps['gain_total_5'],sfc_cost_5=sum(s['upgrade_costs'][skey][:5]),ps1_cost_5=ps['cost_total_5'],sfc_gain_7=increment*7,sfc_cost_7=sum(s['upgrade_costs'][skey][:7]),same_gain_5=increment*5==ps['gain_total_5'],same_cost_5=sum(s['upgrade_costs'][skey][:5])==ps['cost_total_5']))
result={
 'scope':'Five shared upgrade stages, below numeric/menu caps; original input versions only',
 'source_hashes':{'sfc_rom':s['rom_sha256'],'ps1_boot_exe':p1['exe_sha256']},
 'identity_policy':'No cross-version identity is inferred from equal unit or pilot IDs.',
 'common_stages':5,'rows':rows,
 'storage':{'sfc':{'stage_bits':3,'fields':['hp','en','limit','armor_raw'],'menu_stage_cap':7},'ps1':{'stage_bits':4,'fields':['hp','en','limit','armor','mobility'],'menu_cap':p1['upgrades']['menu_cap']}},
 'armor_scale':'SFC raw armor is multiplied by 10 in battle preparation; raw +5 gives battle-scale +50. UI display separately unverified.',
 'additional_ps1_field':{'field':'mobility','gain_5':p1['upgrades']['summary']['dex']['gain_total_5'],'cost_5':p1['upgrades']['summary']['dex']['cost_total_5'],'sfc_counterpart_in_upgrade_menu':None},
 'sfc_cap_distinction':{'arithmetic_hp_saturation':65535,'menu_rejects_pre_upgrade_hp_at_or_above':9999,'arithmetic_en_limit_armor_raw_saturation':255},
 'status':{'table_and_consumer_linked':True,'full_gameplay_verified':False,'ps1_cap_flag_scenario_meaning_known':False,'named_units_matched_across_versions':False},
 'consequence':'Preserving SFC progression requires stage encoding, gains, costs and menu eligibility together; replacing base stats alone is insufficient.'}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
