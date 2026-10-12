# SPDX-License-Identifier: MIT
"""Private-input-free native bytecode tests against explicit semantic outcomes."""
import unittest
from audit_callback import public_source, run, START, END, VP, RP, SCRIPT_PC


class PublicNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.native, cls.labels = public_source()

    def execute(self, config): return run(self.native, self.labels['update_end'], config)

    def test_exact_owned_allocation_and_normal_call_sequence(self):
        self.assertEqual(len(self.native), END - START)
        result = self.execute({'threads': 16, 'palette': 1})
        expected = [(0x80104fb8, (0x80170c00, 64))]
        expected += [(0x800ea350, (VP + 4 + i * 16,)) for i in range(16)]
        expected += [(0x800e9d2c, ()), (0x800e9ad0, ()), (0x800e9e4c, ())]
        expected += [(0x80109750, (0x80170c00 + offset, 0x80178000 + i * 24)) for i, offset in enumerate((12, 12, 20, 20))]
        expected += [(0x800ee234, (RP,)), (0x80109790, (0x80155810, 0x80170cfc, 0x80170c00))]
        self.assertEqual(result['calls'], expected)
        self.assertEqual((result['vm_calls'], len(result['endpoints']), result['renderer_calls']), (16, 1, 1))

    def test_r1_held_exactly_one_extra_update(self):
        result = self.execute({'held': 8})
        self.assertEqual((result['vm_calls'], len(result['endpoints']), result['renderer_calls']), (32, 2, 1))

    def test_nonzero_signals_each_suppress_extra(self):
        for signal in (1, 2, 3, 4, 5, 7, 0x80000000):
            with self.subTest(signal=signal):
                result = self.execute({'held': 8, 'signals': [signal]})
                self.assertEqual((len(result['endpoints']), result['vm_calls']), (1, 16))

    def test_released_r1_and_both_skip_inputs(self):
        for held, pressed in ((0, 0), (8 | 0x800, 0), (8 | 0x20, 0), (8, 0x800), (8, 0x20)):
            with self.subTest(held=held, pressed=pressed):
                result = self.execute({'held': held, 'pressed': pressed})
                self.assertEqual((len(result['endpoints']), result['renderer_calls']), (1, 1))

    def test_inactive_stale_record_does_not_enable_acceleration(self):
        for count in (-1, 0, 1, 15, 17):
            with self.subTest(count=count):
                result = self.execute({'threads': count, 'held': 8, 'script_pc': SCRIPT_PC})
                self.assertEqual((len(result['endpoints']), result['vm_calls']), (1, max(0, count)))

    def test_skip_tail_pcs_do_not_accelerate(self):
        for pc in (0x8016b939, 0x8016b93c, 0x8016b93e):
            with self.subTest(pc=pc): self.assertEqual(len(self.execute({'held': 8, 'script_pc': pc})['endpoints']), 1)

    def test_thread_count_is_reread_after_callee(self):
        self.assertEqual(self.execute({'threads': 16, 'change_threads': (3, 3)})['vm_calls'], 3)
        self.assertEqual(self.execute({'threads': 3, 'change_threads': (3, 16)})['vm_calls'], 16)

    def test_second_pass_cannot_repeat_if_helpers_change_count_to_zero(self):
        result = self.execute({'held': 8, 'helper_threads': [0, 0]})
        self.assertEqual((len(result['endpoints']), result['vm_calls'], result['renderer_calls']), (2, 16, 1))

    def test_original_direct_callback_cancellation(self):
        result = self.execute({'held': 0x90f})
        self.assertEqual(result['calls'], [(0x80104fb8, (0x80170c00, 64)), (0x80069758, (15, 0))])
        self.assertEqual((result['vm_calls'], len(result['endpoints']), result['renderer_calls']), (0, 0, 0))


if __name__ == '__main__': unittest.main()
