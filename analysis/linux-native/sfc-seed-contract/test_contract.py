# SPDX-License-Identifier: MIT
"""Synthetic scalar checks only; no source ROM or old project is loaded."""
import random
import unittest
from dataclasses import FrozenInstanceError
from seed_model import adc16, initialize_reset, prepare_words
from verify_source import candidates, verify, EXPECTED_SIZE


def tables(value=0):
    return tuple(tuple(value for _ in range(64)) for _ in range(3))


def wordwise_oracle(seed, source, carry):
    """Separate byte-column expression of each ADC's word carry."""
    result = []
    for row in range(64):
        lo, hi = seed & 255, seed >> 8
        c = carry if row == 0 else 0
        for source_table in source:
            operand = source_table[row]
            low_total = lo + (operand & 255) + c
            high_total = hi + (operand >> 8) + (low_total >> 8)
            lo, hi, c = low_total & 255, high_total & 255, high_total >> 8
        result.append(lo | (hi << 8))
    return tuple(result)


def rotating_oracle(words):
    """Keep the write position at list index zero rather than indexed modulo."""
    p = (words[-1] & 0x7E) // 2
    queue = list(words[p:] + words[:p])
    for _ in range(256):
        last = queue[9] ^ queue[40]
        queue[0] = last
        queue = queue[1:] + queue[:1]
    restored = queue[-p:] + queue[:-p] if p else queue
    return tuple(restored), p * 2, last


