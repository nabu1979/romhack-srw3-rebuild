#!/usr/bin/env python3
"""Source-only additive preparation tests. No derived game source is written."""
import importlib.util
from pathlib import Path
import unittest
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('card_recipe',HERE/'prepare_card_seams.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
class Prepare(unittest.TestCase):
 def setUp(self):self.path=p.ROOT/'private/sfc-gundam-rifle-prepared003/SLPS_025.30_full_122.c';self.raw=self.path.read_bytes()
 def test_exact_additive_roundtrip(self):
  result,report=p.transform(self.raw);self.assertTrue(report['exact_reverse']);self.assertEqual(result.decode().replace(p.DECL,'',1).replace(p.PRE,'').replace(p.POST,''),self.raw.decode());self.assertEqual(self.path.read_bytes(),self.raw)
 def test_changed_input_rejected(self):
  with self.assertRaises(ValueError):p.transform(self.raw+b'\n')
 def test_double_patch_rejected(self):
  result,_=p.transform(self.raw)
  with self.assertRaises(ValueError):p.transform(result)
if __name__=='__main__':unittest.main()
