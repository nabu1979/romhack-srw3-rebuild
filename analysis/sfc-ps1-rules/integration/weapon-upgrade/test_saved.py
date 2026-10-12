# SPDX-License-Identifier: MIT
from copy import deepcopy
import json,unittest
import verify_saved as v
class RuntimeSavedTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.e=json.loads((v.ROOT/'runtime-contracts/evidence.json').read_text());cls.m=json.loads((v.ROOT/'runtime-contracts/source-manifest.json').read_text());cls.a=json.loads((v.ROOT/'runtime-review/audit-evidence.json').read_text())
 def reject(self,e=None,m=None,a=None):
  with self.assertRaises(ValueError):v.validate_runtime(e or self.e,m or self.m,a or self.a)
 def test_saved_replay(self):self.assertEqual(v.run()['runtime']['bounded_runtime_cases'],8)
 def test_no_natural_completion_claim(self):self.assertFalse(v.run()['runtime']['natural_ui_or_complete_removal_proved'])
 def test_empty_source_ranges(self):
  m=deepcopy(self.m);m['source_ranges']=[];self.reject(m=m)
 def test_machine_payment_without_input_change(self):
  e=deepcopy(self.e);e['machine_input_observations']['before_commit_hp_stage']=0;self.reject(e=e)
 def test_original_underflow_not_silently_fixed(self):
  e=deepcopy(self.e);e['cases'][4]['money']=0;self.reject(e=e)
 def test_excluded_row_hash_mutation(self):
  e=deepcopy(self.e);e['cases'][1]['raw_after_sha256']='0'*64;self.reject(e=e)
 def test_exit_stack_not_popped(self):
  e=deepcopy(self.e);e['cases'][-1]['vm_depth']=1;self.reject(e=e)
 def test_candidate_replacement_changed(self):
  m=deepcopy(self.m);m['adapters'][0]['sha256']='0'*64;self.reject(m=m)
 def test_missing_boundary_guard_proof(self):
  a=deepcopy(self.a);a['boundary_guard_bytes_per_checkpoint']=0;self.reject(a=a)
 def test_retail_or_saved_input_claim(self):
  m=deepcopy(self.m);m['saved_inputs_loaded']=True;self.reject(m=m)
if __name__=='__main__':unittest.main()
