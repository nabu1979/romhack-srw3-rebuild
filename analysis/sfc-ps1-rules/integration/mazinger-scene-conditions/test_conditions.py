# SPDX-License-Identifier: MIT
"""Small extraction/scope regression suite, not a new combat fixture."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import conditions as c


class ScopeTests(unittest.TestCase):
    def test_both_actual_weapon_flags_exclude_known_producer(self):
        for flags in (0, 64):
            self.assertTrue(c.known_producer_absence(flags)['fresh_known_bit2000_producer_forced_false'])

    def test_bit20_present_does_not_prove_absence(self):
        for flags in (32, 96, 255):
            self.assertFalse(c.known_producer_absence(flags)['fresh_known_bit2000_producer_forced_false'])

    def test_local_negative_never_claims_all_effects_or_total(self):
        for flags in range(256):
            out = c.known_producer_absence(flags)
            self.assertIsNone(out['all_defense_effects_none'])
            self.assertIsNone(out['natural_total_en_cost'])

    def test_unknown_or_invalid_flag_rejected(self):
        for value in (None, True, False, 0.0, -1, 256, '0'):
            with self.assertRaises(ValueError):
                c.known_producer_absence(value)

    def test_wrong_originals_rejected(self):
        for fn in (c.selected_sfc, c.selected_ps1_enemy):
            with self.assertRaises(ValueError):
                fn(bytes(2048))

    def test_original_hash_gate_not_assert_dependent(self):
        with self.assertRaises(ValueError):
            c.require(False, 'Explicit reject')

    def test_outside_table_read_rejected(self):
        for at in (-1, 1, True):
            with self.assertRaises(ValueError):
                c.u16(bytes(2), at)

    def test_existing_output_and_symlink_rejected(self):
        with tempfile.TemporaryDirectory(dir=c.HERE) as directory:
            p = Path(directory) / 'evidence.json'
            p.write_text('unchanged')
            link = Path(directory) / 'link.json'
            link.symlink_to(p)
            with patch.object(c, 'HERE', Path(directory)):
                for target in (p, link):
                    with self.assertRaises(FileExistsError):
                        c.write_new(target, {})
            self.assertEqual(p.read_text(), 'unchanged')

    def test_output_outside_module_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                c.write_new(Path(directory) / 'new.json', {})

    def test_changed_saved_pin_rejected(self):
        with tempfile.TemporaryDirectory(dir=c.HERE) as directory:
            root = Path(directory)
            (root / 'input.json').write_text('changed')
            (root / 'conditions-source-pins.json').write_text(json.dumps(
                {'sources': [{'path': 'input.json', 'sha256': c.sha(b'original')}]}))
            with patch.object(c, 'HERE', root):
                with self.assertRaises(ValueError):
                    c.verify_sources(root)


@unittest.skipUnless(all(os.environ.get(k) for k in ('CONDITIONS_REPO', 'SFC_ROM', 'PS1_EXE')),
                     'Exact supplied sources not configured')
class OriginalEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = c.inspect(os.environ['CONDITIONS_REPO'], os.environ['SFC_ROM'], os.environ['PS1_EXE'])

    def test_actual_fixed_rows_and_run46(self):
        d = self.result
        self.assertEqual(d['ps1_counter_fixed_table']['weapon_id'], 825)
        self.assertEqual([(x['robot_id'], x['slot'], x['weapon_id'], x['record0'])
                          for x in d['sfc_fixed_tables']], [(36, 4, 34, 0), (37, 3, 34, 0), (135, 0, 51, 64)])
        self.assertEqual(d['ps1_observation']['observed_actor0_en'], [175, 170])
        tail = d['sfc_eligibility']['bounded_new_selector_tail']
        self.assertTrue(tail['selected_local_post_resource_gate_passes'])
        self.assertFalse(tail['external_call_traced'])
        self.assertIsNone(tail['natural_selected_gate_passed'])

    def test_unproven_fields_remain_unknown(self):
        d = self.result
        self.assertIsNone(d['all_additional_effects_none'])
        self.assertIsNone(d['natural_sfc_total_en_cost'])
        self.assertIsNone(d['sfc_eligibility']['natural_full_eligibility'])
        self.assertIsNone(d['sfc_eligibility']['natural_current_en'])
        self.assertFalse(d['adapter_changes'])
        self.assertFalse(d['native_adapter_ready'])
        self.assertFalse(d['new_game_execution'])

    def test_repeat_matches_saved_aggregate(self):
        expected = json.loads((c.HERE / 'conditions-evidence.json').read_text())
        self.assertEqual(self.result, expected)


if __name__ == '__main__':
    unittest.main()
