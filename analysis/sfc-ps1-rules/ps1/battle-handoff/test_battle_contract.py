# SPDX-License-Identifier: MIT
import unittest
from battle_contract import enqueue, drain, raw_row, store_successor

class Contracts(unittest.TestCase):
    def test_installments(self):
        d,q,c=101,0,0;amounts=[]
        for _ in range(3):
            x=enqueue(d,q,c,3);amounts.append(x['transferred']);d,q,c=x['d4'],x['residual'],x['current']
        self.assertEqual(amounts,[33,34,34]);self.assertEqual((d,q,c),(0,101,255))
    def test_skip(self):
        self.assertTrue(enqueue(30,0,255,3)['skipped']);self.assertTrue(enqueue(30,0,3,3)['skipped'])
    def test_zero_quotient(self):
        x=enqueue(1,0,0,3);self.assertEqual((x['transferred'],x['d4'],x['current']),(0,1,1))
    def test_field_wrap(self):
        self.assertEqual(enqueue(3,65535,0,1)['residual'],2)
    def test_drain(self):
        self.assertEqual(drain(30,100),{'step':7,'residual':23,'hp':93})
        self.assertEqual(drain(3,2),{'step':1,'residual':2,'hp':1})
        self.assertEqual(drain(0,70),{'step':0,'residual':0,'hp':70})
    def test_raw_row_domain(self):
        self.assertEqual(raw_row(0x8019ac28,0x8019ac46)['index'],1)
        self.assertFalse(raw_row(0x8019ac28,0x8019ac28+116*30)['within_static_116_rows'])
        with self.assertRaises(ValueError):raw_row(0x8019ac28,0x8019ac29)
    def test_delay_slot_negative(self):
        self.assertEqual(store_successor(0x800d0ce0,0x0803433a),0x800d0ce8)
        self.assertNotEqual(store_successor(0x800d0ce0,0x0803433a),0x800d0ce4)
        self.assertIsNone(store_successor(0x80000004,0x10000010))
        self.assertEqual(store_successor(0x80064668,0),0x8006466c)
    def test_range_negative(self):
        for vals in [(-1,0,0,1),(1,65536,0,1),(1,0,256,1)]:
            with self.assertRaises(ValueError):enqueue(*vals)
        with self.assertRaises(ValueError):drain(-1,100)

if __name__=='__main__':unittest.main()
