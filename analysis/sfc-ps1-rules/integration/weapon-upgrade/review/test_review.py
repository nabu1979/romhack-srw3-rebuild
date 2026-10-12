# SPDX-License-Identifier: MIT
"""Independent bounded review: static anchors and host models, never emulation.

Original bytes are read only and are never fixture outputs. CLI failure probes use
only a self-authored synthetic sentinel, with the image inspector mocked.
"""
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C = load('review_consumers', ROOT / 'consumers' / 'audit_consumers.py')
R = load('review_routes', ROOT / 'routes' / 'inspect_routes.py')


class HostContracts(unittest.TestCase):
    def test_all_byte_nibbles_and_raw_effective_offsets(self):
        for slot in range(18):
            for packed in range(256):
                raw = bytearray(30)
                raw[7 + slot // 2] = packed
                effective = bytearray(32)
                effective[6:15] = raw[7:16]
                expected = (packed // (16 if slot % 2 == 0 else 1)) % 16
                self.assertEqual(C.stage(effective[6 + slot // 2], slot), expected)
                self.assertEqual(R.stage(raw[7 + slot // 2], slot), expected)

    def test_power_boundaries_against_independent_arithmetic(self):
        for base in [0, 1, 420, 64999, 65000, 65001, 65534, 65535]:
            for gains in [[0] * 10, [1] * 10, [100] * 10,
                          [40000] * 10, [65535] * 10,
                          [32768, 32768] + [0] * 8]:
                for level in range(11):
                    argument = sum(gains[:level]) % 65536
                    expected = base if argument == 0 else min(base + argument, 65535)
                    self.assertEqual(C.native_power(base, gains, level), expected)

    def test_nonzero_aggregate_can_become_zero_argument(self):
        self.assertEqual(C.native_power(420, [32768, 32768] + [0] * 8, 2), 420)
        self.assertNotEqual(420, min(65535, 420 + 65536))

    def test_stage11_is_outside_normal_power_model(self):
        for level in [11, 12, 15]:
            with self.assertRaises(ValueError):
                C.native_power(420, [100] * 10, level)
        self.assertTrue(C.special_entry_allowed(11, 0x80))
        self.assertFalse(C.special_entry_allowed(10, 0x80))

    def test_lui_addiu_and_load_offsets_are_signed_not_ori(self):
        for high, low, expected in [(0x8003, 0xbd58, 0x8002bd58),
                                    (0x800b, 0xe944, 0x800ae944),
                                    (0x8016, 0xc640, 0x8015c640),
                                    (0, 0xffff, 0xffffffff)]:
            self.assertEqual(C.lui_signed_address(high, low), expected)
            self.assertEqual(R.lui_addiu(high, low), expected)
            self.assertNotEqual((high << 16) | low, expected)

    def test_whole_row_zeroing_differs_from_weapon_only_zeroing(self):
        raw = bytes(range(30))
        weapon_only = bytearray(raw)
        weapon_only[7:16] = bytes(9)
        self.assertEqual(weapon_only[:7], raw[:7])
        self.assertEqual(weapon_only[16:], raw[16:])
        self.assertNotEqual(bytes(30)[:7], raw[:7])


class OutputSafety(unittest.TestCase):
    def run_cli_probe(self, source, target):
        """No original path or bytes enter this failure-mode probe."""
        sentinel_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        with patch.object(R, 'Image', return_value=object()), \
             patch.object(R, 'inspect', return_value={'synthetic_review': True}), \
             patch.object(R, 'SOURCE_SHA256', sentinel_hash), \
             patch.object(sys, 'argv', ['inspect_routes.py', '--exe', str(source), '--out', str(target)]):
            with self.assertRaises((ValueError, OSError)):
                R.main()

    def test_routes_rejects_same_input_output(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / 'self_authored_input.txt'
            source.write_text('review sentinel; not executable data')
            before = source.read_bytes()
            self.run_cli_probe(source, source)
            self.assertEqual(source.read_bytes(), before)

    def test_routes_rejects_occupied_and_symlink_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'self_authored_input.txt'
            source.write_text('review sentinel; not executable data')
            target = root / 'occupied.txt'
            target.write_text('keep')
            input_link = root / 'source-link'
            input_link.symlink_to(source)
            missing = root / 'absent'
            dangling = root / 'dangling-link'
            dangling.symlink_to(missing)
            for output in [target, input_link, dangling]:
                with self.subTest(output=output.name):
                    self.run_cli_probe(source, output)
            self.assertEqual(target.read_text(), 'keep')
            self.assertEqual(source.read_text(), 'review sentinel; not executable data')
            self.assertFalse(missing.exists())


@unittest.skipUnless(os.environ.get('SRW3_EXE'), 'exact original not supplied')
class StaticSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = Path(os.environ['SRW3_EXE'])
        cls.image = C.Image(cls.path)

    @classmethod
    def tearDownClass(cls):
        if hashlib.sha256(cls.path.read_bytes()).hexdigest() != C.SHA:
            raise ValueError('Source identity changed during review')

    def test_raw_to_effective_nine_byte_copy_and_getter(self):
        # Selected anchors only; no reconstructed executable output.
        for pc, word in {0x800b6490: 0x90420007, 0x800b6498: 0xa0620006,
                         0x800b649c: 0x2a220009, 0x800b8a30: 0x90420006,
                         0x800b8a48: 0x90420006}.items():
            self.assertEqual(self.image.u32(pc), word)

    def test_u16_argument_and_distinct_power_damage_caps(self):
        for pc, word in {0x800b85a0: 0x30c6ffff, 0x800b8b9c: 0x10c0000f,
                         0x800b8bc0: 0x3402fffe, 0x800b8bc4: 0x0046102b,
                         0x800b8bcc: 0x3402ffff, 0x8007bbc0: 0x3402fde8}.items():
            self.assertEqual(self.image.u32(pc), word)

    def test_stage_gate_uses_cached_last_observation(self):
        # Initialized once, read before getter, and written at the getter's
        # successor. Earlier skip branches do not update this saved stage.
        for pc, word in {0x800b8250: 0xa3a00018, 0x800b8334: 0x93a20018,
                         0x800b833c: 0x2c42000b, 0x800b8368: 0x0c02e285,
                         0x800b8374: 0xa3a20018, 0x800b82c8: 0x11000058}.items():
            self.assertEqual(self.image.u32(pc), word)

    def test_fixed_table_entry_counts_and_alias(self):
        image = self.image
        records = [image.record(0x8002bd58, i) for i in range(image.count(0x8002bd58))]
        self.assertEqual(len(records), 1331)
        self.assertEqual(len(set(records)), 1330)
        self.assertEqual(records[0], records[1])
        self.assertEqual(records[0], 0x8002d228)
        self.assertEqual(records, sorted(records))

    def test_robot_survey_terminators_slots_and_flags(self):
        image = self.image
        self.assertEqual(image.count(0x80021458), 408)
        entries = []
        counts = []
        for index in range(408):
            record = image.record(0x80021458, index)
            for n in range(64):
                address = record + 0x30 + 4 * n
                value = image.u16(address)
                if value == 0:
                    counts.append(n)
                    break
                entries.append((value >> 11, image.u8(address + 2)))
            else:
                self.fail('unterminated fixed robot list')
        self.assertEqual(len(entries), 1280)
        self.assertEqual(max(counts), 16)
        self.assertEqual(max(slot for slot, flags in entries), 17)
        self.assertEqual(sum(bool(flags & 0x80) for slot, flags in entries), 0)
        self.assertEqual(sum(bool(flags & 0x40) for slot, flags in entries), 10)

    def test_selected_cost_stride_is_twenty_two(self):
        base = self.image.u32(0x80033d7c)
        self.assertEqual(self.image.u16(base + 22) * 10, 4000)
        self.assertEqual(self.image.u16(base + 20) * 10, 90000)


if __name__ == '__main__':
    unittest.main()
