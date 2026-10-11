# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import tempfile
import unittest
from compare_scene import compare, guard, translation, write_result

ROOT = Path(__file__).resolve().parents[2]


class SceneComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = [json.loads((ROOT / p).read_text()) for p in
                     ('sfc/first-scenario/evidence.json', 'ps1/first-scenario/scene-evidence.json',
                      'ps1/first-scenario/map-header-evidence.json', 'ps1/first-scenario/trace-correlation.json')]

    def test_selected_coordinates(self):
        result = compare(*self.data)
        self.assertEqual([r['delta'] for r in result['selected_identity_correspondences']],
                         [[1, 3], [0, 4], [1, 5]])
        self.assertFalse(result['coordinate_comparison']['single_translation_matches'])

    def test_translation_positive_and_negative(self):
        self.assertTrue(translation([[1, 3], [1, 3]])['single_translation_matches'])
        self.assertFalse(translation([[1, 3], [1, 4]])['single_translation_matches'])
        with self.assertRaises(ValueError):
            translation([])

    def test_source_hash_negative(self):
        for i, key in [(0, 'source'), (1, 'input_sha256')]:
            data = copy.deepcopy(self.data)
            data[i][key]['sha256' if i == 0 else 'scenario'] = '0' * 64
            with self.assertRaises(ValueError):
                compare(*data)

    def test_name_negative(self):
        self.data[1]['named_samples'][0]['pilot']['name'] = 'unknown'
        with self.assertRaises(ValueError):
            compare(*self.data)

    def test_missing_and_duplicate_identity(self):
        for rows in [[], self.data[1]['named_samples'] * 2]:
            data = copy.deepcopy(self.data)
            data[1]['named_samples'] = rows
            with self.assertRaises(ValueError):
                compare(*data)

    def test_no_runtime_or_map_promotion(self):
        result = compare(*self.data)
        self.assertFalse(result['new_game_execution'])
        self.assertFalse(result['game_body_changed'])
        self.assertFalse(result['map_contract']['topology_equivalence_proven'])
        self.assertNotIn('ps1_dimensions', result['map_contract'])
        for r in result['selected_identity_correspondences']:
            self.assertFalse(r['individual_record_runtime_operands_observed'])
            self.assertIn('not established', r['ps1_c7_cfg_status'].lower())

    def test_aliases_and_atomic_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = root / 'input.json'
            original.write_text('{}')
            sym = root / 'sym.json'; sym.symlink_to(original)
            hard = root / 'hard.json'; hard.hardlink_to(original)
            for output in [original, sym, hard]:
                with self.assertRaises(ValueError):
                    guard(output, [original])
                with self.assertRaises(ValueError):
                    write_result(output, [original], {'changed': True})
            out = root / 'out.json'
            write_result(out, [original], {'ok': True})
            self.assertEqual(json.loads(out.read_text()), {'ok': True})
            self.assertEqual(original.read_text(), '{}')


if __name__ == '__main__':
    unittest.main()
