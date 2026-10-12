#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate already captured rand entry/return values; does not claim missing store coverage."""
import argparse,collections,hashlib,json
from pathlib import Path
from inspect_random import need,step

def check(blob, include_private_details=False):
    events=[json.loads(line) for line in blob.decode().splitlines()]
    need(all(b['seq']==a['seq']+1 for a,b in zip(events,events[1:])),'event sequence gap')
    start=next(e for e in events if e['kind']=='snapshot_restored');end=next(e for e in events if e['kind']=='slice_complete')
    need(start['seq']<end['seq'],'window order');state=start['state']['rng_seed'];pending=None;draws=[];seeds=0;ras=collections.Counter()
    for e in events:
        if not start['seq']<e['seq']<end['seq']:continue
        if e['kind']=='srand_entry':
            need(pending is None,'srand interleaved with pending rand; needs instruction-level trace')
            need(e['pc']==0xbfc06328 and e['ra']==0x80068ff4,'srand owner changed')
            need(e['seed_before']==state,'srand preceding boundary inconsistent')
            state=e['argument'];step(state);seeds+=1
        elif e['kind']=='rng_entry':
            need(pending is None,'nested rand needs stack-aware observer')
            need(e['pc']==0xbfc062fc and e['seed_before']==state,'rand entry state or entry address')
            pending=e
        elif e['kind']=='rng_return':
            need(pending is not None,'return without entry')
            need(e['ordinal']==pending['ordinal']==len(draws)+1,'rand ordinal')
            need(e['return_pc']==pending['return_pc']==e['pc'],'rand return owner')
            need(e['seed_before']==pending['seed_before'],'rand entry/return seed')
            predicted,value=step(pending['seed_before'])
            need(e['seed_after']==predicted and e['value']==value,'rand transition or return mismatch')
            state=predicted;ra=e['return_pc'];ras[f'{ra:08X}']+=1
            draws.append({'ordinal':e['ordinal'],'frame':e['frame'],'entry_pc':'BFC062FC','return_pc':f'{ra:08X}','callsite':f'{ra-8:08X}','seed_before':e['seed_before'],'seed_after':e['seed_after'],'return_value':e['value'],'cycles_entry':pending['cycles'],'cycles_return':e['cycles'],'entry_seq':pending['seq'],'return_seq':e['seq']});pending=None
    need(pending is None,'unfinished rand');need(state==end['state']['rng_seed'],'final boundary seed mismatch')
    result={'schema':'srw3-existing-random-trace-check-v1','source_events_sha256':hashlib.sha256(blob).hexdigest(),'new_guest_execution':False,'passed':True,'rand_pairs':len(draws),'srand_entries':seeds,'all_recorded_rand_transitions_and_returns_match':True,'all_recorded_srand_arguments_match_next_observed_seed_boundary':True,'state_write_coverage_verified':False,'srand_post_store_coverage_verified':False,'unknown_writer_absence_proven':False,'owner_return_counts':dict(ras),'phase_draw_counts':{'calculation':sum(d['return_pc']!='800D3B58' for d in draws),'result_script':sum(d['return_pc']=='800D3B58' for d in draws)},'limits':['This checks every recorded pair and the seed boundary chain, not unrecorded activity between hooks.','No BIOS state-write watch or direct post-srand hook in source run; do not set coverage_verified=true for compare_journals.','Counts apply to this one original prompt-to-outer-return execution, not all battles.']}
    press=next((e for e in events if e['kind']=='controller' and e.get('down') and start['seq']<e['seq']<end['seq']),None)
    if press is not None:
        wait=[e for e in events if start['seq']<e['seq']<press['seq']]
        reseeds=[e for e in wait if e['kind']=='srand_entry']
        result['preinput_prompt_wait_aggregate']={
            'window':'restoration to first controller press, excluding the press',
            'srand_entries':len(reseeds),
            'distinct_seed_arguments':len({e['argument'] for e in reseeds}),
            'rand_entries':sum(e['kind']=='rng_entry' for e in wait),
            'prompt_input_entries':sum(e['kind']=='point' and e.get('label')=='prompt_input_entry' for e in wait),
            'all_reseed_branch_flag_bit_20_clear':bool(reseeds) and all(e['state']['loop_flags']&0x20==0 for e in reseeds),
            'seed_arguments_increase_by_one_between_recorded_entries':len(reseeds)>1 and all(b['argument']==a['argument']+1 for a,b in zip(reseeds,reseeds[1:])),
            'alternative_input_timing_experiment_run':False,
            'input_timing_effect_classification':'Inference from original counter-based reseeding and observed pre-input progression; no alternate-timing comparison run.'}
    if include_private_details:
        result.update(start_seed=start['state']['rng_seed'],end_seed=state,end_frame=end['frame'],end_reason=end['reason'],draws=draws)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('events',type=Path);p.add_argument('--output',type=Path);p.add_argument('--private-details',type=Path,help='Optional detailed output; path must be in a private directory, never the publication allowlist');a=p.parse_args();blob=a.events.read_bytes();r=check(blob);t=json.dumps(r,indent=2)+'\n'
    if a.private_details:
        need('private' in a.private_details.resolve().parts,'Detailed output requires a private directory')
        need(not a.output or a.private_details.resolve()!=a.output.resolve(),'Public and private output must differ')
        a.private_details.write_text(json.dumps(check(blob,include_private_details=True),indent=2)+'\n')
    if a.output:a.output.write_text(t)
    else:print(t,end='')
