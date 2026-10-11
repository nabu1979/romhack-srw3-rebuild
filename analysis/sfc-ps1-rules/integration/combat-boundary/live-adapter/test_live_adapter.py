# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import tempfile
import unittest
from live_adapter import (Memory, Exe, name_codes, selected_name, upgrade_stages,
                          weapon_stage, native_slot, native_joint, sfc_joint,
                          native_damage, sfc_damage, sfc_pre_tile_damage, write_new, native_exchange)
from verify import validate_public

HERE = Path(__file__).resolve().parent


class Models(unittest.TestCase):
    def test_packed_machine_fields(self):
        for stage in range(16):
            w2, w4, w6 = (stage & 7) << 13, (stage >> 3) | (stage << 1) | (stage << 5) | (stage << 9) | ((stage & 7) << 13), stage >> 3
            self.assertEqual(upgrade_stages(w2, w4, w6), dict.fromkeys(('hp', 'en', 'armor', 'limit', 'dex'), stage))

    def test_weapon_storage_is_independent(self):
        self.assertEqual(weapon_stage(0xA3, 0), 10)
        self.assertEqual(weapon_stage(0xA3, 1), 3)
        self.assertEqual(weapon_stage(0x30, 2), 3)
        self.assertEqual(weapon_stage(0x03, 2), 0)
        with self.assertRaises(ValueError):
            weapon_stage(0, 18)

    def test_native_selector_branches(self):
        for mode in (7, 8, 9):
            for move in (0, 1):
                for flags in (0, 0x40, 0x81):
                    self.assertEqual(native_slot(move, mode, flags), 3)
        self.assertEqual(native_slot(0, 0, 0), 2)
        self.assertEqual(native_slot(1, 0, 0), 0)
        self.assertEqual(native_slot(1, 0, 0x40), 1)
        for move in (2, 3):
            self.assertIsNone(native_slot(move, 9, 0x40))
        with self.assertRaises(ValueError):
            native_slot(4, 0, 0)

    def test_rank_semantics_are_not_interchangeable(self):
        self.assertEqual(native_joint(4, 4), 120)
        self.assertEqual(sfc_joint(4, 4), 70)
        self.assertEqual(native_joint(0, 7), 0)
        self.assertEqual(sfc_joint(0, 7), 65)
        self.assertEqual(sfc_joint(7, 7), 100)
        self.assertEqual(native_joint(7, 7), 0)

    def test_native_round_each_stage(self):
        case = dict(weapon_power=1001, weapon_percent=70, pilot_attack=123,
                    attack_morale=127, attack_percent=80, armor=456,
                    defense_morale=119, defense_percent=100, tile_percent=90)
        r = native_damage(case)
        self.assertEqual(r['attack_steps'], [700, 861, 1093, 874])
        self.assertEqual(r['defense_steps'], [542, 542])
        self.assertEqual(r['ordinary_return'], 298)

    def test_sfc_prepared_contract_and_missing_values(self):
        prepared = dict(attack_byte=34, weapon_power=550, weapon_percent=100,
                        attack_percent=100, attack_morale=100, defense_value=240,
                        defense_percent=100, defense_morale=100, tile_percent=100)
        self.assertEqual(sfc_damage(prepared), 650)
        for field in prepared:
            bad = dict(prepared)
            bad[field] = None
            with self.assertRaises(ValueError):
                sfc_damage(bad)
        prepared['attack_percent'] = 120
        with self.assertRaises(ValueError):
            sfc_damage(prepared)

    def test_sfc_integer_boundaries(self):
        base = dict(attack_byte=0, weapon_power=101, weapon_percent=99,
                    attack_percent=99, attack_morale=101, defense_value=1,
                    defense_percent=99, defense_morale=101, tile_percent=99)
        # floor(101*.99)=99, products=989901 - 9999 =>97, then *.99=>96
        self.assertEqual(sfc_damage(base), 96)
        base['defense_value'] = 1000
        self.assertEqual(sfc_damage(base), 0)

    def test_original_name_prefix_is_not_numeric_id_alias(self):
        self.assertEqual(name_codes(bytes.fromhex('1918ec4eec49ff'), 'ps1'), [25, 24, 334, 329])
        self.assertEqual(name_codes(bytes.fromhex('1918f04ef049ff'), 'sfc'), [25, 24, 334, 329])
        self.assertEqual(selected_name(bytes.fromhex('1918ec4eec49ff'), 'ps1')[0], 'DC兵士')
        with self.assertRaises(ValueError):
            name_codes(b'\xec', 'ps1')
        with self.assertRaises(ValueError):
            selected_name(b'\x90\xff', 'ps1')

    def test_memory_does_not_wrap_invalid_addresses(self):
        mem = Memory(bytes(0x200000))
        self.assertEqual(mem.u32(0x80000000), 0)
        for address in (0, 0xA0000000, 0x80200000, -1):
            with self.assertRaises(ValueError):
                mem.u8(address)
        with self.assertRaises(ValueError):
            mem.u32(0x801FFFFF)
        with self.assertRaises(ValueError):
            Memory(bytes(1))

    def test_unknown_exe_is_rejected(self):
        with self.assertRaises(ValueError):
            Exe(bytes(2048))

    def test_new_output_is_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'output.json'
            write_new(path, {'test': 1})
            with self.assertRaises(FileExistsError):
                write_new(path, {'test': 2})
            self.assertEqual(json.loads(path.read_text()), {'test': 1})
            link = Path(tmp) / 'link.json'
            link.symlink_to(path)
            with self.assertRaises(FileExistsError):
                write_new(link, {'test': 3})


