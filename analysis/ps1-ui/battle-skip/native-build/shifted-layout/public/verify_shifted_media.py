# SPDX-License-Identifier: MIT
"""Frozen 24 media safety tests plus four shifted-layout checks; no game media."""
import json
from pathlib import Path
import sys
import types
import unittest
sys.dont_write_bytecode=True
import build_shifted_media as b
sys.modules['build_media']=b
path=b.PRIOR_MEDIA/'public/test_media.py'
source=b.pinned_bytes(path,'808c7b0cf217af15038e1c7ab9eebe701a1d93c236de0a1b86aa061b28efc20b')
old=types.ModuleType('frozen_media_tests');old.__file__=str(path)
exec(compile(source,str(path),'exec'),old.__dict__)


class ShiftedTests(unittest.TestCase):
    def test_shifted_layout_and_unchanged_transfer(self):
        loader=b.sources()['native_loader']
        self.assertEqual((loader.AUX,loader.STATE),(0x801f6180,0x801f7140))
        self.assertEqual(b.NEW_EXTENTS,{'WRAP.EXE':(232456,6144),'SKIP.BIN':(232459,4096)})
        self.assertEqual(b.PRIOR_ALLOWED_EXTENTS,set(range(232456,232461)))
        self.assertFalse(hasattr(b,'FULL_TO_REDUCED_DIFF'))
        self.assertEqual(b.FROZEN_PRIOR['private/build-01/SKIP.BIN'],'9754cb2878f8e34cd28293096d019ca7c9e73f562a17d92a64bebbba141629bf')
    def test_public_summary_preserves_boundaries(self):
        report=dict(loader_guard_mode='reduced',runtime_non_hook_body_corruption_detection=False,
            actual_build02_to_build03_changed_lbas=[232457,232459,232460],
            heap_reservation_unchanged=True,native_game_runs=0,placement_safety_validated=False)
        self.assertEqual(b.summary(report),report)
    def test_shifted_reduced_contract_and_two_fail_closed_gates(self):
        loader=b.sources()['native_loader']
        target=loader.exe(bytes(4096),0x80010000,0x80010000)
        c=loader.make_contract(target,b.sha(target),bytes(4096),[(0x80010100+4*i,i+1)for i in range(11)],loader.AUX)
        full=loader.generate(c,target_name='SLPS_025.30;1')
        reduced=loader.generate(c,target_name='SLPS_025.30;1',guard_mode='reduced')
        self.assertEqual((reduced['frame'],len(reduced['exe'])),(80,6144))
        self.assertEqual(set(reduced['stages']),{'header','aux'})
        self.assertFalse(reduced['runtime_body_crc']);self.assertEqual(reduced['contract'],full['contract'])
        self.assertEqual(reduced['exe'][:2048],full['exe'][:2048]);self.assertEqual(reduced['exe'][4096:],full['exe'][4096:])
        self.assertTrue(all(b.validate_reduced_branches(reduced,loader).values()))
        with self.assertRaises(ValueError):loader.generate(c,guard_mode='unknown')
    def test_owner_transfer_init_guard_rejections(self):
        loader=b.sources()['native_loader'];target=loader.exe(bytes(4096),0x80010000,0x80010000)
        patches=[(0x80010100+4*i,i+1)for i in range(11)]
        for init in (0x801f6004,0x801f7140,0x801f7180,0x801f6181):
            with self.assertRaises(ValueError):loader.make_contract(target,b.sha(target),bytes(4096),patches,init)
        for count in (4095,4097):
            with self.assertRaises(ValueError):loader.make_contract(target,b.sha(target),bytes(count),patches,loader.AUX)


def main():
    suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(old),
        unittest.defaultTestLoader.loadTestsFromTestCase(ShiftedTests)])
    b.need(suite.countTestCases()==28,'Exact 24 existing plus four new media methods')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    b.need(result.wasSuccessful(),'Shifted synthetic media checks')
    print(json.dumps(dict(schema='srw3-square-shifted-media-synthetic-v1',passed=True,
        test_methods=result.testsRun,frozen_methods=24,shifted_methods=4,
        source_sha256={name:b.sha((b.HERE/name).read_bytes())for name in ('build_shifted_media.py','loader.py','verify_shifted_media.py')},
        new_game_runs=0,media_outputs=0),indent=2))

if __name__=='__main__':main()