class SeedContractTests(unittest.TestCase):
    def test_adc_boundaries(self):
        for left in (0, 1, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF):
            for right in (0, 1, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF):
                for carry in (0, 1):
                    value, cout = adc16(left, right, carry)
                    self.assertEqual(value + 65536 * cout, left + right + carry)

    def test_reset_carry_one_only_on_first_row(self):
        self.assertEqual(prepare_words(seed_word=0, tables=tables(), entry_carry=1),
                         (1,) + (0,) * 63)
        self.assertEqual(prepare_words(seed_word=0, tables=tables(), entry_carry=0),
                         (0,) * 64)

    def test_adc_internal_carries_cannot_be_dropped(self):
        source = (tuple([1] * 64), tuple([0] * 64), tuple([0] * 64))
        prepared = prepare_words(seed_word=0xFFFF, tables=source, entry_carry=1)
        self.assertEqual(prepared, (2,) + (1,) * 63)
        self.assertNotEqual(prepared[0], (0xFFFF + 1 + 1) & 0xFFFF)
        self.assertEqual(prepare_words(seed_word=0xFFFF, tables=tables(0xFFFF),
                                       entry_carry=1), (0xFFFF,) + (0xFFFE,) * 63)

    def test_cp_x_resets_previous_row_carry(self):
        source = tables(0xFFFF)
        for seed in range(0, 65536, 257):
            actual = prepare_words(seed_word=seed, tables=source, entry_carry=1)
            self.assertEqual(actual, wordwise_oracle(seed, source, 1))
            # Compare sees X=2..128, irrespective of the row ADC carry-out.
        self.assertEqual(tuple(int(x >= 128) for x in range(2, 129, 2)),
                         (0,) * 63 + (1,))

    def test_input_seed_reloaded_for_each_row(self):
        result = prepare_words(seed_word=3, tables=tables(5), entry_carry=1)
        self.assertEqual(result, (19,) + (18,) * 63)

    def test_warmup_and_pointer_with_independent_oracle(self):
        generator = random.Random(20261018)  # Synthetic test generation only.
        for _ in range(256):
            seed = generator.randrange(65536)
            source = tuple(tuple(generator.randrange(65536) for _ in range(64))
                           for _ in range(3))
            before = tuple(tuple(row) for row in source)
            result = initialize_reset(seed_word=seed, tables=source)
            self.assertEqual(result.words_before_warmup,
                             wordwise_oracle(seed, source, 1))
            expected = rotating_oracle(result.words_before_warmup)
            self.assertEqual((result.ring_after_warmup, result.byte_pointer,
                              result.seed_word_after_warmup), expected)
            self.assertEqual(result.byte_pointer, result.words_before_warmup[-1] & 0x7E)
            self.assertEqual(result.warmup_draws, 256)
            self.assertEqual(source, before)
            self.assertEqual(initialize_reset(seed_word=seed, tables=source), result)

    def test_all_even_pointer_starts(self):
        for pointer in range(0, 128, 2):
            source = [[0] * 64 for _ in range(3)]
            source[2][-1] = pointer
            result = initialize_reset(seed_word=0, tables=source)
            self.assertEqual(result.byte_pointer, pointer)
            self.assertEqual((result.ring_after_warmup, result.byte_pointer,
                              result.seed_word_after_warmup),
                             rotating_oracle(result.words_before_warmup))

    def test_pointer_high_byte_requires_reset_clear(self):
        for original in (0, 1, 0xFF, 0x0100, 0xFF83, 0xFFFF):
            cleared = original & ~0x00FF
            pointer = cleared | 0x007E
            self.assertEqual(pointer >> 8, original >> 8)
        # TRB low mask alone cannot validate a general-call pointer high byte.
        self.assertEqual((0xFF83 & ~0x00FF) | 0x007E, 0xFF7E)

    def test_synthetic_overlapping_mvn_clear(self):
        # This is an array proof of byte-copy order, not CPU/ROM execution.
        bank_7e = bytearray([0xA5] * 65536)
        bank_7f = bytearray([0x5A] * 65536)
        bank_7e[0:2] = b'\x00\x00'
        for i in range(65536):
            bank_7e[(i + 1) & 0xFFFF] = bank_7e[i]
        for i in range(65536):
            bank_7f[(i + 1) & 0xFFFF] = bank_7e[i]
        self.assertFalse(any(bank_7e))
        self.assertFalse(any(bank_7f))
        self.assertEqual(bank_7e[0x83:0x85], b'\x00\x00')

    def test_no_default_or_invalid_input(self):
        with self.assertRaises(TypeError):
            initialize_reset()
        for bad in (None, True, -1, 65536, 1.0, '0'):
            with self.assertRaises(ValueError):
                initialize_reset(seed_word=bad, tables=tables())
        for bad in (None, (), ((), (), ()), tables()[:2], tables() + (tables()[0],)):
            with self.assertRaises(ValueError):
                initialize_reset(seed_word=0, tables=bad)
        for bad in (None, True, -1, 2):
            with self.assertRaises(ValueError):
                prepare_words(seed_word=0, tables=tables(), entry_carry=bad)
        source = [[0] * 64 for _ in range(3)]
        for bad in (None, True, -1, 65536, 1.0):
            source[1][4] = bad
            with self.assertRaises(ValueError):
                initialize_reset(seed_word=0, tables=source)
        result = initialize_reset(seed_word=0, tables=tables())
        with self.assertRaises(FrozenInstanceError):
            result.byte_pointer = 2

    def test_raw_scan_boundaries_and_nonproof(self):
        pattern = bytes((0x20, 0x34, 0x12))
        self.assertEqual(candidates(pattern, 0x20, 3, 0x1234), [0])
        self.assertEqual(candidates(b'\x00' + pattern, 0x20, 3, 0x1234), [1])
        self.assertEqual(candidates(pattern[:2], 0x20, 3, 0x1234), [])
        self.assertEqual(candidates(bytes((0x22, 0x34, 0x12)), 0x22, 4, 0x1234), [])
        self.assertEqual(candidates(bytes((0x22, 0x34, 0x12, 0x80)),
                                    0x22, 4, 0x1234), [0])

    def test_unrecognized_source_rejected(self):
        for source in (b'', bytes(EXPECTED_SIZE), bytes(EXPECTED_SIZE + 1)):
            with self.assertRaises(ValueError):
                verify(source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
