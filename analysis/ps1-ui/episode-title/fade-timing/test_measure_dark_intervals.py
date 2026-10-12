#!/usr/bin/env python3
import contextlib,hashlib,io,json,tempfile,unittest
from pathlib import Path
import numpy as np
from measure_dark_intervals import rgb,analyze

class TestDarkIntervals(unittest.TestCase):
 def fixture(self,d):
  state=dict(cd_pending=0,cd_state=2,vm_opcode=0,vm_argument=0,pad_held=0,signals=0,map=1)
  frames=[]
  for i,word in enumerate([0,1,3,0,31]):
   f=100+i*2;stem=d/f'continuous-{f:05d}';raw=np.array([word]*4,dtype='<u2').tobytes();stem.with_suffix('.pixels').write_bytes(raw)
   stem.with_suffix('.json').write_text(json.dumps(dict(width=2,height=2,bpp=0,frame=f,audio_before={'sample_frame':i*1323},state=state)))
   frames.append(dict(vsync=f,sample_frame=i*1323,host_ns=i*30000000,sha256=hashlib.sha256(raw).hexdigest()))
  (d/'frame-audio-timeline.json').write_text(json.dumps(frames));(d/'av-validation.json').write_text(json.dumps(dict(sample_end_exclusive=5*1323,sha256='synthetic')))
 def test_rgb555_white_and_red(self):
  with tempfile.TemporaryDirectory()as td:
   p=Path(td)/'frame';p.with_suffix('.json').write_text(json.dumps(dict(width=2,height=1,bpp=0)));p.with_suffix('.pixels').write_bytes(np.array([0x7fff,31],dtype='<u2').tobytes());a,m=rgb(p)
   self.assertEqual(a.tolist(),[[[255,255,255],[255,0,0]]])
 def test_bad_pixel_length_rejected(self):
  with tempfile.TemporaryDirectory()as td:
   p=Path(td)/'frame';p.with_suffix('.json').write_text(json.dumps(dict(width=2,height=1,bpp=0)));p.with_suffix('.pixels').write_bytes(b'\0\0')
   with self.assertRaisesRegex(ValueError,'byte count'):rgb(p)
 def test_strict_and_near_black_distinct(self):
  with tempfile.TemporaryDirectory()as td:
   d=Path(td);self.fixture(d)
   with contextlib.redirect_stdout(io.StringIO()):analyze(d,d/'out')
   s=json.loads((d/'out/dark-intervals.json').read_text())['thresholds'];self.assertEqual(len(s['strict_black']['runs']),2)
   self.assertEqual(s['strict_black']['runs'][0]['duration_seconds'],.03);self.assertEqual(s['near_black_8']['runs'][0]['duration_seconds'],.06)
 def test_hash_mismatch_rejected(self):
  with tempfile.TemporaryDirectory()as td:
   d=Path(td);self.fixture(d);(d/'continuous-00100.pixels').write_bytes(b'\xff'*8)
   with self.assertRaisesRegex(ValueError,'SHA256'):analyze(d,d/'out')
 def test_vsync_gap_rejected(self):
  with tempfile.TemporaryDirectory()as td:
   d=Path(td);self.fixture(d);p=d/'frame-audio-timeline.json';t=json.loads(p.read_text());t.pop(2);p.write_text(json.dumps(t))
   with self.assertRaisesRegex(ValueError,'every-two'):analyze(d,d/'out')
if __name__=='__main__':unittest.main()
