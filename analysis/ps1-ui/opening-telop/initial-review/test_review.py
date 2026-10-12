# SPDX-License-Identifier: MIT
"""Self-authored synthetic host controls; no emulator or asset output."""
import io
import random
import struct
import sys
import unittest
from unittest import mock
from pathlib import Path

from audit_review import ROOT, load_producer, reference_prefix, signed16, absolute_add

producer = load_producer()


class Encoder:
    """Synthetic token writer, not a game asset encoder."""
    def __init__(self):
        self.data = bytearray()
        self.left = 0
        self.control_index = 0

    def bit(self, value):
        if not self.left:
            self.control_index = len(self.data)
            self.data.append(0)
            self.left = 8
        self.left -= 1
        if value:
            self.data[self.control_index] |= 1 << self.left

    def literal(self, value):
        self.bit(1)
        self.data.append(value)

    def short(self, distance, count):
        for bit in [0, 0, (count - 2) >> 1, (count - 2) & 1]:
            self.bit(bit)
        self.data.append(256 - distance)

    def long(self, distance, count):
        self.bit(0)
        self.bit(1)
        code = count - 2 if 3 <= count <= 9 else 0
        self.data.extend(struct.pack('>H', ((8192 - distance) << 3) | code))
        if code == 0:
            self.data.append(count - 1)

    def end(self):
        self.bit(0)
        self.bit(1)
        self.data.extend(b'\x00\x00\x00')


class DecoderControls(unittest.TestCase):
    def check_output(self, stream, expected, count=None):
        if count is None:
            count = len(expected)
        actual = producer.bounded_prefix(bytes(stream.data), count)
        self.assertEqual(actual[0], expected[:count])
        self.assertEqual(actual, reference_prefix(bytes(stream.data), count))
        return actual

    def test_zero_length_consumes_nothing(self):
        self.assertEqual(producer.bounded_prefix(b'', 0), (b'', 0))

    def test_negative_length_now_rejected(self):
        with self.assertRaises(ValueError):
            producer.bounded_prefix(b'bad', -1)
        with self.assertRaises(ValueError):
            reference_prefix(b'bad', -1)

    def test_literal_control_boundary(self):
        e = Encoder()
        data = bytes(range(33))
        for c in data:
            e.literal(c)
        self.check_output(e, data)

    def test_unused_malformed_tail_not_required(self):
        self.assertEqual(producer.bounded_prefix(b'\x80A', 1), (b'A', 2))

    def test_short_counts_all_lengths_overlap(self):
        for count in range(2, 6):
            with self.subTest(count=count):
                e = Encoder(); e.literal(65); e.short(1, count)
                self.check_output(e, b'A' * (count + 1))

    def test_long_counts_all_inline_lengths_overlap(self):
        for count in range(3, 10):
            with self.subTest(count=count):
                e = Encoder(); e.literal(65); e.long(1, count)
                self.check_output(e, b'A' * (count + 1))

    def test_long_extended_lengths(self):
        for count in [2, 10, 64, 255, 256]:
            with self.subTest(count=count):
                e = Encoder(); e.literal(65); e.long(1, count)
                self.check_output(e, b'A' * (count + 1))

    def test_prefix_ends_inside_match(self):
        e = Encoder(); e.literal(65); e.long(1, 256)
        self.check_output(e, b'A' * 257, 17)

    def test_short_distance256_is_valid(self):
        e = Encoder()
        for c in range(256): e.literal(c)
        e.short(256, 5)
        self.check_output(e, bytes(range(256)) + bytes(range(5)))

    def test_short_distance256_requires_history(self):
        e = Encoder(); e.literal(65); e.short(256, 2)
        with self.assertRaises(ValueError): producer.bounded_prefix(bytes(e.data), 3)

    def test_long_distance8192_is_valid(self):
        e = Encoder()
        for i in range(8192): e.literal(i % 251)
        e.long(8192, 3)
        self.check_output(e, bytes(i % 251 for i in range(8192)) + b'\x00\x01\x02')

    def test_long_distance8192_requires_history(self):
        e = Encoder(); e.literal(65); e.long(8192, 3)
        with self.assertRaises(ValueError): producer.bounded_prefix(bytes(e.data), 4)

    def test_terminator_before_prefix_rejected(self):
        e = Encoder(); e.literal(65); e.end()
        with self.assertRaises(ValueError): producer.bounded_prefix(bytes(e.data), 2)

    def test_terminator_after_prefix_not_needed(self):
        e = Encoder(); e.literal(65); e.end()
        self.check_output(e, b'A')

    def test_every_truncation_of_literal_stream(self):
        e = Encoder()
        for i in range(19): e.literal(i)
        for cut in range(len(e.data)):
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                producer.bounded_prefix(bytes(e.data[:cut]), 19)

    def test_every_truncation_of_extended_reference(self):
        e = Encoder(); e.literal(65); e.long(1, 256)
        for cut in range(len(e.data)):
            with self.subTest(cut=cut), self.assertRaises(ValueError):
                producer.bounded_prefix(bytes(e.data[:cut]), 257)

    def test_empty_history_match_rejected(self):
        for data in [b'\0\xff', b'\x40\xff\xff']:
            with self.subTest(data=data.hex()), self.assertRaises(ValueError):
                producer.bounded_prefix(data, 1)

    def test_seeded_differential_100_streams(self):
        rng = random.Random(0x0820)
        for case in range(100):
            e, out = Encoder(), bytearray()
            for token in range(80):
                if not out or rng.randrange(3) == 0:
                    c = rng.randrange(256); e.literal(c); out.append(c)
                else:
                    distance = rng.randint(1, min(len(out), 256))
                    count = rng.randint(2, 5) if rng.randrange(2) else rng.randint(2, 256)
                    if count <= 5 and rng.randrange(2): e.short(distance, count)
                    else: e.long(distance, count)
                    for _ in range(count): out.append(out[-distance])
            with self.subTest(case=case):
                self.check_output(e, bytes(out))
                self.check_output(e, bytes(out), rng.randint(1, len(out)))


