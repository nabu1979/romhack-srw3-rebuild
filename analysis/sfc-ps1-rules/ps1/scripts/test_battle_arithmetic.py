# SPDX-License-Identifier: MIT
import unittest
from battle_arithmetic import *
class ArithmeticModels(unittest.TestCase):
 def test_signed_division(self):self.assertEqual(truncdiv(-199,100),-1)
 def test_sequential_damage_rounding(self):
  self.assertEqual(base_damage_core(1001,70,123,127,80,456,119,100,90),298)
 def test_min_damage(self):self.assertEqual(base_damage_core(100,100,100,100,100,999,100,100,100),10)
 def test_cap(self):self.assertEqual(base_damage_core(65000,100,255,150,120,0,100,100,100),65000)
 def test_half_before_clamp(self):self.assertEqual(base_damage_core(21,100,100,100,100,0,100,100,100,half=True),10)
 def test_adaptation_zero(self):self.assertEqual(adaptation_factor(4,0),0)
 def test_adaptation_average(self):self.assertEqual(adaptation_factor(4,3),100)
 def test_flash_over_sure_hit(self):self.assertEqual(hit_core(200,40,120,150,200,40,100,150,0,sure_hit=True,def_flash=True),0)
 def test_sure_hit_after_halves(self):self.assertEqual(hit_core(200,40,120,150,200,40,100,150,-100,sure_hit=True,half=True,disrupted=True),100)
 def test_hit_limits(self):self.assertEqual(hit_core(100,40,120,150,100,40,100,150,-5),95)
if __name__=='__main__':unittest.main()
