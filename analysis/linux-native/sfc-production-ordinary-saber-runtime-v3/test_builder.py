#!/usr/bin/env python3
# Private authored recipe regression; no new license grant.
import importlib.util,tempfile,unittest
from pathlib import Path
P=Path(__file__).with_name('build_o2.py');s=importlib.util.spec_from_file_location('ordinary_saber_builder',P);b=importlib.util.module_from_spec(s);exec(compile(P.read_bytes(),str(P),'exec'),b.__dict__)
class Recipe(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.context=b.read_context()
 def test_exact_replacement_and_link(self):
  commands,rows,link=b.make_plan(self.context,Path('/tmp/sfc-production-ordinary-saber-native-o2-v3-test-only'))
  self.assertEqual((len(commands),len(rows)),(17,472));self.assertEqual(sum(x['action']=='reuse' for x in rows),455)
  for row in self.context[2]:self.assertNotIn(row['object'],link)
  self.assertEqual(len({x['source'] for x in rows}),472)
  self.assertEqual(sum('sfc-profile-session-production/profile_session.cpp' in x['source'] for x in rows),1)
  self.assertFalse(any('sfc-normal-attack-token' in x['source'] or 'sfc-profile-session-v2' in x['source'] for x in rows))
  for command in commands:
   self.assertIn('-O2',command);self.assertIn('-ffp-contract=off',command)
   self.assertTrue(any(x.endswith('/public/sfc-growth-input') for x in command))
 def test_documented_output_prefix(self):
  self.assertEqual(b.OUTPUT_PREFIX,'sfc-production-ordinary-saber-native-o2-v3')
  b.validate_output(Path('/tmp')/(b.OUTPUT_PREFIX+'-recipe-only-uncreated'))
  for old in ('sfc-production-ordinary-saber-native-o2-v1','sfc-production-ordinary-saber-native-o2-v2','sfc-production-ordinary-saber-native-o2-v30'):
   with self.assertRaises(ValueError):b.validate_output(Path('/tmp')/(old+'-recipe-only-uncreated'))
  with tempfile.TemporaryDirectory(prefix=b.OUTPUT_PREFIX+'-') as directory:
   with self.assertRaises(ValueError):b.validate_output(Path(directory))
  self.assertIn('/tmp/'+b.OUTPUT_PREFIX,Path(__file__).with_name('README.md').read_text())
 def test_no_test_entropy(self):
  for define in ('-DSRW_SFC_CARD_RUNTIME_TEST','-DSRW_SFC_OTHER_TEST=1'):
   with self.assertRaises(ValueError):b.clean(['c++',define])
 def test_input_changes_reject(self):
  with tempfile.TemporaryDirectory(prefix='srw-recipe-') as name:
   p=Path(name)/'synthetic-input';p.write_text('original');pin={str(p):b.sha(p)};b.verify_protected(pin);p.write_text('changed')
   with self.assertRaises(ValueError):b.verify_protected(pin)
if __name__=='__main__':unittest.main()