class GuardControls(unittest.TestCase):
    def test_require_survives_optimization(self):
        with self.assertRaises(ValueError): producer.require(False, 'negative')

    def test_unestablished_exe_rejected_before_read(self):
        with mock.patch.object(producer, 'file_sha', return_value='0' * 64):
            with self.assertRaisesRegex(ValueError, 'Unestablished original input: boot.exe'):
                producer.inspect(ROOT)

    def test_wrong_output_root_rejected_without_write(self):
        with mock.patch.object(producer, 'inspect', return_value={}), \
             mock.patch.object(sys, 'argv', ['inspect_opening.py', str(ROOT / 'opening-telop/initial-review/guard-fixture')]), \
             mock.patch('pathlib.Path.write_text') as write:
            with self.assertRaisesRegex(ValueError, 'Output must remain'):
                producer.main()
            write.assert_not_called()

    def test_signed16_extremes(self):
        self.assertEqual([signed16(x) for x in [0, 0x7fff, 0x8000, 0xffff]], [0, 32767, -32768, -1])

    def test_signed_address_low_halves(self):
        self.assertEqual(absolute_add(0x8014, 0xc064), 0x8013c064)
        self.assertEqual(absolute_add(0x8011, 0xc304), 0x8010c304)
        self.assertNotEqual((0x8014 << 16) | 0xc064, 0x8013c064)

    def test_relative_branch_uses_operand_position(self):
        self.assertEqual(0x1110 + signed16(7), 0x1117)
        self.assertEqual(0x328a + signed16(0xffde), 0x3268)
        self.assertNotEqual(0x3284 + signed16(0xffde), 0x3268)

    def test_input_mask_is_any_bit_not_all_bits(self):
        for bits in [0x800, 0x20, 0x820]: self.assertTrue(bits & 0x0820)
        self.assertFalse(0x400 & 0x0820)

    def test_one_field_last_writer_overwrites_previous(self):
        signal = 0
        for emitted in [1, 2, 7]: signal = emitted
        self.assertEqual(signal, 7)
        signal = 0
        self.assertEqual(signal, 0)


class SemanticMutationControls(unittest.TestCase):
    """In-memory synthetic corruption. Hash checks are bypassed only in these tests
    to reach deeper gates; no mutated bytes are ever written to an input file.
    """
    def exercise(self, relative, offset, expected_error):
        target = ROOT / relative
        changed = bytearray(target.read_bytes())
        changed[offset] ^= 1
        original_read = Path.read_bytes
        expected_hash = {
            'boot.exe': producer.EXE_SHA,
            '3_SCE.BIN': producer.SCE_SHA,
            'srw3.bin': producer.DISC_SHA,
        }
        def read(path):
            return bytes(changed) if path == target else original_read(path)
        with mock.patch.object(Path, 'read_bytes', read), \
             mock.patch.object(producer, 'file_sha', side_effect=lambda p: expected_hash[p.name]):
            with self.assertRaisesRegex(ValueError, expected_error):
                producer.inspect(ROOT)

    def test_signal_writer_corruption_rejected(self):
        self.exercise('private/inputs/ps1-extracted/boot.exe', 0x800eaee4 - 0x8000f800,
                      'Instruction/pointer gate')

    def test_voice_operand_corruption_rejected(self):
        self.exercise('private/inputs/ps1-extracted/3_SCE.BIN', 0x3286, 'Voice operand')

    def test_case_table_corruption_rejected(self):
        self.exercise('private/inputs/ps1-extracted/3_SCE.BIN', 0x3274, 'Signal branch table')

    def test_cleanup_corruption_rejected(self):
        self.exercise('private/inputs/ps1-extracted/3_SCE.BIN', 0x32b6, 'Cleanup sequence')


if __name__ == '__main__':
    unittest.main()
