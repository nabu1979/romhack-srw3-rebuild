"""Tests of the private paired input; no emulator or source mutation."""
from pathlib import Path
import importlib.util
import json
import os
import tempfile
import subprocess
import sys
import unittest
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('paired_builder', HERE / 'build_pair.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
ROM = os.environ.get('SRW3_SFC_ROM')
EXE = os.environ.get('SRW3_PS1_EXE')

class PairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((HERE / 'paired-input.json').read_text())
        cls.fresh = builder.make_pair(ROM, EXE) if ROM and EXE else cls.saved

    @unittest.skipUnless(ROM and EXE, "Set SRW3_SFC_ROM and SRW3_PS1_EXE for source regeneration")
    def test_regenerate_matches_saved(self):
        self.assertEqual(self.fresh, self.saved)

    def test_revision_and_readonly(self):
        p = self.fresh
        self.assertTrue(p['sources_unchanged'])
        self.assertEqual(p['source_sha256_before'], p['source_sha256_after'])
        self.assertEqual(p['source_sha256_before']['sfc'], builder.sfc.EXPECTED_SHA256)
        self.assertEqual(p['source_sha256_before']['ps1_exe'], builder.ps.EXPECTED_SHA256)

    def test_actual_data_and_growth(self):
        s = self.fresh['sfc_data_for_both_sides']
        self.assertEqual([s[k] for k in ('piloting','accuracy','attack','reaction','sp','intuition_raw')], [47,77,34,73,86,200])
        self.assertEqual([s[k] for k in ('hp_max','en_max','limit','armor_raw','weapon_power','weapon_accuracy_unsigned')], [1500,100,145,12,550,100])
        self.assertEqual(s['growth_terms'], 8)
        self.assertEqual(self.fresh['original_ps1_stripped_diagnostic']['growth_terms'], 7)

    def test_independent_neutral_arithmetic(self):
        s = self.fresh['sfc_data_for_both_sides']
        defense = s['armor_raw'] * 10 + min(s['piloting'], s['limit']) + min(s['reaction'], s['limit'])
        damage = s['attack'] * 10 + s['weapon_power'] - defense
        hit = s['weapon_accuracy_unsigned'] + min(s['accuracy'], s['limit']) - min(s['piloting'], s['limit']) - min(s['reaction'], s['limit'])
        self.assertEqual(self.fresh['expected_sfc_core'], {'damage_core': damage, 'hit_core': hit})
        self.assertEqual((damage, hit), (650, 57))

    def test_weapon_encoding_is_not_raw_copy(self):
        s = self.fresh['sfc_data_for_both_sides']
        p = self.fresh['original_ps1_stripped_diagnostic']
        self.assertEqual(s['weapon_accuracy_unsigned'], p['weapon_hit_signed'] + 100)
        self.assertNotEqual(s['weapon_accuracy_unsigned'], p['weapon_hit_signed'])
        self.assertEqual(p['weapon_attack_selector'], 1)

    def test_critical_limits_are_explicit(self):
        p = self.fresh
        self.assertIn('not a claim', p['identity']['mirror_warning'])
        self.assertIn('not proven', p['identity']['ps1_variant_basis'])
        self.assertIn('no PS1 tile', p['synthetic_controls']['terrain_warning'])
        self.assertIn('Not used', p['synthetic_controls']['rng'])
        self.assertIn('not a natural PS1', p['original_ps1_stripped_diagnostic']['status'])
        self.assertEqual(p['natural_handoff_reference']['ps1_damage_observed'], [336,326])
        self.assertIn('neither', p['natural_handoff_reference']['use'])

    @unittest.skipUnless(EXE, "Set SRW3_PS1_EXE for original instruction gates")
    def test_ps1_attack_selector_consumer_gate(self):
        im = builder.ps.Image(EXE)
        mips = builder.module('pair_mips', builder.RULES / 'ps1/scripts/mips_scan.py')
        checks = {
            0x800b85e4: 'lbu v1, 1(s3)', 0x800b85ec: 'sll v1, v1, 4',
            0x800b85f0: 'andi v1, v1, 0x100', 0x800b85f8: 'sh v0, 50(s0)',
            0x8007b9b0: 'lhu v1, 50(s3)', 0x8007b9b8: 'srl v1, v1, 8',
            0x8007b9bc: 'andi v1, v1, 0x1', 0x8007b9c0: 'addiu v0, sp, 894',
            0x8007b9c4: 'addu v0, v0, v1', 0x8007b9cc: 'lbu v1, 0(v0)',
        }
        for pc, expected in checks.items():
            self.assertEqual(mips.decode(im.u32(pc), pc), expected, hex(pc))

    def test_bad_revision_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            rom, exe = Path(td)/'wrong.sfc', Path(td)/'wrong.exe'
            rom.write_bytes(b'not the expected ROM'); exe.write_bytes(b'not the expected EXE')
            before = (rom.read_bytes(), exe.read_bytes())
            with self.assertRaises(ValueError):
                builder.make_pair(rom, exe)
            self.assertEqual((rom.read_bytes(), exe.read_bytes()), before)

    def test_cli_output_aliases_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source = root/'source'; source.write_bytes(b'preserve')
            link = root/'symlink'; link.symlink_to(source)
            hard = root/'hardlink'; os.link(source, hard)
            for target in (source, link, hard, root):
                cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
                result = subprocess.run(cmd+[str(HERE/'build_pair.py'), '--rom', str(source), '--exe', str(source), '--output', str(target)], capture_output=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(source.read_bytes(), b'preserve')

    @unittest.skipUnless(ROM and EXE, "Set source paths for CLI regeneration")
    def test_cli_new_output_regenerates(self):
        with tempfile.TemporaryDirectory() as td:
            target = Path(td)/'new.json'
            cmd = [sys.executable, '-B'] + (['-O'] if sys.flags.optimize else [])
            subprocess.run(cmd+[str(HERE/'build_pair.py'), '--rom', ROM, '--exe', EXE, '--output', str(target)],check=True,stdout=subprocess.DEVNULL)
            self.assertEqual(json.loads(target.read_text()), self.saved)

if __name__ == '__main__':
    unittest.main(verbosity=2)
