# SPDX-License-Identifier: MIT
"""Read-only first-scenario Mazinger identity join, never a general variant map.

Own bounded extraction over fixed existing evidence and two already-captured RAM
images. Does not execute a game, change a source or export original bytes.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os

HERE = Path(__file__).resolve().parent
ROM_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
RAM_SHA = '317c1dbff384814dd0ffdd2cb131ee05288f0a86afd713b4527d2126230f6979'
SNAPSHOT_SHA = '930eb586a563bd20b5cc51d7d3a3467ad56d778b9c51dd8773745d68eade6994'
FIRST = 'analysis/sfc-ps1-rules/sfc/first-scenario/'
LIVE = 'analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/live_adapter.py'
BASE = 'analysis/sfc-ps1-rules/integration/mazinger-base-en/mapping-evidence.json'
PS1 = 'analysis/sfc-ps1-rules/ps1/positive-en-handoff/'
CURRENT_RUN = '46-freeze-full-exchange'
PREVIOUS_RUN = '45-freeze-battle-prompt'
GLYPHS = {0x100: '兜', 0x101: '甲', 0x102: '児'}
CONSUMERS = ('deployment_table_select', 'roster_and_carrier_consumer',
             'pilot_placement_consumer', 'pilot_id_roster_lookup',
             'unit_id_roster_lookup', 'roster_field_writer', 'friendly_field_writer')


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_module(path):
    spec = importlib.util.spec_from_file_location('selected_live_names', path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def exact_integer_dict(got, expected, label):
    require(type(got) is dict and set(got) == set(expected), label + ' fields differ')
    require(all(type(got[k]) is int and got[k] == v for k, v in expected.items()),
            label + ' identity differs')


def validate_initial_join(sfc, ps1):
    exact_integer_dict(sfc, dict(scenario_index=0, pilot_id=45, robot_id=36,
                                weapon_slot=4, weapon_id=34), 'SFC initial')
    exact_integer_dict(ps1, dict(unit_index=4, raw_index=2, pilot_row=2,
                                pilot_id=85, robot_id=30, weapon_slot=0,
                                weapon_id=120), 'PS1 saved')
    return {'scope': 'first_scenario_initial_identity_only',
            'sfc': dict(sfc), 'ps1': dict(ps1),
            'initial_correspondence_established': True,
            'all_scenario_variant_mapping_established': False,
            'robot37_role': None, 'robot37_transition_conditions': None,
            'coordinate_equivalence_established': False,
            'same_gameplay_point_state_equivalence_established': False,
            'later_sfc_variant_changes_checked': False,
            'sfc_natural_weapon_selection_established': False,
            'adopted_product_mapping': False, 'native_adapter_ready': False}


def source_path(repo, path, restored_first=None):
    if restored_first is not None and path.startswith(FIRST) and not (repo / path).exists():
        return Path(restored_first) / path[len(FIRST):]
    return repo / path


def verify_sources(repo, restored_first=None):
    rows = json.loads((HERE / 'variant-source-pins.json').read_text())['sources']
    for row in rows:
        path = source_path(repo, row['path'], restored_first)
        require(sha(path.read_bytes()) == row['sha256'], 'Saved source changed: ' + row['path'])
    return rows


def join_pilot(roster, placements, pilot_id):
    rows = [r for r in roster if r['pilot_id'] == pilot_id]
    positions = [p for p in placements if p['pilot_id'] == pilot_id]
    require(len(rows) == len(positions) == 1, 'Pilot association missing or ambiguous')
    row, position = rows[0], positions[0]
    return row, {**position, 'unit_id': row['unit_id'], 'level_raw': row['level_raw']}


def selected_deployment(data, names, saved):
    """Re-read only the known initial deployment lists; no map/event decoding."""
    u16 = names.u16
    pointer = names.rom_offset(0x060000 | u16(data, 0x301C0))
    require(pointer == 0x30260, 'Initial deployment pointer differs')
    cursor, enemies = pointer, 0
    while u16(data, cursor) != 0xFFFF:
        require(enemies < 16, 'Enemy list exceeds selected bound')
        enemies += 1
        cursor += 8
    require(enemies == 16 and cursor == 0x302E0, 'Enemy list boundary differs')
    cursor += 2
    require(u16(data, cursor) == 0xFFFF, 'Neutral list no longer empty')
    cursor += 2
    roster = []
    while u16(data, cursor) != 0xFFFF:
        require(len(roster) < 11, 'Initial roster bound exceeded')
        roster.append(dict(file=hex(cursor), pilot_id=data[cursor], level_raw=data[cursor+1],
                           unit_id=data[cursor+2], unit_flags=hex(data[cursor+3])))
        cursor += 4
    require(cursor == 0x30310 and len(roster) == 11, 'Initial roster boundary differs')
    cursor += 4  # terminator and separately-consumed carrier coordinate
    placements = []
    while u16(data, cursor) != 0xFFFF:
        require(len(placements) < 8, 'Initial placement bound exceeded')
        placements.append(dict(file=hex(cursor), x=data[cursor], y=data[cursor+1],
                               pilot_id=data[cursor+2]))
        cursor += 3
    require(len(placements) == 8 and cursor == 0x3032C, 'Initial placement boundary differs')
    require(cursor+2 == names.rom_offset(0x060000 | u16(data, 0x301C2)),
            'Next scenario boundary differs')
    require(roster == saved['deployment']['roster_additions'], 'Saved roster differs')
    joined = [join_pilot(roster, placements, p['pilot_id'])[1] for p in placements]
    require(joined == saved['deployment']['friendly_placements'], 'Saved placements differ')
    row, position = join_pilot(roster, placements, 45)
    require((row['unit_id'], position['x'], position['y']) == (36, 4, 21),
            'Selected initial robot or coordinate differs')
    counts = {str(robot): sum(r['unit_id'] == robot for r in roster) for robot in (36, 37)}
    require(counts == {'36': 1, '37': 0}, 'Initial candidate multiplicity differs')
    anchors = {}
    for name in CONSUMERS:
        span = saved['spans'][name]
        require(sha(data[int(span['start'], 16):int(span['end_exclusive'], 16)]) == span['sha256'],
                'Existing consumer anchor differs: ' + name)
        anchors[name] = span
    return dict(scenario_index=0, roster=row, placement=position,
                candidate_roster_occurrences=counts, existing_consumer_anchors=anchors,
                original_cpu_executed=False)


def pilot_name(data, names, category):
    raw, offset, _ = names.sfc_name_raw(data, category, 45)
    codes = names.name_codes(raw, 'sfc')
    expected = [0x100, 0x101, 0x102] if category == 0x10 else [0x101, 0x102]
    require(codes == expected and all(c in GLYPHS for c in codes), 'Selected pilot glyph differs')
    table_cpu = int.from_bytes(data[0x5277+3*category:0x527A+3*category], 'little')
    return dict(pilot_id=45, category=category, text=''.join(GLYPHS[c] for c in codes),
                pointer_file=hex(names.rom_offset(table_cpu)+2*45), string_file=hex(offset),
                string_sha256=sha(raw), string_length=len(raw))


def read_ps1_identity(data, names):
    """Known row and +0 u16 identity fields only. pilot row is never a person ID."""
    ram = names.Memory(data)
    unit = ram.u32(0x8013BD28) + 16 * 4
    raw_index = ram.u8(unit + 2)
    require(raw_index == 2, 'PS1 selected raw row differs')
    robot = ram.u32(0x8013BD34) + 30 * raw_index
    pilot_row = ram.u8(robot + 16)
    require(pilot_row == 2, 'PS1 selected pilot row differs')
    pilot = ram.u32(0x8013BD38) + 12 * pilot_row
    result = dict(unit_index=4, raw_index=raw_index, pilot_row=pilot_row,
                  pilot_id=ram.u16(pilot), robot_id=ram.u16(robot), weapon_slot=0, weapon_id=120)
    exact_integer_dict(result, dict(unit_index=4, raw_index=2, pilot_row=2,
                                   pilot_id=85, robot_id=30, weapon_slot=0, weapon_id=120), 'PS1 saved')
    return result, dict(unit_address=hex(unit), robot_row_address=hex(robot),
                       pilot_row_address=hex(pilot), pilot_id_field_offset=0,
                       pilot_id_field_width=2, pilot_row_is_person_id=False)


def verify_capture(root, saved, plan, names):
    root = Path(root)
    required = dict(saved['hashes']['commit_capture'])
    files = {CURRENT_RUN+'/'+file: expected for file, expected in required.items()}
    files.update({CURRENT_RUN+'/initial.ram': RAM_SHA,
                  PREVIOUS_RUN+'/final.ram': RAM_SHA,
                  PREVIOUS_RUN+'/final.snapshot': SNAPSHOT_SHA})
    for file, expected in files.items():
        require(sha((root / file).read_bytes()) == expected, 'Private capture changed: ' + file)
    runs = {r['run']: r for r in plan['runs']}
    current, previous = runs[CURRENT_RUN], runs[PREVIOUS_RUN]
    run = json.loads((root / CURRENT_RUN / 'run.json').read_text())
    require(current['parent'] == PREVIOUS_RUN and current['input_snapshot_sha256'] ==
            previous['final_snapshot_sha256'] == run['input_sha256']['snapshot'] == SNAPSHOT_SHA,
            'Controller snapshot chain differs')
    require(run['actions'] == current['actions'] and run['returncode'] == 0 and
            run['inputs_unchanged'] is True and run['snapshot_restore'] is True,
            'Saved run receipt differs')
    require(saved['whole_observer_valid'] is True and saved['commit_count'] == 1,
            'Saved clean PS1 observation required')
    initial = json.loads((root / CURRENT_RUN / 'initial.json').read_text())
    actor = initial['state']['actors']['0']
    require(actor['weapon_slot'] == 0 and actor['row']['unit_index'] == 4 and
            actor['row']['raw_index'] == 2 and actor['row']['robot_id'] == 30 and
            actor['row']['pilot_index'] == 2, 'Captured actor differs')
    result, addresses = read_ps1_identity((root / CURRENT_RUN / 'initial.ram').read_bytes(), names)
    return result, dict(existing_capture=CURRENT_RUN, preceding_capture=PREVIOUS_RUN,
                        initial_ram_sha256=RAM_SHA, preceding_final_ram_sha256=RAM_SHA,
                        input_snapshot_sha256=SNAPSHOT_SHA,
                        controller_chain_verified=True, captured_identity_addresses=addresses,
                        pilot_short_name='甲児',
                        name_basis='Previously reviewed natural UI and pinned positive-en README; pilot row +0 independently re-read',
                        new_game_execution=False, new_ps1_original_read=False), files


def inspect(repo, rom_path, observation_root, restored_first=None):
    repo, rom_path = Path(repo), Path(rom_path)
    pins = verify_sources(repo, restored_first)
    data = rom_path.read_bytes()
    require(len(data) == 1572864 and sha(data) == ROM_SHA, 'Exact supplied SFC original required')
    names = load_module(repo / LIVE)
    saved = json.loads(source_path(repo, FIRST+'evidence.json', restored_first).read_text())
    require(saved['scope']['internal_scenario_index'] == 0 and saved['source']['sha256'] == ROM_SHA,
            'Saved first-scenario context differs')
    scene = selected_deployment(data, names, saved)
    selected_names = [pilot_name(data, names, category) for category in (0x10, 0x11)]
    font = names.rom_offset(int.from_bytes(data[0x80003:0x80006], 'little'))
    require(font == 0x80856, 'Original selected font pointer differs')
    glyphs = [dict(code=hex(code), reading=reading, file=hex(font+code*32-0x1000),
                   length=32, sha256=sha(data[font+code*32-0x1000:font+code*32-0x1000+32]))
              for code, reading in GLYPHS.items()]
    base = json.loads((repo / BASE).read_text())
    mounts = []
    for candidate in base['sfc_mounted_candidates']:
        ident = candidate['robot_id']
        require(ident in (36, 37), 'Unexpected SFC candidate')
        record = names.sfc_record(data, 'robot', ident)
        slot = 4 if ident == 36 else 3
        require(record == int(candidate['record_file'], 16) and candidate['slot'] == slot,
                'Mounted candidate record or slot differs')
        at = record+0x16+2*slot
        word = names.u16(data, at)
        require(word & 0x3FF == 34 and not word & 0x8000 and
                sha(data[at:at+2]) == candidate['mount_sha256'], 'Selected mount differs')
        mounts.append(dict(robot_id=ident, weapon_slot=slot, weapon_id=34,
                           initial_roster_present=scene['candidate_roster_occurrences'][str(ident)] == 1))
    require(sorted(m['robot_id'] for m in mounts) == [36, 37], 'Both existing candidates required')
    weapon = names.sfc_record(data, 'weapon', 34)
    require(weapon == 0x233AD and data[weapon+8] == 5, 'SFC selected weapon cost differs')
    clean = json.loads((repo / PS1 / 'clean-mazinger.json').read_text())
    plan = json.loads((repo / PS1 / 'controller-plan.json').read_text())
    ps1, capture, capture_files = verify_capture(observation_root, clean, plan, names)
    initial = dict(scenario_index=0, pilot_id=45, robot_id=36, weapon_slot=4, weapon_id=34)
    result = dict(schema_version=1, scope='First-scenario initial identity only; not all-scenario variant mapping',
                  source=dict(sha256=ROM_SHA, bytes=len(data), unchanged=True),
                  saved_source_pin_count=len(pins), sfc_initial=scene, sfc_pilot_names=selected_names,
                  sfc_pilot_stat_pointer_file='0x2005a',
                  sfc_pilot_stat_record_file=hex(names.sfc_record(data, 'pilot', 45)),
                  new_selected_glyph_evidence=glyphs,
                  glyph_basis='Three selected original SFC glyphs privately rendered and visually read; not an automatic visual re-proof',
                  sfc_fixed_mounts=mounts, ps1_saved_identity=capture,
                  comparison=validate_initial_join(initial, ps1),
                  shared_selected_weapon=dict(name='冷凍ビーム', sfc_weapon_id=34, ps1_weapon_id=120,
                                              base_en=5, cost_alone_used_to_choose_variant=False),
                  not_established=['Meaning or transition conditions of SFC robot37',
                                   'Global or all-scenario correspondence of PS1 robot30',
                                   'Matching map coordinates or topology across versions',
                                   'Natural SFC runtime selection or full weapon eligibility',
                                   'Product adoption, state writeback or native integration'],
                  new_game_execution=False, new_cpu_execution=False)
    require(sha(rom_path.read_bytes()) == ROM_SHA, 'SFC original changed during inspection')
    for file, expected in capture_files.items():
        require(sha((Path(observation_root)/file).read_bytes()) == expected, 'Capture changed during inspection')
    verify_sources(repo, restored_first)
    return result


def guard_output(path):
    path = Path(path)
    require(path.parent.resolve() == HERE, 'Output must be a new file in this module directory')
    require(not path.exists() and not path.is_symlink(), 'Output already exists or aliases another file')


def write_new(path, result):
    guard_output(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--rom', type=Path, required=True)
    ap.add_argument('--observation-root', type=Path, required=True)
    ap.add_argument('--restored-first-scenario', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    guard_output(args.output)  # Reject aliases before reading any original.
    result = inspect(args.repo, args.rom, args.observation_root, args.restored_first_scenario)
    write_new(args.output, result)
