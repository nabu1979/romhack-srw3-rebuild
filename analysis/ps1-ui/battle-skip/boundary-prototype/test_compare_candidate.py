# SPDX-License-Identifier: MIT
import copy,json,unittest,os
from pathlib import Path
from compare_candidate import check_candidate
P=Path(os.environ.get('SRW3_BOUNDARY_PRIVATE',str(Path(__file__).resolve().parents[1]/'private')))
class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all((P/n/'events.jsonl').is_file()for n in ('original-observe-01','candidate-consumers-02')):raise unittest.SkipTest('Private original/candidate replays unavailable; set SRW3_BOUNDARY_PRIVATE to run evidence tests')
        cls.original=[json.loads(l)for l in(P/'original-observe-01/events.jsonl').read_text().splitlines()]
        cls.candidate=[json.loads(l)for l in(P/'candidate-consumers-02/events.jsonl').read_text().splitlines()]
    def reject(self,edit):
        c=copy.deepcopy(self.candidate);edit(c)
        with self.assertRaises((ValueError,KeyError)):check_candidate(c,self.original)
    def test_actual(self):self.assertTrue(check_candidate(self.candidate,self.original)['normal_return'])
    def test_wrong_stop(self):self.reject(lambda c:c[-1].update(stop_fetch=0x80011ef0))
    def test_pending_poststore(self):self.reject(lambda c:c[-1].update(pending_after={'x':1}))
    def test_wrong_callee(self):self.reject(lambda c:next(e for e in c if e['kind']=='adapter_call').update(target=0x800957a8))
    def test_wrong_counter_dispatch(self):self.reject(lambda c:next(e for e in c if e['kind']=='adapter_return'and e['name']=='side-end').update(value=0x5001))
    def test_raw_hp_early_mutation(self):self.reject(lambda c:next(e for e in c if e['kind']=='adapter_return')['state'].update(raw_hp0=564))
    def test_callee_saved_corruption(self):self.reject(lambda c:next(e for e in c if e['kind']=='adapter_return')['gpr'].update(sp=0))
    def test_wrong_host_ram_target(self):self.reject(lambda c:next(e for e in c if e['kind']=='host_vm_argument_write').update(address=0x8019ad4c))
    def test_wrong_rng(self):self.reject(lambda c:next(e for e in c if e['kind']=='rng_return').update(value=1))
    def test_hiding_terminal_difference(self):self.reject(lambda c:c[-1]['state'].update(event_continuation=0))
    def test_restoration_corruption(self):self.reject(lambda c:next(e for e in c if e['kind']=='adapter_finished')['gpr'].update(ra=0))
if __name__=='__main__':unittest.main()
