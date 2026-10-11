# SPDX-License-Identifier: MIT
"""Portable read-only verification; emits numeric/hash evidence, no game bytes."""
import argparse, json, tempfile
from pathlib import Path
from build_fixture import build, require, sha, cases, SOURCE_SHA
import sfc_candidate
SFC_SOURCE_SHA='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
SFC_FIELDS=['damage_result', 'result_flags', 'rng_pointer', 'unchanged_current_hp', 'core_damage', 'core_hit']
SFC_SPAN_HASHES={'weapon_prepare': 'b0c25049fc1e3282a0c70794c0f20d5f97f27e4b8156f1eca1f3491f6d1bc024', 'prepared_core': 'dd934e2372991e242de78aa3f833cd84841e791cc818af56af0799f32104fd18', 'caller_core_action_hit_order': 'e95b1f9790c29b993c5f78ed86dedc450cf64e7a6f7096822c5fc656854f4608', 'defend_half': '3e017e8ef35b74e3c41ae8ba0d55f76bad3e7d4855275a29de509c14a88d74be', 'normal_full_resolution': '6da585e75a208f5a9b8c5378219b619ced45a3b29fbd10ae685bf2bed82c20e3', 'critical_decision': '7182fd220067f83f58d553941bd7c4a42c177ae8935ab25d239150dabf51389e', 'critical_double_cap': '1fe68f3d94d7e1619fe07a982bd7c1aa983abe60d9de08c87c32c44370e947f5', 'hit_minimum_one': '5a42dd8e370ca1127ca00dc32d135eaee406cafcc5288eb6c84c7321e04aa4d9', 'special_hp_cap': '0cddba7906e0f56ccea72c20beadceac405eaefb03da1a7a96a2cff03bd310b6', 'counter_critical_and_tail': '392a9f5bd64c5734acb29a9dae026dd87542cf57753b8c16f445b7014bfce8e8', 'heat_setter': 'f4f26bccfe01da2ab158519af0ec213e013da0f0835c6ef0bf070b40fc56ebe9', 'rng': '255e41d22b530f435b2a7be3d94ee67e9575cc68f8ebe591bdedf478156e7b3e', 'multiply8': '4c2db5802b989d67d3887b95df000a335019cf0f931f6f8dbdbb2aa75d2db91f', 'multiply16x8': '3a3736c090ff58cc879f1c73f37c19455472b8879afe91782c33850e7e39acde', 'multiply16x16': '6664ce0ef734f71afc78856b5ef1ece951eab86853146bc774247b1bb94efd40', 'divide32x16': '51b43e3287d96b73de35ba64d10bdfa1801c5f76f12039199c89ebc361f52566', 'divide100': '7d3c329a9de44be925ab40ffc17e23ba421366398478662ed93f0e7a48caffc6', 'selected_weapon_pointer': '2ce7e38ddcdc6aca29f9449b2e078e57023dfacb0522ba57b7d34107d42a75e0', 'selected_weapon_record': '2e3647ff2e7cd00c558c11248c990d84062c51685667ebc9717ca2f4af013ff0', 'joint_terrain_coefficients': '6c7a5ca4ea7cd489b3f1b1cff1e2af195760834710a9a8e98e8a001da1695c38', 'weapon_terrain_coefficients': '2790d0191d9ee3fff488d76b33b842c08bf71b8a897d5dd4139d8396d37eeb7b', 'size_coefficients': '3c9248b7ecf3072319df97563490758d80eb5bedcb6837c079cf03adc2879b30'}

