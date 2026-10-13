"""Substitute table-derived space factors into the saved artificial L8 fixture.

No source game inputs, emulation, native connection, or PRNG calls are used.
"""
from pathlib import Path
import hashlib
import json
import sys
from space_table import SFC_SHA, PS1_SHA, require, sfc_joint, ps1_joint, weapon_factor

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]

def verify_pins():
    pins = json.loads((HERE / 'source-pins.json').read_text())
    for row in pins['sources']:
        data = (REPO / row['path']).read_bytes()
        require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Saved source pin mismatch')
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == row['git_blob_sha'], 'Saved Git blob mismatch')
    return len(pins['sources'])

def factors(evidence):
    require(evidence['source_sha256'] == {'sfc': SFC_SHA, 'ps1': PS1_SHA}, 'Original source hashes differ')
    require(evidence['natural_input_proven'] is False and evidence['native_connection'] is False and
            evidence['ps1_pilot_variant_selected'] is None, 'Unsupported live/variant claim')
    result = {}
    for version, pilot_ids, robot_id, weapon_ids, slot in [('sfc', [3], 39, [52, 56, 362], 1), ('ps1', [151, 181, 10], 1, [1, 2, 3], 3)]:
        groups = evidence['tables'][version]
        for kind, ids in [('pilot', pilot_ids), ('robot', [robot_id]), ('weapon', weapon_ids)]:
            rows = groups[kind]
            require(len(rows) == len(ids) and all(type(row['id']) is int for row in rows) and
                    [row['id'] for row in rows] == ids, 'Selected IDs differ')
            require(all(type(row['space_slot']) is int and row['space_slot'] == slot for row in rows), 'Unestablished terrain slot')
        robot = groups['robot'][0]['rank']
        joint = {}
        for row in groups['pilot']:
            value = (sfc_joint if version == 'sfc' else ps1_joint)(row['rank'], robot)
            require(type(row['joint_percent_with_gundam']) is int and row['joint_percent_with_gundam'] == value, 'Joint value inconsistent')
            joint[str(row['id'])] = value
        weapons = {}
        for row in groups['weapon']:
            value = weapon_factor(version, row['rank'])
            require(type(row['weapon_percent']) is int and row['weapon_percent'] == value, 'Weapon value inconsistent')
            weapons[str(row['id'])] = value
        result[version] = {'joint_percent_by_pilot': joint, 'weapon_percent_by_id': weapons}
    return result

def compare(evidence):
    count = verify_pins()
    values = factors(evidence)
    sys.path.insert(0, str(HERE.parent / 'amuro-pure-fixture'))
    # Existing self-authored modules, verified before import.
    from fixture import EXPECTED_SAMPLE, CONTROL_VALUES, prepare_named_fixture
    from pure_model import combat_core, ordinary_final
    prepared = prepare_named_fixture(EXPECTED_SAMPLE, CONTROL_VALUES)
    changed = dict(prepared, weapon_terrain_percent=values['sfc']['weapon_percent_by_id']['56'],
                   attack_terrain_percent=values['sfc']['joint_percent_by_pilot']['3'],
                   defense_terrain_percent=values['sfc']['joint_percent_by_pilot']['3'])
    original_core, table_core = combat_core(**prepared), combat_core(**changed)
    cases = []
    for name, defend, heat in [('ordinary', False, False), ('defend', True, False),
                               ('heat', False, True), ('defend_heat', True, True)]:
        final = lambda core: ordinary_final(core_damage=core['damage_core'], current_hp=1500,
                                            hit=True, defend=defend, critical=heat)
        a, b = final(original_core), final(table_core)
        cases.append({'name': name, 'synthetic_100_final': a, 'table_space_final': b, 'equal': a == b})
    wrong = dict(changed, attack_terrain_percent=values['ps1']['joint_percent_by_pilot']['151'],
                 defense_terrain_percent=values['ps1']['joint_percent_by_pilot']['151'])
    # Deliberately wrong cross-version joint factor; manual arithmetic only,
    # because the bounded SFC model correctly rejects a percent above100.
    weapon = wrong['weapon_power'] * wrong['weapon_terrain_percent'] // 100
    wrong_core = max(0, (wrong['pilot_attack_scaled'] + weapon) * wrong['attack_terrain_percent'] * wrong['attack_morale'] -
                     wrong['defense_value'] * wrong['defense_terrain_percent'] * wrong['defense_morale']) // 10000
    return {'schema_version': 1, 'source_pin_count': count, 'factors': values,
            'case': 'Saved synthetic L8 beam-rifle mirror; both actors Amuro/Gundam',
            'retained_artificial_controls': {'level_input': 8, 'morale_both': 100, 'current_hp_both': 1500,
                'upgrades': 0, 'parts': 0, 'tile_damage_percent': 100, 'tile_hit_percent': 100,
                'size_percent': 100, 'hit': True, 'natural_critical': False},
            'synthetic_100_core': original_core, 'table_space_core': table_core,
            'prepared_equal': prepared == changed, 'final_cases': cases,
            'negative_control': {'kind': 'Deliberately wrong PS1 joint120 inserted into SFC arithmetic',
                'not_actual_ps1_damage': True, 'sfc_model_must_reject': True, 'manual_wrong_damage_core': wrong_core},
            'natural_input_proven': False, 'native_connection': False, 'new_game_execution': False}

if __name__ == '__main__':
    print(json.dumps(compare(json.loads((HERE / 'evidence.json').read_text())), ensure_ascii=False, indent=2))
