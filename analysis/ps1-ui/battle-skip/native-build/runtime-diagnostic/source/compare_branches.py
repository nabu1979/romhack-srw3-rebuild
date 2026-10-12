# SPDX-License-Identifier: MIT
"""Read-only finite A/B adjudication. Never compares full RAM or changes RNG."""
import argparse
import json
from pathlib import Path
from run_runtime import within,read_json,sha,RANGES
from prepare_plan import need

BOUNDARIES=['before-animation-1','animation-return-1','before-commit-1','after-commit-1','outer-return']

def events(directory):return [json.loads(x)for x in(directory/'events.jsonl').read_text().splitlines()]
def captures(events,name):return [e for e in events if e['kind']=='capture'and e.get('name')==name]
def draw_window(events):
    start=captures(events,'before-calculate-1');end=captures(events,'before-animation-1')
    need(len(start)==len(end)==1 and start[0]['seq']<end[0]['seq'],'One current calculation interval')
    return [dict(owner=e['call']['ra'],value=e['value'],seed_before=e['call']['seed_before'],seed_after=e['seed_after'])for e in events if e['kind']=='rng_return'and e['call']['kind']=='rand'and start[0]['seq']<e['seq']<end[0]['seq']]

def compare(circle,square):
    dirs=[within(circle),within(square)];cfgs=[read_json(d/'config.json')for d in dirs];runs=[read_json(d/'run.json')for d in dirs]
    need([c['case']for c in cfgs]==['circle','square']and all(c['execution_mode']=='branch'for c in cfgs),'One circle and one square branch')
    need(all(r['passed']and r['protected_inputs_unchanged']for r in runs),'Both bounded runs completed; unsupported fallback is inconclusive')
    need(cfgs[0]['lineage']==cfgs[1]['lineage'],'Exactly the same new-native prompt lineage and owner assumptions')
    evs=[events(d)for d in dirs];draws=[draw_window(es)for es in evs]
    result=dict(schema='native-square-one-battle-ab-comparison-v1',passed=False,scope='one observed supported surviving pair',
        full_ram_equality_claimed=False,future_rng_identity_required=False,future_rng_compensation=False,
        same_snapshot_sha256=cfgs[0]['lineage']['snapshot_sha256'],current_calculation_draws=draws,
        current_calculation_draws_match=bool(draws[0])and draws[0]==draws[1],boundaries={},differences=[])
    for name in BOUNDARIES:
        memory=[(d/(name+'.ram')).read_bytes()for d in dirs];need(all(len(x)==0x200000 for x in memory),'Full diagnostic capture available, only owned slices compared')
        result['boundaries'][name]={}
        for owner,a,b in RANGES:
            equal=memory[0][a-0x80000000:b-0x80000000]==memory[1][a-0x80000000:b-0x80000000]
            result['boundaries'][name][owner]=equal
            if not equal:result['differences'].append(dict(boundary=name,owner=owner,classification='unresolved owned-state difference; inspect bytes/semantic owner before adjudication'))
    terminal=[]
    for es in evs:
        rng=[e for e in es if e['kind']=='rng_window_end'];native=[e for e in es if e['kind']=='native_observer_summary'];done=[e for e in es if e['kind']=='one_battle_complete']
        need(len(rng)==1 and native and len(done)==1,'Complete current-window RNG/native/one-commit evidence')
        need(native[-1]['abi_complete']and done[0]['battle_counts']['commit']==1,'No unresolved ABI difference and one commit')
        terminal.append(dict(terminal_seed=rng[0]['terminal_seed'],rand_totals=rng[0]['totals'],
            original_reseed_sources=[dict(flags=e['flags'],seed_source=e['seed_source'],sdk_counter=e['sdk_counter'])for e in es if e['kind']=='reseed_source']))
    result['terminal_random_diagnostics']=terminal
    result['terminal_seed_equal']=terminal[0]['terminal_seed']==terminal[1]['terminal_seed']
    result['terminal_seed_difference_classification']='equal'if result['terminal_seed_equal']else'Not automatically excused: inspect recorded unchanged counter-source/reseed path; future identity is a separate diagnostic'
    frames=[r['status']['frame']for r in runs];result['vsync_to_same_outer_return']=dict(circle=frames[0],square=frames[1]);result['square_faster']=frames[1]<frames[0]
    result['passed']=result['current_calculation_draws_match']and not result['differences']and result['square_faster']
    result['game_safety_certified']=False
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--circle',type=Path,required=True);p.add_argument('--square',type=Path,required=True);a=p.parse_args()
    print(json.dumps(compare(a.circle,a.square),indent=2))