def verify_observations(manifest,observed):
    cc=cases();sc=sfc_candidate.make_cases()
    require(manifest['cases']==cc,'Cases differ from current reference')
    require(manifest['sfc_candidate']['cases']==sc,'SFC cases differ from current reference')
    require(observed.get('native_hp_unchanged') is True and observed.get('native_result_guard_unchanged') is True and observed.get('native_postcore_finishes')==len(cc),'Native HP/guard boundary unverified')
    require(observed.get('runtime_code_identity_verified') is True,'No runtime identity evidence')
    require(observed.get('identity_checks')==len(cc)+1,'Wrong identity check count')
    require(observed.get('sfc_candidate_registers_preserved') is True,'No candidate register proof')
    require(observed.get('sfc_candidate_starts')==len(sc),'Wrong candidate invocation count')
    counts={'barrier_neutral':len(cc),
            'half_special_neutral':sum(c['result_flags']&0x30!=0x20 for c in cc),
            'evasion_special_neutral':sum(c['result_flags']&0x30!=0x10 for c in cc)}
    require(observed.get('neutral_adapter_calls')==counts,'Unexpected special adapter call count')
    require(len(observed['cases'])==len(cc),'Wrong PS1 case count')
    require(len(observed['sfc_cases'])==len(sc),'Wrong SFC candidate case count')
    for index,(c,r) in enumerate(zip(cc,observed['cases'])):
        expected=dict(c['expected'],tail_return=c['expected_tail'],index=index)
        require(set(r)==set(expected),'Wrong PS1 observation fields')
        for k,v in expected.items():
            require(type(r[k]) is int and r[k]==v,'PS1 mismatch '+c['name']+': '+k)
    for index,(c,r) in enumerate(zip(sc,observed['sfc_cases'])):
        expected=dict(c['expected'],index=index)
        require(set(r)==set(expected),'Wrong SFC observation fields')
        for k,v in expected.items():
            require(type(r[k]) is int and r[k]==v,'SFC mismatch '+c['name']+': '+k)
    return dict(ps1_case_count=len(cc),ps1_passed=len(cc),sfc_candidate_cases=len(sc),sfc_candidate_passed=len(sc),
                identity_checks=observed['identity_checks'],neutral_adapter_calls=counts)

def validate_sfc_report(source):
    require(source.get('source_sha256')==SFC_SOURCE_SHA,'Wrong owned SFC source revision')
    require(source.get('source_unchanged_after_run') is True,'SFC input immutability unverified')
    require(source.get('output_fields')==SFC_FIELDS,'Wrong SFC output schema')
    require(type(source.get('passed')) is int and type(source.get('case_count')) is int and
            source['passed']==source['case_count']==len(source['cases']),'SFC source run incomplete')
    require(set(source.get('spans',{}))==set(SFC_SPAN_HASHES),'SFC retained span set differs')
    for name,expected in SFC_SPAN_HASHES.items():
        span=source['spans'][name]
        require(span.get('unchanged') is True and span.get('source_sha256')==expected and
                span.get('fixture_sha256')==expected,'SFC retained span mismatch: '+name)
    for c in source['cases']:
        for key in ('expected','actual_bsnes'):
            values=c.get(key)
            require(type(values) is list and len(values)==len(SFC_FIELDS) and
                    all(type(v) is int and 0<=v<=65535 for v in values),'Malformed SFC numeric observation')
        require(c.get('passed') is True and c['expected']==c['actual_bsnes'],'SFC source mismatch')

def compare_bsnes(path,manifest,observed):
    raw=Path(path).read_bytes();source=json.loads(raw)
    validate_sfc_report(source)
    fields=source['output_fields'];keys=['core','hp','hit','defend','critical','heat']
    lut={tuple(c[k] for k in keys):(c,r) for c,r in zip(manifest['sfc_candidate']['cases'],observed['sfc_cases'])}
    rows=[];projected=set()
    for original in source['cases']:
        require(original['passed'] is True and original['expected']==original['actual_bsnes'],'SFC source mismatch')
        c=original['input'];obs=dict(zip(fields,original['actual_bsnes']))
        # Critical/heat here are already-resolved final-boundary inputs; RNG is not ported.
        key=(c['core_damage'],c['current_hp'],int(c['hit']),int(c.get('defend',False)),int(c.get('critical',False)),int(c.get('heat',False)))
        require(key in lut,'SFC source vector missing from MIPS candidate: '+c['name'])
        candidate,r=lut[key];projected.add(key)
        require(r['damage']==obs['damage_result'] and r['kill_flag']==(obs['result_flags']&0x8000),'Cross-CPU mismatch: '+c['name'])
        rows.append(dict(sfc_case=c['name'],candidate_case=candidate['name'],damage=r['damage'],kill_flag=r['kill_flag']))
    return dict(sfc_report_sha256=sha(raw),sfc_source_sha256=source['source_sha256'],
                sfc_fixture_sha256=source['fixture_sha256'],source_cpu_cases_matched=len(rows),
                distinct_final_input_projections=len(projected),rows=rows,
                scope='Only final damage and kill marker with explicit resolved hit/critical/heat inputs. SFC RNG and all result-flag translations remain external.')

