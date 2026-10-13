# SPDX-License-Identifier: MIT
"""Pure host checks: pinned source reads and selfcode only; no game execution."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import source_stats as stats


PRIVATE = Path(os.environ["PHASE65_PRIVATE"]) if os.environ.get("PHASE65_PRIVATE") else None
REPO = Path(os.environ["PHASE65_REPO"]) if os.environ.get("PHASE65_REPO") else None
REFERENCE = REPO / "analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter" if REPO else None


class SourceStatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if PRIVATE is None or REPO is None:
            raise unittest.SkipTest("Supply PHASE65_PRIVATE and PHASE65_REPO for pinned-input tests")
        cls.rom_path = PRIVATE / "inputs/sfc-original.sfc"
        cls.exe_path = PRIVATE / "inputs/ps1-original.exe"
        cls.rom = cls.rom_path.read_bytes()
        cls.exe = cls.exe_path.read_bytes()
        cls.before = {p: hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in (cls.rom_path, cls.exe_path)}
        cls.bundle = stats.derive_source_stats(cls.rom, cls.exe)
        cls.evidence = json.loads((REFERENCE / "evidence.json").read_text())
        spec = importlib.util.spec_from_file_location("live_adapter_reference", REFERENCE / "live_adapter.py")
        cls.reference = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.reference)

    @classmethod
    def tearDownClass(cls):
        for path, before in cls.before.items():
            after = hashlib.sha256(path.read_bytes()).hexdigest()
            if before != after:
                raise AssertionError(f"Source changed during tests: {path.name}")

    def test_all_eight_rows_match_independent_reference(self):
        count = 0
        for actor in self.evidence["ps1_live_actors"]:
            for level in stats.LEVELS:
                live = copy.deepcopy(actor)
                live["level"] = level
                ref = self.reference.sfc_actor_partial(
                    self.rom, live, self.evidence["terrain_semantic_contract"])
                actual = stats.row_for(self.bundle, actor["robot_id"], actor["pilot_id"],
                                       actor["weapon"]["id"], level)
                expected = {"level": level,
                    "attack_byte": ref["derived"]["attack_byte"],
                    "defense_value": ref["derived"]["defense_value"],
                    "joint_percent": ref["terrain_translation"]["joint_percent"],
                    "weapon_base_power": ref["stats"]["weapon_base_power"],
                    "weapon_percent": ref["terrain_translation"]["weapon_percent"]}
                self.assertEqual(actual, expected)
                self.assertEqual(ref["growth_terms"], level)
                count += 1
        self.assertEqual(count, 8)

    def test_observed_levels_feed_reference_core(self):
        gm = stats.row_for(self.bundle, 211, 170, 784, 2)
        dc = stats.row_for(self.bundle, 224, 322, 825, 4)
        for attacker, defender, expected in ((dc, gm, 325), (gm, dc, 357)):
            inputs = {"attack_byte": attacker["attack_byte"],
                "weapon_power": attacker["weapon_base_power"],
                "weapon_percent": attacker["weapon_percent"],
                "attack_percent": attacker["joint_percent"], "attack_morale": 100,
                "defense_value": defender["defense_value"],
                "defense_percent": defender["joint_percent"], "defense_morale": 100,
                "tile_percent": 100}
            self.assertEqual(self.reference.sfc_damage(inputs), expected)

    def test_alias_set_preserved_and_different_records_rejected(self):
        actor = self.bundle["actors"][1]
        self.assertEqual(actor["sfc_pilot_alias_ids"], [161, 169])
        self.assertEqual(actor["pilot_unique_record_count"], 1)
        self.assertEqual(actor["pilot_identity_policy"], "shared_record_alias_set")
        self.assertEqual(stats.resolve_alias_record({161: 100, 169: 100}), 100)
        with self.assertRaisesRegex(ValueError, "different ability records"):
            stats.resolve_alias_record({161: 100, 169: 101})
        original_record = stats._PinnedROM.record
        def changed_alias(source, kind, ident):
            result = original_record(source, kind, ident)
            return result + 1 if kind == "pilot" and ident == 169 else result
        with patch.object(stats._PinnedROM, "record", changed_alias):
            with self.assertRaisesRegex(ValueError, "different ability records"):
                stats.derive_source_stats(self.rom)

    def test_source_mutation_is_rejected(self):
        for original, kind in ((self.rom, "ROM"), (self.exe, "EXE")):
            mutated = bytearray(original)
            mutated[-1] ^= 1
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                stats.derive_source_stats(bytes(mutated), self.exe) if kind == "ROM" else \
                    stats.derive_source_stats(self.rom, bytes(mutated))
        with self.assertRaisesRegex(ValueError, "immutable"):
            stats.derive_source_stats(bytearray(self.rom))

    def test_other_levels_and_tuples_are_rejected(self):
        for level in (-1, 0, 5, 99, True, 2.0, "2", None):
            with self.subTest(level=level), self.assertRaises(ValueError):
                stats.row_for(self.bundle, 211, 170, 784, level)
        for ids in ((211, 322, 784), (224, 322, 784), (210, 170, 784),
                    (True, 170, 784)):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                stats.row_for(self.bundle, *ids, 2)
        for terrain in ("land", "sea", "air", 1, None):
            with self.subTest(terrain=terrain), self.assertRaises(ValueError):
                stats.row_for(self.bundle, 211, 170, 784, 2, terrain)

    def test_packed_growth_uses_L_high_nibble_first_and_cap(self):
        synthetic = bytes((0x12, 0x34))
        self.assertEqual([stats.apply_packed_growth(10, synthetic, level)
                          for level in stats.LEVELS], [11, 13, 16, 20])
        self.assertEqual(stats.apply_packed_growth(250, bytes((0xFF, 0xFF)), 4), 255)
        self.assertEqual(stats.apply_packed_growth(255, bytes((0, 0)), 4), 255)
        with self.assertRaises(ValueError):
            stats.apply_packed_growth(10, bytes((0x12,)), 3)
        with self.assertRaises(ValueError):
            stats.apply_packed_growth(10, synthetic, 0)
        with self.assertRaises(ValueError):
            stats.apply_packed_growth(256, synthetic, 1)

    def test_defense_caps_stats_independently(self):
        self.assertEqual(stats.defense_value(8, 200, 201, 115), 310)
        self.assertEqual(stats.defense_value(10, 105, 54, 105), 259)
        self.assertEqual(stats.defense_value(255, 255, 255, 255), 3060)

    def test_space_coefficients_are_source_derived(self):
        for actor in self.bundle["actors"]:
            ranks = actor["space_ranks"]
            expected_joint = 30 + 5 * (ranks["pilot"] + ranks["robot"])
            expected_weapon = (0, 40, 50, 60, 70, 80, 90, 100)[ranks["weapon"]]
            for row in actor["rows"]:
                self.assertEqual(row["joint_percent"], expected_joint)
                self.assertEqual(row["weapon_percent"], expected_weapon)
                self.assertEqual(row["weapon_percent"], 100)
        self.assertEqual(self.bundle["terrain"]["sfc_slot"], 1)
        self.assertEqual(self.bundle["terrain"]["ps1_slot"], 3)

    def test_layout_is_38_bytes_and_has_no_direction_constants(self):
        data = stats.pack_runtime_tables(self.bundle)
        self.assertEqual(len(data), 38)
        for actor_index, actor in enumerate(self.bundle["actors"]):
            for row in actor["rows"]:
                offset = actor_index * 16 + (row["level"] - 1) * 4
                self.assertEqual(struct.unpack_from("<BBH", data, offset),
                    (row["attack_byte"], row["joint_percent"], row["defense_value"]))
        self.assertEqual(struct.unpack_from("<HH", data, 32), (420, 350))
        self.assertEqual(struct.unpack_from("<BB", data, 36), (100, 100))
        self.assertFalse(any("damage" in key or "direction" in key
                            for actor in self.bundle["actors"] for row in actor["rows"]
                            for key in row))

    def test_source_pins_and_row_copy(self):
        self.assertEqual(self.bundle["source_sha256"],
                         {"sfc_rom": stats.ROM_SHA256, "ps1_exe": stats.EXE_SHA256})
        row = stats.row_for(self.bundle, 211, 170, 784, 2)
        row["attack_byte"] = 0
        self.assertNotEqual(stats.row_for(self.bundle, 211, 170, 784, 2)["attack_byte"], 0)


if __name__ == "__main__":
    unittest.main()
