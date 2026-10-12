# SPDX-License-Identifier: MIT
import copy,json,os,unittest
from pathlib import Path
from verify_square import validate_case,hashed
P=Path(os.environ.get('SRW3_SQUARE_PRIVATE',str(Path(__file__).resolve().parents[1]/'private')))
class StandaloneTests(unittest.TestCase):
    def test_empty_rejected(self):
        with self.assertRaises(ValueError):validate_case([],'circle')
    def test_hash_order_independent_for_keys(self):self.assertEqual(hashed({'a':1,'b':2}),hashed({'b':2,'a':1}))
    def test_hash_preserves_sequence_order(self):self.assertNotEqual(hashed([1,2]),hashed([2,1]))
class RuntimeEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all((P/(c+'-01')/'events.jsonl').is_file()for c in ('circle','square','preheld','chord')):raise unittest.SkipTest('Set SRW3_SQUARE_PRIVATE to the four private runtime cases')
        cls.es={c:[json.loads(l)for l in(P/(c+'-01')/'events.jsonl').read_text().splitlines()]for c in ('circle','square','preheld','chord')}
    def reject(self,case,edit):
        es=copy.deepcopy(self.es[case]);edit(es)
        with self.assertRaises((ValueError,KeyError)):validate_case(es,case)
    def test_four_actual_cases(self):
        for c,es in self.es.items():self.assertEqual(validate_case(es,c)['case'],c)
    def test_sequence_gap(self):self.reject('square',lambda es:es[3].update(seq=100))
    def test_wrong_input_mask(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='input_local_write').update(after=0x20))
    def test_synthetic_prior_input(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='input_local_write')['context'].update(synthetic=0x20))
    def test_wrong_context(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='input_local_write')['context'].update(menu=10))
    def test_wrong_join(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='vm_return'and e['state']['script_parameter']==0x80011dfc).update(value=0))
    def test_double_consumption(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='input_case_complete').update(consumed=2))
    def test_bad_rng(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='rng_return').update(value=0))
    def test_circle_adapter_writes(self):self.reject('circle',lambda es:next(e for e in es if e['kind']=='input_case_complete').update(host_register_writes=1))
    def test_preheld_armed(self):self.reject('preheld',lambda es:next(e for e in es if e['kind']=='prompt_admission_sample').update(armed=True))
    def test_chord_missing_direction(self):self.reject('chord',lambda es:next(e for e in es if e['kind']=='prompt_admission_sample'and e['frame']==30)['context']['raw'].update({'1':128,'2':128}))
    def test_prompt_coverage_gap(self):self.reject('preheld',lambda es:next(e for e in es if e['kind']=='prompt_admission_sample'and e['frame']==40).update(frame=39))
    def test_missing_release(self):self.reject('square',lambda es:next(e for e in es if e['kind']=='controller'and e['frame']==32).update(down=True))
    def test_pending_store(self):self.reject('square',lambda es:es[-1].update(pending_after={'pc':1}))
if __name__=='__main__':unittest.main()
