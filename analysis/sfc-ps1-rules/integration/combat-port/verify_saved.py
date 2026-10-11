# SPDX-License-Identifier: MIT
"""Replay published numbers and hash declarations. Not private-byte/CPU reexecution."""
from pathlib import Path
import argparse, hashlib, json, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime-prototype'))
from build_probe import make_cases, require, CANDIDATE_SHA, SOURCE_SHA, FLOW_FIELDS, GUARD, sha

def load():
    d=HERE/'runtime-prototype/results'
    return {name:json.loads(path.read_text()) for name,path in {
        'pair':HERE/'dependencies/paired-input.json','manifest':d/'probe-manifest.json',
        'observed':d/'observed.json','runtime':d/'runtime-results.json','run':d/'run.json',
        'slices':d/'slice-evidence.json'}.items()}

def verify(data):
    pair,m,o,r,run,s=(data[k] for k in ['pair','manifest','observed','runtime','run','slices'])
    cases=make_cases(pair)
    require(len(cases)==42 and m['cases']==cases,'Cases differ from independent input/models')
    require(m['source_sha256']==r['source_sha256']==s['source_sha256']==SOURCE_SHA,'Source identity mismatch')
    require(m['candidate_sha256']==r['candidate_sha256']==s['candidate_sha256']==CANDIDATE_SHA,'Candidate identity mismatch')
    require(m['fixture_sha256']==r['fixture_sha256'],'Fixture hash declaration mismatch')
    require(m['paired_input_sha256']==r['paired_input_sha256']==sha((HERE/'dependencies/paired-input.json').read_bytes()),'Input hash mismatch')
    require(m['design_source_sha256']==sha((HERE/'connection-design/design_core.py').read_bytes()),'Design source differs')
    require(o['pc']==int(m['done'],16) and o['starts']==42,'Incomplete execution marker')
    require(o['identity_checks']==r['runtime_identity_checks']==85 and o['runtime_code_identity_verified'] is True and r['runtime_code_identity_verified'] is True,'Missing runtime identity observations')
    require(len(o['cores'])==len(o['tail_returns'])==len(r['cases'])==42,'Truncated observations')
    for i,(c,a,tail,row) in enumerate(zip(cases,o['cores'],o['tail_returns'],r['cases'])):
        require(a['index']==i and a['core']==c['expected_core']==row['observed_core'],'Core mismatch')
        require(tail==c['expected_tail']==row['observed_tail'],'Tail mismatch')
        require(a['s2']==0x51eb851f and a['frame_unchanged'] is True and a['preserved_register_changes']==[],'ABI mismatch')
        require(row['input']==c and row['passed'] is True and row['frame_unchanged'] is True and row['promised_gprs_unchanged'] is True,'Saved case classification differs')
        require(row['sfc_model_match']==(c['independent_sfc_model'] is not None),'SFC scope mismatch')
        require(row['interpreter_cycles']==a['interpreter_cycles'],'Diagnostic cycles mismatch')
    require(r['case_count']==42 and r['sfc_model_case_count']==39 and r['representation_stress_case_count']==3,'Coverage count mismatch')
    require(r['all_passed'] is True and r['original_and_paired_input_unchanged'] is True,'Incomplete result')
    require(run==r['execution'] and run['returncode']==0 and run['timed_out'] is False and run['interpreter'] is True,'Run status mismatch')
    require(run['retail_bios_used'] is False and run['game_save_or_disc_loaded'] is False,'Wrong execution scope')
    require(m['original_builders_executed'] is False and m['original_boot_entry_executed'] is False and m['existing_card_or_snapshot_loaded'] is False,'Unsupported natural execution declaration')
    require(r['flow']==o['flow'] and set(o['flow'])==set(FLOW_FIELDS),'Flow projection mismatch')
    flow=o['flow'];damage=cases[0]['expected_tail'];hp0=1500;pending=damage;hp=hp0;steps=0
    first=max(pending>>2,1)
    expected={'returned_damage':damage,'produced_primary':damage,'produced_secondary':damage,'raw_before_display':hp0,
      'queued_damage':damage,'secondary_after_route':0,'display_after_first_step':hp0-first,'pending_after_first_step':damage-first,
      'raw_after_first_step':hp0,'display_after_drain':hp0-damage,'pending_after_drain':0,'raw_before_commit':hp0,
      'raw_after_commit':hp0-damage,'primary_after_commit':damage,'secondary_after_commit':0,'display_after_extra_steps':hp0-damage,
      'raw_after_extra_steps':hp0-damage,'pending_after_extra_steps':0,'raw_guard_before':GUARD,'raw_guard_after':GUARD,
      'display_guard':GUARD,'result_guard':GUARD&65535,'queue_guard_before':GUARD,'queue_guard_after':GUARD}
    require(flow==expected,'Ownership/guard mismatch')
    while pending:
        step=max(pending>>2,1);pending-=step;hp-=step;steps+=1
    require(steps==r['presentation_steps_to_drain']==23 and hp==850,'Drain model mismatch')
    require('model' in r['presentation_steps_to_drain_basis'].lower(),'Model vs observation distinction missing')
    require(m['source_bytes_copied']==r['source_bytes_copied']==sum(x['bytes'] for x in s['slices'])==572,'Slice extent mismatch')
    require(len(m['slices'])==len(s['slices'])==6,'Slice list truncated')
    for a,b in zip(m['slices'],s['slices']):
        for key in ['name','start','end_exclusive','bytes','sha256','copied_byte_identical']:
            require(a[key]==b[key],'Slice declaration mismatch')
    return {'status':'PASS','cpu_cases':42,'sfc_model_domain':39,'representation_stress':3,'synthetic_consumption_flows':1,
        'runtime_identity_checks_declared':85,'downstream_fields':24,'drain_steps_model_only':23,
        'scope':'Public numeric/hash replay only. Actual private fixture/loaded-byte checking is separate. No new CPU run or natural battle.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);a=p.parse_args()
    text=json.dumps(verify(load()),indent=2)+'\n'
    if a.output:
        require(not a.output.exists() and not a.output.is_symlink(),'Output must be new')
        with a.output.open('x') as f:f.write(text)
    else:print(text,end='')
if __name__=='__main__':main()
