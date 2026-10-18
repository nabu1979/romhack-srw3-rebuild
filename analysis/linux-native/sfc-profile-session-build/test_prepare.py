#!/usr/bin/env python3
# Private prototype additions; no new license grant.
import importlib.util,unittest
from pathlib import Path
p=Path(__file__).with_name('build_o2.py');spec=importlib.util.spec_from_file_location('build',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Prepare(unittest.TestCase):
 def test_exact_roundtrip(self):
  d=(m.BASE/'main.cpp').read_bytes();new=m.main_source(d);self.assertEqual(new.count(b'srw_sfc_profile_test_bootstrap();'),1);self.assertEqual(new.count(b'srw_sfc_rifle_reset();'),2)
 def test_changed_source_refused(self):
  with self.assertRaises(ValueError):m.main_source((m.BASE/'main.cpp').read_bytes()+b'\n')
 def test_clean(self):self.assertEqual(m.clean(['c++','-O0','-MD','-MF','a','-MT','b','-c','src','-o','out','-DTEST']),['c++','-DTEST'])
if __name__=='__main__':unittest.main()
