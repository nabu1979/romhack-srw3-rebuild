import unittest,json
from pathlib import Path
from hit_rules import rng_step,resolve

class HitRulesTests(unittest.TestCase):
    def test_rng_taps_and_writeback(self):
        words=[i*997&65535 for i in range(64)]
        for p in range(0,128,2):
            raw,nextp,out=rng_step(words,p)
            self.assertEqual(raw,words[((p-110)&126)//2]^words[((p-48)&126)//2])
            self.assertEqual(nextp,(p+2)&126)
            self.assertEqual(out[p//2],raw)
            self.assertEqual([out[i] for i in range(64) if i!=p//2],[words[i] for i in range(64) if i!=p//2])
    def test_strict_comparator(self):
        self.assertFalse(resolve(49,49));self.assertTrue(resolve(49,50))
        for raw in (0,1,99,100,101,65535):
            self.assertFalse(resolve(raw,0));self.assertTrue(resolve(raw,100));self.assertTrue(resolve(raw,255))
        self.assertFalse(resolve(65535,35));self.assertTrue(resolve(65535,36))
    def test_invalid_state_rejected(self):
        with self.assertRaises(ValueError):rng_step([0]*64,1)
        with self.assertRaises(ValueError):rng_step([0]*63,0)
        with self.assertRaises(ValueError):resolve(65536,50)
        with self.assertRaises(ValueError):resolve(0,256)
    def test_saved_independent_bsnes_results(self):
        result=json.loads(Path(__file__).with_name('bsnes_results.json').read_text())
        self.assertEqual(result['case_count'],240);self.assertEqual(result['passed'],240)
        self.assertTrue(all(c['actual_bsnes']==c['expected'] for c in result['cases']))
        self.assertTrue(all(s['unchanged'] for s in result['spans'].values()))
if __name__=='__main__':unittest.main(verbosity=2)
