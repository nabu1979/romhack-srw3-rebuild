# SPDX-License-Identifier: MIT
"""Project PRIVATE resource events into small semantic aggregates, not raw dumps."""
import argparse
import hashlib
import json
from pathlib import Path

def pick(data, keys):
    return {k:data[k] for k in keys if k in data}

def actors(state):
    out=[]
    for key, actor in sorted(state.get('actors',{}).items()):
        d=pick(actor, ('side','actor_byte','action_byte','action_kind','weapon_slot','unit_index_low7'))
        row=actor.get('row')
        d['row']=pick(row,('unit_index','raw_index','robot_id','pilot_index','hp','en')) if isinstance(row,dict) else None
        out.append(d)
    return out

def helper(data):
    if data is None: return None
    return pick(data, ('unit_index','weapon_slot','entry_a0','entry_a1','flag80','mapped_index','ammo_before','ammo_address','mapping_seen','managed','count_call_matches','entry_ra','entry_sp'))

def summarize(events):
    if any(e['kind']=='contract_reject' for e in events):
        raise ValueError('Rejected observer evidence')
    if not events or events[-1]['kind']!='window_complete':
        raise ValueError('Incomplete observation window')
    out={'initial_actors':actors(next(e['state'] for e in events if e['kind']=='snapshot_restored')),
         'final_actors':actors(events[-1]['state']),
         'point_counts':events[-1]['point_counts'],'store_counts':events[-1]['store_counts'],
         'open_commit':events[-1]['open_commit'],'skip_join_counts':events[-1].get('skip_join_counts',{}),'stores':[],'helpers':[],'points':[],'skip_joins':[]}
    for e in events:
        if e['kind']=='post_store':
            d=pick(e['store'], ('id','label','pre_pc','post_pc','address','width','before','expected','after','expected_matches','changed','same_value_write','delta','classification'))
            d.update(pick(e, ('frame','seq','commit_id','iteration','helper_id')))
            d['actors']=actors(e['state'])
            own=e['store'].get('owner',{})
            d['current_s1_s3']=pick(own,('s1_loop','s3_other_side'))
            d['register_scope']='inside_resource_helper_not_loop_indices' if d.get('label') in ('ammo','helper_en') else 'commit_body_loop_indices'
            d['target_actor_sides']=[]
            offset=22 if d.get('label')=='commit_hp' else 24
            if d.get('width')==2:
                for side,a in e['state'].get('actors',{}).items():
                    row=a.get('row')
                    if isinstance(row,dict) and row.get('raw_address') is not None and row['raw_address']+offset==d.get('address'):
                        d['target_actor_sides'].append(int(side))
            d['helper']=helper(own.get('helper',{}))
            out['stores'].append(d)
        elif e['kind']=='skip_store_join':
            d=pick(e,('label','reason','frame','seq','commit_id','iteration','helper_id'))
            d['helper']=helper(e['state'].get('current_helper',{}));out['skip_joins'].append(d)
        elif e['kind']=='exec_point':
            label=e['label']
            if label=='helper_mapping':
                d=helper(e['state']['current_helper']);d['call_before_load_delay']=pick(e['state']['current_helper'].get('count_call') or {},('pre_a0','expected_a0','a1','expected_ra'));d.update(pick(e,('frame','seq','commit_id','iteration','helper_id')));out['helpers'].append(d)
            if label in ('producer','normal_enqueue_entry','commit_entry','commit_loop','commit_return_instruction'):
                d=pick(e, ('label','frame','seq','commit_id','iteration'))
                d['actors']=actors(e['state'])
                d['results']=[pick(v,('side','flags','damage','remaining')) for k,v in sorted(e['state'].get('results',{}).items())]
                d['descriptors']=[pick(v,('side','role','total_en_u16','extra_en_u8')) for k,v in sorted(e['state'].get('descriptors',{}).items())]
                d['loop_registers']=pick(e['gpr'],('s1','s3')) if label=='commit_loop' else None
                out['points'].append(d)
    if out['open_commit']:
        raise ValueError('Unclosed commit')
    if any(not s['expected_matches'] for s in out['stores']):
        raise ValueError('Store/post mismatch')
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('events',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
    raw=args.events.read_bytes();events=[json.loads(x) for x in raw.splitlines()]
    result=summarize(events);result['private_events_sha256']=hashlib.sha256(raw).hexdigest()
    with args.output.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
if __name__=='__main__':main()
