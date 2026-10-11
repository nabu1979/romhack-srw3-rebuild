# SPDX-License-Identifier: MIT
"""Compare bounded scene evidence, not game payloads or a scenario converter."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

SFC_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
PS1_SHA = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
# Explicit selected-name correspondences, never numeric cross-platform ID equality.
PAIRS = [('amuro', 3, 181, 39, 1, 'アムロ', 'ガンダム'),
         ('bright', 18, 152, 176, 52, 'ブライト', 'ホワイトベース'),
         ('kai', 19, 159, 68, 16, 'カイ', 'ガンキャノン')]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(rows, key, value):
    found = [r for r in rows if r[key] == value]
    require(len(found) == 1, 'Missing or ambiguous selected identity')
    return found[0]


def translation(deltas):
    require(bool(deltas), 'Need at least one correspondence')
    unique = sorted({tuple(v) for v in deltas})
    return {'single_translation_matches': len(unique) == 1,
            'distinct_translations': [list(v) for v in unique],
            'scope': 'Declared placement coordinates only; not a general geometry impossibility proof'}


def compare(sfc, ps1, map_header, trace):
    require(sfc['source']['sha256'] == SFC_SHA and ps1['input_sha256']['scenario'] == PS1_SHA,
            'Unexpected established inputs')
    require(sfc['scope']['internal_scenario_index'] == 0 and ps1['selector'] == 1,
            'Different representative scene')
    require(map_header['scenario_selector'] == 1 and map_header['archive_index'] == 0,
            'Different representative map')
    roster = sfc['deployment']['roster_additions']
    positions = sfc['deployment']['friendly_placements'] + [sfc['deployment']['carrier_placement']]
    names = {r['key']: r for r in sfc['additional_selected_names']}
    rows = []
    for tag, sid, pid, suid, puid, name, unit in PAIRS:
        s = one(positions, 'pilot_id', sid)
        registration = one(roster, 'pilot_id', sid)
        p = one([dict(r, pilot_id=r['pilot']['id']) for r in ps1['named_samples']], 'pilot_id', pid)
        require(registration['unit_id'] == suid and p['roster_candidate']['robot']['id'] == puid,
                'Selected registration identity changed')
        require(p['pilot']['name'] == name and p['roster_candidate']['robot']['name'] == unit,
                'Selected PS1 name changed')
        if sid == 3:
            require(sfc['identity_connection']['pilot_name'] == 'アムロ レイ'
                    and sfc['identity_connection']['unit_name'] == unit, 'Selected SFC name changed')
            pilot_name_sha_equal = None
        else:
            sn = names[hex(0x1100 + sid)]
            require(sn['reading'] == name and names[hex(0x1200 + suid)]['reading'] == unit,
                    'Selected SFC name changed')
            pilot_name_sha_equal = sn['string']['sha256'] == p['pilot']['encoded_sha256']
        pos = p['placement']
        require(pos['pilot_key'] == pid, 'PS1 placement identity changed')
        rows.append({'identity': tag, 'name': name, 'sfc_pilot_id': sid, 'ps1_declared_pilot_key': pid,
                     'sfc_unit_id': suid, 'ps1_c7_candidate_robot_id': puid,
                     'sfc_coordinates': [s['x'], s['y']], 'ps1_declared_coordinates': [pos['x'], pos['y']],
                     'delta': [pos['x'] - s['x'], pos['y'] - s['y']],
                     'sfc_level_raw': registration['level_raw'],
                     'ps1_c7_candidate_level_argument': p['roster_candidate']['level_argument'],
                     'ps1_placement_mode_bits': pos['mode_bits'],
                     'selected_short_name_hash_equal': pilot_name_sha_equal,
                     'ps1_c7_cfg_status': p['roster_candidate']['status'],
                     'individual_record_runtime_operands_observed': False})
    return {'schema': 1, 'source_authority': 'SFC rules, difficulty and scenario',
            'runtime_target': 'PS1 required; A/B/C not selected',
            'selected_scene': {'sfc_internal_index': 0, 'ps1_selector': 1,
                'basis': 'SFC initial static route and prior PS1 natural first-map trace; individual PS1 VM operands not retained'},
            'counts': {'sfc_roster_records': len(roster), 'sfc_enemy_records': sfc['deployment']['enemy_count'],
                'sfc_map_placements_including_carrier': len(positions),
                'ps1_declared_ca02_records': ps1['creation_group']['records'],
                'ps1_declared_ca01_records': ps1['existing_roster_placement']['records'],
                'existing_trace_writer_counts': trace['count_comparison'],
                'count_limit': 'Matching counts are not proof of identical individual entities, content or command invocation counts'},
            'selected_identity_correspondences': rows,
            'coordinate_comparison': translation([r['delta'] for r in rows]),
            'map_contract': {'sfc_valid_dimensions': [sfc['map']['width_tiles'], sfc['map']['height_tiles']],
                'sfc_backing_stride': sfc['map']['backing_stride_tiles'],
                'ps1_scenario_selector': 1, 'ps1_map_state_value': map_header['map_state_value'],
                'ps1_archive_index': map_header['archive_index'], 'ps1_boundary_fields': map_header['boundary_fields'],
                'ps1_size_status': map_header['size_status'], 'topology_equivalence_proven': False},
            'conversion_units': ['scenario/map identity and terrain topology',
                'pilot identity, unit identity and roster registration',
                'placement coordinates and carrier/mode flags',
                'event flag, actor reference, call/yield/resume state'],
            'not_proven': ['PS1 entry2 candidate C7 record reachability and runtime operands',
                'usual root-to-entry4 VM control flow', 'terrain-label/topology equivalence',
                'full victory/reinforcement/branching event coverage', 'converted-save compatibility',
                'A/B/C feasibility, final cost or implementation choice'],
            'new_game_execution': False, 'game_body_changed': False}


def guard(output, inputs):
    output = Path(output)
    for p in map(Path, inputs):
        if output.resolve() == p.resolve() or (output.exists() and os.path.samefile(output, p)):
            raise ValueError('Output aliases input')


def write_result(output, inputs, result):
    output = Path(output)
    guard(output, inputs)
    temp = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=output.parent, delete=False) as f:
            temp = Path(f.name)
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write('\n')
        guard(output, inputs)
        os.replace(temp, output)
        temp = None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for role in ['sfc', 'ps1', 'map', 'trace']:
        p.add_argument('--' + role, required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    inputs = [a.sfc, a.ps1, a.map, a.trace]
    guard(a.output, inputs)
    data = [p.read_bytes() for p in inputs]
    result = compare(*(json.loads(v) for v in data))
    result['input_artifact_sha256'] = dict(zip(['sfc', 'ps1', 'map', 'trace'],
        [hashlib.sha256(v).hexdigest() for v in data]))
    require(all(p.read_bytes() == v for p, v in zip(inputs, data)), 'Input changed during comparison')
    write_result(a.output, inputs, result)
    print('PASS: three named declaration comparisons; no game execution or modification')

if __name__ == '__main__':
    main()
