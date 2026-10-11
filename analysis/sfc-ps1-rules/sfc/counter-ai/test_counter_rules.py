import unittest,json
from pathlib import Path
from counter_rules import choose
class CounterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e=json.loads(Path(__file__).with_name('bsnes_results.json').read_text());cls.c={c['name']:c for c in cls.e['cases']}
    def test_independent_bsnes_results(self):
        self.assertEqual(self.e['case_count'],34);self.assertEqual(self.e['passed'],34)
        for c in self.e['cases']:self.assertEqual(c['actual_bsnes'],list(choose(**c['input']).values()))
    def test_armor_strict_threshold(self):
        self.assertEqual(self.c['armor40_intuition200']['actual_bsnes'][0]&0x300,0x200)
        self.assertEqual(self.c['armor41_intuition200']['actual_bsnes'][0]&0x300,0x100)
        self.assertEqual(self.c['armor41_intuition204']['actual_bsnes'][0]&0x300,0x100)
        self.assertEqual(self.c['armor41_intuition205']['actual_bsnes'][0]&0x300,0x200)
    def test_odd_damage_ceil_guard_floor_output(self):
        self.assertEqual(self.c['damage201_hp101']['actual_bsnes'][:3],[0x2c0,201,49])
        self.assertEqual(self.c['damage201_hp102']['actual_bsnes'][:3],[0x1c0,100,99])
    def test_focus_and_reaction_no_direct_input(self):
        values=[self.c[f'focusflag{s}_reaction{r}']['actual_bsnes'] for s in (0,1024) for r in (0,255)]
        self.assertTrue(all(v==values[0] for v in values));self.assertEqual(values[0][0]&0x300,0x100)
    def test_original_slice_unchanged(self):self.assertTrue(all(s['unchanged'] and s['source_sha256']==s['fixture_sha256'] for s in self.e['spans'].values()))
if __name__=='__main__':unittest.main(verbosity=2)
