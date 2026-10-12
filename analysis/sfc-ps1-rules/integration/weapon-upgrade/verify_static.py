# SPDX-License-Identifier: MIT
"""Replay saved static scalars and source seals; not original-input authentication."""
from pathlib import Path
import hashlib
import importlib.util
import json

ROOT=Path(__file__).resolve().parent
SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'

def require(ok,text):
    if not ok:raise ValueError(text)

def validate(c,r,review):
    def integer_json(value):
        require(not isinstance(value,float),'Static integer field encoded as float')
        if isinstance(value,dict):
            for item in value.values():integer_json(item)
        elif isinstance(value,list):
            for item in value:integer_json(item)
    for value in (c,r,review):integer_json(value)
    require(c['source_sha256']==r['source']['sha256']==review['source_sha256']==SHA,'Source identities differ')
    require(c['no_emulation'] is True and c['game_writes'] is False and r['source_changed'] is False,'Static scope changed')
    require(c['stage_storage']['raw_robot_work']=='row+7+slot//2' and c['stage_storage']['effective_robot']=='row+6+slot//2','Packed offsets differ')
    require(c['direct_calls']['0x800b8a14']==['0x800a9a40','0x800a9b74','0x800ae9d4','0x800b8368','0x800b8550','0x800b89a0'],'Stage consumers differ')
    require(c['power']['mutator_saturation']==65535 and c['power']['stride_bytes']==20,'Weapon power confused with damage/cost')
    require(c['fixed_robot_list_survey']['records']==408 and c['fixed_robot_list_survey']['flag80_entries']==0,'Fixed-list survey differs')
    w=c['fixed_weapon_normal_stage_survey']
    require((w['indexed_entries'],w['unique_records'],w['maximum_native_power'])==(1331,1330,15800),'Fixed weapon survey differs')
    expected={'0x1b':'0x800a99a0','0x1c':'0x800a9a08','0x1d':'0x800a9aa8','0x1e':'0x800a9adc','0x6':'0x800a7e60','0x7':'0x800a868c','0x8':'0x800a8aa0'}
    require({x['index']:x['target'] for x in r['handlers']}==expected,'Weapon/machine dispatch boundary differs')
    require([(x['selector'],x['target']) for x in r['renderer_callbacks']]==[('0x58','0x800ae944'),('0x59','0x800aed20')],'Preview callbacks differ')
    cost=r['cost_rule'];require((cost['stride_bytes'],cost['entry_count_per_type'],cost['multiplier'])==(22,11,10),'Cost geometry differs')
    require(cost['type1_selected_costs']=={'0':4000,'3':8000,'9':60000,'10':90000},'Selected costs differ')
    exit=r['non_purchase_exit']
    require((exit['commit_normal_return'],exit['consumed_subcommand_bytes'],exit['cleanup_entry'],exit['existing_return_opcode'])==('0x6001',1,'0x800142f3','0x800142ff'),'VM return/cleanup contract differs')
    require(review['evidence_regeneration']=={'consumer':'identical','routes':'identical'},'Review regeneration missing')
    require(review['upstream_test_counts']=={'consumer_normal':14,'consumer_optimized':14,'route_normal':14,'route_optimized':14},'Static test totals differ')
    require(review['independent_review_tests']=={'normal':14,'optimized':14},'Independent review missing')
    return {'static_saved_consistency':'passed','exact_source_rechecked':False,'game_cpu_executed_by_this_validator':False,'upstream_distinct_host_tests':42,'complete_weapon_removal_proved':False}

def run():
    c=json.loads((ROOT/'consumers/evidence.json').read_text())
    r=json.loads((ROOT/'routes/evidence.json').read_text())
    rev=json.loads((ROOT/'review/validation.json').read_text())
    result=validate(c,r,rev)
    checked=0
    for group in ['consumers','routes','review']:
        for line in (ROOT/group/'SHA256SUMS').read_text().splitlines():
            expected,name=line.split('  ',1);path=ROOT/group/name
            require(path.is_file() and not path.is_symlink(),'Missing/separate seal file')
            require(hashlib.sha256(path.read_bytes()).hexdigest()==expected,'Subpackage checksum mismatch')
            checked+=1
    for name,expected in rev['reviewed_source_hashes'].items():
        require(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,'Reviewed source changed')
    spec=importlib.util.spec_from_file_location('saved_weapon_consumers',ROOT/'consumers/audit_consumers.py')
    cmod=importlib.util.module_from_spec(spec);spec.loader.exec_module(cmod)
    require(cmod.native_power(65000,[100]*10,1)==65100,'Power boundary replay mismatch')
    require(cmod.native_power(420,[32768,32768]+[0]*8,2)==420,'U16 addition argument replay mismatch')
    result['subpackage_hashes_checked']=checked
    return result

if __name__=='__main__':print(json.dumps(run(),indent=2))
