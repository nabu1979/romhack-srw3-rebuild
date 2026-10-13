"""Five known scalar fields for three matched weapons; unknown semantics stay null.

This reads only previously located fixed tables. It does not decode instructions,
execute a game, resolve a live state, or change a resource/save/weapon record.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
EXPECTED_HASHES = {'sfc': '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34',
                   'ps1': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'}
SCOPE = 'Previously established selected scalar fields; no inferred EN/ammo usage rule'
LAYOUT = {'sfc': {'range_labeled_raw': {'offset': '0x04', 'width': 1}, 'ammo_labeled_raw': {'offset': '0x07', 'width': 1}},
          'ps1': {'pilot_attack_selector': {'offset': '0x01', 'width': 1, 'shift': 4, 'mask': 1},
                  'environment_source_class': {'offset': '0x00', 'width': 1, 'shift': 6, 'mask': 3},
                  'qualification_candidate_raw': {'offset': '0x10', 'width': 1}}}
MOUNTS = {'sfc': [{'weapon_id': wid, 'slot': slot} for slot, wid in enumerate((52, 56, 362))],
          'ps1': [{'weapon_id': wid, 'slot': slot} for slot, wid in enumerate((1, 2, 3))]}
IDENTITIES = [('ビームサーベル', '0x23485', '0x1da28'), ('ビームライフル', '0x234b5', '0x1da39'), ('バルカン', '0x242e9', '0x1da4a')]

def require(ok, message):
    if not ok:
        raise ValueError(message)

def exact(value, expected):
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict):
        return value.keys() == expected.keys() and all(exact(value[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(value) == len(expected) and all(exact(a, b) for a, b in zip(value, expected))
    return value == expected

def verify_pins():
    pins = json.loads((HERE / 'source-pins.json').read_text())
    for row in pins['sources']:
        data = (REPO / row['path']).read_bytes()
        require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Saved source SHA-256 mismatch')
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == row['git_blob_sha'], 'Saved Git blob mismatch')
    return len(pins['sources'])

def table_module():
    verify_pins()
    spec = importlib.util.spec_from_file_location('bounded_space_table', HERE.parent / 'amuro-space-table/space_table.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def environment_owner(value):
    require(type(value) is int and value in (0, 1), 'Outside selected class domain')
    return 'defender' if value == 1 else 'attacker'

def attack_operand(value):
    require(type(value) is int and value in (0, 1), 'Outside selected attack-selector domain')
    return f'pilot_attack_operand_{value}'

UNKNOWN_FIELDS = ('sfc_weapon_type_label', 'ps1_weapon_type_label', 'sfc_range_rule',
                  'ps1_range_rule', 'sfc_ammo_zero_rule', 'sfc_ammo_per_use',
                  'ps1_ammo_field', 'ps1_ammo_per_use', 'sfc_en_cost', 'ps1_en_cost',
                  'sfc_use_qualification', 'ps1_use_qualification', 'consumption_commit_boundary')

def validate(evidence):
    require(set(evidence) == {'schema_version', 'source_sha256', 'sources_unchanged', 'scope', 'layout',
                             'selected_mounts', 'weapons', 'natural_input_proven', 'new_game_execution',
                             'resource_adapter_ready'}, 'Unexpected evidence schema keys')
    require(exact(evidence['schema_version'], 1) and evidence['scope'] == SCOPE, 'Unsupported schema/scope')
    require(evidence['source_sha256'] == EXPECTED_HASHES, 'Unsupported original source hashes')
    require(exact(evidence['layout'], LAYOUT) and exact(evidence['selected_mounts'], MOUNTS), 'Layout or mounted ID/slot differs')
    require(evidence['natural_input_proven'] is False and evidence['resource_adapter_ready'] is False,
            'Unproved live/resource claim')
    require(evidence['new_game_execution'] is False and evidence['sources_unchanged'] is True,
            'Invalid read-only scope')
    rows = evidence['weapons']
    expected = [(52, 1, 1, 0, 0, 1), (56, 2, 4, 10, 1, 0), (362, 3, 1, 5, 1, 0)]
    require(len(rows) == 3, 'Only three selected weapons admitted')
    for row, (sid, pid, raw_range, raw_ammo, selector, cls), identity in zip(rows, expected, IDENTITIES):
        require(set(row) == {'name', 'sfc_id', 'ps1_id', 'sfc_record_file', 'ps1_record_file', 'sfc', 'ps1',
                             'unresolved', 'use_allowed', 'resource_delta'}, 'Unexpected weapon schema keys')
        require((row['name'], row['sfc_record_file'], row['ps1_record_file']) == identity, 'Name or record correspondence differs')
        require(set(row['sfc']) == {'range_labeled_raw', 'ammo_labeled_raw'} and
                set(row['ps1']) == {'pilot_attack_selector', 'attack_operand_role', 'environment_source_class',
                                    'environment_owner_role', 'qualification_candidate_raw'}, 'Unexpected semantic fields')
        scalars = (row['sfc_id'], row['ps1_id'], row['sfc']['range_labeled_raw'], row['sfc']['ammo_labeled_raw'],
                   row['ps1']['pilot_attack_selector'], row['ps1']['environment_source_class'], row['ps1']['qualification_candidate_raw'])
        require(all(type(v) is int for v in scalars), 'Exact integer scalar required')
        require(scalars == (sid, pid, raw_range, raw_ammo, selector, cls, 0), 'Selected values differ')
        require(row['ps1']['attack_operand_role'] == attack_operand(selector), 'Attack role mismatch')
        require(row['ps1']['environment_owner_role'] == environment_owner(cls), 'Environment role mismatch')
        require(row['use_allowed'] is None and row['resource_delta'] is None, 'Unproved gameplay output')
        require(set(row['unresolved']) == set(UNKNOWN_FIELDS) and all(v is None for v in row['unresolved'].values()),
                'Unknown semantics must not be invented')
    return {'selected_weapons': 3, 'read_scalar_count': 15, 'resource_adapter_ready': False}

def extract(rom_path, exe_path):
    module = table_module()
    paths = {'sfc': Path(rom_path), 'ps1': Path(exe_path)}
    data = {k: p.read_bytes() for k, p in paths.items()}
    sources = {k: module.Source(v, k) for k, v in data.items()}
    mounts = {k: v.selected_mounts() for k, v in sources.items()}
    rows = []
    for sid, pid, name in module.MATCHES:
        sp, _ = sources['sfc'].record('weapon', sid)
        pp, _ = sources['ps1'].record('weapon', pid)
        sf = lambda field: module.read(data['sfc'], sp + field, 1)
        pf = lambda field: module.read(data['ps1'], pp + field, 1)
        selector, cls = (pf(1) >> 4) & 1, pf(0) >> 6
        rows.append({'name': name, 'sfc_id': sid, 'ps1_id': pid,
                     'sfc_record_file': hex(sp), 'ps1_record_file': hex(pp),
                     'sfc': {'range_labeled_raw': sf(4), 'ammo_labeled_raw': sf(7)},
                     'ps1': {'pilot_attack_selector': selector, 'attack_operand_role': attack_operand(selector),
                             'environment_source_class': cls, 'environment_owner_role': environment_owner(cls),
                             'qualification_candidate_raw': pf(0x10)},
                     'unresolved': dict.fromkeys(UNKNOWN_FIELDS), 'use_allowed': None, 'resource_delta': None})
    before = {k: module.sha(v) for k, v in data.items()}
    require(before == {k: module.sha(p.read_bytes()) for k, p in paths.items()}, 'Original input changed')
    result = {'schema_version': 1, 'source_sha256': before, 'sources_unchanged': True,
              'scope': SCOPE, 'layout': LAYOUT,
              'selected_mounts': mounts, 'weapons': rows, 'natural_input_proven': False,
              'new_game_execution': False, 'resource_adapter_ready': False}
    validate(result)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', required=True); parser.add_argument('--exe', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = extract(args.rom, args.exe)
    with Path(args.output).open('x', encoding='utf-8') as out:
        out.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
