import os
from pathlib import Path
import unittest
import flag_semantics as f

class FlagSemanticsTests(unittest.TestCase):
    def test_threshold_and_hit_gate_exhaustive(self):
        for hit in (False, True):
            for ability in (0, 0x80):
                for en in range(256):
                    expected = hit and ability == 0x80 and en >= 20
                    self.assertEqual(f.flag_produced(hit=hit, weapon_flags=0x20,
                        defender_ability_byte=ability, defender_en=en), expected)

    def test_unrelated_weapon_bits_exhaustive(self):
        for weapon in range(256):
            self.assertEqual(f.flag_produced(hit=True, weapon_flags=weapon,
                defender_ability_byte=0x80, defender_en=20), bool(weapon & 0x20))

    def test_unrelated_ability_bits_exhaustive(self):
        for ability in range(256):
            self.assertEqual(f.flag_produced(hit=True, weapon_flags=0x20,
                defender_ability_byte=ability, defender_en=20), bool(ability & 0x80))

    def test_defender_en_is_not_spent_in_producer(self):
        for en in (0, 19, 20, 21, 255):
            stage = f.producer_stage(hit=True, weapon_flags=0x20,
                defender_ability_byte=0x80, defender_en=en, incoming_damage=650)
            self.assertEqual(stage['current_en_unchanged'], en)
            self.assertEqual(stage['damage_at_zero_stage'], 0 if en >= 20 else 650)

    def test_result_namespace_is_high_byte(self):
        stage = f.producer_stage(hit=True, weapon_flags=0x20,
            defender_ability_byte=0x80, defender_en=20, incoming_damage=650,
            initial_result_word=0x0120)
        self.assertEqual(stage['result_word'], 0x2120)
        self.assertTrue(stage['produced'])

    def test_no_unrelated_flags_clobbered(self):
        for initial in (0, 0x10, 0x40, 0x1000, 0xffff):
            stage = f.producer_stage(hit=True, weapon_flags=0x20,
                defender_ability_byte=0x80, defender_en=20,
                incoming_damage=65535, initial_result_word=initial)
            self.assertEqual(stage['result_word'], initial | 0x2000)
            self.assertEqual(stage['damage_at_zero_stage'], 0)

    def test_damage_zero_after_minimum_stage(self):
        for damage in (0, 1, 650, 9999, 65535):
            self.assertEqual(f.producer_stage(hit=True, weapon_flags=0x20,
                defender_ability_byte=0x80, defender_en=20,
                incoming_damage=damage)['damage_at_zero_stage'], 0)

    def test_miss_skips_producer(self):
        stage = f.producer_stage(hit=False, weapon_flags=0x20,
            defender_ability_byte=0x80, defender_en=255, incoming_damage=650)
        self.assertFalse(stage['produced'])
        self.assertEqual(stage['result_word'], 0)
        self.assertIsNone(stage['damage_at_zero_stage'])

    def test_stale_standalone_flag_not_same_as_cleared_normal_entry(self):
        base = dict(hit=True, weapon_flags=0x20, defender_ability_byte=0,
                    defender_en=0, incoming_damage=650)
        stale = f.producer_stage(**base, initial_result_word=0x2000)
        normal = f.producer_stage(**base, initial_result_word=0)
        self.assertFalse(stale['produced'])
        self.assertEqual(stale['damage_at_zero_stage'], 0)
        self.assertEqual(normal['damage_at_zero_stage'], 650)

    def test_ability_gate_does_not_reserve_weapon_cost(self):
        for en in (20, 21, 22, 23, 24):
            self.assertTrue(f.flag_produced(hit=True, weapon_flags=0x20,
                defender_ability_byte=0x80, defender_en=en))
            self.assertTrue(en >= 5)
            self.assertLess(en, 20 + 5)
        # These are arithmetic diagnostics only. Reaching a battle where the
        # same participant uses weapon323 and activates this defense is open.

    def test_invalid_inputs(self):
        base = dict(hit=True, weapon_flags=0x20, defender_ability_byte=0x80, defender_en=20)
        for name in ('weapon_flags', 'defender_ability_byte', 'defender_en'):
            for value in (-1, 256, True, 1.2, None):
                with self.assertRaises(ValueError):
                    f.flag_produced(**(base | {name: value}))
        for value in (0, 1, None, 'true'):
            with self.assertRaises(ValueError):
                f.flag_produced(**(base | {'hit': value}))

    def test_expected_original_and_sparse_instruction_gates(self):
        if not os.environ.get('SFC_ROM') or not os.environ.get('SFC_REPO'):
            self.skipTest('Exact original and sparse repository paths are required')
        result = f.inspect(os.environ['SFC_ROM'], os.environ['SFC_REPO'])
        self.assertEqual(result['instruction_gate_count'], len(f.GATES))
        self.assertTrue(result['source']['unchanged'])
        self.assertIsNone(result['ui_ability_name'])
        self.assertIsNone(result['total_battle_en_cost'])
        self.assertFalse(result['natural_activation_observed'])

if __name__ == '__main__':
    unittest.main()
