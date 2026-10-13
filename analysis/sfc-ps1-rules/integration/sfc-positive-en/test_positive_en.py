# SPDX-License-Identifier: MIT
import json
import os
from pathlib import Path
import tempfile
import unittest
import positive_en as p

def default_repo():
    for root in p.HERE.parents:
        if (root / p.CHAIN / 'resource_chain.py').is_file():
            return root
    return p.HERE.parents[1] / 'repo-candidate'


REPO = Path(os.environ.get('SFC_REPO', default_repo()))
ROM = Path(os.environ['SFC_ROM']) if os.environ.get('SFC_ROM') else None


class PositiveEnTests(unittest.TestCase):
    def test_saved_source_pins(self):
        self.assertEqual(p.verify_pins(REPO), 12)

    def test_original_hash_and_length_are_required(self):
        for bad in (b'', bytes(p.ROM_SIZE - 1), bytes(p.ROM_SIZE)):
            with self.assertRaises(ValueError):
                p.checked_original(bad)

    def test_actual_mount_selected(self):
        self.assertEqual(p.MOUNT & 1023, 323)
        self.assertEqual((p.MOUNT >> 10) & 15, 8)
        self.assertFalse(p.MOUNT & 0x8000)
        with self.assertRaises(ValueError):
            p.local_eligibility(5, 0x143)  # Same ID, invented ammo group0 rejected.

    def test_all_en_gate_values(self):
        for current in range(256):
            gate = p.local_eligibility(current)
            self.assertEqual(gate['resource_slice_passed'], current >= 5)
            self.assertIsNone(gate['full_weapon_usable'])
            self.assertEqual(gate['ammo_gate'], 'bypassed_by_actual_mount')
            self.assertEqual(gate['record9_gate'], 'bypassed_by_zero_threshold')

    def test_gate_fail_does_not_claim_commit(self):
        for current in range(5):
            case = p.flag_free_baseline(current)
            self.assertIsNone(case['prepared_cost'])
            self.assertIsNone(case['en_after_one_commit'])
            self.assertFalse(case['natural_observation'])

    def test_boundary_baselines(self):
        for current, expected in ((5, 0), (6, 1), (255, 250)):
            case = p.flag_free_baseline(current)
            self.assertEqual(case['prepared_cost'], 5)
            self.assertEqual(case['en_after_one_commit'], expected)
            self.assertEqual(case['adjacent_byte_after'], 0xA5)

    def test_reset_clears_pair_preserves_following_byte(self):
        for guard in range(256):
            self.assertEqual(p.reset_pair((guard << 16) | 0xFFFF), guard << 16)

    def test_primary_tsb_preserves_counter_and_following_byte(self):
        for low in range(256):
            before = 0xA55A00 | low
            self.assertEqual(p.prepare_selected(before, 'primary'), 0xA55A00 | (low | 5))

    def test_counter_tsb_preserves_primary_and_following_byte(self):
        for cost in range(256):
            before = 0xA5005A | cost << 8
            self.assertEqual(p.prepare_selected(before, 'counter'), 0xA5005A | ((cost | 5) << 8))

    def test_two_sides_have_separate_cost_bytes(self):
        pair = p.prepare_selected(p.prepare_selected(0xA50000, 'primary'), 'counter')
        self.assertEqual(pair, 0xA50505)

    def test_tsb_is_not_addition_and_repeats_are_idempotent(self):
        self.assertEqual(p.prepare_selected(20, 'primary'), 21)
        self.assertNotEqual(p.prepare_selected(20, 'primary'), 25)
        self.assertEqual(p.prepare_selected(p.prepare_selected(0, 'primary'), 'primary'), 5)
        self.assertEqual(p.prepare_selected(p.prepare_selected(0, 'counter'), 'counter'), 0x500)

    def test_debit_exhaustive_byte_and_adjacent_byte(self):
        for word in range(65536):
            self.assertEqual(p.debit_one(word, 5), (word & 0xFF00) | max(0, (word & 255) - 5))

    def test_isolated_underflow_is_not_natural_reachability(self):
        self.assertEqual(p.debit_one(0xA504, 5), 0xA500)
        self.assertFalse(p.local_eligibility(4)['resource_slice_passed'])
        self.assertIsNone(p.flag_free_baseline(4)['en_after_one_commit'])

    def test_commit_repetition_not_idempotent(self):
        first = p.debit_one(0xA50A, 5)
        self.assertEqual(first, 0xA505)
        self.assertEqual(p.debit_one(first, 5), 0xA500)

    def test_surcharge_bounds_and_disabled_flag(self):
        for cost in range(256):
            self.assertEqual(p.flag_surcharge(cost, 0x20), min(255, cost + 20))
            self.assertEqual(p.flag_surcharge(cost, 0), cost)
        self.assertEqual([p.flag_surcharge(n, 32) for n in (235, 236, 255)], [255, 255, 255])

    def test_unresolved_order_has_different_outputs(self):
        self.assertEqual(p.prepare_selected(p.flag_surcharge(0, 32), 'primary'), 21)
        self.assertEqual(p.flag_surcharge(p.prepare_selected(0, 'primary'), 32), 25)

    def test_invalid_integer_inputs_fail_closed(self):
        for bad in (None, True, -1, 256, 5.0, '5'):
            with self.assertRaises(ValueError): p.local_eligibility(bad)
            with self.assertRaises(ValueError): p.flag_surcharge(bad, 0)
            with self.assertRaises(ValueError): p.debit_one(5, bad)
        for bad in (None, False, -1, 65536, 5.0):
            with self.assertRaises(ValueError): p.debit_one(bad, 5)
        for bad in (None, True, -1, 16777216, 5.0):
            with self.assertRaises(ValueError): p.prepare_selected(bad, 'primary')
            with self.assertRaises(ValueError): p.reset_pair(bad)
        with self.assertRaises(ValueError): p.prepare_selected(0, 'unknown')

    @unittest.skipIf(ROM is None, 'Set SFC_ROM to run exact-original extraction check')
    def test_read_only_extraction_matches_saved(self):
        before = p.sha(ROM.read_bytes())
        expected = json.loads((p.HERE / 'evidence.json').read_text())
        self.assertEqual(p.inspect(REPO, ROM), expected)
        self.assertEqual(p.sha(ROM.read_bytes()), before)
        self.assertEqual(expected['selected_weapon']['name'], 'ハンドビーム')
        self.assertEqual(expected['selected_weapon']['base_en_cost'], 5)
        self.assertIsNone(expected['selected_mount']['robot_name'])
        self.assertIsNone(expected['chain']['total_battle_cost'])
        for field in ('new_game_execution', 'new_cpu_execution', 'native_adapter_ready', 'design_adoption'):
            self.assertFalse(expected[field])

    def test_saved_payload_has_no_raw_source_fields(self):
        evidence = json.loads((p.HERE / 'evidence.json').read_text())
        forbidden = {'raw', 'bytes_hex', 'string_bytes', 'glyph_codes', 'ram_dump', 'disassembly'}
        def check(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden & value.keys())
                for child in value.values(): check(child)
            elif isinstance(value, list):
                for child in value: check(child)
        check(evidence)

    def test_fresh_output_only_and_no_external_path(self):
        with tempfile.NamedTemporaryFile(dir=p.HERE, prefix='test-output-', delete=False) as file:
            target = Path(file.name)
        try:
            with self.assertRaises(FileExistsError): p.write_new(target, {})
            target.unlink()
            p.write_new(target, {'test': True})
            self.assertEqual(json.loads(target.read_text()), {'test': True})
        finally:
            target.unlink(missing_ok=True)
        with self.assertRaises(ValueError): p.write_new(p.HERE.parent / 'forbidden-output.json', {})

    def test_existing_symlink_output_is_not_followed(self):
        with tempfile.NamedTemporaryFile(dir=p.HERE, prefix='test-target-', delete=False) as file:
            target = Path(file.name)
            file.write(b'unchanged')
        link = target.with_name(target.name + '-link')
        try:
            link.symlink_to(target)
            with self.assertRaises(FileExistsError): p.write_new(link, {})
            self.assertEqual(target.read_bytes(), b'unchanged')
        finally:
            link.unlink(missing_ok=True)
            target.unlink(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
