# SPDX-License-Identifier: MIT
import unittest
from counter_rules import *
class CounterRulesTests(unittest.TestCase):
 def test_rate_thresholds(self):
  self.assertEqual([choose_ps1(a,70,100) for a in (64,65,75,76)],[EVADE,DEFEND,DEFEND,DEFEND])
 def test_percent_threshold(self):
  self.assertEqual([choose_ps1(65,d,100) for d in (70,71)],[DEFEND,EVADE])
 def test_fraction_threshold(self):
  self.assertEqual([choose_ps1(65,d,101) for d in (71,72)],[DEFEND,EVADE])
 def test_hp_equal(self):
  self.assertEqual([choose_ps1(100,100,h) for h in (99,100,101)],[EVADE,EVADE,DEFEND])
 def test_zero_hp(self):self.assertEqual(choose_ps1(100,10,0),EVADE)
 def test_half_before_cap(self):
  self.assertEqual((hit_tail(130),hit_tail(130,True)),(100,65))
 def test_second_rate_boundary(self):self.assertEqual(hit_tail(152,True),76)
 def test_odd_half(self):self.assertEqual(hit_tail(99,True),49)
 def test_sure_hit_last(self):self.assertEqual(hit_tail(99,True,True,True),100)
 def test_two_halves(self):self.assertEqual(hit_tail(151,True,True),37)
 def test_negative_floor(self):self.assertEqual(hit_tail(-1,True),0)
 def test_damage_flags(self):
  self.assertEqual([normal_defense_damage(201,f) for f in (0,0x10,0x20,0x30)],[201,201,100,201])
 def test_sfc_hp_ceil_difference(self):
  self.assertEqual(sfc_choice(201,101,41,200),EVADE)
  self.assertEqual(sfc_choice(201,102,41,200),DEFEND)
 def test_sfc_raw_threshold(self):
  self.assertEqual([sfc_choice(10,100,a,200) for a in (40,41)],[EVADE,DEFEND])
 def test_domain_reject(self):
  with self.assertRaises(ValueError):choose_ps1(256,100,200)
if __name__=='__main__':unittest.main()
