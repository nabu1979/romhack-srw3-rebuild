import copy,unittest
from analyze_clock import *
def fixture(host_scale=1,pcm_scale=1):
 rows=[]
 for i in range(1201):
  t=i*PERIOD/CLOCK
  rows.append(dict(vsync=9000+i,cycles=9000*PERIOD+i*PERIOD,host_before_ns=round((10+t*host_scale)*1e9),host_after_ns=round((10+t*host_scale)*1e9)+1000,screenshot_ns=0,enqueue_ns=0))
 marks=[]
 for r in rows[::60]:
  s=round((r['cycles']-rows[0]['cycles'])/CLOCK*RATE*pcm_scale/441)*441
  marks.append(dict(vsync=r['vsync'],cycles=r['cycles'],host_before_ns=r['host_before_ns'],host_after_ns=r['host_after_ns'],sample_frame=s,bytes=s*8))
 return rows,marks
class ClockTests(unittest.TestCase):
 def test_ideal_quantized_audio_passes(self):self.assertTrue(metrics(*fixture())['clock_gates_passed'])
 def test_host_slower_is_not_natural(self):self.assertFalse(metrics(*fixture(1.06,1))['gates']['guest_vs_wall_within_one_percent'])
 def test_audio_slow_is_not_sync(self):self.assertFalse(metrics(*fixture(1,0.94))['gates']['pcm_guest_drift_within_20ms_plus_brackets'])
 def test_both_slower_is_not_natural(self):self.assertFalse(metrics(*fixture(1.06,1.06))['gates']['guest_vs_wall_within_one_percent'])
 def test_missing_vsync_rejected(self):
  r,m=fixture();r.pop(500)
  with self.assertRaises(ValueError):metrics(r,m)
 def test_duplicate_vsync_rejected(self):
  r,m=fixture();r[100]['vsync']=r[99]['vsync']
  with self.assertRaises(ValueError):metrics(r,m)
 def test_reverse_host_rejected(self):
  r,m=fixture();r[100]['host_before_ns']=0
  with self.assertRaises(ValueError):metrics(r,m)
 def test_wrong_audio_alignment_rejected(self):
  r,m=fixture();m[0]['bytes']=1
  with self.assertRaises(ValueError):metrics(r,m)
 def test_guest_model_drift_rejected(self):
  r,m=fixture()
  for i in range(500,len(r)):r[i]['cycles']+=2147
  self.assertFalse(metrics(r,m)['gates']['fixed_guest_clock_within_one_scanline'])
 def test_underflow_never_proven_absent(self):self.assertFalse(metrics(*fixture())['sample_exact_event_sync_proven'])
if __name__=='__main__':unittest.main()