class PublicEvidence(unittest.TestCase):
    def setUp(self):
        self.e = json.loads((HERE / 'evidence.json').read_text())

    def test_public_replay(self):
        r = validate_public(self.e)
        self.assertEqual(r['native_static_model_damage'], [336, 326])
        self.assertFalse(r['exact_source_rechecked'])

    def test_fixed_actor_and_sfc_namespaces(self):
        a, d = self.e['ps1_live_actors']
        self.assertEqual((a['robot_id'], d['robot_id']), (224, 211))
        target = self.e['sfc_partial_actors']
        self.assertEqual([x['robot_candidates'][0]['id'] for x in target], [135, 115])
        self.assertEqual([x['id'] for x in target[0]['pilot_candidates']], [161, 169])
        self.assertEqual(target[0]['pilot_unique_record_count'], 1)

    def test_verified_space_and_pre_tile_endpoint_are_separate(self):
        pairs = self.e['sfc_partial_exchanges']
        self.assertEqual([x['damage_core_inputs']['attack_percent'] for x in pairs], [95, 90])
        self.assertEqual([x['damage_core_inputs']['defense_percent'] for x in pairs], [90, 95])
        self.assertEqual(sfc_pre_tile_damage(pairs[1]['damage_core_inputs']), 357)
        self.assertEqual(pairs[1]['damage_core_inputs']['tile_percent'], 100)
        self.assertIsNone(self.e['terrain_semantic_contract']['sfc_exact_tile_class'])
        self.assertEqual(pairs[0]['damage_core_inputs']['weapon_power'], 350)

    def test_different_weapon_environment_source(self):
        attack, counter = self.e['native_static_reconstruction']
        self.assertEqual(attack['attacker_environment_map_slot'], 7)
        self.assertEqual(counter['attacker_environment_map_slot'], 7)
        # Artificial environments exercise selector routing, not a new game run.
        actors = copy.deepcopy(self.e['ps1_live_actors'])
        actors[0]['terrain']['selected_native_slot'] = 0
        actors[1]['terrain']['selected_native_slot'] = 2
        out = native_exchange(actors[0], actors[1])
        self.assertEqual(out['attacker_slot'], 2)
        actors[0]['weapon']['environment_source_class'] = 0
        self.assertEqual(native_exchange(actors[0], actors[1])['attacker_slot'], 0)

    def test_weapon_policy_keeps_source_and_target_separate(self):
        pairs = self.e['sfc_partial_exchanges']
        self.assertEqual([sfc_damage(p['damage_core_inputs']) for p in pairs], [325, 357])
        self.assertEqual([p['sfc_expected_hit_core'] for p in pairs], [99, 86])
        self.assertEqual(self.e['ps1_live_actors'][0]['weapon']['stage'], 3)
        self.assertEqual(self.e['ps1_live_actors'][0]['weapon']['effective_power'], 500)
        self.assertEqual(self.e['sfc_partial_actors'][0]['weapon_upgrade_contribution_to_sfc_power'], 0)
        self.assertEqual(self.e['sfc_partial_actors'][0]['weapon_power_for_sfc_core'], 350)
        for pair in pairs:
            self.assertIsNone(pair['final_damage'])
            self.assertFalse(pair['readiness']['live_game_connection'])
            self.assertFalse(pair['readiness']['hit_miss_resolution'])

    def test_rejects_mutated_evidence(self):
        mutations = [
            lambda e: e.update(live_sfc_adapter_ready=True),
            lambda e: e['weapon_upgrade_policy'].update(decision='retain'),
            lambda e: e['sfc_partial_actors'][0].update(weapon_upgrade_contribution_to_sfc_power=150),
            lambda e: e['terrain_semantic_contract'].update(sfc_exact_tile_class=24),
            lambda e: e['terrain_semantic_contract']['sfc_scope'].update(tileset_selector=3),
            lambda e: e['sfc_partial_actors'][1]['terrain_translation'].update(sfc_exact_tile_class=24),
            lambda e: e['sfc_partial_exchanges'][1]['readiness'].update(hit_miss_resolution=True),
            lambda e: e['sfc_partial_actors'][1].update(unresolved=[]),
            lambda e: e['source_sha256_before'].update(ram='0' * 64),
            lambda e: e['ps1_live_actors'][0]['weapon'].update(stage=0),
            lambda e: e['ps1_live_actors'][0]['terrain'].update(selected_native_slot=1),
            lambda e: e['native_static_reconstruction'][0]['model'].update(ordinary_return=337),
            lambda e: e['existing_observation'][0].update(flags=7),
            lambda e: e['sfc_partial_actors'][0].update(weapon_power_for_sfc_core=500),
            lambda e: e['sfc_partial_actors'][1].update(growth_terms=1),
            lambda e: e['sfc_partial_exchanges'][1]['damage_core_inputs'].update(attack_percent=100),
        ]
        for change in mutations:
            with self.subTest(change=change):
                bad = copy.deepcopy(self.e)
                change(bad)
                with self.assertRaises(ValueError):
                    validate_public(bad)


if __name__ == '__main__':
    unittest.main()
