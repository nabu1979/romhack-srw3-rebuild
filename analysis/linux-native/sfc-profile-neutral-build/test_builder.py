#!/usr/bin/env python3
import importlib.util,unittest
from pathlib import Path
p=Path(__file__).with_name('build_o2.py');s=importlib.util.spec_from_file_location('neutral_builder',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_command_preservation(self):
  old='-I'+str(m.PUBLIC/'sfc-profile-session')
  self.assertEqual(m.clean(['c++',old,'-DKEEP=1','-Ikeep','-g','-ffp-contract=off','-O0','-MD','-MF','old.d','-MT','old.o','-c','a.cpp','-o','a.o']),['c++','-DKEEP=1','-Ikeep','-g','-ffp-contract=off'])
 def test_split_include(self):
  self.assertEqual(m.clean(['c++','-I',str(m.PUBLIC/'sfc-card-owner-bridge'),'-I','keep']),['c++','-I','keep'])
 def test_real_read_only_plan(self):
  r=m.run(None)
  self.assertEqual((r['fresh_host_tus'],r['old_host_tus_removed'],r['compiled_when_run'],r['linked_when_run'],r['reused']),(31,21,39,480,441))
  self.assertFalse(r['output_written']);self.assertTrue(r['inputs_unchanged']);self.assertGreater(r['headers_verified'],100)
if __name__=='__main__':unittest.main()
