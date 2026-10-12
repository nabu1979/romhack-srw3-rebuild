# SPDX-License-Identifier: MIT
import copy,json,struct,unittest
from pathlib import Path
from build_native import HERE,ROOT,patch_exe,need
from analyze_native import analyze,check_events,rows

class NativeStaticTests(unittest.TestCase):
 def fake(self):
  b=bytearray(1230848)
  for a,data in [(0x80010c77,bytes((0x81,0x12,0x96))),(0x800a5c08,struct.pack('<I',0x0c015504)),(0x800a5c0c,struct.pack('<I',0x00852025)),(0x800a5c14,struct.pack('<I',0x24026001))]:b[a-0x8000f800:a-0x8000f800+len(data)]=data
  return b
 def test_exact_eight_byte_delta(self):
  b=self.fake();n,sites=patch_exe(b);self.assertEqual(len(sites),8);self.assertEqual(len(n),len(b));self.assertEqual([i for i,(a,c)in enumerate(zip(b,n))if a!=c],sites)
 def test_wrong_background_rejected(self):
  b=self.fake();b[0x1477]=0
  with self.assertRaises(ValueError):patch_exe(b)
 def test_wrong_delay_slot_rejected(self):
  b=self.fake();b[0x800a5c0c-0x8000f800]=0
  with self.assertRaises(ValueError):patch_exe(b)
 def test_validation_survives_optimization(self):
  with self.assertRaises(ValueError):need(False,'closed')
 def test_read_only_observer(self):
  s=(HERE/'observe_native.lua').read_text()
  for x in ['writeU8','writeU16','writeU32','loadSaveState','createSaveState','loadExe','regs.pc=']:self.assertNotIn(x,s)

class NativeRecordedTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=HERE.parent/'private/native-01'
  if not(cls.d/'run.json').exists():raise unittest.SkipTest('Private native cold-boot evidence required; test never launches emulator')
  cls.es=rows(cls.d);cls.ref=rows(ROOT/'episode-title/map-overlay-prototype/private/candidate-01')
 def reject(self,mutate):
  e=copy.deepcopy(self.es);mutate(e)
  with self.assertRaises(ValueError):check_events(e,self.ref)
 def test_complete_native_evidence(self):self.assertEqual(analyze(self.d)['timeline']['hold_subsequent_decrements'],179)
 def test_wrong_hold_rejected(self):self.reject(lambda e:next(x for x in e if x['kind']=='title_hold_loaded').update(delay_operand=102))
 def test_wrong_countdown_rejected(self):self.reject(lambda e:next(x for x in e if x['kind']=='title_hold_decrement').update(after=0))
 def test_voice_command_rejected(self):self.reject(lambda e:next(x for x in e if x['kind']=='sound_enqueue').update(command=0x0d017001))
 def test_duplicate_placement_rejected(self):self.reject(lambda e:next(x for x in e if x['kind']=='generated_placement').update(slot=250))
 def test_wrong_commit_rejected(self):self.reject(lambda e:next(x for x in e if x['kind']=='placement_committed').update(actual=0))
 def test_hold_still_pressed_rejected(self):self.reject(lambda e:next(x for x in e if x['kind']=='post_setup_input_sample').update(pad_held=32))
 def test_second_vsync_rejected(self):self.reject(lambda e:e[-1].update(frame=e[-1]['frame']+1))
 def test_map_visibility_rejected(self):
  def m(e):next(x for x in e if x['kind']=='title_voice_handler')['state']['map_flags']&=~1
  self.reject(m)
if __name__=='__main__':unittest.main()
