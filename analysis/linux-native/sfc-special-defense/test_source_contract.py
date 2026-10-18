# SPDX-License-Identifier: MIT
import unittest
from source_contract import (pre_hit_slice, beam_tail_slice, selected_defense,
                             barrier_cost_slice, pair_special_eligibility)
from verify_source import Reader, derive, offset


class StaticMeaningTests(unittest.TestCase):
    def test_selected_defense_has_no_random_input(self):
        for core in range(65536):
            self.assertEqual(selected_defense(core), core // 2)

    def test_evasion_morale_boundary(self):
        for morale in [0, 100, 129]:
            self.assertEqual(pre_hit_slice(4, morale, 86, 0, 0).special_draws, 0)
        for morale in [130, 131, 200, 255]:
            self.assertEqual(pre_hit_slice(4, morale, 86, 0, 0, 1).hit_value, 0)
            self.assertEqual(pre_hit_slice(4, morale, 86, 0, 0, 0).hit_value, 86)

    def test_all_raw_words_evasion_is_parity(self):
        for raw in range(65536):
            got = pre_hit_slice(4, 130, 86, 0, 0, raw)
            self.assertEqual((got.hit_value, got.result_bits, got.special_draws),
                             (0 if raw & 1 else 86, 0x4000 if raw & 1 else 0, 1))

    def test_status_order_does_not_undo_draw_or_special_marker(self):
        self.assertEqual(pre_hit_slice(4, 130, 86, 0x1000, 0, 1).hit_value, 100)
        got = pre_hit_slice(4, 130, 86, 0x1000, 0x0800, 1)
        self.assertEqual((got.hit_value, got.result_bits, got.special_draws), (0, 0x4000, 1))
        self.assertEqual(pre_hit_slice(0, 100, 255, 0x1000, 0).hit_value, 100)
        self.assertEqual(pre_hit_slice(0, 100, 255, 0, 0x0800).hit_value, 0)

    def test_all_capability_bytes_independent_bits(self):
        for cap in range(256):
            for attr in [0, 0x10, 0x20, 0x30, 0x40, 0x120]:
                got = pair_special_eligibility(cap, attr)
                self.assertEqual(got['random_evasion_capability'], bool(cap & 4))
                self.assertEqual(got['beam_nullification_capability'], bool(cap & 128))
                self.assertEqual(got['beam_absorption_capability'], bool(cap & 8))
                self.assertEqual(got['incoming_beam_attribute'], bool(attr & 32))
                self.assertEqual(got['primary_weapon_10_effect_candidate'], bool(attr & 16))

    def test_fixed_source_values_neutral_for_relevant_capabilities(self):
        # Small selected source facts, not all records or a table transplant.
        for attr in [0x40, 0x120]:
            p = pair_special_eligibility(0, attr)
            self.assertFalse(p['random_evasion_capability'])
            self.assertFalse(p['beam_nullification_capability'])
            self.assertFalse(p['beam_absorption_capability'])
            self.assertFalse(p['primary_weapon_10_effect_candidate'])
            self.assertEqual(beam_tail_slice(attr, 0, 255, 357, 800, 800).amount, 357)

    def test_beam_qualification_and_en_boundary(self):
        for cap in range(256):
            for attr in [0, 0x20]:
                for en in [0, 19, 20, 255]:
                    r = beam_tail_slice(attr, cap, en, 650, 800, 1000)
                    nullify = bool(attr & 32 and cap & 128 and en >= 20)
                    absorb = bool(attr & 32 and cap & 8)
                    self.assertEqual(bool(r.result_bits & 0x2000), nullify)
                    self.assertEqual(bool(r.result_bits & 0x1000), absorb)
                    self.assertEqual(r.amount, 0 if nullify else 200 if absorb else 650)
                    self.assertEqual(r.hp_operation, 'add' if absorb else 'subtract')

    def test_full_hp_absorption_is_zero_not_lethal(self):
        r = beam_tail_slice(0x20, 8, 0, 650, 800, 800)
        self.assertEqual((r.amount, r.result_bits, r.hp_operation), (0, 0x1000, 'add'))

    def test_hp_equality_and_zero_boundaries(self):
        for hp in [0, 1, 649, 650, 651]:
            r = beam_tail_slice(0, 0, 0, 650, hp, 1000)
            self.assertEqual(r.amount, min(hp, 650))
            self.assertEqual(bool(r.result_bits & 0x8000), 650 >= hp)
        r = beam_tail_slice(0x20, 0x88, 20, 650, 0, 1000)
        self.assertEqual((r.amount, r.result_bits, r.hp_operation), (0, 0x3000, 'add'))

    def test_barrier_cost_order_saturates(self):
        for cost in range(256):
            self.assertEqual(barrier_cost_slice(0x2000, 0x2000, cost, cost),
                             (min(255, cost+20), min(255, cost+20), False))
            self.assertEqual(barrier_cost_slice(0xA000, 0x2000, cost, cost),
                             (cost, min(255, cost+20), True))

    def test_invalid_inputs_fail(self):
        invalid = [lambda: selected_defense(-1), lambda: selected_defense(65536),
                   lambda: selected_defense(True),
                   lambda: pre_hit_slice(4, 130, 86, 0, 0),
                   lambda: pre_hit_slice(0, 130, 86, 0, 0, 1),
                   lambda: pre_hit_slice(4, 130, 86, 0, 0, 65536),
                   lambda: beam_tail_slice(0, 0, 0, 1, 2, 1),
                   lambda: beam_tail_slice(0, 0, 256, 1, 1, 1),
                   lambda: barrier_cost_slice(0, 0, 0, 256),
                   lambda: pair_special_eligibility(256, 0)]
        for fn in invalid:
            with self.assertRaises(ValueError): fn()

    def test_lorom_and_bounds(self):
        self.assertEqual(offset(0x02DA6C), 0x15A6C)
        r = Reader(bytes([1, 2, 3]))
        self.assertEqual(r.u16(0), 513)
        for off, size in [(-1, 1), (0, -1), (3, 1), (2, 2)]:
            with self.assertRaises(ValueError): r.span(off, size)
        with self.assertRaises(ValueError): offset(0x7eDA6C)
        with self.assertRaises(ValueError): offset(0x020000)
        with self.assertRaises(ValueError): r.record(0, 0)

    def test_identity_gate(self):
        with self.assertRaisesRegex(ValueError, 'before decoding'): derive(bytes())
        with self.assertRaisesRegex(ValueError, 'before decoding'): derive(bytes(1572864))

if __name__ == '__main__':
    unittest.main()
