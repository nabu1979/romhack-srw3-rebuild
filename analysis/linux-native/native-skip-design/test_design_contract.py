#!/usr/bin/env python3
"""Pure scalar tests of design propositions, not a game or adapter simulator."""
import unittest

def bank_to_policy(word):
    if not 0 <= word <= 0xffff:
        raise ValueError('not a u16')
    return ((word & 0xff) << 8) | (word >> 8)

def packet_to_active_bank(sio_active_low):
    low, high = sio_active_low & 255, sio_active_low >> 8
    packet_word = (low << 8) + high
    return (~packet_word) & 0xffff

def fresh_square_bank(edge, held, release_repeat, synthetic):
    return (edge == 0x80 and held == 0x80 and
            (edge & held & ~release_repeat & 0xffff) == 0x80 and synthetic == 0)

def queue_step(value, shift):
    if not 0 <= value <= 0xffff or shift not in (2, 3):
        raise ValueError('outside the abstract recurrence')
    return value - max(1, value >> shift) if value else 0

def completion_action(consumed, call_completed, queues_zero, last_side_done):
    # The intent is to forbid falling back after any consumer has run.
    if not consumed:
        return 'original'
    if not call_completed:
        return 'fault'
    return 'finish' if queues_zero and last_side_done else 'continue'

class DesignTests(unittest.TestCase):
    def test_bank_and_policy_are_different_namespaces(self):
        self.assertEqual(bank_to_policy(0x80), 0x8000)
        self.assertEqual(bank_to_policy(0x20), 0x2000)
        for word in range(65536):
            self.assertEqual(bank_to_policy(bank_to_policy(word)), word)
            self.assertEqual(bank_to_policy(word) == 0x8000, word == 0x80)

    def test_valid_digital_packet_full_word_conversion(self):
        for sio_word in range(65536):
            held_bank = packet_to_active_bank(sio_word)
            policy_word = (~sio_word) & 0xffff
            self.assertEqual(bank_to_policy(held_bank), policy_word)
        self.assertEqual(packet_to_active_bank(0x7fff), 0x80)
        self.assertEqual(packet_to_active_bank(0xffff), 0)
        self.assertNotEqual(bank_to_policy(0x8000), 0x8000)  # no double swap

    def test_bank_fresh_requires_more_than_held_word(self):
        self.assertTrue(fresh_square_bank(0x80, 0x80, 0, 0))
        for bad in [(0, 0x80, 0, 0), (0x80, 0x80, 0x80, 0),
                    (0x80, 0x81, 0, 0), (0x81, 0x80, 0, 0),
                    (0x80, 0x80, 0, 1)]:
            self.assertFalse(fresh_square_bank(*bad))

    def test_each_u16_queue_strictly_decreases_without_external_writer(self):
        for shift in (2, 3):
            self.assertEqual(queue_step(0, shift), 0)
            for q in range(1, 65536):
                after = queue_step(q, shift)
                self.assertGreaterEqual(after, 0)
                self.assertLess(after, q)

    def test_all_u16_queue_drain_bounds(self):
        # DP uses the already proved decreasing recurrence, no game calls.
        maxima = {}
        for shift in (2, 3):
            count = [0] * 65536
            for q in range(1, 65536):
                count[q] = 1 + count[queue_step(q, shift)]
            maxima[shift] = max(count)
            if shift == 2:
                self.assertEqual(count[336], 21)
                self.assertEqual(count[326], 21)
        self.assertEqual(maxima, {2: 40, 3: 79})

    def test_post_consumption_fault_is_never_original_fallback(self):
        for completed in (False, True):
            for zero in (False, True):
                for done in (False, True):
                    self.assertEqual(completion_action(False, completed, zero, done), 'original')
                    self.assertNotEqual(completion_action(True, completed, zero, done), 'original')
        self.assertEqual(completion_action(True, False, True, True), 'fault')
        self.assertEqual(completion_action(True, True, True, True), 'finish')

if __name__ == '__main__':
    unittest.main()
