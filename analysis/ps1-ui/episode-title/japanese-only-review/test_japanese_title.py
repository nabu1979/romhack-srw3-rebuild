#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Small synthetic rejection tests; never launches a game or modifies evidence."""
import copy, unittest
import numpy as np
from audit_japanese_title import patch_gate,pixel_gate,hold_gate

class NegativeGuards(unittest.TestCase):
    def definitions(self):
        before=bytearray(65*14)
        for i,w in [(13,16),(22,80),(24,112)]:
            before[i*14+2]=2;before[i*14+6]=w;before[i*14+7]=24
        after=before.copy()
        for i in (13,22,24):after[i*14+6:i*14+8]=b'\0\0'
        return before,after
    def hold(self):
        x=[{'kind':'title_hold_loaded','delay_operand':180,'counter_value':179,'object':1,'frame':100},
           {'kind':'title_hold_load_committed','actual':179,'object':1}]
        x += [{'kind':'title_hold_decrement','ordinal':i,'before':180-i,'after':179-i,'object':1}for i in range(1,180)]
        x += [{'kind':'title_hold_complete','decrement_steps':179,'elapsed_vsyncs':180,'frame':280,'object':1}]
        return x
    def test_accept_exact_patch(self):self.assertEqual(len(patch_gate(*self.definitions())),6)
    def test_reject_extra_resource_byte(self):
        a,b=self.definitions();b[0]=1
        with self.assertRaises(ValueError):patch_gate(a,b)
    def test_reject_unremoved_width(self):
        a,b=self.definitions();b[13*14+6]=16
        with self.assertRaises(ValueError):patch_gate(a,b)
    def test_reject_wrong_sprite_palette(self):
        a,b=self.definitions();a[13*14+2]=b[13*14+2]=3
        with self.assertRaises(ValueError):patch_gate(a,b)
    def test_accept_upper_text_only(self):
        a=np.zeros((232,320),dtype=np.uint16);b=a.copy();b[8,300]=1
        self.assertEqual(pixel_gate(a,b)['different_pixels'],1)
    def test_reject_japanese_pixel_change(self):
        a=np.zeros((232,320),dtype=np.uint16);b=a.copy();b[145,208]=1
        with self.assertRaises(ValueError):pixel_gate(a,b)
    def test_reject_map_pixel_change(self):
        a=np.zeros((232,320),dtype=np.uint16);b=a.copy();b[80,20]=1
        with self.assertRaises(ValueError):pixel_gate(a,b)
    def test_accept_exact_hold(self):self.assertEqual(hold_gate(self.hold())['elapsed_vsyncs'],180)
    def test_reject_missing_decrement(self):
        x=self.hold();del x[33]
        with self.assertRaises(ValueError):hold_gate(x)
    def test_reject_changed_hold_duration(self):
        x=self.hold();x[-1]['frame']+=1
        with self.assertRaises(ValueError):hold_gate(x)
if __name__=='__main__':unittest.main(verbosity=2)
