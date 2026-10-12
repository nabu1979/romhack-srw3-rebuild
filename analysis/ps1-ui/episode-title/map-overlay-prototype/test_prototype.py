# SPDX-License-Identifier: MIT
import copy, json, tempfile, unittest
from pathlib import Path
from analyze_prototype import HERE, analyze, event_checks, pair_checks, need, sha
from run_prototype import fresh

class PureSafetyTests(unittest.TestCase):
 def test_require_survives_optimization(self):
  with self.assertRaises(ValueError):need(False,'closed')
 def test_empty_events_rejected(self):
  with self.assertRaises(ValueError):event_checks([],'candidate')
 def test_hash_known(self):
  self.assertEqual(sha(b''),'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855')
 def test_fresh_refuses_existing(self):
  with tempfile.TemporaryDirectory()as d:
   with self.assertRaises(ValueError):fresh(Path(d),[])
 def test_fresh_refuses_input_parent(self):
  with tempfile.TemporaryDirectory()as d:
   p=Path(d)/'input';p.write_text('keep')
   with self.assertRaises(ValueError):fresh(Path(d),[p])
   self.assertEqual(p.read_text(),'keep')

class RecordedPairTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.base=HERE.parent/'private/baseline-01';cls.candidate=HERE.parent/'private/candidate-01'
  if not(cls.base/'run.json').exists()or not(cls.candidate/'run.json').exists():raise unittest.SkipTest('Requires private first-episode pair; no emulator launches')
  cls.a=[json.loads(x)for x in(cls.base/'events.jsonl').read_text().splitlines()]
  cls.b=[json.loads(x)for x in(cls.candidate/'events.jsonl').read_text().splitlines()]
 def reject(self,mutator):
  b=copy.deepcopy(self.b);mutator(b)
  with self.assertRaises(ValueError):pair_checks(self.a,b)
 def test_full_recorded_pair(self):
  r=analyze(self.base,self.candidate);self.assertTrue(all(r['checks'].values()))
 def test_nonzero_voice_rejected(self):
  self.reject(lambda e:next(x for x in e if x['kind']=='sound_enqueue').update(command=0x0d017001))
 def test_changed_placement_rejected(self):
  self.reject(lambda e:next(x for x in e if x['kind']=='generated_placement'and'gpr'in x).update(slot=250))
 def test_bad_commit_rejected(self):
  self.reject(lambda e:next(x for x in e if'actual'in x).update(actual=0))
 def test_background_overlay_rejected(self):
  def m(es):next(e for e in es if e['kind']=='title_voice_handler')['state']['overlay_enable0']=1
  self.reject(m)
 def test_map_off_rejected(self):
  def m(es):next(e for e in es if e['kind']=='title_voice_handler')['state']['map_flags']&=~1
  self.reject(m)
 def test_signal_endpoint_rejected(self):
  self.reject(lambda e:next(x for x in e if x['kind']=='signal_set'and x['signal_argument']==0).update(signal_argument=31))
 def test_wrong_loop_rejected(self):
  def m(es):next(e for e in es if e['kind']=='first_map_loop_setup')['state']['vm_argument']=0x80010d11
  self.reject(m)
 def test_extra_frame_rejected(self):
  self.reject(lambda e:e[-1].update(frame=e[-1]['frame']+1))
 def test_controller_mismatch_rejected(self):
  self.reject(lambda e:next(x for x in e if x['kind']=='controller').update(down=False))
 def test_event_continuation_rejected(self):
  def m(es):next(e for e in es if e['kind']=='selected_vm_fetch'and e['fetch_pc']==0x8001710f and e['state']['vm_stack'].get('0')==0x80010ccd)['state']['vm_stack']['0']=0x80010c8c
  self.reject(m)
if __name__=='__main__':unittest.main()
