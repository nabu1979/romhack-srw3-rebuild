# SPDX-License-Identifier: MIT
"""Replay bounded public numeric evidence. No original input or emulator is used."""
from pathlib import Path
import argparse, importlib.util, json, sys
HERE=Path(__file__).resolve().parent


def require(ok,message):
    if not ok:raise ValueError(message)


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


sys.path.insert(0,str(HERE/'ps1-final'))
PS1=module('boundary_ps1_verify',HERE/'ps1-final/verify_fixture.py')
SFC=module('boundary_sfc_model',HERE/'sfc-final/final_damage.py')
sys.path.insert(0,str(HERE/'live-adapter'))
LIVE=module('boundary_live_verify',HERE/'live-adapter/verify.py')
COMPARE=module('boundary_comparison',HERE/'comparison/compare_boundaries.py')


def load():
    return {key:json.loads((HERE/path).read_text()) for key,path in {
        'sfc':'sfc-final/final-runtime-results.json',
        'ps1':'ps1-final/final-runtime-results.json',
        'live':'live-adapter/evidence.json',
        'comparison':'comparison/results.json'}.items()}


def validate_sfc_rows(d):
    PS1.validate_sfc_report(d)
    require(d['case_count']==d['passed']==len(d['cases'])==77,'Wrong original SFC coverage')
    runtime=d['frontend_runtime']
    require(runtime['done'] is True and runtime['frames']<=20,'Incomplete SFC execution')
    require(runtime['configuration_readback_verified'] is True and runtime['sa1_present'] is False
            and runtime['research_enabled'] is False,'Wrong SFC frontend configuration')
    paired=0
    for row in d['cases']:
        c=row['input']
        ar,al,dr,dl=c.get('reaction_inputs',[73,145,73,145])
        critical=SFC.critical_outcome(attacker_reaction=ar,attacker_limit=al,
            defender_reaction=dr,defender_limit=dl,attacker_flag_0100=c.get('flag0100',False),
            heat=c['heat'],rng_word=c['raw_critical'])
        require(critical==row['critical_model'],'SFC critical model differs')
        if c['hit']:require(critical['critical']==c.get('critical',False),'Resolved critical differs')
        stage=SFC.ordinary_final(**{k:c[k] for k in
            ('core_damage','current_hp','hit','defend','critical','raw_u16_boundary') if k in c})
        require(stage==row['stage_model'],'SFC final model differs')
        hit_core=57 if 'prepared_core' in c else 0
        if 'prepared_core' in c:
            require(c['prepared_core']==SFC.PAIRED_CORE and c['core_damage']==650,'Paired core input differs')
            paired+=1
        expected=[stage['damage_result'],stage['result_flags'],
                  2*(1+(critical['rng_draws'] if c['hit'] else 0)),c['current_hp'],c['core_damage'],hit_core]
        require(row['expected']==row['actual_bsnes']==expected,'SFC numeric row differs')
    require(paired==4,'Wrong original core-to-final group')


def validate(data):
    validate_sfc_rows(data['sfc'])
    ps=PS1.verify_public_report(data['ps1'])
    require(ps['ps1_case_count']==ps['ps1_passed']==94,'Wrong native PS1 coverage')
    require(ps['sfc_candidate_cases']==ps['sfc_candidate_passed']==183,'Wrong candidate coverage')
    cross=data['ps1']['cross_cpu']
    require(cross['source_cpu_cases_matched']==77 and cross['distinct_final_input_projections']==70,
            'Wrong cross-CPU projection count')
    # Compare current in-memory reports as well as their independently stored file hashes.
    keys=('core','hp','hit','defend','critical','heat')
    lut={tuple(r['input'][k] for k in keys):(r['input'],r['observed']) for r in data['ps1']['sfc_cases']}
    cross_rows=[]; projected=set()
    for row in data['sfc']['cases']:
        c=row['input']; key=(c['core_damage'],c['current_hp'],int(c['hit']),int(c.get('defend',False)),
                             int(c.get('critical',False)),int(c['heat']))
        require(key in lut,'Original SFC input missing from candidate')
        candidate,obs=lut[key]; actual=row['actual_bsnes'];projected.add(key)
        require((obs['damage'],obs['kill_flag'])==(actual[0],actual[1]&0x8000),'Cross-CPU result differs')
        cross_rows.append(dict(sfc_case=c['name'],candidate_case=candidate['name'],damage=obs['damage'],kill_flag=obs['kill_flag']))
    require(len(projected)==70,'SFC projection cardinality differs')
    require(cross['rows']==cross_rows,'Published cross-CPU rows differ')
    require(cross['sfc_source_sha256']==data['sfc']['source_sha256'] and cross['sfc_fixture_sha256']==data['sfc']['fixture_sha256'],'Cross-CPU source identity differs')
    live=LIVE.validate_public(data['live'])
    require(data['comparison']==COMPARE.build(),'Same-core boundary comparison differs')
    return {'status':'PASS','sfc_original_cpu_cases':77,'ps1_original_slice_cases':94,
        'sfc_final_candidate_cpu_cases':183,'cross_cpu_rows':77,'cross_cpu_unique_inputs':70,
        'same_core_model_comparisons':13,'live_native_reconstructed_damage':[336,326],
        'live_sfc_adapter_ready':False,
        'scope':'Public scalar/model replay only; no new CPU/game execution, original-byte authentication, or natural port integration.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);a=p.parse_args()
    data=load();result=validate(data)
    PS1.verify_public_report(data['ps1'],HERE/'sfc-final/final-runtime-results.json')
    text=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if a.output:
        require(not a.output.exists() and not a.output.is_symlink(),'Output must be new')
        with a.output.open('x') as f:f.write(text)
    else:print(text,end='')
if __name__=='__main__':main()
