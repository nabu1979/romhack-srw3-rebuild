# SPDX-License-Identifier: MIT
import copy,unittest
from verify_saved import load,validate
class SavedBoundary(unittest.TestCase):
    def setUp(self):self.data=load()
    def test_genuine(self):self.assertEqual(validate(self.data)['cross_cpu_rows'],77)
    def rejected(self,edit):
        d=copy.deepcopy(self.data);edit(d)
        with self.assertRaises((ValueError,KeyError,TypeError)):validate(d)
    def test_reject_source_revision(self):self.rejected(lambda d:d['sfc'].__setitem__('source_sha256','0'*64))
    def test_reject_missing_original_row(self):self.rejected(lambda d:d['sfc']['cases'].pop())
    def test_reject_critical_draw(self):self.rejected(lambda d:d['sfc']['cases'][0]['critical_model'].__setitem__('rng_draws',0))
    def test_reject_final_damage(self):self.rejected(lambda d:d['sfc']['cases'][0]['actual_bsnes'].__setitem__(0,10))
    def test_reject_candidate_result(self):self.rejected(lambda d:d['ps1']['sfc_cases'][0]['observed'].__setitem__('damage',7))
    def test_reject_published_cross_row(self):self.rejected(lambda d:d['ps1']['cross_cpu']['rows'][0].__setitem__('damage',7))
    def test_reject_live_stage(self):self.rejected(lambda d:d['live']['ps1_live_actors'][0]['weapon'].__setitem__('stage',0))
    def test_reject_automatic_ready_claim(self):self.rejected(lambda d:d['live'].__setitem__('live_sfc_adapter_ready',True))
    def test_reject_changed_comparison(self):self.rejected(lambda d:d['comparison']['cases'][0]['sfc_final'].__setitem__('damage_result',651))
    def test_reject_unconfigured_frontend(self):self.rejected(lambda d:d['sfc']['frontend_runtime'].__setitem__('configuration_readback_verified',False))
if __name__=='__main__':unittest.main()
