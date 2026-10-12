# SPDX-License-Identifier: MIT
"""Negative checks using only the final, public numeric result."""
import copy,json,unittest
from pathlib import Path
from verify_saved import verify_evidence
class SavedTests(unittest.TestCase):
 def setUp(self):self.r=json.loads((Path(__file__).resolve().parent/'results/runtime-validation.json').read_text())
 def rejected(self,change):
  change(self.r)
  with self.assertRaises(ValueError):verify_evidence(self.r)
 def test_valid(self):self.assertTrue(verify_evidence(self.r))
 def test_missing_comparison(self):self.rejected(lambda r:r['comparisons'].pop('held'))
 def test_false_comparison(self):self.rejected(lambda r:r['comparisons']['held'].__setitem__('passed',False))
 def test_empty_checks(self):self.rejected(lambda r:r['comparisons']['held'].__setitem__('checks',{}))
 def test_false_check(self):self.rejected(lambda r:r['checks'].__setitem__('hold_release_returns_one_update',False))
 def test_missing_run(self):self.rejected(lambda r:r['runs'].pop('candidate-natural'))
 def test_relabel(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('label','baseline-r1-held'))
 def test_wrong_mode(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('mode','baseline'))
 def test_no_acceleration(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('extra_updates',0))
 def test_double_renderer(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('renderer_calls',5495))
 def test_missing_signal(self):self.rejected(lambda r:r['runs']['candidate-r1-held']['signal_pairs'].pop())
 def test_progression_hash_drift(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('flow_sequence_sha256','0'*64))
 def test_body_missing(self):self.rejected(lambda r:r['body_display_evidence']['samples'].pop())
 def test_body_offscreen(self):self.rejected(lambda r:r['body_display_evidence']['samples'][0].__setitem__('rectangle',[32,230,224,63]))
 def test_body_transformed(self):self.rejected(lambda r:r['body_display_evidence']['samples'][0].__setitem__('flags',256))
 def test_short_post_observation(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('final_frame',2905))
 def test_original_changed(self):self.rejected(lambda r:r['runs']['candidate-r1-held'].__setitem__('inputs_unchanged',False))
if __name__=='__main__':unittest.main()
