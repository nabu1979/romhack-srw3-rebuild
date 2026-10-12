# SPDX-License-Identifier: MIT
import unittest
from audit_callback import source, inspect, compare, ROOT


class CallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (ROOT / 'private/inputs/ps1-extracted/boot.exe').is_file():
            raise unittest.SkipTest('Private original-instruction comparison is unavailable; public contract tests run separately')
        cls.original, cls.native, cls.labels = source()

    def damaged_word(self, pc, word):
        import struct
        result = bytearray(self.native)
        struct.pack_into('<I', result, pc - 0x800e97ac, word)
        return bytes(result)

    def test_all_synthetic_cases(self):
        result = inspect()
        self.assertEqual(result['case_count'], 132)
        self.assertEqual(result['failures'], [])
        self.assertEqual(result['passed_count'], result['case_count'])

    def test_lost_s2_restore_rejected(self):
        bad = self.damaged_word(self.labels['epilogue'] + 12, 0)
        with self.assertRaisesRegex(ValueError, 'restored'):
            compare(dict(held=8), self.original, bad, self.labels)

    def test_signal_guard_removed_rejected(self):
        # Replace (signal | iteration/count mismatch) with mismatch alone.
        bad = self.damaged_word(self.labels['update_end'] + 20, 0x01401021)
        with self.assertRaisesRegex(ValueError, 'differs'):
            compare(dict(held=8, signals=[7, 0]), self.original, bad, self.labels)

    def test_skip_pc_guard_removed_rejected(self):
        import struct
        pc = self.labels['post'] - 8
        old = struct.unpack_from('<I', self.native, pc - 0x800e97ac)[0]
        # Preserve target displacement but compare zero with zero.
        bad = self.damaged_word(pc, 0x10000000 | (old & 65535))
        with self.assertRaisesRegex(ValueError, 'differs'):
            compare(dict(held=8, script_pc=0x8016b939), self.original, bad, self.labels)

    def test_pressed_skip_guard_removed_rejected(self):
        pc = self.labels['update_end'] + 36
        bad = self.damaged_word(pc, 0x31080000)  # andi t0,t0,0
        with self.assertRaisesRegex(ValueError, 'differs'):
            compare(dict(held=8, pressed=0x800), self.original, bad, self.labels)

    def test_inactive_stale_thread_guard_removed_rejected(self):
        # xori t2,s2,16 loses the observed active-thread-count operand.
        bad = self.damaged_word(self.labels['update_end'] + 16, 0x3a4a0010)
        with self.assertRaisesRegex(ValueError, 'differs'):
            compare(dict(threads=1, held=8), self.original, bad, self.labels)

    def test_extra_iteration_latch_removed_rejected(self):
        bad = self.damaged_word(self.labels['post'] - 4, 0)
        with self.assertRaises(ValueError):
            compare(dict(held=8), self.original, bad, self.labels)


if __name__ == '__main__': unittest.main()
