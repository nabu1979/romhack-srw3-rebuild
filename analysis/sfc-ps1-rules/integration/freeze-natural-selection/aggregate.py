# SPDX-License-Identifier: MIT
"""Validate one private natural Freeze Beam trace; emit scalar/hash evidence only.

The trace, snapshots, ROM, IPL, screenshots and binaries remain private.
No emulator execution, writes to original files, or native adapter output.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def gate(row, position, relation, selector):
    if row['word1586'] == 0:
        return 'presence_zero'
    flags = row['word1306']
    if flags & 0x4000:
        return 'excluded_bit4000'
    if not ((flags ^ 0x1c0) & ((relation << 1) & 0x1c0)):
        return 'relation_mask'
    pos = row['word1506']
    distance = (abs((position & 255) - (pos & 255)) + abs((position >> 8) - (pos >> 8))) & 255
    if distance > 1:
        return 'distance'
    offset = (flags >> 8) & 14
    if offset and selector == 3:
        offset = 6
    if offset > 8:
        return 'unknown_category'
    return 'accepted' if (0x7000, 0x0e00, 0x01c0, 0x0038, 7)[offset // 2] & 0x01c4 else 'target_mask'

def one(rows, kind, before=True):
    out = [x for x in rows if x['kind'] == kind and x.get('before') is before]
    require(len(out) == 1, 'Expected one ' + kind)
    return out[0]

def project(events):
    calls = [x for x in events if x['kind'] == 'callee_entry']
    require([x['weapon_id'] for x in calls] == [30,31,32,33,34,35], 'Observed six-weapon order differs')
    require([x['active_cache_byte_index'] for x in calls] == [0,2,4,6,8,10], 'Observed cache slots differ')
    require(all(x['dp_word2e']==6 and x['source_index']==12 for x in calls), 'Six-call actor/count changed')
    selected = [x for x in events if x.get('weapon_id') == 34]
    entry = one(selected, 'callee_entry')
    returned = one(selected, 'callee_return')
    caller = one(selected, 'caller_return')
    write_before = one(selected, 'reject_write')
    write_after = one(selected, 'reject_write', False)
    require(all(x['source_index']==12 and x['active_cache_byte_index']==8 and x['weapon_id']==34 and x['dp_word2e']==6 for x in selected), 'Selected event binding changed')
    required_order=[entry,returned,caller,write_before,write_after]
    positions=[events.index(x) for x in required_order]
    require(positions==sorted(positions) and len(set(positions))==5, 'Selected lifecycle events reordered')
    probe_positions=[i for i,x in enumerate(events) if x in selected and x['kind']=='candidate_probe']
    require(all(positions[0]<i<positions[1] for i in probe_positions), 'Candidate probe outside callee interval')
    cpu = entry['cpu']
    require(entry['source_index'] == 12 and entry['active_cache_byte_index'] == 8, 'Wrong actor/cache binding')
    require(entry['source_word1506'] == 0x1504 and entry['source_word1487'] == 0x60, 'Different natural actor fields')
    require(cpu['dp'] == 0 and cpu['dbr'] == 1 and cpu['e'] == 0 and cpu['p'] & 0x38 == 0, 'Unsupported CPU context')
    require(entry['dp_word2e'] == 6, 'Actual list count changed')
    require(entry['selector_0e9b'] & 255 == 2, 'Different map selector')
    require(entry['cache'] == {'mount':0x2022,'record01':0,'record45':0x2801,'record67':140,'record89':5,'record1011':0x01c4}, 'Cache binding changed')
    rows = entry['candidate_rows']
    require(len(rows) == 64 and [r['unit_byte_index'] for r in rows] == list(range(0,128,2)), 'Incomplete candidate rows')
    require(all(type(r[k]) is int and 0 <= r[k] < 65536 for r in rows for k in ('word1306','word1506','word1586')), 'Invalid raw word')
    require(rows[6]['word1586'] & 255 == 45 and rows[6]['word1506'] == 0x1504, 'Initial pilot/position binding differs')
    probes = [r['candidate'] for r in selected if r['kind'] == 'candidate_probe']
    require(probes == rows, 'Candidate probes differ from entry snapshot')
    counts = dict(sorted(Counter(gate(r, entry['source_word1506'],entry['source_word1487'],2) for r in rows).items()))
    require(counts == {'distance':16,'presence_zero':39,'relation_mask':9}, 'Unexpected bounded candidate result')
    require(not any(r['kind']=='accepted_store' for r in selected), 'Unexpected accepted candidate write')
    require(returned['pc'] == 0x992f and returned['cpu']['p'] & 1 and caller['pc'] == 0x9884 and caller['cpu']['p'] & 1, 'Observed carry did not reject')
    require(write_before['cache']['mount'] == 0x2022 and write_after['cache']['mount'] == 0xa022, 'Reject-bit write differs')
    require(all(x['en1786_unit12'] == 200 for x in selected), 'Natural current EN changed')
    end = [r for r in events if r['kind']=='observer_end']
    require(len(end)==1 and end[0]['en_changes']==0 and end[0]['consumption_boundary_hits']==0, 'Consumption monitor differs')
    return dict(schema_version=1,scope='one natural initial SFC actor-selection input, rejected before attack command',
      actor=dict(initial_robot_id=36,pilot_id=45,unit_byte_index=12,position=[4,21],identity_basis='fixed first-scene placement plus pilot field and six-mount order; no direct runtime robot-ID claim'),
      weapon=dict(id=34,initial_equipment_slot=4,runtime_cache_byte_index=8,runtime_order_index=4,actual_list_count_dp2e=6,observed_list_ids=[x['weapon_id'] for x in calls],cache_scalar_fields=entry['cache']),
      current_en=dict(value=200,cost=5,comparison_passes=True,maximum_en=None,changes_in_two_frame_replay=0),
      cpu_context=dict(m8=False,x8=False,decimal=False,dp=0,dbr=1,emulation=False),
      candidate_projection=dict(rows=64,observed_probes=64,rejection_counts=counts,accepted_count=0,unknown_count=0,accepted_vector_writes=0),
      observed_return=dict(callee_return_pc='00992F',caller_pc='009884',carry_set=True,cache_reject_bit_before=False,cache_reject_bit_after=True),
      consumption=dict(known_boundary_addresses=['02D1B2','02D53C','02DE86'],hits=0,limit='monitored two-frame selection replay only, plus unchanged natural before/after EN; not proof of all battle writers'),
      ui=dict(command_items=['移動','精神','能力'],attack_item_present=False,freeze_weapon_name_menu_observed=False),
      limitations=['No target acceptance or combat executed','No general weapon eligibility or category semantics','Current EN is not maximum EN','No native integration, total cost, surcharge order or exactly-once proof'])

def aggregate(private):
    private=Path(private)
    trace=private/'replay_v2_on.events.jsonl'
    events=[json.loads(x) for x in trace.read_text().splitlines()]
    out=project(events)
    equality={}
    for ext in ('wram','ppm','state','jsonl'):
        hashes={mode:sha(private/f'replay_v2_{mode}.{ext}') for mode in ('stock','off','on')}
        require(len(set(hashes.values()))==1,'Stock/off/on mismatch: '+ext)
        equality[ext]={'sha256':next(iter(hashes.values())),'stock_off_on_identical':True}
        if ext!='jsonl':
            require(sha(private/f'seg11_select_koji.{ext}')==next(iter(hashes.values())),'Original natural episode mismatch')
            equality[ext]['matches_original_natural_episode']=True
    # Frame-level register/context and all observed rows are also contained in this exact JSONL hash.
    out['equivalence']=equality
    out['manifest_sha256']=sha(private/'manifest.bml')
    out['private_trace_sha256']=sha(trace)
    out['replay_input_sha256']=sha(private/'replay_v2.inputs')
    out['starting_snapshot_sha256']=sha(private/'seg10_cursor_koji.state')
    out['ui_screenshot_sha256']=sha(private/'seg12_refusal_ui.ppm')
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--private-dir',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    out=Path(a.output);require(not out.exists() and not out.is_symlink(),'Output must be new')
    value=aggregate(a.private_dir)
    with out.open('x') as f:json.dump(value,f,indent=2,ensure_ascii=False);f.write('\n')
