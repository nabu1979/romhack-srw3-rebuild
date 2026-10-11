# SPDX-License-Identifier: MIT
"""Static/code-generation and independent Python-model tests, never CPU runs."""
import importlib.util
import random
import tempfile
import ast
import unittest
from pathlib import Path
from design_core import START, END, generate, audit, native_input_model, inspect_source

RULES = Path(__file__).resolve().parents[3]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


SFC = module('known_sfc_model', RULES / 'sfc/sfc_rules.py')
MIPS = module('existing_decoder', RULES / 'ps1/scripts/mips_scan.py')


class DesignTests(unittest.TestCase):
    def test_footprint_and_no_stores(self):
        result = audit()
        self.assertEqual(result['span_bytes'], 312)
        self.assertEqual(result['active_bytes'], 208)
        self.assertEqual(result['memory_writes'], 0)
        self.assertEqual(result['control_flow_paths'], 2)

    def test_independent_word_decode(self):
        for row in generate()[1]:
            decoded = MIPS.decode(row['word'], row['pc'])
            self.assertFalse(decoded.startswith('.word'), decoded)
            expected = row['asm']
            if row['kind'] == 'branch':
                expected = expected.rsplit(', ', 1)[0] + f", 0x{row['target']:08x}"
            # Existing decoder spells offsets and addiu immediates decimal.
            if row['kind'] == 'load':
                raw = row['word'] & 65535
                expected = expected.replace(f'0x{raw:x}(', f'{raw}(')
            if expected == 'addiu t0, sp, 0x37e':
                expected = 'addiu t0, sp, 894'
            if expected == 'andi v1, v1, 1':
                expected = 'andi v1, v1, 0x1'
            self.assertEqual(decoded, expected, hex(row['pc']))

    def test_tails_and_hilo(self):
        data, rows, labels, used = generate()
        self.assertEqual(rows[used // 4 - 2]['target'], END)
        self.assertEqual(rows[used // 4 - 1]['word'], 0)
        self.assertEqual(set(data[used:]), {0})
        self.assertEqual(labels['finish'], START + 48 * 4)
        self.assertEqual(audit()['mfhilo_two_instruction_audit'], 'pass')

    def test_sfc_prepared_input_equivalence(self):
        rng = random.Random(0x7B994)
        for _ in range(300):
            f = dict(weapon=rng.randrange(2551), weapon_factor=rng.randrange(101),
                     pilot_byte=rng.randrange(256), attack_morale=rng.randrange(201),
                     attack_factor=rng.randrange(101), armor=rng.randrange(3061),
                     defense_morale=rng.randrange(201), defense_factor=rng.randrange(101),
                     map_factor=rng.randrange(101))
            known = SFC.combat_core(pilot_attack_scaled=f['pilot_byte'] * 10,
                    weapon_power=f['weapon'], weapon_terrain_percent=f['weapon_factor'],
                    attack_terrain_percent=f['attack_factor'], attack_morale=f['attack_morale'],
                    defense_value=f['armor'], defense_terrain_percent=f['defense_factor'],
                    defense_morale=f['defense_morale'], tile_damage_percent=f['map_factor'],
                    weapon_accuracy=0, attacker_accuracy=0, defender_evasion=0,
                    size_percent=100, tile_hit_percent=100)['damage_core']
            self.assertEqual(native_input_model(**f), known)

    def test_ordinary_and_native_difference(self):
        ordinary = dict(weapon=1000, weapon_factor=100, pilot_byte=18,
                        attack_morale=100, attack_factor=100, armor=296,
                        defense_morale=100, defense_factor=100, map_factor=100)
        self.assertEqual(native_input_model(**ordinary), 884)
        native = dict(weapon=1001, weapon_factor=70, pilot_byte=123,
                      attack_morale=127, attack_factor=80, armor=456,
                      defense_morale=119, defense_factor=100, map_factor=90)
        self.assertEqual(native_input_model(**native), 1276)
        # This is a documented synthetic native vector, not a natural battle.
        ps1 = module('known_ps1_model', RULES / 'ps1/scripts/battle_arithmetic.py')
        self.assertEqual(ps1.base_damage_core(1001, 70, 123, 127, 80, 456, 119, 100, 90), 298)

    def test_native_width_bound(self):
        proof = audit()
        self.assertLess(proof['max_attack_product'], 2 ** 31)
        self.assertLess(proof['max_defense_product'], 2 ** 31)
        self.assertLess(proof['max_map_product'], 2 ** 31)
        self.assertEqual(native_input_model(weapon=65535, weapon_factor=100, pilot_byte=255,
                        attack_morale=255, attack_factor=120, armor=0,
                        defense_morale=0, defense_factor=0, map_factor=255), 531267)

    def test_invalid_domain_rejected(self):
        with self.assertRaises(ValueError):
            native_input_model(weapon=65536, weapon_factor=100, pilot_byte=255,
                        attack_morale=255, attack_factor=120, armor=0,
                        defense_morale=0, defense_factor=0, map_factor=255)


    def test_bad_source_revision_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'bad.exe'; path.write_bytes(b'wrong revision')
            with self.assertRaises(ValueError):
                inspect_source(path)
            self.assertEqual(path.read_bytes(), b'wrong revision')

    def test_static_gates_not_removed_by_optimization(self):
        source = (Path(__file__).parent/'design_core.py').read_text()
        self.assertFalse(any(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(source))))

if __name__ == '__main__':
    unittest.main()
