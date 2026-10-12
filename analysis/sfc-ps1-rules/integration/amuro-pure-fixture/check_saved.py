"""Read pinned saved documents and run host arithmetic only; never open a ROM."""
from pathlib import Path
import ast
import hashlib
import json
import pure_model
from fixture import prepare_named_fixture, run_named_fixture

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
PATHS={
 'core_model':'sfc/sfc_rules.py',
 'final_model':'integration/combat-boundary/sfc-final/final_damage.py',
 'input_sheet':'integration/amuro-input/input-contract.json',
 'core_results':'sfc/core-runtime/bsnes_results.json',
 'final_results':'integration/combat-boundary/sfc-final/final-runtime-results.json',
 'preparation_report':'integration/combat-port/input-review/REVIEW.md',
 'resolution_report':'integration/combat-boundary/sfc-final/REPORT_ja.md',
}

def require(ok,reason):
    if not ok: raise ValueError(reason)

def load_sources():
    pins=json.loads((HERE/'source-pins.json').read_text())
    require(pins['base_commit']=='8545decaa7bb55b86535f5b71cddab36e393ed57','Wrong saved revision')
    require({k:v['path'] for k,v in pins['sources'].items()}==PATHS,'Unexpected source')
    contents={}
    for key,entry in pins['sources'].items():
        path=ROOT/entry['path']
        require(not path.is_symlink() and path.resolve().is_relative_to(ROOT.resolve()),'Source path')
        raw=path.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==entry['sha256'],'Source sha256 '+key)
        require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['git_blob_sha'],'Source blob '+key)
        contents[key]=raw.decode()
    # Parse only previously self-authored Python; never execute its extractors/imports.
    new={x.name:x for x in ast.parse((HERE/'pure_model.py').read_text()).body if isinstance(x,ast.FunctionDef)}
    for key,names in pins['frozen_functions'].items():
        old={x.name:x for x in ast.parse(contents[key]).body if isinstance(x,ast.FunctionDef)}
        for name in names:
            require(ast.dump(old[name])==ast.dump(new[name]),'Frozen arithmetic changed '+name)
    return contents

def run_checks():
    contents=load_sources()
    sheet=json.loads(contents['input_sheet']);facts={x['id']:x['value'] for x in sheet['facts']}
    sample=facts['L8_sfc_data_for_both_sides'];controls=facts['L8_synthetic_controls']
    prepared=prepare_named_fixture(sample,controls)
    require(prepared==facts['L8_sfc_prepared_core_input'],'Prepared fields')
    core=pure_model.combat_core(**prepared)
    require(core==facts['L8_expected_sfc_core'],'Named core')
    core_cases=[x for x in json.loads(contents['core_results'])['cases'] if x['kind']=='combat_core']
    require(len(core_cases)==18,'Core case count')
    for c in core_cases:
        actual=pure_model.combat_core(**c['input'])
        require(c['passed'] is True and c['actual_bsnes']==c['expected'],'Historical core evidence failed')
        require([actual['damage_core'],actual['hit_core']]==c['actual_bsnes'][:2],'Core mismatch '+c['name'])
    final_cases=json.loads(contents['final_results'])['cases']
    require(len(final_cases)==77,'Final case count')
    for c in final_cases:
        i=c['input']
        actual=pure_model.ordinary_final(core_damage=i['core_damage'],current_hp=i['current_hp'],
            hit=i['hit'],defend=i.get('defend',False),critical=i.get('critical',False),
            raw_u16_boundary=i.get('raw_u16_boundary',False))
        require(actual==c['stage_model'],'Final stages '+i['name'])
        require(c['passed'] is True and c['actual_bsnes']==c['expected'],'Historical final evidence failed')
        require([actual['damage_result'],actual['result_flags']]==c['actual_bsnes'][:2],'Final values '+i['name'])
        require(i['current_hp']==c['actual_bsnes'][3],'Historical HP unchanged')
    critical_cases=[c for c in final_cases if 'reaction_inputs' in c['input']]
    require(len(critical_cases)==10,'Critical case count')
    for c in critical_cases:
        i=c['input'];a,al,d,dl=i['reaction_inputs']
        actual=pure_model.critical_outcome(attacker_reaction=a,attacker_limit=al,
            defender_reaction=d,defender_limit=dl,attacker_flag_0100=i['flag0100'],
            heat=i['heat'],rng_word=i['raw_critical'])
        require(actual==c['critical_model'],'Critical selection '+i['name'])
    named_cases=[c for c in final_cases if 'prepared_core' in c['input']]
    require(len(named_cases)==4,'Named case count')
    named=[]
    for c in named_cases:
        i=c['input']
        result=run_named_fixture(sample,controls,hit=True,defend=i['defend'],heat=i['heat'],natural_critical=False)
        require(result['prepared']==i['prepared_core'],'Named preparation')
        require(result['final']==c['stage_model'],'Named final')
        require([result['core']['damage_core'],result['core']['hit_core']]==c['actual_bsnes'][4:6],'Named original core')
        named.append({'name':i['name'],'resolved':result['resolved'],'core':result['core'],'damage':result['final']['damage_result'],'flags':result['final']['result_flags']})
    return {'schema_version':1,'scope':'New host arithmetic checks against existing stored evidence; no new CPU/game observation',
        'saved_source_files':len(contents),'saved_core_cases_rechecked':18,'saved_final_cases_rechecked':77,
        'critical_selection_cases_within_final_77':10,'named_connections_within_final_77':4,
        'prepared_input_matches_saved':True,'new_game_runs':0,'rng_engine_executed':False,
        'natural_input_or_integration_proven':False,'named_resolved_hit_cases':named}

if __name__=='__main__':
    print(json.dumps(run_checks(),ensure_ascii=False,indent=2))
