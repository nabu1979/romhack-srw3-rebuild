# SPDX-License-Identifier: MIT
import unittest
from mips_model import Machine


class DelayTests(unittest.TestCase):
    def test_load_one_instruction_delay(self):
        # lw v0,0(a0); addu v1,v0,zero; addu a1,v0,zero
        m = Machine({0: 0x8c820000, 4: 0x00401821, 8: 0x00402821}, 0)
        m.r[4] = 0x100
        m.put(0x100, 99)
        for _ in range(3): m.step()
        self.assertEqual((m.r[3], m.r[5]), (2, 99))
        self.assertEqual(m.load_hazards, [(4, 2)])

    def test_branch_delay_slot_executes(self):
        # beq zero,zero,+2; addiu v0,zero,7; skipped; addiu v1,v0,1
        m = Machine({0: 0x10000002, 4: 0x24020007, 12: 0x24430001}, 0)
        for _ in range(3): m.step()
        self.assertEqual(m.executed, [0, 4, 12])
        self.assertEqual(m.r[3], 8)

    def test_jal_and_jr_delays(self):
        m = Machine({0: 0x0c000004, 4: 0x24040005, 16: 0x03e00008, 20: 0x24850003}, 0)
        for _ in range(4): m.step()
        self.assertEqual((m.pc, m.r[31], m.r[5]), (8, 8, 8))

    def test_next_write_overrides_delayed_load(self):
        m = Machine({0: 0x8c820000, 4: 0x24020007}, 0)
        m.r[4] = 0x100
        m.put(0x100, 99)
        m.step(); m.step()
        self.assertEqual(m.r[2], 7)

    def test_load_in_taken_branch_slot(self):
        m = Machine({0: 0x10000002, 4: 0x8c820000, 12: 0x00401821, 16: 0x00402821}, 0)
        m.r[4] = 0x100
        m.put(0x100, 99)
        for _ in range(4): m.step()
        self.assertEqual((m.r[3], m.r[5]), (2, 99))
        self.assertEqual(m.load_hazards, [(12, 2)])


if __name__ == '__main__': unittest.main()
