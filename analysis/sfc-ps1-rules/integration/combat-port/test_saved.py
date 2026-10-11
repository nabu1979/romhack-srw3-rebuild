# SPDX-License-Identifier: MIT
import copy, unittest
from verify_saved import load, verify
class SavedTests(unittest.TestCase):
    def check_bad(self,mutate):
        data=copy.deepcopy(load());mutate(data)
        with self.assertRaises(ValueError):verify(data)
    def test_baseline(self):self.assertEqual(verify(load())['cpu_cases'],42)
    def test_core(self):self.check_bad(lambda d:d['observed']['cores'][0].__setitem__('core',649))
    def test_tail(self):self.check_bad(lambda d:d['observed']['tail_returns'].__setitem__(0,649))
    def test_frame(self):self.check_bad(lambda d:d['observed']['cores'][0].__setitem__('frame_unchanged',False))
    def test_register(self):self.check_bad(lambda d:d['observed']['cores'][0].__setitem__('preserved_register_changes',['s7']))
    def test_double_commit(self):self.check_bad(lambda d:d['observed']['flow'].__setitem__('raw_after_commit',200))
    def test_identity(self):self.check_bad(lambda d:d['observed'].__setitem__('identity_checks',84))
    def test_natural_scope(self):self.check_bad(lambda d:d['manifest'].__setitem__('original_builders_executed',True))
if __name__=='__main__':unittest.main()
