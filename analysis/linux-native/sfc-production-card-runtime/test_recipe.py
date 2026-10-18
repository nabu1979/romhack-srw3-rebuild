#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import importlib.util,unittest
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('card_builder',HERE/'build_o2.py');b=importlib.util.module_from_spec(spec);exec(compile((HERE/'build_o2.py').read_bytes(),str(HERE/'build_o2.py'),'exec'),b.__dict__)
class RecipeTests(unittest.TestCase):
 def test_retained_card_seams(self):
  raw=(b.BASE/'SLPS_025.30_full_122.c').read_bytes();stripped,report=b.transform_shard(raw)
  self.assertTrue(report['exact_reverse']);self.assertEqual(raw.count(b'(void)srw_sfc_card_before(cpu);'),2);self.assertEqual(raw.count(b'(void)srw_sfc_card_after(cpu);'),2)
  for bad in (stripped,raw+b'\n',raw.replace(b'srw_sfc_card_before(cpu);',b'srw_sfc_card_after(cpu);',1)):
   with self.assertRaises(ValueError):b.transform_shard(bad)
 def test_no_test_flags(self):
  for flag in ('-DSRW_SFC_TITLE_PROBE_TEST','-DSRW_SFC_CARD_RUNTIME_TEST'):
   with self.assertRaises(ValueError):b.clean(['c++',flag])
  self.assertEqual(b.clean(['c++','-O0','-c','old.cpp','-o','old.o','-I'+str(b.PUBLIC/'sfc-profile-neutral-runtime')]),['c++'])
 def test_reject_exports_and_empty_cache(self):
  report=b.module(HERE/'verify_sources.py','card_verifier').verify();self.assertEqual(report['unchanged_reject_exports'],14);self.assertEqual(report['native_ranges'],8);self.assertEqual(len(report['fresh_host_sources']),9);self.assertTrue(report['card_seam_exact_reverse']);self.assertFalse(report['native_ready'])
if __name__=='__main__':unittest.main()
