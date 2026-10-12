# SPDX-License-Identifier: MIT
"""Validate the one original replay and export numeric/hash evidence only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

OBS='65619977a555d38cf3f5897e7f03f52efafb08ff28273aa73288436ccd4f1289'
SNAP='12672608d907bfc2dc926cf8c33fe705ca46f4184cbd0f2bbb625b354553a627'

def check(ok,message):
    if not ok:raise ValueError(message)
def digest(b):return hashlib.sha256(b).hexdigest()
def rand(seed):
    after=(seed*0x41c64e6d+0x3039)&0xffffffff
    return after,(after>>16)&0x7fff

def validate_events(es):
    check(bool(es),'Empty events')
    check([e['seq']for e in es]==list(range(1,len(es)+1)),'Event sequence gap')
    check(all(a['frame']<=b['frame']for a,b in zip(es,es[1:])),'Frame order')
    check(es[0]['kind']=='observer_armed','Missing observer arm')
    restores=[e for e in es if e['kind']=='snapshot_restored'];check(len(restores)==1 and restores[0]['frame']==0,'Restore contract')
    ends=[e for e in es if e['kind']=='slice_complete'];check(len(ends)==1 and ends[0]is es[-1],'Completion contract')
    end=ends[0];check(end.get('stop_fetch')==0x800173b1 and end['frame']==2379,'Wrong normal stop')
    check(end['pending_after']=={},'Unresolved after-store hooks')
    counts=Counter(e['label']for e in es if e['kind']=='point')
    check(dict(counts)==end['point_counts'],'Point counts not backed by events')
    for label,n in [('calculate_command_entry',1),('producer_entry',2),('calculation_store',2),('commit_command_entry',1),('raw_hp_store',2),('normal_enqueue_entry',2),('display_hp_store',42)]:
        check(counts[label]==n,'Unexpected '+label)
    check(sum(e['kind']=='write'for e in es)==end['writes'],'Write count mismatch')
    entries=[e for e in es if e['kind']=='rng_entry'];returns=[e for e in es if e['kind']=='rng_return']
    check(len(entries)==len(returns)==8,'Expected eight original rand pairs')
    seed=restores[0]['state']['rng_seed'];pending=None;ordered=[];srand=[]
    for e in es:
        kind=e['kind']
        if kind=='srand_entry':
            check(pending is None,'srand overlaps pending rand')
            check(e['seed_before']==seed,'srand entry seed chain')
            check(e['ra']==0x80068ff4,'Unexpected srand caller')
            seed=e['argument'];srand.append((e['frame'],seed))
            # Srand write is statically confirmed; its post-state is independently checked at the next observed RNG event.
        elif kind=='rng_entry':
            check(pending is None and e['seed_before']==seed,'rand entry seed chain')
            check(e['ordinal']==len(ordered)+1,'rand ordinal')
            pending=e
        elif kind=='rng_return':
            check(pending is not None,'rand return without entry')
            check((e['ordinal'],e['return_pc'],e['seed_before'])==(pending['ordinal'],pending['return_pc'],pending['seed_before']),'rand pair mismatch')
            check((e['seed_after'],e['value'])==rand(seed),'rand transition mismatch')
            check(e['pc']==e['return_pc'],'Not captured after return delay slot')
            seed=e['seed_after'];ordered.append({k:e[k]for k in ('ordinal','frame','return_pc','seed_before','seed_after','value')});pending=None
    check(pending is None,'Pending rand')
    check(seed==end['state']['rng_seed'],'Final seed chain')
    check(len(srand)==1301,'srand count')
    check([x['frame']for x in ordered]==[32]*4+[216]*4,'Original rand phases')
    script=[e for e in entries if e['return_pc']==0x800d3b58]
    check(len(script)==4 and all(e['state']['script_parameter']==0x80018407 and e['state']['opcode']==0x70 for e in script),'Four draws must be setup 70/1A')
    enqueue=[e for e in es if e['kind']=='point'and e['label']=='normal_enqueue_entry']
    check([e['frame']for e in enqueue]==[884,1616],'Enqueue timing')
    check([e['state']['side_flag']for e in enqueue]==[5,7],'Enqueue side contract')
    cleanup=[e for e in es if e['kind']=='vm_fetch'and e['fetch_pc']==0x80018460]
    check(len(cleanup)==1 and cleanup[0]['frame']==1866,'Cleanup join')
    cs=cleanup[0]['state'];fs=end['state']
    for s in [cs,fs]:
        check([s['result0']['d2'],s['result1']['d2']]==[336,326],'Result damage')
        check([s['result0']['d4'],s['result1']['d4'],s['queue']]==[0,0,0],'Display cleanup precondition')
        check(s['sound_queue_count']==0,'Sound command queue not empty')
    check([cs['raw_hp0'],cs['raw_hp1']]==[900,800],'Early raw HP application')
    check([fs['raw_hp0'],fs['raw_hp1']]==[564,474],'Final raw HP')
    check(fs['side_flag']==0 and all(fs[k]==0 for k in ('pad_raw_edge','pad_raw_held','pad_mapped_edge','pad_mapped_held')),'Side/input terminal contract')
    return {'events':len(es),'event_kind_counts':dict(Counter(e['kind']for e in es)),
            'point_counts':dict(counts),'stop_frame':end['frame'],'stop_script':end['stop_fetch'],
            'rng':{'draw_count':len(ordered),'calculation_draw_count':4,'presentation_setup_draw_count':4,'draw_sequence_sha256':digest(json.dumps(ordered,separators=(',',':'),sort_keys=True).encode()),'srand_count':len(srand),'srand_first':srand[0],'srand_last':srand[-1],
                   'srand_frame_argument_sequence_sha256':digest(json.dumps(srand,separators=(',',':')).encode()),
                   'seed_chain_verified':True,'srand_post_write_directly_hooked':False},
            'cleanup_entry_frame':cleanup[0]['frame'],'final_selected_state':{k:v for k,v in fs.items()if k!='vm_stack'},'final_vm_stack_sha256':digest(json.dumps(fs['vm_stack'],sort_keys=True,separators=(',',':')).encode()),
            'vm_fetch_coverage':'80069D30 normal fetch only; D-return fetch at 80069D10 not hooked; not complete command coverage',
            'audio_coverage':'shared command enqueue and queue count; not all SPU handles/waveform/resource writes'}

def summarize(base):
    b=Path(base);root=b/'battle-skip/boundary-prototype/private/original-observe-01'
    run=json.loads((root/'run.json').read_text());check(run['returncode']==0 and not run['timed_out']and run['inputs_unchanged'],'Failed runtime')
    check(run['observer_sha256']==OBS and run['input_sha256']['snapshot']==SNAP,'Provenance mismatch')
    frozen=b/'battle-skip/boundary-prototype/private/frozen-original-01/observe_battle.lua';check(digest(frozen.read_bytes())==OBS,'Frozen observer mismatch')
    actions=[{'frame':30,'button':'CIRCLE','down':True},{'frame':32,'button':'CIRCLE','down':False}]
    check(run['actions']==actions and run['frames_bound']==2400,'Wrong controller/bound')
    raw=(root/'events.jsonl').read_bytes();result=validate_events([json.loads(line)for line in raw.splitlines()])
    first=(root/'initial.ram').read_bytes();check(first==(b/'battle-handoff/private/battle23-first-attack-prompt/final.ram').read_bytes(),'Wrong restored RAM')
    states={n:(root/(n+'.ram')).read_bytes()for n in ['initial','before-animation-1','animation-return-1','before-commit-1','after-commit-1','final']}
    check(all(len(v)==0x200000 for v in states.values()),'Incomplete saved RAM')
    rows=[]
    for idx in [9,22]:
        a=0x19ac28+idx*30
        vals={n:{'hp':struct.unpack_from('<H',v,a+0x16)[0],'raw_plus_18':struct.unpack_from('<H',v,a+0x18)[0],
                 'row_sha256':digest(v[a:a+30])}for n,v in states.items()}
        for n in ['before-animation-1','animation-return-1','before-commit-1']:
            check(states[n][a:a+30]==first[a:a+30],'Raw row changed before commit')
        differences=[i for i in range(30)if first[a+i]!=states['final'][a+i]]
        check(differences==[22,23],'Unexpected raw row difference')
        rows.append({'index':idx,'states':vals,'initial_to_final_different_byte_offsets':differences})
    protected=json.loads((b/'battle-skip/boundary-prototype/private/preflight.json').read_text())
    for key,v in protected.items():
        if isinstance(v,dict)and 'path'in v:check(digest((b/v['path']).read_bytes())==v['sha256'],'Protected input changed: '+key)
    result.update({'new_original_runs':1,'new_candidate_runs':0,'observer_sha256':OBS,'raw_events_sha256':digest(raw),'input_sha256':run['input_sha256'],
                   'raw_rows':rows,'saved_ram_sha256':{n:digest(v)for n,v in states.items()},'all_original_inputs_unchanged':True,
                   'candidate_equivalence':'not tested; no RAM/register/media patch performed'})
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();t=json.dumps(summarize(a.base),indent=2)+'\n'
    if a.output:
        with a.output.open('x')as f:f.write(t)
    else:print(t,end='')
