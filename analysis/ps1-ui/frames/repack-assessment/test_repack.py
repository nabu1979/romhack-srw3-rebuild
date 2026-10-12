# SPDX-License-Identifier: MIT
"""Synthetic tests only; no game assets are embedded."""
import struct
import tempfile
import unittest
from pathlib import Path
import assess_repack as m
import inspect_references as refs


class RepackTests(unittest.TestCase):
    def test_signed_boundary(self):
        self.assertEqual(m.signed_address_parts(0x80037fa0),(0x8003,0x7fa0))
        self.assertEqual(m.signed_address_parts(0x80038144),(0x8004,0x8144))
        self.assertEqual((0x8004<<16)+(0x8144-65536),0x80038144)
        self.assertEqual((0x8003<<16)+(0x8144-65536),0x80028144)
        self.assertNotEqual((0x8003<<16)+(0x8144-65536),0x80038144)
        self.assertEqual((0x8003<<16)|0x8144,0x80038144)

    def test_signed_parts_all_low16(self):
        for low in range(65536):
            address=0x80030000+low
            hi,lo=m.signed_address_parts(address)
            self.assertEqual(((hi<<16)+(lo if lo<32768 else lo-65536))&0xffffffff,address)

    def test_align(self):
        self.assertEqual([m.align4(x) for x in range(8)],[0,4,4,4,4,8,8,8])

    def test_no_implicit_extra_space(self):
        plan=m.pack_pool(bytes(20),0x1000,b'ABCDE',bytes(4),[bytes(5)])
        self.assertEqual(plan['required_bytes'],21)
        self.assertEqual(plan['remaining_bytes'],-1)
        self.assertNotIn('pool',plan)

    def test_font_tail_and_alignment(self):
        old=bytes(range(48));font=b'fontdata';record=b'sc01ab'
        plan=m.pack_pool(old,0x1000,b'bk01abcdxy',font,[record])
        self.assertEqual(plan['font_slot'],0x100c)
        self.assertEqual(plan['font_start'],0x1010)
        self.assertEqual(plan['pool'][10:12],b'\0\0')
        self.assertEqual(struct.unpack_from('<I',plan['pool'],12)[0],0x1010)
        self.assertEqual(plan['pool'][16:24],font)
        self.assertEqual(plan['pool'][30:],old[30:])
        self.assertEqual(len(plan['pool']),len(old))

    def test_exact_record_dedup(self):
        plan=m.pack_pool(bytes(64),0x1000,b'bk01',b'FONT',[b'sc01A',b'sc01B',b'sc01A'])
        self.assertEqual(plan['unique_record_count'],2)
        self.assertEqual(plan['targets'][0],plan['targets'][2])
        self.assertNotEqual(plan['targets'][0],plan['targets'][1])
        self.assertEqual(plan['remaining_bytes'],42)

    def test_keep_original_variant_cost(self):
        old=bytes(64);args=(old,0x1000,b'bk01',b'FONT')
        one=m.pack_pool(*args,[b'sc01F'])
        two=m.pack_pool(*args,[b'sc01F',b'sc01original'])
        self.assertEqual(one['remaining_bytes']-two['remaining_bytes'],len(b'sc01original'))

    def test_reference_pair_and_clobber(self):
        data=struct.pack('<II',0x3c038003,0x8c637fa0)
        hit=refs.pair_scan(data,{0x80037fa0},64)
        self.assertEqual(len(hit),1)
        self.assertEqual(hit[0]['target'],'0x80037fa0')
        clobbered=struct.pack('<III',0x3c038003,0x24030001,0x8c637fa0)
        self.assertEqual(refs.pair_scan(clobbered,{0x80037fa0},64),[])

    def test_reference_window(self):
        data=struct.pack('<'+'I'*15,0x3c038003,*([0]*13),0x8c637fa0)
        self.assertEqual(refs.pair_scan(data,{0x80037fa0},12),[])
        self.assertEqual(len(refs.pair_scan(data,{0x80037fa0},64)),1)

    def test_reject_bounds_and_identity(self):
        with self.assertRaises(ValueError):m.read(bytes(4),m.DELTA-1,1)
        with self.assertRaises(ValueError):m.read(bytes(4),m.DELTA,5)
        with self.assertRaises(ValueError):m.read(bytes(4),m.DELTA,-1)
        with self.assertRaises(ValueError):m.assess(b'',b'',None,None)
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'data';path.write_bytes(b'synthetic')
            with self.assertRaises(ValueError):m.load_module(path,'0'*64,'bad')
            with self.assertRaises(FileExistsError):m.write_fresh(path,b'new')
            self.assertEqual(path.read_bytes(),b'synthetic')


if __name__=='__main__':unittest.main()
