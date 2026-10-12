# SPDX-License-Identifier: MIT
"""Read-only finite A/B adjudication. Never compares full RAM or changes RNG."""
import argparse
import json
from pathlib import Path
from run_runtime import within,read_json,sha,RANGES
from prepare_plan import need

STATE_FIELDS=('initialized','parameter','opcode','depth','prefix','event_continuation','cd_pending','cd_state','raw_pointer','unit_pointer','scenario_pointer','state_pointer')
BOUNDARIES=['before-animation-1','animation-return-1','before-commit-1','after-commit-1','outer-return']

def events(directory):return [json.loads(x)for x in(directory/'events.jsonl').read_text().splitlines()]
def captures(events,name):return [e for e in events if e['kind']=='capture'and e.get('name')==name]
def draw_window(events):
    start=captures(events,'before-calculate-1');end=captures(events,'before-animation-1')
    need(len(start)==len(end)==1 and start[0]['seq']<end[0]['seq'],'One current calculation interval')
    return [dict(owner=e['call']['ra'],value=e['value'],seed_before=e['call']['seed_before'],seed_after=e['seed_after'])for e in events if e['kind']=='rng_return'and e['call']['kind']=='rand'and start[0]['seq']<e['seq']<end[0]['seq']]

def full_rand_window(rows):
    start=[e for e in rows if e['kind']=='rng_window_start'];end=[e for e in rows if e['kind']=='rng_window_end']
    need(len(start)==len(end)==1 and start[0]['seq']<end[0]['seq'],'One entire selected battle RNG interval')
    draws=[dict(owner=e['call']['ra'],value=e['value'],seed_before=e['call']['seed_before'],seed_after=e['seed_after'])for e in rows if e['kind']=='rng_return'and e['call']['kind']=='rand'and start[0]['seq']<e['seq']<end[0]['seq']]
    totals=end[0]['totals'];need(len(draws)>0 and all(totals['rand_'+part]==len(draws)for part in('entry','write','return')),'Every current-window rand call/store/return accounted for')
    return draws

def semantic_state(info):
    state=info['state'];need(all(k in state for k in STATE_FIELDS),'Complete existing boundary semantic fields')
    view={k:state[k]for k in STATE_FIELDS}
    if view['prefix']=={}:view['prefix']=[] # Existing Lua JSON empty-table encoding.
    need(isinstance(view['prefix'],list)and len(view['prefix'])==view['depth'],'Exact VM prefix/depth')
    need(state['vm_argument']==view['parameter']and state['vm_opcode']==view['opcode']and state['vm_depth']==view['depth'],'VM field aliases are internally consistent')
    return view

def semantic_capture_names(rows):
    start=next(e['seq']for e in rows if e['kind']=='rng_window_start');end=next(e['seq']for e in rows if e['kind']=='rng_window_end')
    names=[e['name']for e in rows if e['kind']=='capture'and start<e['seq']<end]
    need(len(names)==len(set(names))and all(n in names for n in BOUNDARIES),'Same finite unique semantic capture set')
    return names

def compare(circle,square):
    dirs=[within(circle),within(square)];cfgs=[read_json(d/'config.json')for d in dirs];runs=[read_json(d/'run.json')for d in dirs]
    need([c['case']for c in cfgs]==['circle','square']and all(c['execution_mode']=='branch'for c in cfgs),'One circle and one square branch')
    need(all(r['passed']and r['protected_inputs_unchanged']for r in runs),'Both bounded runs completed; unsupported fallback is inconclusive')
    need(cfgs[0]['lineage']==cfgs[1]['lineage'],'Exactly the same new-native prompt lineage and owner assumptions')
    evs=[events(d)for d in dirs];draws=[draw_window(es)for es in evs];full_draws=[full_rand_window(es)for es in evs]
    result=dict(schema='native-square-one-battle-ab-comparison-v1',passed=False,scope='one observed supported surviving pair',
        full_ram_equality_claimed=False,future_rng_identity_required=False,future_rng_compensation=False,
        same_snapshot_sha256=cfgs[0]['lineage']['snapshot_sha256'],current_calculation_draws=draws,
        current_calculation_draws_match=bool(draws[0])and draws[0]==draws[1],
        entire_battle_rand_returns=full_draws,entire_battle_rand_counts=[len(x)for x in full_draws],
        entire_battle_rand_returns_match=full_draws[0]==full_draws[1],boundaries={},semantic_boundaries={},differences=[])
    capture_names=[semantic_capture_names(es)for es in evs]
    result['semantic_capture_sequences_match']=capture_names[0]==capture_names[1]
    if not result['semantic_capture_sequences_match']:result['differences'].append(dict(owner='semantic capture sequence',circle=capture_names[0],square=capture_names[1]))
    for name in sorted(set(capture_names[0])&set(capture_names[1])):
        states=[semantic_state(read_json(d/(name+'.json')))for d in dirs]
        matching={k:states[0][k]==states[1][k]for k in STATE_FIELDS};result['semantic_boundaries'][name]=matching
        for key,equal in matching.items():
            if not equal:result['differences'].append(dict(boundary=name,owner=key,circle=states[0][key],square=states[1][key],classification='unresolved existing semantic capture difference'))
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
    result['passed']=result['current_calculation_draws_match']and result['entire_battle_rand_returns_match']and not result['differences']and result['square_faster']
    result['game_safety_certified']=False
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--circle',type=Path,required=True);p.add_argument('--square',type=Path,required=True);a=p.parse_args()
    print(json.dumps(compare(a.circle,a.square),indent=2))
