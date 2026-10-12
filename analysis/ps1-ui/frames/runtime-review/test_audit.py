# SPDX-License-Identifier: MIT
"""Synthetic offline tests; no proprietary byte arrays or game execution."""
import struct
import unittest
from audit_runtime import (require, parse_primitives, primitive_comparison,
                           load_atlas, load_map, border_reference, border_mismatch,
                           compare_regions, canonical_events, close_check,
                           verify_text_pixels)


class AuditTests(unittest.TestCase):
    def test_explicit_checks_survive_optimization(self):
        with self.assertRaises(ValueError):
            require(False,'expected')

    def test_invalid_primitives(self):
        for data in [b'1', struct.pack('<4I',0,0,0,0),
                     struct.pack('<4I',0,0,0,65)+bytes(65),
                     struct.pack('<4I',0,0,0,4)+bytes(3)]:
            with self.assertRaises(ValueError):
                parse_primitives(data)

    def test_primitive_roundtrip(self):
        payload = b'abcd'
        self.assertEqual(parse_primitives(struct.pack('<4I',1,2,3,4)+payload),[(1,2,3,payload)])

    def test_primitive_timing(self):
        with self.assertRaises(ValueError):
            primitive_comparison([(1,2,3,b'abcd')],[(2,2,3,b'abcd')])

    def test_primitive_unapproved_caller(self):
        with self.assertRaises(ValueError):
            primitive_comparison([(1,2,3,bytes(12))],[(1,2,3,bytes(8)+bytes([1])+bytes(3))])

    def test_map_shape(self):
        with self.assertRaises(ValueError):
            load_map(bytes(656))

    def test_atlas_shape(self):
        for data in [b'',bytes(17252),struct.pack('>HH',17,512)+bytes(16992)]:
            with self.assertRaises(ValueError):
                load_atlas(data)

    def synthetic(self, opaque):
        atlas=bytearray(17252)
        struct.pack_into('>HH',atlas,0,176,512)
        struct.pack_into('>H',atlas,6,1234)
        if opaque:
            atlas[868:]=bytes([0x11])*16384
        tilemap=bytearray(656)
        tilemap[4:8]=(20).to_bytes(4,'big')
        tilemap[10:12]=bytes([40,8])
        return border_reference(atlas,tilemap)

    def test_opaque_border_geometry(self):
        expected, transparent=self.synthetic(True)
        self.assertEqual((len(expected),transparent),(5888,0))
        self.assertEqual(border_mismatch(struct.pack('<H',1234)*74240,expected,8),0)

    def test_transparent_border(self):
        expected,transparent=self.synthetic(False)
        self.assertEqual((len(expected),transparent),(0,5888))

    def test_pixels_outside_active_rejected(self):
        layers={'0':{'active':False},'1':{'active':False}}
        with self.assertRaises(ValueError):
            compare_regions(bytes(148480),bytes([1])+bytes(148479),layers)

    def test_event_discontinuity(self):
        with self.assertRaises(ValueError):
            canonical_events([{'seq':2,'kind':'controller'}])

    def test_close_tail_rejected(self):
        active={'layers':{'0':{'active':True},'1':{'active':True}}}
        inactive={'layers':{'0':{'active':False},'1':{'active':False}}}
        events=[{'frame':1,'kind':'state_change','state':active},
                {'frame':2,'kind':'both_closed','state':inactive},
                {'frame':121,'kind':'complete','closed':2,'state':inactive}]
        with self.assertRaises(ValueError):
            close_check(events)

    def test_text_pixel_erasure_rejected(self):
        palette=bytearray(16384); struct.pack_into('<H',palette,0x1262,1234)
        pixels=bytearray(148480); struct.pack_into('<H',pixels,(16*320+56)*2,1234)
        layers={'0':{'active':False},'1':{'active':True}}
        self.assertEqual(verify_text_pixels(pixels,pixels,palette,layers),1)
        with self.assertRaisesRegex(ValueError,'text pixel'):
            verify_text_pixels(pixels,bytes(148480),palette,layers)

    def test_text_pixel_insertion_rejected(self):
        palette=bytearray(16384); struct.pack_into('<H',palette,0x1262,1234)
        pixels=bytearray(148480); struct.pack_into('<H',pixels,(16*320+56)*2,1234)
        layers={'0':{'active':False},'1':{'active':True}}
        with self.assertRaisesRegex(ValueError,'text pixel'):
            verify_text_pixels(bytes(148480),pixels,palette,layers)


if __name__=='__main__':
    unittest.main()
