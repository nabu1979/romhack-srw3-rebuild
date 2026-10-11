# SPDX-License-Identifier: MIT
import unittest
from policy_rules import *
class PolicyTests(unittest.TestCase):
 def test_packed_modes(self):
  for mode in range(4):self.assertEqual(unpack_policy((mode&1)<<31,mode>>1),mode)
 def test_other_packed_bits(self):
  for mode in range(4):self.assertEqual(unpack_policy(((mode&1)<<31)|0x7fffffff,(mode>>1)|0xfffffffe),mode)
 def test_mode0(self):self.assertEqual(ps1_primary(0,100,1000,1,1,99),WEAPON)
 def test_mode3(self):self.assertEqual(ps1_primary(3,0,0,65535,99,1,False),CHOICE)
 def test_mode1_damage_equal(self):
  self.assertEqual([ps1_primary(1,100,d,100,1,99) for d in (99,100,101)],[WEAPON,CHOICE,CHOICE])
 def test_mode1_zero_hit(self):self.assertEqual(ps1_primary(1,0,1000,100,1,99),WEAPON)
 def test_mode1_special_gate(self):self.assertEqual(ps1_primary(1,100,1000,100,1,99,False),WEAPON)
 def test_mode2_levels(self):
  self.assertEqual([ps1_primary(2,100,99,100,10,d) for d in (9,10,11)],[WEAPON,WEAPON,CHOICE])
 def test_mode2_level_even_zero_hit(self):self.assertEqual(ps1_primary(2,0,99,100,10,11,False),CHOICE)
 def test_mode2_lethal_even_level_not_lower(self):self.assertEqual(ps1_primary(2,100,100,100,11,10),CHOICE)
 def test_weapon_failure_fallback(self):self.assertEqual([ps1_after_weapon_failure(m) for m in (0,1,2)],[UNABLE,CHOICE,CHOICE])
 def test_sfc_halfhp(self):self.assertEqual([sfc_primary(2,99,100,m) for m in (100,199,200,1000)],[WEAPON,WEAPON,CHOICE,CHOICE])
 def test_sfc_mode1_no_hit_gate(self):self.assertEqual(sfc_primary(1,100,100,200),CHOICE)
 def test_domains(self):
  with self.assertRaises(ValueError):ps1_primary(4,100,1,1,1,1)
if __name__=='__main__':unittest.main()
