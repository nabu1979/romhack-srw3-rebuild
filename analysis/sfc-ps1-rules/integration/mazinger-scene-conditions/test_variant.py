# SPDX-License-Identifier: MIT
"""Host regressions; exact-source tests are optional via explicit environment."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import variant as v

SFC = dict(scenario_index=0, pilot_id=45, robot_id=36, weapon_slot=4, weapon_id=34)
PS1 = dict(unit_index=4, raw_index=2, pilot_row=2, pilot_id=85,
           robot_id=30, weapon_slot=0, weapon_id=120)


class JoinTests(unittest.TestCase):
    def test_known_initial_only(self):
        got = v.validate_initial_join(SFC, PS1)
        self.assertTrue(got['initial_correspondence_established'])
        self.assertFalse(got['all_scenario_variant_mapping_established'])
        self.assertIsNone(got['robot37_role'])
        self.assertIsNone(got['robot37_transition_conditions'])
        self.assertFalse(got['adopted_product_mapping'])

    def test_robot37_rejected(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'robot_id': 37, 'weapon_slot': 3}, PS1)

    def test_same_en_does_not_select_variant(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'robot_id': 37, 'base_en': 5}, PS1)

    def test_slot_swap_rejected(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'weapon_slot': 3}, PS1)

    def test_ps1_slot_not_sfc_slot(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'weapon_slot': 0}, PS1)

    def test_other_scene_rejected(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'scenario_index': 1}, PS1)

    def test_pilot_row_is_not_person_id(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join(SFC, {**PS1, 'pilot_id': 2})

    def test_cross_version_pilot_id_rejected(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'pilot_id': 85}, PS1)

    def test_other_weapon_rejected(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'weapon_id': 323}, PS1)

    def test_bool_ids_rejected(self):
        with self.assertRaises(ValueError):
            v.validate_initial_join({**SFC, 'scenario_index': False}, PS1)

    def test_missing_field_rejected(self):
        incomplete = dict(PS1)
        del incomplete['pilot_id']
        with self.assertRaises(ValueError):
            v.validate_initial_join(SFC, incomplete)

    def test_duplicate_pilot_roster_rejected(self):
        rows = [dict(pilot_id=45, unit_id=36, level_raw=6)] * 2
        with self.assertRaises(ValueError):
            v.join_pilot(rows, [dict(pilot_id=45, x=4, y=21)], 45)

    def test_duplicate_pilot_placement_rejected(self):
        rows = [dict(pilot_id=45, unit_id=36, level_raw=6)]
        with self.assertRaises(ValueError):
            v.join_pilot(rows, [dict(pilot_id=45, x=4, y=21)] * 2, 45)

    def test_missing_roster_pilot_rejected(self):
        with self.assertRaises(ValueError):
            v.join_pilot([], [dict(pilot_id=45, x=4, y=21)], 45)

    def test_association_uses_pilot_not_placement_position(self):
        rows = [dict(pilot_id=45, unit_id=36, level_raw=6),
                dict(pilot_id=41, unit_id=58, level_raw=3)]
        row, placed = v.join_pilot(rows, [dict(pilot_id=41, x=0, y=20),
                                         dict(pilot_id=45, x=4, y=21)], 45)
        self.assertEqual(placed['unit_id'], 36)


class OutputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patch = patch.object(v, 'HERE', self.root)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_new_output(self):
        target = self.root / 'out.json'
        v.write_new(target, {'test': True})
        self.assertEqual(json.loads(target.read_text()), {'test': True})

    def test_existing_file_unchanged(self):
        target = self.root / 'original'
        target.write_bytes(b'preserve')
        with self.assertRaises(ValueError):
            v.write_new(target, {})
        self.assertEqual(target.read_bytes(), b'preserve')

    def test_symlink_rejected(self):
        target = self.root / 'alias'
        target.symlink_to(self.root / 'nonexistent')
        with self.assertRaises(ValueError):
            v.write_new(target, {})

    def test_hardlink_rejected(self):
        source = self.root / 'source'
        source.write_bytes(b'preserve')
        target = self.root / 'alias'
        target.hardlink_to(source)
        with self.assertRaises(ValueError):
            v.write_new(target, {})
        self.assertEqual(source.read_bytes(), b'preserve')

    def test_external_output_rejected(self):
        with tempfile.TemporaryDirectory() as other:
            with self.assertRaises(ValueError):
                v.write_new(Path(other)/'out.json', {})

    def test_source_pin_modification_rejected(self):
        (self.root/'one.py').write_text('changed')
        (self.root/'variant-source-pins.json').write_text(json.dumps({'sources': [
            dict(path='one.py', sha256=v.sha(b'original'))]}))
        with self.assertRaises(ValueError):
            v.verify_sources(self.root)


class ExactSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        needed = ('SFC_REPO', 'SFC_ROM', 'PS1_OBSERVATION_ROOT')
        if not all(os.environ.get(k) for k in needed):
            raise unittest.SkipTest('Exact owned ROM and saved observation paths required')
        cls.repo = Path(os.environ['SFC_REPO'])
        cls.rom = Path(os.environ['SFC_ROM'])
        cls.obs = Path(os.environ['PS1_OBSERVATION_ROOT'])
        cls.restored = os.environ.get('FIRST_SCENARIO_RESTORED')
        cls.names = v.load_module(cls.repo / v.LIVE)
        cls.data = cls.rom.read_bytes()
        cls.saved = json.loads(v.source_path(cls.repo, v.FIRST+'evidence.json', cls.restored).read_text())

    def test_extraction_repeat_unchanged(self):
        before = v.sha(self.rom.read_bytes())
        one = v.inspect(self.repo, self.rom, self.obs, self.restored)
        two = v.inspect(self.repo, self.rom, self.obs, self.restored)
        self.assertEqual(one, two)
        self.assertEqual(one, json.loads((v.HERE/'variant-evidence.json').read_text()))
        self.assertEqual(before, v.sha(self.rom.read_bytes()))
        self.assertEqual(before, v.ROM_SHA)

    def test_wrong_original_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'wrong.sfc'
            data = bytearray(self.data)
            data[-1] ^= 1
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'Exact supplied SFC'):
                v.inspect(self.repo, path, self.obs, self.restored)

    def test_selected_pilot_names(self):
        self.assertEqual(v.pilot_name(self.data, self.names, 0x10)['text'], '兜甲児')
        self.assertEqual(v.pilot_name(self.data, self.names, 0x11)['text'], '甲児')

    def test_unknown_glyph_rejected(self):
        data = bytearray(self.data)
        data[0x35607] = 0x03
        with self.assertRaisesRegex(ValueError, 'glyph differs'):
            v.pilot_name(data, self.names, 0x10)

    def test_roster_variant_substitution_rejected(self):
        data = bytearray(self.data)
        data[0x302FE] = 37
        with self.assertRaises(ValueError):
            v.selected_deployment(data, self.names, self.saved)

    def test_bad_placement_pilot_rejected(self):
        data = bytearray(self.data)
        data[0x30325] = 41
        with self.assertRaises(ValueError):
            v.selected_deployment(data, self.names, self.saved)

    def test_bad_consumer_anchor_rejected(self):
        data = bytearray(self.data)
        data[0xAC1D] ^= 1
        with self.assertRaisesRegex(ValueError, 'consumer anchor'):
            v.selected_deployment(data, self.names, self.saved)

    def test_saved_person_id(self):
        data = (self.obs/v.CURRENT_RUN/'initial.ram').read_bytes()
        profile, addresses = v.read_ps1_identity(data, self.names)
        self.assertEqual(profile, PS1)
        self.assertFalse(addresses['pilot_row_is_person_id'])

    def test_stale_pilot_row_rejected(self):
        data = bytearray((self.obs/v.CURRENT_RUN/'initial.ram').read_bytes())
        # Derive location from checked chain to avoid an unchecked hardcoded offset.
        ram = self.names.Memory(data)
        robot = ram.u32(0x8013BD34) + 30*2
        data[robot-0x80000000+16] = 3
        with self.assertRaises(ValueError):
            v.read_ps1_identity(data, self.names)

    def test_ps1_person_id_substitution_rejected(self):
        data = bytearray((self.obs/v.CURRENT_RUN/'initial.ram').read_bytes())
        ram = self.names.Memory(data)
        pilot = ram.u32(0x8013BD38)+12*2
        data[pilot-0x80000000:pilot-0x80000000+2] = (2).to_bytes(2, 'little')
        with self.assertRaises(ValueError):
            v.read_ps1_identity(data, self.names)

    def test_broken_controller_chain_rejected(self):
        clean = json.loads((self.repo/v.PS1/'clean-mazinger.json').read_text())
        plan = json.loads((self.repo/v.PS1/'controller-plan.json').read_text())
        next(r for r in plan['runs'] if r['run'] == v.CURRENT_RUN)['parent'] = 'other-run'
        with self.assertRaisesRegex(ValueError, 'snapshot chain'):
            v.verify_capture(self.obs, clean, plan, self.names)


if __name__ == '__main__':
    unittest.main()
