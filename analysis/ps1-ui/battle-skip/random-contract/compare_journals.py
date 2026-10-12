#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline strict PRNG journal diagnostic; not a UI-skip acceptance decision. The trace producer must fulfill REPORT's coverage contract.
This never claims completeness solely from a self-consistent log.
"""
import argparse,json
from pathlib import Path
from inspect_random import need,step

def validate(j):
    need(j.get('schema')=='srw3-random-journal-v1','schema')
    need(j.get('coverage_verified') is True,'coverage is not verified')
    need(j.get('faults')==[],'observer faults')
    need(j.get('unfinished')==0,'unfinished call or store')
    need(j.get('start_boundary') and j.get('end_boundary'),'semantic boundaries required')
    state=j['start_seed'];step(state)
    draws=[];seeds=[]
    for i,e in enumerate(j['mutations'],1):
        need(e['ordinal']==i,'mutation ordinal gap/duplicate')
        need(e['before']==state,'mutation chain broken')
        kind=e['kind'];need(kind in ('rand','srand'),'unknown state owner')
        need(type(e['ra']) is int and 0<=e['ra']<2**32 and e['ra']%4==0,'return owner')
        need(e.get('post_store_verified') is True and e.get('return_verified') is True,'unverified completion')
        if kind=='rand':
            state,result=step(state)
            need(e['store_pc']==0xbfc06318,'rand writer')
            need(e['after']==state and e['v0']==result,'rand transition/return')
            draws.append((e['ra'],e['before'],e['after'],e['v0']))
        else:
            step(e['argument']);state=e['argument']
            need(e['store_pc']==0xbfc06330,'srand writer')
            need(e['after']==state,'srand argument/store')
            seeds.append((e['ra'],e['before'],e['after']))
    need(j['end_seed']==state,'end state')
    need(j['rand_entry_count']==j['rand_return_count']==len(draws),'rand coverage counts')
    need(j['srand_entry_count']==j['srand_return_count']==len(seeds),'srand coverage counts')
    need(j['state_write_count']==len(j['mutations']),'write coverage count')
    return {'draws':draws,'seeds':seeds,'ordered_mutations':[(e['kind'],e['ra'],e['before'],e['after'],e.get('v0')) for e in j['mutations']]}

def compare(a,b):
    va,vb=validate(a),validate(b)
    need((a['start_boundary'],a['end_boundary'])==(b['start_boundary'],b['end_boundary']),'semantic boundary mismatch')
    return {'schema':'srw3-random-journal-comparison-v1','diagnostic_only':True,'same_start_seed':a['start_seed']==b['start_seed'],'same_end_seed':a['end_seed']==b['end_seed'],'same_ordered_draws':va['draws']==vb['draws'],'same_draw_count':len(va['draws'])==len(vb['draws']),'same_reseed_events':va['seeds']==vb['seeds'],'strict_mutation_equivalence':a['start_seed']==b['start_seed'] and va['ordered_mutations']==vb['ordered_mutations'],'baseline_draw_count':len(va['draws']),'candidate_draw_count':len(vb['draws']),'warning':'Original counter-derived reseeds can differ with a shorter animation. Exact mutation identity is diagnostic, not an added UI-skip acceptance requirement. Preserve the original reseeding path; current-battle draw/result correctness and unexplained writes require separate checks.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);a=p.parse_args();print(json.dumps(compare(json.loads(a.baseline.read_text()),json.loads(a.candidate.read_text())),indent=2))
