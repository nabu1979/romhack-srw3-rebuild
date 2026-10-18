# SPDX-License-Identifier: MIT
"""Synthetic scalar tests only; no ROM or game access."""
import unittest
from dataclasses import replace
from default_policy_contract import (Input, Proof, SOURCE_SHA256, FIXED_PREPARATION,
    UnknownInput, UnsupportedProfile, prove_fixed_spray_counter)

BASE = Input(SOURCE_SHA256, FIXED_PREPARATION, 0x40, 325, 900, 800, 1, 8)

class ContractTest(unittest.TestCase):
    def test_all_supported_ammo_distance_values(self):
        for distance in range(1, 4):
            for ammo in range(2, 256):
                v = replace(BASE, manhattan_distance=distance, spray_current_ammo=ammo)
                out = prove_fixed_spray_counter(v)
                self.assertEqual(out, Proof(178, 8 if ammo == 255 else ammo, 357, 86, 307))
                self.assertEqual(v.spray_current_ammo, ammo)

    def test_unknown_fields_rejected(self):
        for field in Input.__dataclass_fields__:
            with self.subTest(field=field), self.assertRaises(UnknownInput):
                prove_fixed_spray_counter(replace(BASE, **{field: None}))
        for value in (None, {}, 0, True):
            with self.assertRaises(UnknownInput):
                prove_fixed_spray_counter(value)

    def test_noninteger_fields_rejected(self):
        for field in list(Input.__dataclass_fields__)[2:]:
            for value in (True, False, 1.0, '1', [], {}):
                with self.subTest(field=field, value=value), self.assertRaises(UnknownInput):
                    prove_fixed_spray_counter(replace(BASE, **{field: value}))

    def test_unsupported_values_rejected(self):
        for field in list(Input.__dataclass_fields__)[2:]:
            for value in (-1, 65536):
                with self.subTest(field=field, value=value), self.assertRaises(UnsupportedProfile):
                    prove_fixed_spray_counter(replace(BASE, **{field: value}))
        for field, value in [('source_sha256', 'unknown'), ('preparation_profile', 'ps1_manual_counter'),
                             ('policy', 0), ('policy', 0x80), ('policy', 0xc0),
                             ('incoming_damage_core', 900), ('gm_current_hp', 325),
                             ('target_current_hp', 249), ('manhattan_distance', 0),
                             ('manhattan_distance', 4), ('spray_current_ammo', 0),
                             ('spray_current_ammo', 1)]:
            with self.subTest(field=field, value=value), self.assertRaises(UnsupportedProfile):
                prove_fixed_spray_counter(replace(BASE, **{field: value}))

    def test_known_source_marker_does_not_mutate_input(self):
        v = replace(BASE, spray_current_ammo=255)
        result = prove_fixed_spray_counter(v)
        self.assertEqual(result.normalized_spray_ammo, 8)
        self.assertEqual(v.spray_current_ammo, 255)
        self.assertFalse(result.consumes_ammo)
        self.assertFalse(result.advances_rng)

    def test_synthetic_source_score_formula(self):
        values = [(300,145,249,111,249),(350,130,294,96,282),(420,120,357,86,307)]
        for power,accuracy,damage,hit,score in values:
            actual_damage = max(0,(160+power)*100*90 - 173*100*95)//10000
            actual_hit = min(255,max(0,accuracy+219-253))
            self.assertEqual((actual_damage, actual_hit), (damage, hit))
            self.assertEqual(actual_damage*min(actual_hit,100)//100, score)
            self.assertLess(score, 800)
        self.assertGreater(values[2][4], max(values[0][4], values[1][4]))

if __name__ == '__main__':
    unittest.main(verbosity=2)
