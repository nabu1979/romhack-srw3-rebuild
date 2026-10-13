"""Standard-library tests; no original game files or execution needed."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from unittest.mock import patch
import space_table as s
import compare_fixture as c

HERE = Path(__file__).resolve().parent

class SpaceTables(unittest.TestCase):
    def setUp(self):
        self.e = json.loads((HERE / 'evidence.json').read_text())

    def test_twelve_selected_scalars(self):
        self.assertEqual(sum(len(self.e['tables'][v][k]) for v in ('sfc', 'ps1') for k in ('pilot', 'robot', 'weapon')), 12)

    def test_exact_factors(self):
        f = c.factors(self.e)
        self.assertEqual(f['sfc'], {'joint_percent_by_pilot': {'3': 100}, 'weapon_percent_by_id': {'52': 100, '56': 100, '362': 100}})
        self.assertEqual(f['ps1'], {'joint_percent_by_pilot': {'151': 120, '181': 120, '10': 120}, 'weapon_percent_by_id': {'1': 100, '2': 100, '3': 100}})

    def test_source_pins(self):
        self.assertEqual(c.verify_pins(), 7)

    def test_wrong_original_hash_refused(self):
        for version in ('sfc', 'ps1'):
            with self.assertRaises(ValueError): s.Source(b'not-original', version)

    def test_unknown_version_refused(self):
        with self.assertRaises(ValueError): s.Source(b'', 'other')
        with self.assertRaises(ValueError): s.weapon_factor('other', 0)

    def test_read_boundaries(self):
        self.assertEqual(s.read(b'\x01\x02', 0, 2), 513)
        for offset, width in [(-1, 1), (0, 3), (2, 1), (0, 0), (False, 1), (0, True)]:
            with self.assertRaises(ValueError): s.read(b'\x00\x00', offset, width)

    def test_strict_ranks(self):
        for value in (-1, 8, None, True, 7.0):
            with self.assertRaises(ValueError): s.sfc_joint(value, 7)
            with self.assertRaises(ValueError): s.ps1_joint(4, value)
        for value in (-1, 4, True, 3.0):
            with self.assertRaises(ValueError): s.weapon_factor('ps1', value)

    def test_do_not_smooth_zero_rank_rules(self):
        self.assertEqual(s.sfc_joint(0, 7), 65)
        self.assertEqual(s.ps1_joint(0, 4), 0)
        self.assertEqual(s.weapon_factor('sfc', 0), 0)

    def test_distinct_coefficient_scales(self):
        self.assertEqual(s.sfc_joint(6, 7), 95)
        self.assertEqual(s.ps1_joint(3, 4), 100)
        self.assertEqual(s.weapon_factor('sfc', 3), 60)
        self.assertEqual(s.weapon_factor('ps1', 3), 100)

    def test_slot_or_id_change_refused(self):
        for key, value in [('id', 10), ('id', 3.0), ('space_slot', 3), ('space_slot', True)]:
            e = deepcopy(self.e); e['tables']['sfc']['pilot'][0][key] = value
            with self.assertRaises(ValueError): c.factors(e)

    def test_unknown_live_input_refused(self):
        for key, value in [('natural_input_proven', True), ('natural_input_proven', 0), ('native_connection', True), ('ps1_pilot_variant_selected', 151)]:
            e = deepcopy(self.e); e[key] = value
            with self.assertRaises(ValueError): c.factors(e)

    def test_changed_source_refused(self):
        e = deepcopy(self.e); e['source_sha256']['sfc'] = '0' * 64
        with self.assertRaises(ValueError): c.factors(e)

    def test_inconsistent_coefficients_refused(self):
        for key, value in [('rank', 6), ('rank', 7.0), ('joint_percent_with_gundam', 95), ('joint_percent_with_gundam', 100.0)]:
            e = deepcopy(self.e); e['tables']['sfc']['pilot'][0][key] = value
            with self.assertRaises(ValueError): c.factors(e)

    def test_weapon_inconsistent_refused(self):
        e = deepcopy(self.e); e['tables']['ps1']['weapon'][0]['weapon_percent'] = 70
        with self.assertRaises(ValueError): c.factors(e)

    def test_unchanged_l8_arithmetic(self):
        result = c.compare(self.e)
        self.assertTrue(result['prepared_equal'])
        self.assertEqual(result['table_space_core'], {'damage_core': 650, 'hit_core': 57})
        self.assertEqual([x['table_space_final']['damage_result'] for x in result['final_cases']], [650, 325, 1300, 650])
        self.assertTrue(all(x['equal'] for x in result['final_cases']))

    def test_wrong_ps1_factor_cannot_enter_sfc_model(self):
        result = c.compare(self.e)
        self.assertEqual(result['negative_control']['manual_wrong_damage_core'], 780)
        from fixture import EXPECTED_SAMPLE, CONTROL_VALUES, prepare_named_fixture
        from pure_model import combat_core
        inputs = prepare_named_fixture(EXPECTED_SAMPLE, CONTROL_VALUES)
        inputs['attack_terrain_percent'] = 120
        with self.assertRaises(ValueError): combat_core(**inputs)

    def test_id_allowlist_before_pointer_read(self):
        fake = object.__new__(s.Source); fake.version = 'sfc'; fake.data = b''
        for kind, ident in [('pilot', 4), ('robot', 3), ('weapon', 1), ('pilot', True), ('pilot', 3.0), ('other', 3)]:
            with self.assertRaises(ValueError): fake.record(kind, ident)

    def test_mount_slot_ambiguity_refused(self):
        fake = object.__new__(s.Source); fake.version = 'ps1'
        # Self-authored miniature list, unrelated to source bytes.
        fake.data = bytes(0x30) + b''.join(w.to_bytes(2, 'little') + b'\0\0' for w in (1, (1 << 11) | 2, (2 << 11) | 3, 4, 0))
        with patch.object(s.Source, 'record', return_value=(0, 0)):
            with self.assertRaisesRegex(ValueError, 'slot is ambiguous'): fake.selected_mounts()

    def test_rank_neighbor_bits_ignored(self):
        for version, kind, ident, field, value, expected in [
            ('sfc', 'pilot', 3, 7, 0x8038, 7),
            ('ps1', 'pilot', 151, 9, 0xFC, 4),
            ('ps1', 'robot', 1, 26, 0xFC, 4),
            ('ps1', 'weapon', 1, 11, 0xFF, 3)]:
            fake = object.__new__(s.Source); fake.version = version
            data = bytearray(32); data[field:field+2] = value.to_bytes(2, 'little'); fake.data = bytes(data)
            with patch.object(s.Source, 'record', return_value=(0, 0)):
                self.assertEqual(fake.rank(kind, ident)['rank'], expected)

    def test_sfc_low_half_pointer_refused(self):
        fake = object.__new__(s.Source); fake.version = 'sfc'; fake.data = bytes(0x20008)
        with self.assertRaisesRegex(ValueError, 'high-half'): fake.record('pilot', 3)

    def test_mount_missing_and_duplicate_id_refused(self):
        for words in [(1, (1 << 11) | 2, 0), (1, (1 << 11) | 2, (2 << 11) | 3, (3 << 11) | 1, 0)]:
            fake = object.__new__(s.Source); fake.version = 'ps1'
            fake.data = bytes(0x30) + b''.join(w.to_bytes(2, 'little') + b'\0\0' for w in words)
            with patch.object(s.Source, 'record', return_value=(0, 0)):
                with self.assertRaisesRegex(ValueError, 'weapon absent or ambiguous'): fake.selected_mounts()

    def test_mount_conditional_and_unterminated_refused(self):
        for data in [bytes(0x30) + b'\x01\x00\xC0\x00', bytes(0x30) + b'\x01\x00\x00\x00' * 32]:
            fake = object.__new__(s.Source); fake.version = 'ps1'; fake.data = data
            with patch.object(s.Source, 'record', return_value=(0, 0)):
                with self.assertRaises(ValueError): fake.selected_mounts()

    def test_selected_mount_slots(self):
        for version, ids in [('sfc', [52, 56, 362]), ('ps1', [1, 2, 3])]:
            rows = self.e['tables'][version]['selected_mounted_weapons']
            self.assertEqual([r['weapon_id'] for r in rows], ids)
            self.assertEqual([r['slot'] for r in rows], [0, 1, 2])

    def test_saved_comparison_reproduces(self):
        self.assertEqual(c.compare(self.e), json.loads((HERE / 'comparison.json').read_text()))

if __name__ == '__main__':
    unittest.main()