def verify_public_report(report,sfc_results=None):
    """Recheck published numeric evidence only; no EXE or emulator is used.

    This validates the report against current models/candidate and, optionally,
    a pinned SFC source-CPU report. It does not recreate private execution.
    """
    require(report.get('source_sha256')==SOURCE_SHA,'Wrong PS1 source revision')
    require(report.get('source_unchanged') is True,'PS1 source immutability missing')
    manifest={'cases':[r['input'] for r in report['ps1_cases']],
              'sfc_candidate':{'cases':[r['input'] for r in report['sfc_cases']]}}
    observed=dict(report['runtime_evidence'],cases=[r['observed'] for r in report['ps1_cases']],
                  sfc_cases=[r['observed'] for r in report['sfc_cases']])
    summary=verify_observations(manifest,observed)
    for k,v in summary.items():require(report[k]==v,'Public numeric summary mismatch: '+k)
    code=sfc_candidate.generate()
    require(report['candidate']['sha256']==sha(code) and report['candidate']['bytes']==len(code),'Public candidate identity mismatch')
    if sfc_results:
        cross=compare_bsnes(sfc_results,manifest,observed)
        require(report.get('cross_cpu')==cross,'Public cross-CPU projection mismatch')
    return dict(mode='Published numeric/model recheck only; no private bytes or emulator rerun',**summary,
                cross_cpu_rechecked=bool(sfc_results))

def verify(source,workdir,sfc_results=None):
    source=Path(source);root=Path(workdir);raw=(root/'probe-manifest.json').read_bytes();manifest=json.loads(raw)
    observed_raw=(root/'observed.json').read_bytes();observed=json.loads(observed_raw)
    require(sha(source.read_bytes())==SOURCE_SHA,'Wrong original source')
    # Reconstruct in a fresh temporary private directory from the current self-authored sources.
    with tempfile.TemporaryDirectory(prefix='ps1-final-reverify-') as tmp:
        target=Path(tmp)/'fixture';fresh=build(source,target)
        for name in ('probe.exe','probe-manifest.json','probe-cases.lua'):
            require((root/name).read_bytes()==(target/name).read_bytes(),'Fixture reproduction mismatch: '+name)
    require(fresh==manifest,'Manifest mismatch')
    run=json.loads((root/'run.json').read_text())
    require(run.get('returncode')==0 and run.get('timed_out') is False and run.get('interpreter') is True,'Runtime incomplete')
    summary=verify_observations(manifest,observed)
    report=dict(schema_version=1,**summary,source_sha256=SOURCE_SHA,source_unchanged=True,
        fixture_sha256=manifest['fixture_sha256'],observed_sha256=sha(observed_raw),manifest_sha256=sha(raw),
        openbios_sha256=run['openbios_sha256'],source_bytes_copied=manifest['source_bytes_copied'],
        runtime_evidence={k:v for k,v in observed.items() if k not in ('cases','sfc_cases')},
        source_audit=manifest['source_audit'],candidate={k:v for k,v in manifest['sfc_candidate'].items() if k!='cases'},
        exact_fixture_reproduced=True,sfc_candidate_registers_preserved=True,native_hp_unchanged=True,native_result_guard_unchanged=True,
        ps1_cases=[dict(input=c,observed=r) for c,r in zip(manifest['cases'],observed['cases'])],
        sfc_cases=[dict(input=c,observed=r) for c,r in zip(manifest['sfc_candidate']['cases'],observed['sfc_cases'])],
        limits=['Prepared native tail and actual postcore only; full original input builders are not executed',
                'Three special helpers are neutral self-authored return-zero adapters; no special ability classification',
                'Native postcore conditional arithmetic is tested; hit and critical RNG production are excluded',
                'SFC candidate is standalone explicit-register arithmetic; no live adapter, original result flag translation, or permanent splice',
                'Original data, disc, saves, maps, deployment and retail startup were not loaded or changed'])
    if sfc_results:report['cross_cpu']=compare_bsnes(sfc_results,manifest,observed)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('workdir',type=Path);p.add_argument('output',type=Path);p.add_argument('--sfc-results',type=Path);a=p.parse_args()
    require(not a.output.exists() and not a.output.is_symlink(),'Output must be new')
    report=verify(a.source,a.workdir,a.sfc_results)
    with a.output.open('x') as f:f.write(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('ps1_case_count','sfc_candidate_cases','fixture_sha256')},indent=2))
