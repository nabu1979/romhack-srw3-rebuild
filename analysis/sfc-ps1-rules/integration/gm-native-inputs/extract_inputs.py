# SPDX-License-Identifier: MIT
"""Read existing GM input scalars. Never runs native code or mutates game data."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def check_hash(data, expected):
    require(sha(data) == expected, 'Input revision mismatch')


def load_sources(repo, private):
    pins = json.loads((HERE / 'source-pins.json').read_text())['sources']
    paths = {key: (Path(repo) if row['scope'] == 'repository' else Path(private)) /
             row['relative_path'] for key, row in pins.items()}
    data = {key: path.read_bytes() for key, path in paths.items()}
    for key, value in data.items():
        check_hash(value, pins[key]['sha256'])
    return paths, data


def project_gm_ammo(count, model, mount=0x04B2, capacity=8):
    """Explicit host-only count projection, not an SFC observation or writer."""
    require(type(count) is int and 1 <= count <= capacity,
            'Only a known positive live count within the matched capacity is supported')
    require(mount == 0x04B2 and capacity == 8, 'Unsupported selected SFC weapon')
    # Upper byte is a host container only. No SFC or PS1 adjacent byte is copied.
    gate = model.selection_resource_gate(mount, count, capacity, 80, 0, 100, 0)
    result = model.consume_ammo(mount, count, capacity)
    require(gate['resource_slice_passed'] and result['written'], 'Selected count projection failed')
    return dict(before=count, after=result['ammo_word'] & 255,
                local_resource_gate_passed=True, native_write=False,
                natural_sfc_observation=False, projection_adopted=False)


def initial_row(wram, first_scene, xy, expected_index, kind):
    require(len(wram) == 131072, 'Expected saved 128 KiB WRAM')
    u16 = lambda at: int.from_bytes(wram[at:at + 2], 'little')
    entries = first_scene['deployment'][kind]
    declarations = [row for row in entries if (row['x'], row['y']) == xy]
    require(len(declarations) == 1, 'Ambiguous original placement coordinate')
    matches = [index for index in range(0, 128, 2)
               if u16(0x1586 + index) != 0 and
               (wram[0x1506 + index], wram[0x1507 + index]) == xy]
    require(matches == [expected_index], 'Saved natural placement does not join uniquely')
    i = matches[0]
    return dict(byte_index=i, coordinate=list(xy),
                identity_basis='Unique original placement coordinate; no unknown runtime ID interpretation',
                robot_id=declarations[0]['unit_id'], pilot_id=declarations[0]['pilot_id'],
                level_raw=declarations[0]['level_raw'],
                status1386=u16(0x1386 + i), state1306=u16(0x1306 + i),
                ability1907=wram[0x1907 + i],
                known_en20_defense_bit80=bool(wram[0x1907 + i] & 128),
                current_en=wram[0x1786 + i], current_hp=u16(0x1806 + i),
                morale=wram[0x1607 + i],
                known_spirit_mask_0400_0800_1000_4000=u16(0x1386 + i) & 0x5C00,
                critical_delta_half_bit0100=bool(u16(0x1306 + i) & 256),
                scope='Existing SFC initial selection snapshot; not PS1 battle24 current state')


def extract(repo, private):
    paths, data = load_sources(repo, private)
    live = module('phase64_live', paths['live'])
    pa = module('phase64_ps1_ammo', paths['ps1_ammo'])
    sr = module('phase64_sfc_resource', paths['sfc_resource'])
    ram = live.Memory(data['ram'])
    exe = live.Exe(data['exe'], ram)
    gm = json.loads(data['gm'])
    existing = json.loads(data['resources'])
    scene = json.loads(data['first_scene'])
    require(data['sfc_initial'] == data['sfc_initial_duplicate'], 'Saved WRAM captures differ')
    actors = []
    for side, slot, weapon_slot in ((0, 62, 1), (1, 7, 2)):
        actor = live.extract_actor(exe, ram, slot, weapon_slot)
        require((ram.u8(0x8013BFFC + side), ram.u8(0x8013C0AC + side)) ==
                (slot, weapon_slot), 'Current selected action differs')
        mount = int(actor['weapon']['list_address'], 16)
        weapon = exe.record('weapon', actor['weapon']['id'])
        group = exe.u8(mount + 2)
        mapped = pa.mapped_index(group)
        offset = pa.ammo_relative_offset(slot, mapped)
        address = None if offset is None else ram.u32(0x8013BD3C) + offset
        unit = int(actor['unit_work_address'], 16)
        actors.append(dict(side=side, map_slot=slot, raw_robot_row=actor['robot_slot'],
            robot_id=actor['robot_id'], pilot_row=actor['pilot_slot'], pilot_id=actor['pilot_id'],
            level=actor['level'], morale=actor['morale'], hp_current=actor['hp_current'],
            en_current=actor['en_current'], unit_work_address=hex(unit),
            robot_work_address=actor['robot_work_address'],
            unit_status_word=ram.u32(unit + 8),
            packed_ps1_counter_policy=(ram.u32(unit) >> 31) | ((ram.u32(unit + 4) & 1) << 1),
            active_special_ids=actor['pilot']['active_special_ids'],
            shield_eligible=actor['robot']['shield_eligible'],
            coordinate=[actor['terrain']['x'], actor['terrain']['y']],
            weapon_id=actor['weapon']['id'], weapon_slot=weapon_slot,
            mount_address=hex(mount), mount_word=exe.u16(mount), group_byte=group,
            mapped_ammo_index=mapped, ammo_managed=mapped != 255,
            current_ammo_address=None if address is None else hex(address),
            current_ammo=None if address is None else ram.u8(address),
            source_capacity=exe.u8(weapon + 12), source_base_en=exe.u16(weapon + 13),
            source_count_address=hex(weapon + 12)))
    require([(a['pilot_id'], a['current_ammo'], a['en_current']) for a in actors] ==
            [(322, None, 91), (170, 8, 80)], 'Selected natural state differs')
    sfc_weapons = []
    for rid, wid, slot in ((135, 51, 0), (115, 178, 2)):
        robot = live.sfc_record(data['rom'], 'robot', rid)
        weapon = live.sfc_record(data['rom'], 'weapon', wid)
        mount = live.u16(data['rom'], robot + 22 + 2 * slot)
        require(mount & 1023 == wid and mount & 0x8000 == 0, 'SFC selected mount differs')
        sfc_weapons.append(dict(robot_id=rid, weapon_id=wid, slot=slot, mount=mount,
            ammo_group=sr.ammo_group(mount), ammo_offset=sr.ammo_offset(mount),
            base_capacity=data['rom'][weapon + 7], base_en=data['rom'][weapon + 8],
            threshold=data['rom'][weapon + 9], record0=data['rom'][weapon],
            target_mask=live.u16(data['rom'], weapon + 10),
            known_en20_incoming_bit20=bool(data['rom'][weapon] & 32)))
    window = existing['resource_windows']['battle31-map-return']
    stores = [{key: s[key] for key in ('label', 'address', 'width', 'before', 'after',
               'pre_pc', 'post_pc', 'seq', 'commit_id', 'iteration', 'helper_id')}
              for s in window['stores'] if s['label'] in ('ammo', 'primary_en', 'secondary_en')]
    ammo = [s for s in stores if s['label'] == 'ammo']
    require(len(ammo) == 1 and (ammo[0]['address'], ammo[0]['before'], ammo[0]['after']) ==
            (int(actors[1]['current_ammo_address'], 16), 8, 7), 'Accepted ammo-store evidence differs')
    en = [s for s in stores if s['label'] != 'ammo']
    require(len(en) == 4 and all(s['before'] == s['after'] for s in en), 'Accepted EN evidence differs')
    rows = [initial_row(data['sfc_initial'], scene, (22, 15), 72, 'enemy_rows'),
            initial_row(data['sfc_initial'], scene, (22, 17), 74, 'enemy_rows'),
            initial_row(data['sfc_initial'], scene, (6, 21), 10, 'friendly_placements')]
    require([(r['robot_id'], r['pilot_id'], r['ability1907']) for r in rows] ==
            [(135, 161, 0), (135, 161, 0), (115, 20, 0)], 'Initial counterpart identity differs')
    initial_ammo_address = 0x1B06 + rows[2]['byte_index'] + sfc_weapons[1]['ammo_offset']
    raw_initial_ammo = data['sfc_initial'][initial_ammo_address]
    require(raw_initial_ammo == 255, 'Expected SFC initial lazy count sentinel')
    lazy = sr.selection_resource_gate(0x04B2, raw_initial_ammo, 8, 80, 0, 100, 0)
    projection = project_gm_ammo(actors[1]['current_ammo'], sr)
    reactions = [a['stats']['reaction'] for a in gm['sfc_actors']]
    limits = [a['stats']['limit'] for a in gm['sfc_actors']]
    delta = [max(0, min(reactions[i], limits[i]) - min(reactions[1-i], limits[1-i]))
             for i in (0, 1)]
    initial_threshold = [(delta[i] // 2 if row['critical_delta_half_bit0100'] else delta[i]) + 1
                         for i, row in enumerate((rows[0], rows[2]))]
    for key, path in paths.items():
        require(sha(path.read_bytes()) == sha(data[key]), 'Source changed during extraction')
    return dict(schema_version=1,
        scope='Inputs for one PS1-native prepared-stat/SFC-core connection diagnostic',
        new_game_execution=False, new_native_execution=False, new_original_branch_analysis=False,
        sources_unchanged=True, source_sha256={k: sha(v) for k, v in data.items()},
        ps1_live_actors=actors, ps1_resource_state_base=hex(ram.u32(0x8013BD3C)),
        sfc_fixed_weapon_resources=sfc_weapons,
        existing_ps1_resource_observation=dict(accepted_summary_source='ps1/resource-handoff/evidence.json',
            event_sha256=window['private_events_sha256'], stores=stores,
            original_ammo_writer_retained=True, new_native_ammo_writer=False,
            provenance_warning='The accepted summary pins corrected events. Do not substitute the preserved first-attempt events file.'),
        explicit_ps1_to_sfc_ammo_projection=projection,
        sfc_initial_reference=dict(rows=rows,
            gm_ammo_address=hex(initial_ammo_address), gm_raw_ammo=raw_initial_ammo,
            gm_raw_ammo_meaning='Uninitialized sentinel, not 255 usable shots',
            gm_known_local_lazy_initialization=lazy['ammo_word'] & 255,
            lazy_initialization_executed_in_game=False,
            current_state_equivalence_with_ps1_battle24=False,
            initial_attribute_invariance_to_ps1_progress_proved=False),
        prepared_core=dict(damage=[325, 357], hit=[99, 86],
            evidence_scope=gm['case'], final_damage=None,
            conditional_neutral_hp_after_by_ps1_actor=[443, 575]),
        staged_minimum=dict(
            scope='Actual caller8009527C and exact pair only; PS1 selection, hit/critical RNG and resource owners retained',
            current_ammo_input_resolved=True,
            original_ps1_state_guard=dict(unit_status_word=[65535, 65535], current_ammo=[None, 8],
                active_special_ids=[[60], []], hp=[800, 900], en=[91, 80], selected_slots=[1, 2]),
            unknown_values_defaulted_to_zero=False,
            neutral_result_acceptance='Require both resolved ordinary hits, no critical/kill/absorb, verified neutral helper/outer conditions, expected amount and descriptor EN; otherwise the verification observer must stop before raw commit and discard diagnostic; this is not an implemented native product guard',
            resource_owner='Original PS1 helper/descriptor writers only; never also apply host projection',
            not_required_now=['A same-progress natural SFC snapshot',
                'A native SFC RNG/status/action/defense-capability subsystem',
                'Full SFC weapon-list/cache membership, all maps or all special abilities']),
        future_full_sfc_resolution=dict(
            required=['Translate current status and action semantics rather than copy packed words',
                'Establish capability1907 provenance or explicitly scoped supported attribute policy',
                'Own SFC hit/critical draws and special flags without duplicate PS1 effects',
                'Select one native resource owner before enabling SFC resource writes'],
            enemy_initial_critical_threshold=initial_threshold[0],
            enemy_without_half_bit_threshold=delta[0] + 1,
            gm_initial_critical_threshold=initial_threshold[1],
            sfc_known_en20_fresh_path_in_initial_reference=False,
            sfc_known_en20_fresh_path_at_ps1_progress=None,
            initial_snapshot_attribute_auto_adoption=False),
        native_input_design_ready_for_review=True, native_execution_verified=False,
        complete_sfc_battle_ready=False)


def write_new(output, value):
    output = Path(output)
    require(output.parent.resolve() == HERE, 'Output must be in this artifact directory')
    require(not output.exists() and not output.is_symlink(), 'Refusing existing output or symlink')
    with output.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')


class InputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get('PHASE64_REPO') or not os.environ.get('PHASE64_PRIVATE'):
            raise unittest.SkipTest('Set PHASE64_REPO and PHASE64_PRIVATE for exact-input checks')
        cls.repo = Path(os.environ['PHASE64_REPO'])
        cls.private = Path(os.environ['PHASE64_PRIVATE'])
        cls.result = extract(cls.repo, cls.private)

    def test_exact_repeat(self):
        self.assertEqual(self.result, extract(self.repo, self.private))
        self.assertEqual(self.result, json.loads((HERE / 'inputs.json').read_text()))
        self.assertTrue(self.result['sources_unchanged'])

    def test_ammo_and_owners(self):
        enemy, gm = self.result['ps1_live_actors']
        self.assertIsNone(enemy['current_ammo'])
        self.assertIsNone(enemy['current_ammo_address'])
        self.assertEqual(gm['current_ammo'], 8)
        stores = self.result['existing_ps1_resource_observation']['stores']
        self.assertEqual([(s['before'], s['after']) for s in stores if s['label'] == 'ammo'], [(8, 7)])
        self.assertEqual(len([s for s in stores if s['label'] != 'ammo']), 4)
        self.assertFalse(self.result['existing_ps1_resource_observation']['new_native_ammo_writer'])

    def test_initial_reference_scope_and_sentinel(self):
        ref = self.result['sfc_initial_reference']
        self.assertEqual(ref['gm_raw_ammo'], 255)
        self.assertEqual(ref['gm_known_local_lazy_initialization'], 8)
        self.assertFalse(ref['current_state_equivalence_with_ps1_battle24'])
        self.assertEqual([r['ability1907'] for r in ref['rows']], [0, 0, 0])
        future = self.result['future_full_sfc_resolution']
        self.assertIsNone(future['sfc_known_en20_fresh_path_at_ps1_progress'])
        self.assertEqual(future['enemy_initial_critical_threshold'], 3)
        self.assertEqual(future['enemy_without_half_bit_threshold'], 6)
        self.assertFalse(self.result['complete_sfc_battle_ready'])

    def test_projection_rejects_unknown_and_sentinel(self):
        paths, _ = load_sources(self.repo, self.private)
        model = module('test_phase64_resources', paths['sfc_resource'])
        self.assertEqual(project_gm_ammo(8, model)['after'], 7)
        for bad in (None, False, True, -1, 0, 9, 255, '8'):
            with self.assertRaises(ValueError):
                project_gm_ammo(bad, model)

    def test_hash_and_write_guards(self):
        with self.assertRaises(ValueError):
            check_hash(b'altered', '0' * 64)
        with self.assertRaises(ValueError):
            write_new(HERE / 'source-pins.json', {})
        with self.assertRaises(ValueError):
            write_new(HERE.parent / 'refused-phase64-output.json', {})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--private-root', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    write_new(args.output, extract(args.repo, args.private_root))
