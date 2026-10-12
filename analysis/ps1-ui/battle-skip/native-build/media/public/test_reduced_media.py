# SPDX-License-Identifier: MIT
"""Reuse frozen synthetic media tests against the separate reduced builder."""
import sys
import types
import unittest
from unittest.mock import patch
import build_reduced_media as b

sys.dont_write_bytecode=True
sys.modules['build_media']=b
source=b.pinned_bytes(b.MEDIA/'public/test_media.py',b.FROZEN_PRIOR['public/test_media.py'])
old=types.ModuleType('frozen_media_tests');old.__file__=str(b.MEDIA/'public/test_media.py')
exec(compile(source,old.__file__,'exec'),old.__dict__)


class ReducedTests(unittest.TestCase):
    def test_exact_full_candidate_difference_domain(self):
        self.assertEqual(b.FULL_TO_REDUCED_DIFF,{232457})
        self.assertTrue(b.FULL_TO_REDUCED_DIFF <= set(range(*[b.NEW_EXTENTS['WRAP.EXE'][0],b.NEW_EXTENTS['WRAP.EXE'][0]+3])))

    def test_reduced_public_summary_discloses_limit(self):
        report=dict(loader_guard_mode='reduced',runtime_non_hook_body_corruption_detection=False,
            actual_full_to_reduced_changed_lbas=[232457],full_guard_candidate_preserved=True)
        self.assertEqual(b.summary(report),report)

    def test_reduced_generator_full_default_and_mode_contract(self):
        new=b.sources()['native_loader']
        oldsource=b.pinned_bytes(b.ROOT/'battle-skip/native-build/loader/public/loader.py',
            '67984cff2599ceb204202075b3cf2c979509873301028ca95fe719c6fab325b5')
        prior=types.ModuleType('prior_loader');exec(compile(oldsource,'prior_loader.py','exec'),prior.__dict__)
        target=new.exe(b'\0'*4096,0x80010000,0x80010000)
        contract=new.make_contract(target,b.sha(target),b'\0'*4096,[(0x80010100+4*i,i+1)for i in range(11)],new.AUX)
        full=new.generate(contract,target_name='SLPS_025.30;1')
        self.assertEqual(full['exe'],prior.generate(contract,target_name='SLPS_025.30;1')['exe'])
        reduced=new.generate(contract,target_name='SLPS_025.30;1',guard_mode='reduced')
        self.assertFalse(reduced['runtime_body_crc'])
        self.assertEqual(set(reduced['stages']),{'header','aux'})
        self.assertEqual(reduced['frame'],80)
        self.assertEqual(len(reduced['exe']),6144)
        self.assertIn(reduced['code_data_bytes']-full['code_data_bytes'],(44,48))
        self.assertEqual(reduced['contract'],full['contract'])
        self.assertEqual(reduced['exe'][:2048],full['exe'][:2048])
        self.assertEqual(reduced['exe'][4096:],full['exe'][4096:])
        with self.assertRaises(ValueError):new.generate(contract,guard_mode='unknown')

    def test_reduced_preimage_failure_targets_stop(self):
        new=b.sources()['native_loader']
        target=new.exe(b'\0'*4096,0x80010000,0x80010000)
        contract=new.make_contract(target,b.sha(target),b'\0'*4096,[(0x80010100+4*i,i+1)for i in range(11)],new.AUX)
        g=new.generate(contract,target_name='SLPS_025.30;1',guard_mode='reduced')
        for begin,end in [('target_preimage_loop','target_preimage_verified'),('preimage_loop','preimage_verified')]:
            rows=[r for r in g['rows']if g['labels'][begin]<=r['pc']<g['labels'][end]]
            mismatch=[r for r in rows if r['word']>>26==5 and (r['word']>>21)&31==new.R['t1'] and (r['word']>>16)&31==new.R['t2']]
            self.assertEqual(len(mismatch),1)
            r=mismatch[0];imm=r['word']&65535;imm=imm-65536 if imm&32768 else imm
            self.assertEqual(r['pc']+4+4*imm,g['labels']['target_stop'])
        audit=b.validate_reduced_branches(g,new)
        self.assertTrue(audit['normal_target_helper_failure_fallback_preserved'])


if __name__=='__main__':
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(old),
        unittest.defaultTestLoader.loadTestsFromTestCase(ReducedTests)])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
