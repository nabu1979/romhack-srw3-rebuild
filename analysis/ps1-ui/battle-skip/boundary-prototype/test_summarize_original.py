# SPDX-License-Identifier: MIT
"""Negative validator tests using private replay, never re-running the game."""
import copy
import os
import json
from pathlib import Path
import unittest
from summarize_original import rand,validate_events
P=Path(os.environ.get('SRW3_BOUNDARY_PRIVATE',str(Path(__file__).resolve().parents[1]/'private')))/'original-observe-01/events.jsonl'
class OriginalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not P.is_file():raise unittest.SkipTest('Private original replay unavailable; set SRW3_BOUNDARY_PRIVATE to run evidence tests')
        cls.events=[json.loads(l)for l in P.read_text().splitlines()]
    def reject(self,edit):
        es=copy.deepcopy(self.events);edit(es)
        with self.assertRaises((ValueError,KeyError)):validate_events(es)
    def test_actual_trace(self):self.assertEqual(validate_events(self.events)['stop_frame'],2379)
    def test_empty_rejected(self):
        with self.assertRaises(ValueError):validate_events([])
    def test_sequence_gap(self):self.reject(lambda es:es[3].update(seq=99))
    def test_wrong_stop(self):self.reject(lambda es:es[-1].update(stop_fetch=0x80011ef0))
    def test_pending_store(self):self.reject(lambda es:es[-1].update(pending_after={'pc':{}}))
    def test_forged_point_count(self):self.reject(lambda es:es[-1]['point_counts'].update(producer_entry=1))
    def test_bad_rng_return(self):self.reject(lambda es:next(e for e in es if e['kind']=='rng_return').update(value=0))
    def test_rng_not_at_return(self):self.reject(lambda es:next(e for e in es if e['kind']=='rng_return').update(pc=0xbfc06320))
    def test_srand_chain_break(self):self.reject(lambda es:next(e for e in es if e['kind']=='srand_entry').update(seed_before=0))
    def test_script_rng_wrong_stage(self):self.reject(lambda es:next(e for e in es if e['kind']=='rng_entry'and e['frame']==216)['state'].update(script_parameter=0x8001845f))
    def test_unconsumed_result(self):self.reject(lambda es:es[-1]['state']['result0'].update(d4=336))
    def test_early_raw_hp(self):self.reject(lambda es:next(e for e in es if e['kind']=='vm_fetch'and e['fetch_pc']==0x80018460)['state'].update(raw_hp0=564))
    def test_rng_model_zero_and_wrap(self):
        self.assertEqual(rand(0),(0x3039,0));self.assertEqual(rand(0xffffffff),(0xbe39e1cc,15929))
if __name__=='__main__':unittest.main()
