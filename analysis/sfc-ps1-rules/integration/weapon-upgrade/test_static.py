# SPDX-License-Identifier: MIT
from copy import deepcopy
import json
import unittest
import verify_static as v

class StaticSavedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=json.loads((v.ROOT/'consumers/evidence.json').read_text())
        cls.r=json.loads((v.ROOT/'routes/evidence.json').read_text())
        cls.rev=json.loads((v.ROOT/'review/validation.json').read_text())
    def reject(self,c=None,r=None,rev=None):
        with self.assertRaises(ValueError):v.validate(c or self.c,r or self.r,rev or self.rev)
    def test_saved_evidence_and_seals(self):self.assertEqual(v.run()['static_saved_consistency'],'passed')
    def test_no_cpu_or_complete_claim(self):
        result=v.run();self.assertFalse(result['game_cpu_executed_by_this_validator']);self.assertFalse(result['complete_weapon_removal_proved'])
    def test_wrong_source(self):
        c=deepcopy(self.c);c['source_sha256']='0'*64;self.reject(c=c)
    def test_cost_stride_negative_control(self):
        r=deepcopy(self.r);r['cost_rule']['stride_bytes']=20;self.reject(r=r)
    def test_damage_cap_confusion(self):
        c=deepcopy(self.c);c['power']['mutator_saturation']=65000;self.reject(c=c)
    def test_raw_effective_offset_confusion(self):
        c=deepcopy(self.c);c['stage_storage']['effective_robot']='row+7+slot//2';self.reject(c=c)
    def test_machine_purchase_accidentally_disabled(self):
        r=deepcopy(self.r);r['handlers'][4]['target']='0x800a9adc';self.reject(r=r)
    def test_indexed_vs_unique_confusion(self):
        c=deepcopy(self.c);c['fixed_weapon_normal_stage_survey']['unique_records']=1331;self.reject(c=c)
    def test_branch_value_not_normal_commit_return(self):
        r=deepcopy(self.r);r['non_purchase_exit']['commit_normal_return']='0x5003';self.reject(r=r)
    def test_review_mismatch(self):
        rev=deepcopy(self.rev);rev['evidence_regeneration']['routes']='unverified';self.reject(rev=rev)
    def test_integer_schema_rejects_float(self):
        c=deepcopy(self.c);c['power']['mutator_saturation']=65535.0;self.reject(c=c)

if __name__=='__main__':unittest.main()
