# SPDX-License-Identifier: MIT
import copy,unittest
from analyze_preview import check_definitions
from check_runtime import check_events,rows
from preview_contract import ROOT
class Definitions(unittest.TestCase):
 def setUp(self):
  self.a=bytearray(65*14)
  for i,w in [(13,16),(22,80),(24,112)]:self.a[i*14+6:i*14+8]=bytes([w,24])
  self.b=bytearray(self.a)
  for i in [13,22,24]:self.b[i*14+6:i*14+8]=bytes(2)
 def test_exact_six(self):self.assertEqual(check_definitions(self.a,self.b),([13,22,24],[188,189,314,315,342,343]))
 def test_missing_dimension(self):
  self.b[188]=16
  with self.assertRaises(ValueError):check_definitions(self.a,self.b)
 def test_japanese_change(self):
  self.b[14+6]=1
  with self.assertRaises(ValueError):check_definitions(self.a,self.b)
 def test_nonzero_replacement(self):
  self.b[188]=1
  with self.assertRaises(ValueError):check_definitions(self.a,self.b)
 def test_extra_english_field(self):
  self.b[13*14+4]=1
  with self.assertRaises(ValueError):check_definitions(self.a,self.b)
 def test_truncated(self):
  with self.assertRaises(ValueError):check_definitions(self.a,self.b[:-1])
class RuntimeGuard(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.reference=rows(ROOT/'episode-title/native-map-overlay/private/native-01')
 def setUp(self):
  # Guard fixture, not a claimed observation: the frozen baseline with expected write-count metadata.
  self.events=copy.deepcopy(self.reference)
  self.events[-1]['injected_write_bytes']=6
 def test_known_valid_runtime_contract(self):check_events(self.events,self.reference)
 def test_wrong_write_count(self):
  self.events[-1]['injected_write_bytes']=5
  with self.assertRaises(ValueError):check_events(self.events,self.reference)
 def test_missing_hold_step(self):
  x=next(x for x in self.events if x['kind']=='title_hold_decrement');x['after']=99
  with self.assertRaises(ValueError):check_events(self.events,self.reference)
 def test_wrong_placement_value(self):
  x=next(x for x in self.events if x['kind']=='placement_committed');x['actual']^=1
  with self.assertRaises(ValueError):check_events(self.events,self.reference)
 def test_voice_enqueued(self):
  x=next(x for x in self.events if x['kind']=='sound_enqueue');x['command']=0x0d017001
  with self.assertRaises(ValueError):check_events(self.events,self.reference)
if __name__=='__main__':unittest.main()
