# SPDX-License-Identifier: MIT
import dataclasses
import struct
import unittest
from cache_contract import *

class ContractTests(unittest.TestCase):
    def test_heap_base_size_joint_change(self):
        x=reservation()
        self.assertEqual(x['heap_reserved_base'],0x8015D9B4)
        self.assertEqual(x['heap_reserved_size_argument'],0x9A650)
        self.assertEqual(x['unchanged_upper_argument_endpoint'],0x801F8004)

    def test_final_add_four_alone_does_not_reserve(self):
        base,size=heap_args(0x8015D970)
        self.assertNotEqual(base+64+size,base+size)

    def test_payload_has_three_independent_pairs(self):
        spans=[Guard(index=i).pointer_span() for i in range(179,182)]
        self.assertEqual(spans,[(ARENA+36,ARENA+44),(ARENA+44,ARENA+52),(ARENA+52,ARENA+60)])

    def test_each_guard_failure_falls_back(self):
        cases={'valid_mask':0,'epoch':0,'current_epoch':2,'mode':0x2011,'index':178,
               'table':0,'source_lba':1,'source_size':1,'scoped':False,'nested':True,
               'payload_matches':False,'startup_confirmed':False}
        for field,value in cases.items():
            g=dataclasses.replace(Guard(),**{field:value})
            self.assertFalse(g.hit(),field)
            with self.assertRaises(ValueError):g.pointer_span()
        self.assertFalse(Guard(index=182).hit())
        self.assertFalse(Guard(mode=0x8011).hit())
        self.assertFalse(Guard(mode=18).hit())
        self.assertFalse(Guard(valid_mask=3).hit())

    def test_parse_valid_synthetic_pair(self):
        self.assertEqual(parse_pair(struct.pack('<II',2000,2036),179,10000),(3432,40))

    def test_pair_invalid_bounds(self):
        for raw,idx,n in [(struct.pack('<II',40,30),179,10000),
                          (struct.pack('<II',2000,2036),179,3440),
                          (b'\0'*7,179,10000),(b'\0'*8,182,10000)]:
            with self.assertRaises(ValueError):parse_pair(raw,idx,n)

    def test_restore_after_one_instruction(self):
        x=Lease();self.assertTrue(x.expose(Guard(),'async'))
        self.assertEqual(x.table,BIAS);x.restore();self.assertEqual(x.table,0xffffffff)
        x.restore();self.assertEqual(x.table,0xffffffff)

    def test_interrupt_and_foreign_reader_restore(self):
        x=Lease();x.expose(Guard(),'async')
        self.assertEqual(x.other_reader_or_interrupt(),0xffffffff)
        self.assertIsNone(x.owner)

    def test_nested_lease_is_refused(self):
        x=Lease();x.expose(Guard(),'async')
        with self.assertRaises(ValueError):x.expose(Guard(),'sync')
        x.restore()

    def test_fallback_does_not_touch_table(self):
        x=Lease();self.assertFalse(x.expose(Guard(index=189),'sync'))
        self.assertEqual(x.table,0xffffffff);self.assertIsNone(x.saved)

if __name__=='__main__':unittest.main()
