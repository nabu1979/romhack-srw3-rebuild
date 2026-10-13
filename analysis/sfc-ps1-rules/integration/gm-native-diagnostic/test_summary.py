# SPDX-License-Identifier: MIT
import importlib.util,unittest
from pathlib import Path
p=Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('summary',p/'summarize_diagnostic.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def e(label,enemy,gm):return {'label':label,'display':{'8015A428':{'hp':enemy},'8015D948':{'hp':gm}},'frame':1,'slice':'mock'}
class SummaryTests(unittest.TestCase):
 def test_two_valid_pairs(self):
  t,errors,n=m.analyze_display([e('display_hp_store_before',800,900),e('display_hp_store_after',800,575),e('display_hp_store_before',800,575),e('display_hp_store_after',443,575)])
  self.assertFalse(errors);self.assertEqual(n,0);self.assertTrue(all(x['continuous']for x in t.values()))
 def test_shared_successor_is_observation(self):
  t,errors,n=m.analyze_display([e('display_hp_store_after',800,900)])
  self.assertFalse(errors);self.assertEqual(n,1);self.assertFalse(any(x['continuous']for x in t.values()))
 def test_unpaired_changed_hp_rejected(self):
  t,errors,n=m.analyze_display([e('display_hp_store_after',800,575)])
  self.assertIn('unpaired_successor_hp_changed:gm',errors)
 def test_missing_post_rejected(self):
  t,errors,n=m.analyze_display([e('display_hp_store_before',800,900)])
  self.assertIn('missing_display_post',errors)
 def test_discontinuous_before_rejected(self):
  t,errors,n=m.analyze_display([e('display_hp_store_before',799,900),e('display_hp_store_after',443,900)])
  self.assertIn('display_before_discontinuous:enemy',errors)
 def test_increasing_step_rejected(self):
  t,errors,n=m.analyze_display([e('display_hp_store_before',800,900),e('display_hp_store_after',801,900)])
  self.assertFalse(t['enemy']['continuous'])
if __name__=='__main__':unittest.main()
