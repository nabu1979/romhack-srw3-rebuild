#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import unittest,propose_build as p
class Tests(unittest.TestCase):
 def test_exact_reverse_and_closure(self):
  text=(p.BASE/'main.cpp').read_bytes();next=p.transform_main(text)
  self.assertNotEqual(next,text);self.assertNotIn(b'srw_sfc_profile_test_bootstrap',next)
  self.assertEqual(next.count(b'srw_sfc_production_prepare_and_start();'),1)
  self.assertEqual(next.count(b'srw_sfc_production_before_guest_reset();'),1)
  self.assertEqual(next.count(b'srw_sfc_rifle_reset();'),1)
  self.assertLess(next.index(b'srw_sfc_production_prepare_and_start();'),next.index(b'session_reboot:'))
  self.assertLess(next.index(b'session_reboot:'),next.index(b'srw_sfc_production_before_guest_reset();'))
  self.assertLess(next.index(b'srw_sfc_production_before_guest_reset();'),next.index(b'    psx_cycles_reset_for_boot();'))
 def test_refuse_altered_or_duplicate_anchor(self):
  text=(p.BASE/'main.cpp').read_bytes()
  for bad in (text.replace(b'session_reboot:',b'session_reboot_altered:'),text+b'extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;\n',p.transform_main(text)):
   with self.assertRaises(ValueError):p.transform_main(bad)
if __name__=='__main__':unittest.main()
