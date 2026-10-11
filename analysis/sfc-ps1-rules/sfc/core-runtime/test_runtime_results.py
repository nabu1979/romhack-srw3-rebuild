from pathlib import Path
import unittest,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import combat_core
class RuntimeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=json.loads(Path(__file__).with_name('bsnes_results.json').read_text())
    def test_counts_and_success(self):
        self.assertEqual(self.r['counts'],{'growth':18,'combat_core':18})
        self.assertEqual(self.r['passed'],36)
        self.assertTrue(all(c['actual_bsnes']==c['expected'] for c in self.r['cases']))
    def test_unmodified_original_routines(self):
        self.assertTrue(all(v['unchanged'] and v['source_sha256']==v['fixture_sha256'] for v in self.r['spans'].values()))
    def test_combat_model_consistency(self):
        for c in self.r['cases']:
            if c['kind']=='combat_core':
                v=combat_core(**c['input']);self.assertEqual(c['actual_bsnes'][:2],[v['damage_core'],v['hit_core']])
if __name__=='__main__':unittest.main(verbosity=2)
