#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import importlib.util,unittest
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('action_builder',HERE/'build_o2.py');b=importlib.util.module_from_spec(spec);exec(compile((HERE/'build_o2.py').read_bytes(),str(HERE/'build_o2.py'),'exec'),b.__dict__)
class RecipeTests(unittest.TestCase):
 def test_no_test_flags(self):
  for flag in ('-DSRW_SFC_TITLE_PROBE_TEST','-DSRW_SFC_CARD_RUNTIME_TEST','-DSRW_SFC_ACTION_RUNTIME_TEST'):
   with self.assertRaises(ValueError):b.clean(['c++',flag])
  self.assertEqual(b.clean(['c++','-O0','-c','old.cpp','-o','old.o','-I'+str(b.PUBLIC/'sfc-profile-neutral-runtime')]),['c++'])
 def test_source_contract(self):
  report=b.module(HERE/'verify_sources.py','action_verifier').verify();self.assertEqual(report['unchanged_reject_exports'],14);self.assertTrue(report['card_dispatch_exact_reverse']);self.assertTrue(report['borrowed_lifetime']);self.assertFalse(report['native_ready'])
 def test_link_closure(self):
  context=b.read_context();commands,rows,link=b.make_plan(context,b.ROOT/'private/never-created-action-test')
  self.assertEqual(len(commands),3);self.assertEqual(len(rows),459);self.assertEqual(sum(row['action']=='reuse' for row in rows),456)
  for row in context[2]:self.assertNotIn(row['object'],link)
  self.assertEqual(sum('sfc-normal-attack-token-v3/action_token.cpp' in row['source'] for row in rows),1)
  for cmd in commands:self.assertIn('-O2',cmd);self.assertIn('-std=c++17',cmd)
if __name__=='__main__':unittest.main()
