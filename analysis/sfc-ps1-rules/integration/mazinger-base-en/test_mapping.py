# SPDX-License-Identifier: MIT
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest import mock

import mapping as m


class MappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(os.environ.get('SFC_REPO', str(m.HERE.parents[3])))
        cls.saved = json.loads((m.HERE / 'mapping-evidence.json').read_text())

    def test_valid_two_record_slot_pairs(self):
        for rid, slot in ((36, 4), (37, 3)):
            row = m.validate_sfc_selection(rid, slot, 34)
            self.assertEqual(row['base_en_cost'], 5)
            self.assertFalse(row['robot_variant_correspondence_established'])

    def test_swapped_sfc_slots_rejected(self):
        for row in ((36, 3, 34), (37, 4, 34)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                m.validate_sfc_selection(*row)

    def test_ps1_ids_and_slot_not_sfc_ids(self):
        for row in ((30, 0, 120), (36, 0, 34), (36, 4, 120), (37, 3, 120)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                m.validate_sfc_selection(*row)

    def test_same_en_hand_beam_is_not_correspondence(self):
        for row in ((28, 0, 323), (36, 4, 323), (37, 3, 323)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                m.validate_sfc_selection(*row)

    def test_selection_requires_exact_integers(self):
        for row in ((True, 4, 34), (36, 4.0, 34), ('36', 4, 34), (36, 4, 34.0), (36, False, 34)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                m.validate_sfc_selection(*row)

    def test_ps1_profile_exact(self):
        profile = {'unit_index': 4, 'raw_index': 2, 'robot_id': 30,
                   'weapon_slot': 0, 'weapon_id': 120, 'base_en': 5}
        self.assertEqual(m.validate_ps1_observation(profile), profile)
        for field in profile:
            wrong = dict(profile)
            wrong[field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                m.validate_ps1_observation(wrong)

    def test_profile_missing_extra_bool_rejected(self):
        profile = {'unit_index': 4, 'raw_index': 2, 'robot_id': 30,
                   'weapon_slot': 0, 'weapon_id': 120, 'base_en': 5}
        cases = [dict(profile, unknown=0), {k: v for k, v in profile.items() if k != 'base_en'},
                 dict(profile, weapon_slot=False), dict(profile, base_en=5.0), None]
        for row in cases:
            with self.subTest(row=row), self.assertRaises(ValueError):
                m.validate_ps1_observation(row)

    def test_unknown_glyph_is_not_guessed(self):
        names = types.SimpleNamespace(READINGS={}, name_codes=lambda raw, version: [0xFE])
        with self.assertRaisesRegex(ValueError, 'Unverified'):
            m.selected_text(names, b'')

    def test_new_glyphs_are_exactly_five_visual_readings(self):
        self.assertEqual(m.VISUALLY_READ, {0xCD: 'マ', 0xA7: 'ジ', 0x2F: 'Z', 0x1BA: '冷', 0x1BB: '凍'})
        self.assertEqual(len(self.saved['new_selected_glyph_evidence']), 5)
        self.assertTrue(all(row['length'] in (16, 32) and len(row['sha256']) == 64
                            for row in self.saved['new_selected_glyph_evidence']))

    def test_saved_identity_ambiguity_preserved(self):
        result = self.saved
        self.assertIsNone(result['comparison']['sfc_robot_id'])
        self.assertIsNone(result['comparison']['sfc_slot'])
        self.assertFalse(result['comparison']['robot_variant_correspondence_established'])
        self.assertEqual([(r['robot_id'], r['slot'], r['weapon_id'])
                          for r in result['sfc_mounted_candidates']], [(36, 4, 34), (37, 3, 34)])
        self.assertNotEqual(result['sfc_mounted_candidates'][0]['record_file'],
                            result['sfc_mounted_candidates'][1]['record_file'])

    def test_direct_name_search_is_not_overstated(self):
        result = self.saved['direct_name_search']
        self.assertEqual(result['robot_ids'], [36, 37])
        self.assertEqual(result['weapon_ids'], [34])
        self.assertFalse(result['complete_semantic_name_search'])
        self.assertEqual(result['unresolved_entries'], [{'category': 19, 'index': 255,
                         'reason': 'Not a LoROM ROM address'}])
        self.assertEqual(sum(row['pointer_entries'] for row in result['categories']), 576)
        self.assertEqual(sum(row['direct_strings_resolved'] for row in result['categories']), 575)

    def test_saved_base_field_and_mounts(self):
        weapon = self.saved['sfc_weapon']
        self.assertEqual((weapon['weapon_id'], weapon['record_file'], weapon['base_en_field_offset'],
                          weapon['base_ammo'], weapon['base_en_cost'], weapon['record9_threshold']),
                         (34, '0x233ad', 8, 0, 5, 0))
        for row in self.saved['sfc_mounted_candidates']:
            self.assertEqual(row['ammo_group'], 8)
            self.assertIs(row['conditional_tail_bit15'], False)
            self.assertIsNone(row['natural_runtime_selected'])

    def test_no_runtime_or_adoption_claim(self):
        for key in ('new_game_execution', 'new_cpu_execution', 'design_adoption', 'native_adapter_ready'):
            self.assertIs(self.saved[key], False)
        self.assertIsNone(self.saved['comparison']['natural_sfc_total_en_cost'])

    def test_source_pins(self):
        self.assertEqual(m.verify_sources(self.repo), 10)

    def test_wrong_source_pin_rejected(self):
        pins = json.loads((m.HERE / 'source-pins.json').read_text())['sources']
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for row in pins:
                target = root / row['path']
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((self.repo / row['path']).read_bytes())
            (root / pins[-1]['path']).write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Saved source changed'):
                m.verify_sources(root)

    def test_exact_hash_required(self):
        for data in (b'', b'\0' * m.ROM_SIZE):
            with self.assertRaises(ValueError):
                m.checked_original(data)

    def test_semantic_output_has_no_raw_originals(self):
        forbidden = {'raw', 'bytes_hex', 'string_bytes', 'glyph_codes', 'ram_dump', 'disassembly', 'pixels'}
        def walk(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden & value.keys())
                for child in value.values():
                    walk(child)
            elif isinstance(value, list):
                for child in value:
                    walk(child)
        walk(self.saved)

    def test_new_output_only_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(m, 'HERE', Path(directory)):
            path = Path(directory) / 'result.json'
            m.write_new(path, {'test': 1})
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                m.write_new(path, {'test': 2})
            self.assertEqual(path.read_bytes(), before)

    def test_output_symlink_hardlink_external_rejected(self):
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(m, 'HERE', Path(directory)):
            root = Path(directory)
            source = root / 'source'
            source.write_text('unchanged')
            link = root / 'link'
            link.symlink_to(source)
            hard = root / 'hard'
            os.link(source, hard)
            for path in (link, hard):
                with self.subTest(path=path), self.assertRaises(FileExistsError):
                    m.write_new(path, {'bad': True})
            with self.assertRaises(ValueError):
                m.write_new(root.parent / 'outside.json', {})
            self.assertEqual(source.read_text(), 'unchanged')

    @unittest.skipUnless(os.environ.get('SFC_ROM'), 'Set SFC_ROM for original extraction and repeat verification')
    def test_original_extract_repeat_and_unchanged(self):
        path = Path(os.environ['SFC_ROM'])
        original = path.read_bytes()
        before = m.sha(original)
        modified = bytearray(original)
        modified[-1] ^= 1
        with self.assertRaises(ValueError):
            m.checked_original(modified)
        first = m.inspect(self.repo, path)
        second = m.inspect(self.repo, path)
        self.assertEqual(first, second)
        self.assertEqual(first, self.saved)
        self.assertEqual(before, m.ROM_SHA256)
        self.assertEqual(m.sha(path.read_bytes()), before)


if __name__ == '__main__':
    unittest.main()
