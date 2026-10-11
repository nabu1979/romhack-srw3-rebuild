# SPDX-License-Identifier: MIT
"""Explicit, optimization-safe verification; publish only source, hashes and numbers."""
import argparse
import json
import struct
from pathlib import Path
from build_probe import (BASE, CANDIDATE_SHA, END, FLOW_FIELDS, GUARD, HERE, REGS, RESUME, RULES,
                         SLICES, SOURCE_SHA, START, make_cases, reject_aliases, require, sha)


def verify(source,paired_input,workdir,output):
    source,paired_input,workdir,output=map(Path,[source,paired_input,workdir,output])
    names=['probe.exe','probe-manifest.json','observed.json','run.json']
    inputs=[source,paired_input]+[workdir/name for name in names]
    paths=[output/'runtime-results.json',output/'slice-evidence.json']
    reject_aliases(inputs,paths)
    require(not any(p.exists() or p.is_symlink() for p in paths),'Refusing to overwrite existing verification results')
    original=source.read_bytes();pair_bytes=paired_input.read_bytes();fixture=(workdir/'probe.exe').read_bytes()
    m=json.loads((workdir/'probe-manifest.json').read_text());o=json.loads((workdir/'observed.json').read_text());run=json.loads((workdir/'run.json').read_text())
    require(sha(original)==SOURCE_SHA==m['source_sha256'],'Original identity changed')
    require(sha(pair_bytes)==m['paired_input_sha256'],'Paired input changed')
    require(sha((HERE.parent/'connection-design/design_core.py').read_bytes())==m['design_source_sha256'],'Candidate source changed')
    require(sha((RULES/'sfc/sfc_rules.py').read_bytes())==m['sfc_model_source_sha256'],'Independent SFC model changed')
    require(sha(fixture)==m['fixture_sha256'],'Fixture identity changed')
    candidate=fixture[START-BASE+2048:RESUME-BASE+2048]
    require(sha(candidate)==CANDIDATE_SHA==m['candidate_sha256'],'Fixture candidate mismatch')
    require(run['returncode']==0 and run['timed_out'] is False and run['interpreter'] is True,'Run was not a successful interpreter completion')
    require(o['pc']==int(m['done'],16),'Observer stopped at unexpected PC')
    cases=make_cases(json.loads(pair_bytes));require(cases==m['cases'],'Case manifest does not regenerate')
    require(o['starts']==len(cases)==len(o['cores'])==len(o['tail_returns']),'Case count mismatch')
    require(o['runtime_code_identity_verified'] is True and o['identity_checks']==2*len(cases)+1,'Runtime code identity checks incomplete')
    spans=[]
    for name,start,end,own_return in SLICES:
        src=original[start-BASE+2048:end-BASE+2048];dst=fixture[start-BASE+2048:end-BASE+2048]
        require(src==dst,'Copied original slice changed: '+name)
        if own_return:require(fixture[end-BASE+2048:end-BASE+2056]==struct.pack('<II',0x03e00008,0),'Missing own return outside slice')
        spans.append(dict(name=name,start=hex(start),end_exclusive=hex(end),bytes=len(src),sha256=sha(src),copied_byte_identical=True))
    require(sum(x['bytes'] for x in spans)==m['source_bytes_copied']==572,'Original slice budget differs')
    rows=[]
    for index,(c,r,tail) in enumerate(zip(cases,o['cores'],o['tail_returns'])):
        require(r['index']==index and r['core']==c['expected_core'],'Core output mismatch: '+c['name'])
        require(tail==c['expected_tail'],'Retained native tail mismatch: '+c['name'])
        require(r['s2']==0x51eb851f,'Tail reciprocal ABI mismatch')
        require(r['frame_unchanged'] is True and r['preserved_register_changes']==[],'Candidate ABI preservation failed')
        rows.append(dict(input=c,observed_core=r['core'],observed_tail=tail,sfc_model_match=c['independent_sfc_model'] is not None,
                         frame_unchanged=True,promised_gprs_unchanged=True,interpreter_cycles=r['interpreter_cycles'],passed=True))
    flow=dict(returned_damage=650,produced_primary=650,produced_secondary=650,raw_before_display=1500,
        queued_damage=650,secondary_after_route=0,display_after_first_step=1338,pending_after_first_step=488,
        raw_after_first_step=1500,display_after_drain=850,pending_after_drain=0,raw_before_commit=1500,
        raw_after_commit=850,primary_after_commit=650,secondary_after_commit=0,display_after_extra_steps=850,
        raw_after_extra_steps=850,pending_after_extra_steps=0,raw_guard_before=GUARD,raw_guard_after=GUARD,
        display_guard=GUARD,result_guard=GUARD&65535,queue_guard_before=GUARD,queue_guard_after=GUARD)
    require(set(flow)==set(FLOW_FIELDS) and o['flow']==flow,'Downstream flow or guard mismatch')
    # Independent deterministic presentation drain, no original-byte interpreter involved.
    pending,hp,steps=650,1500,0
    while pending:
        amount=max(pending>>2,1);pending-=amount;hp=max(0,hp-amount);steps+=1
    require(hp==850 and steps<=41,'Independent presentation model mismatch')
    require(source.read_bytes()==original and paired_input.read_bytes()==pair_bytes,'Input changed during verification')
    result=dict(schema_version=1,scope='Bounded MIPS damage candidate CPU oracle plus retained PS1 tail and one synthetic downstream consumption flow',
        all_passed=True,case_count=len(cases),sfc_model_case_count=sum(r['sfc_model_match'] for r in rows),
        representation_stress_case_count=sum(not r['sfc_model_match'] for r in rows),runtime_identity_checks=o['identity_checks'],
        runtime_code_identity_verified=True,source_sha256=SOURCE_SHA,paired_input_sha256=sha(pair_bytes),candidate_sha256=CANDIDATE_SHA,
        fixture_sha256=sha(fixture),original_and_paired_input_unchanged=True,original_boot_entry_executed=False,
        original_builders_executed=False,source_bytes_copied=572,cases=rows,flow=flow,presentation_steps_to_drain=steps,
        presentation_steps_to_drain_basis="Independent drain model; runtime observes fixed-schedule checkpoints, not every step",
        memory_preservation='1032-byte frame unchanged across candidate execution in all cases; candidate contains no store instructions',
        execution=run,limitations=[
            'Synthetic prepared SFC fields; original PS1 builders, live identity/level/terrain adapters and natural battle were not run',
            '650 is damage core for paired Amuro/Gundam/rifle L8 synthetic input, not a natural battle expectation',
            'Hit57 is only an existing SFC model value; hit chance, RNG and hit/miss were not implemented here',
            'Retained PS1 tail applies half and 10..65000 clamp; this is not complete SFC final damage semantics',
            'Ordinary result+4 to queue transfer and clearing are self-authored routing; original natural enqueue chain not exercised',
            'Downstream flow uses nonlethal positive damage; kill, absorption, critical, spirits and other special paths untested',
            'Emulator interpreter execution is not timing, dynarec, real-console, interrupt or full-game compatibility proof',
            'Shared original routine consumers include forecast/counter/AI; no permanent patch was applied',
            'Existing saves, snapshots, cards, maps and deployment data were not altered; private fresh blank emulator cards may be created',
            'SFC record field labels remain prior mappings; this run does not verify original UI labels'])
    output.mkdir(parents=True,exist_ok=True)
    paths[0].write_text(json.dumps(result,indent=2)+'\n')
    paths[1].write_text(json.dumps(dict(schema_version=1,source_sha256=SOURCE_SHA,slices=spans,
        candidate_start=hex(START),candidate_resume=hex(RESUME),candidate_span_bytes=RESUME-START,
        candidate_active_bytes=208,candidate_sha256=CANDIDATE_SHA,original_tail_end=hex(END),
        ordinary_route=m['ordinary_queue_routing'],runtime_identity_verified=True),indent=2)+'\n')
    return dict(all_passed=True,cases=len(rows),sfc_model_cases=result['sfc_model_case_count'],runtime_identity_checks=o['identity_checks'],flow_fields=len(flow),presentation_steps_to_drain=steps)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('source','paired_input','workdir','output'):p.add_argument(arg,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.source,a.paired_input,a.workdir,a.output),indent=2))
