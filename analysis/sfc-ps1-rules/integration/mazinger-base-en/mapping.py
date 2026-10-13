# SPDX-License-Identifier: MIT
"""Bounded, read-only same-name SFC evidence for one PS1 observed EN weapon.

No game/CPU execution, ROM modification, full tables, or native adapter.
Same-name robot variants are retained rather than silently equated.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os

HERE = Path(__file__).resolve().parent
ROM_SHA256 = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
ROM_SIZE = 1572864
NAMES_PATH = 'analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/live_adapter.py'
PS1_PATH = 'analysis/sfc-ps1-rules/ps1/positive-en-handoff/'
ROBOT_NAME, WEAPON_NAME = 'マジンガーZ', '冷凍ビーム'
# Five additional glyphs were rendered from the supplied original and visually
# read for this task. No missing glyph is guessed from expected game names.
VISUALLY_READ = {0xCD: 'マ', 0xA7: 'ジ', 0x2F: 'Z', 0x1BA: '冷', 0x1BB: '凍'}
ROBOT_CODES = (0xCD, 0xA7, 0xDF, 0x9B, 0x11, 0x2F)
WEAPON_CODES = (0x1BA, 0x1BB, 0xC2, 0x11, 0xCF)
# These are separate robot records; neither is chosen as the PS1 robot variant.
MOUNTS = {36: {'slot': 4, 'record': 0x21562, 'mount': 0x21580},
          37: {'slot': 3, 'record': 0x21586, 'mount': 0x215A2}}
WEAPON_ID, WEAPON_RECORD, BASE_EN = 34, 0x233AD, 5


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked_original(data):
    require(len(data) == ROM_SIZE and sha(data) == ROM_SHA256,
            'Exact supplied original SFC input required')
    return data


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def verify_sources(repo):
    sources = json.loads((HERE / 'source-pins.json').read_text())['sources']
    for source in sources:
        require(sha((Path(repo) / source['path']).read_bytes()) == source['sha256'],
                'Saved source changed: ' + source['path'])
    return len(sources)


def selected_text(names, raw):
    readings = dict(names.READINGS)
    readings.update(VISUALLY_READ)
    codes = names.name_codes(raw, 'sfc')
    require(all(c in readings for c in codes), 'Unverified selected glyph')
    return ''.join(readings[c] for c in codes)


def validate_sfc_selection(robot_id, slot, weapon_id):
    require(all(type(value) is int for value in (robot_id, slot, weapon_id)),
            'Integer SFC identity fields required')
    require(robot_id in MOUNTS, 'Only the two verified same-name SFC robot records are supported')
    require(slot == MOUNTS[robot_id]['slot'], 'SFC slot must belong to its verified robot record')
    require(weapon_id == WEAPON_ID, 'SFC weapon ID cannot be substituted by same EN or PS1 ID')
    return {'robot_id': robot_id, 'slot': slot, 'weapon_id': WEAPON_ID,
            'base_en_cost': BASE_EN, 'robot_variant_correspondence_established': False}


def validate_ps1_observation(profile):
    expected = {'unit_index': 4, 'raw_index': 2, 'robot_id': 30,
                'weapon_slot': 0, 'weapon_id': 120, 'base_en': 5}
    require(type(profile) is dict and set(profile) == set(expected),
            'Exact bounded PS1 identity fields required')
    require(all(type(profile[k]) is int and profile[k] == v for k, v in expected.items()),
            'PS1 observation identity differs; no cross-version ID or slot shortcut')
    return dict(profile)


def name_entry(names, data, category, ident):
    raw, at, _ = names.sfc_name_raw(data, category, ident)
    pointer_at = 0x5277 + 3 * category
    table_cpu = int.from_bytes(data[pointer_at:pointer_at + 3], 'little')
    return {'category': category, 'index': ident, 'name': selected_text(names, raw),
            'name_file': hex(at), 'name_sha256': sha(raw),
            'category_pointer_file': hex(pointer_at),
            'name_pointer_file': hex(names.rom_offset(table_cpu) + 2 * ident)}


def scan_selected_direct_names(names, data):
    """Only compare selected code sequences; never decode/export unrelated names.

    One unusable pointer is recorded. This is not a complete text interpreter.
    """
    result = {'robot_ids': [], 'weapon_ids': [], 'categories': [],
              'unresolved_entries': [], 'complete_semantic_name_search': False}
    for category in (0x12, 0x13, 0x14):
        _, _, count = names.sfc_name_raw(data, category, 0)
        resolved = 0
        target = ROBOT_CODES if category == 0x12 else WEAPON_CODES
        for index in range(count):
            try:
                raw, _, _ = names.sfc_name_raw(data, category, index)
                codes = tuple(names.name_codes(raw, 'sfc'))
            except ValueError as error:
                result['unresolved_entries'].append({'category': category, 'index': index,
                                                      'reason': str(error)})
                continue
            resolved += 1
            if codes == target:
                result['robot_ids' if category == 0x12 else 'weapon_ids'].append(
                    index + (256 if category == 0x14 else 0))
        result['categories'].append({'category': category, 'pointer_entries': count,
                                     'direct_strings_resolved': resolved})
    require(result['robot_ids'] == [36, 37] and result['weapon_ids'] == [34],
            'Selected direct-name candidates changed')
    require(result['unresolved_entries'] == [{'category': 0x13, 'index': 255,
                                             'reason': 'Not a LoROM ROM address'}],
            'Direct-name resolution coverage changed')
    return result


def inspect(repo, rom_path):
    repo, path = Path(repo), Path(rom_path)
    pin_count = verify_sources(repo)
    names = module('saved_live_names', repo / NAMES_PATH)
    data = checked_original(path.read_bytes())
    direct_names = scan_selected_direct_names(names, data)
    weapon_name = name_entry(names, data, 0x13, WEAPON_ID)
    require(weapon_name['name'] == WEAPON_NAME, 'Selected weapon name differs')
    weapon = names.sfc_record(data, 'weapon', WEAPON_ID)
    require(weapon == WEAPON_RECORD, 'Selected weapon record pointer differs')
    require(tuple(data[weapon + i] for i in (7, 8, 9)) == (0, BASE_EN, 0),
            'Selected weapon resource fields differ')
    mounts = []
    for robot_id, expected in MOUNTS.items():
        robot_name = name_entry(names, data, 0x12, robot_id)
        require(robot_name['name'] == ROBOT_NAME, 'Selected robot name differs')
        record = names.sfc_record(data, 'robot', robot_id)
        require(record == expected['record'], 'Selected robot pointer differs')
        found, terminated = [], False
        for slot in range(24):
            at = record + 0x16 + slot * 2
            word = names.u16(data, at)
            if word == 0:
                terminated = True
                break
            require(word & 0x8000 == 0, 'Conditional mount tail requires separate parser')
            if word & 0x3FF == WEAPON_ID:
                found.append((slot, at, word))
        require(terminated and len(found) == 1, 'Selected mount missing or ambiguous')
        slot, at, word = found[0]
        validate_sfc_selection(robot_id, slot, word & 0x3FF)
        require(at == expected['mount'] and (word >> 10) & 15 == 8,
                'Selected mount pointer or ammo group differs')
        mounts.append({'robot_id': robot_id, 'robot_name': robot_name,
                       'record_pointer_file': hex(0x20FC2 + 2 * robot_id),
                       'record_file': hex(record), 'slot': slot, 'weapon_id': WEAPON_ID,
                       'mount_file': hex(at), 'mount_sha256': sha(data[at:at + 2]),
                       'ammo_group': (word >> 10) & 15, 'conditional_tail_bit15': False,
                       'natural_runtime_selected': None})
    # Only saved semantic PS1 results are read. No new PS1 source or run.
    clean = json.loads((repo / PS1_PATH / 'clean-mazinger.json').read_text())
    fields = json.loads((repo / PS1_PATH / 'selected-weapon-fields.json').read_text())
    actors = [actor for actor in clean['actors'] if actor['side'] == 0]
    records = [row for row in fields['selected'] if row['robot_id'] == 30 and row['weapon_slot'] == 0]
    require(len(actors) == len(records) == 1, 'Saved PS1 identity is ambiguous')
    actor, selected = actors[0], records[0]
    profile = validate_ps1_observation({**{key: actor[key] for key in ('unit_index', 'raw_index', 'robot_id', 'weapon_slot')},
                                       **{key: selected[key] for key in ('weapon_id', 'base_en')}})
    require(clean['whole_observer_valid'] is True and clean['commit_count'] == 1,
            'Saved PS1 observation is not clean')
    changed = [row for row in clean['writers'] if not row['same_value_write']]
    require(len(changed) == 1 and (changed[0]['raw_index'], changed[0]['before'],
                                  changed[0]['cost'], changed[0]['after']) == (2, 175, 5, 170),
            'Saved PS1 natural EN observation differs')
    font = names.rom_offset(int.from_bytes(data[0x80003:0x80006], 'little'))
    require(font == 0x80856, 'Known SFC font pointer differs')
    glyphs = []
    for code, reading in VISUALLY_READ.items():
        at, length = (font + code * 16, 16) if code < 0x100 else (font + code * 32 - 0x1000, 32)
        glyphs.append({'code': hex(code), 'reading': reading, 'file': hex(at), 'length': length,
                       'sha256': sha(data[at:at + length])})
    require(sha(path.read_bytes()) == ROM_SHA256, 'Immutable SFC original changed')
    return {'schema_version': 1,
            'scope': 'Selected same-name fixed-table correspondence only; no runtime or adopted rule',
            'source': {'sha256': ROM_SHA256, 'bytes': len(data), 'unchanged': True},
            'saved_source_pin_count': pin_count,
            'ps1_saved_observation': {**profile, 'robot_name': ROBOT_NAME, 'weapon_name': WEAPON_NAME,
                                     'current_en_before': 175, 'current_en_after': 170,
                                     'new_ps1_original_read': False},
            'sfc_weapon': {'weapon_id': WEAPON_ID, 'name_evidence': weapon_name,
                           'record_pointer_file': hex(0x22F21 + WEAPON_ID * 2),
                           'record_file': hex(weapon), 'base_ammo': 0,
                           'base_en_field_offset': 8, 'base_en_cost': BASE_EN, 'record9_threshold': 0},
            'sfc_mounted_candidates': mounts, 'direct_name_search': direct_names,
            'new_selected_glyph_evidence': glyphs,
            'name_basis': 'Existing checked glyphs plus five privately rendered original glyphs visually read',
            'comparison': {'same_names_and_mounted_weapon_established': True,
                           'sfc_robot_id': None, 'sfc_slot': None, 'sfc_weapon_id': WEAPON_ID,
                           'sfc_base_en_cost': BASE_EN, 'ps1_base_en_cost': profile['base_en'],
                           'base_en_agrees_for_both_sfc_robot_candidates': True,
                           'robot_variant_correspondence_established': False,
                           'general_cross_version_id_equivalence': False,
                           'natural_sfc_total_en_cost': None},
            'not_established': ['Which SFC robot variant corresponds to PS1 robot30',
                                'Natural SFC runtime selection, full eligibility, current EN or total cost',
                                'Dynamic alias names beyond directly encoded selected names',
                                'Adopted product behavior, resource adapter or native writeback'],
            'new_game_execution': False, 'new_cpu_execution': False,
            'design_adoption': False, 'native_adapter_ready': False}


def write_new(path, result):
    target = Path(path)
    require(target.parent.resolve() == HERE, 'Output must be a new file in this module directory')
    # O_EXCL rejects existing files, symlinks and hardlinks. Original inputs are never writable.
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    write_new(args.output, inspect(args.repo, args.rom))
