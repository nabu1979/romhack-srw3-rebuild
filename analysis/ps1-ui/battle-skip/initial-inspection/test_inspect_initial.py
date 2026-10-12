# SPDX-License-Identifier: MIT
import unittest
from inspect_initial import branch_target,group20_class,logical_mask,prompt_class


class LocalModelTests(unittest.TestCase):
    def test_native_to_game(self):
        self.assertEqual(logical_mask(1<<15),0x80)
        self.assertEqual(logical_mask(1<<13),0x20)
        self.assertEqual(logical_mask(1<<4),0x1000)
    def test_swap_is_involution(self):
        for x in range(65536):
            self.assertEqual(logical_mask(logical_mask(x)),x)
    def test_single_square_is_other(self):
        self.assertEqual(prompt_class(0x80),0x5006)
    def test_normal_circle_confirm(self):
        self.assertEqual(prompt_class(0x20),0x5002)
    def test_cross_cancel_class(self):
        self.assertEqual(prompt_class(0x40),0x5004)
    def test_circle_has_existing_priority(self):
        self.assertEqual(prompt_class(0xa0),0x5002)
    def test_no_input(self):
        self.assertIsNone(prompt_class(0))
    def test_square_does_not_match_up_down_group(self):
        self.assertEqual(group20_class(0x80),0x5007)
    def test_up_down_priority(self):
        self.assertEqual(group20_class(0x1000),0x5003)
        self.assertEqual(group20_class(0x4000),0x5005)
        self.assertEqual(group20_class(0x5000),0x5003)
    def test_relative_signed_target(self):
        self.assertEqual(branch_target(lambda _:0xffa3,0x80011da8,0x5007),0x80011d52)
        self.assertEqual(branch_target(lambda _:0x4b,0x80011d56,0x5006),0x80011da7)


if __name__=='__main__':
    unittest.main()
