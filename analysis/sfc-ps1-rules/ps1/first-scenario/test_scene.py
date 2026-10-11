# SPDX-License-Identifier: MIT
import unittest
from inspect_scene import placements, fixed_walk
from inspect_map_header import prefix12

class SceneTests(unittest.TestCase):
    def test_existing_placement_masks_flags(self):
        b=bytes([0xca,1,2,0x98,152,0,6,20,181,0,255,255,0])
        rows,end,_=placements(b,0,4,len(b))
        self.assertEqual(end,12)
        self.assertEqual([(r['x'],r['y'],r['pilot_key'],r['mode_bits']) for r in rows],[(2,24,152,128),(6,20,181,0)])

    def test_either_sentinel_terminates(self):
        for pair in [(255,0),(0,255)]:
            rows,end,_=placements(bytes([0xca,1,*pair]),0,4,4)
            self.assertEqual((rows,end),([],4))

    def test_creation_stride_and_signed_relative(self):
        row=bytes([4,5,7,16,9,0,0,0xfe,0xff,0,0,0])
        b=bytes([0xca,2,17])+row+bytes([255,255])
        rows,end,_=placements(b,0,12,len(b))
        self.assertEqual((end,rows[0]['pilot_key'],rows[0]['level_argument'],rows[0]['robot_id']),(17,7,8,9))
        self.assertEqual(rows[0]['relative_aux_target'],'0x8')

    def test_missing_sentinel_rejected(self):
        with self.assertRaises(ValueError):placements(bytes([0xca,1,0,0,0,0]),0,4,6)

    def test_prefix_mismatch_rejected(self):
        with self.assertRaises(ValueError):fixed_walk(bytes([0,1]),0,[(1,None,0,0)])

class HeaderTests(unittest.TestCase):
    def test_literal_prefix(self):
        out,used=prefix12(bytes([255])+bytes(range(8))+bytes([240])+bytes(range(8,12)))
        self.assertEqual((out,used),(bytes(range(12)),14))

    def test_short_overlap(self):
        # Synthetic literals followed by overlapping short references.
        b=bytes([0xf1,10,11,12,13,255,0x87,14,253,15,16])
        out,_=prefix12(b)
        self.assertEqual(out,bytes([10,11,12,13,13,13,13,14,13,13,15,16]))

    def test_long_and_extended_overlap(self):
        out,used=prefix12(bytes([0xa8,65,255,249,255,248,7]))
        self.assertEqual((out,used),(b'A'*12,7))

    def test_bad_reference_and_truncation(self):
        for b in [b'',bytes([0,255]),bytes([0x40,255,248,0]),bytes([255,1])]:
            with self.subTest(b=b),self.assertRaises(ValueError):prefix12(b)

if __name__=='__main__':unittest.main()
