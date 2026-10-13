import unittest
from audit_video import summarize

class AuditTests(unittest.TestCase):
    def source(self):
        return {'streams':[{'codec_type':'video','r_frame_rate':'100/1'}, {'codec_type':'audio','sample_rate':'44100'}]}
    def frames(self, *pts):
        return [{'best_effort_timestamp_time':str(t)} for t in pts]
    def test_irregular(self):
        r=summarize(self.source(), self.frames(0,.03,.07,.1), 'example', 1)
        self.assertEqual(r['interval_ms_histogram'], {'30.0':2,'40.0':1})
        self.assertEqual(r['video']['r_frame_rate'],'100/1')
        self.assertNotIn('game_fps',r)
    def test_regular(self):
        r=summarize(self.source(), self.frames(0,1/60,2/60,3/60), 'example',1)
        self.assertEqual(r['interval_ms_histogram'], {'16.667':3})
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): summarize(self.source(),self.frames(0,0), '',0)
    def test_reverse_rejected(self):
        with self.assertRaises(ValueError): summarize(self.source(),self.frames(1,0), '',0)
    def test_short_rejected(self):
        with self.assertRaises(ValueError): summarize(self.source(),self.frames(0), '',0)
    def test_audio_required(self):
        with self.assertRaises(ValueError): summarize({'streams':[{'codec_type':'video'}]},self.frames(0,1), '',0)

if __name__=='__main__': unittest.main()
