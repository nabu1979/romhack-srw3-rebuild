# SPDX-License-Identifier: MIT
import unittest
from compare_boundaries import build, compare

class Comparison(unittest.TestCase):
    def values(self, **kw):
        r=compare({'name':'test',**kw})
        return r['sfc_final']['damage_result'],r['ps1_outer']['stored_primary']
    def test_neutral_pair(self): self.assertEqual(self.values(core=650),(650,650))
    def test_defend_pair(self): self.assertEqual(self.values(core=650,defend=True),(325,325))
    def test_critical_distinct(self): self.assertEqual(self.values(core=650,critical=True),(1300,975))
    def test_heat_not_duplicate_sfc(self): self.assertEqual(self.values(core=650,heat=True,critical=True),(1300,1950))
    def test_odd_defend_order(self): self.assertEqual(self.values(core=651,defend=True,heat=True,critical=True),(650,976))
    def test_low_core_minima(self):
        self.assertEqual(self.values(core=0),(1,10))
        self.assertEqual(self.values(core=1,defend=True),(1,10))
    def test_critical_only_sfc_cap(self):
        self.assertEqual(self.values(core=10000),(10000,10000))
        self.assertEqual(self.values(core=10000,critical=True),(9999,15000))
    def test_hp_cap(self):
        self.assertEqual(self.values(core=650,hp=650),(650,650))
        self.assertEqual(self.values(core=650,hp=0),(0,0))
    def test_scope_and_count(self):
        d=build();self.assertEqual(d['case_count'],13)
        self.assertEqual(d['controls']['critical_selection'],'explicit booleans, not RNG or live flag translation')
    def test_reject_unsupported(self):
        with self.assertRaises(ValueError):compare(dict(name='x',core=650,soul=True))
        with self.assertRaises(ValueError):compare(dict(name='x',core=650,defend=1))

if __name__=='__main__':unittest.main()
