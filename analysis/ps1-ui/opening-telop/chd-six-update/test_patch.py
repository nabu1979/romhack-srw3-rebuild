# SPDX-License-Identifier: MIT
"""Focused host-model check, NOT emulator or physical runtime validation.

Pass --support pointing to the unchanged archived build_hook (named
prologue_build_hook.py), audit_callback.py and mips_model.py.
"""
import argparse
import importlib
import json
import sys
from patch import callback, CHANGES

def check(support):
    sys.path.insert(0, support)
    generate = importlib.import_module('prologue_build_hook').generate
    run = importlib.import_module('audit_callback').run
    old, _, labels = generate()
    new = callback(old)
    cases = [({}, 1), ({'held':8}, 6), ({'held':8,'palette':1,'buffer':1},6),
             ({'held':8,'pressed':0x20},1), ({'held':8|0x800},1),
             ({'held':8,'signals':[7]},1), ({'held':8,'signals':[0,0,7]},3),
             ({'held':8,'script_pc':0x8016b939},1),
             ({'held':8,'skip_on_first':True},1),
             ({'held':8,'threads':1},1), ({'held':8,'threads':0},1),
             ({'held':8,'threads':-1},1), ({'held':8,'threads':17},1),
             ({'held':8,'helper_threads':[0]},2),
             ({'held':8,'change_threads':(3,3)},1),
             ({'held':0x90f},0)]
    for config, updates in cases:
        result = run(new,labels['update_end'],config)
        assert len(result['endpoints']) == updates, config
        assert result['renderer_calls'] == (0 if config.get('held')==0x90f else 1),config
        if not config.get('held',0)&8 or updates<=1:
            previous = run(old,labels['update_end'],config)
            for key in ('calls','endpoints','writes','vm_calls','renderer_calls'):
                assert result[key] == previous[key], (config,key)
    assert len(run(old,labels['update_end'],{'held':8})['endpoints'])==2
    # R1 release starts a fresh one-update callback; state/register preservation
    # and load/branch delay hazards are checked inside every model invocation.
    assert len(run(new,labels['update_end'],{})['endpoints'])==1
    for damaged in (new, bytes(len(old)),old[:-1]):
        try: callback(damaged)
        except ValueError: pass
        else: raise AssertionError('Wrong/reapplied callback accepted')
    return {'schema':'prologue-six-update-focused-v1','status':'PASS',
            'cases':len(cases),'old_fast_updates':2,'new_fast_updates':6,
            'normal_updates':1,'renderer_calls_per_normal_callback':1,
            'changed_words':len(CHANGES),'callback_bytes':len(new),
            'runtime_validated':False,
            'scope':'Synthetic MIPS-I execution with ABI-clobbering callees; not real game/BGM timing'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--support',required=True)
    print(json.dumps(check(p.parse_args().support),indent=2))
