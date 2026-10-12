# SPDX-License-Identifier: MIT
"""Host-only guards and narrow semantic negatives; runtime is separate."""
import hashlib, importlib.util, json, os, struct, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from contract import *
from run_probe import fresh_output, lua
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe=(ROOT/'private/inputs/ps1-extracted/boot.exe').read_bytes()
        cls.sce=(ROOT/'private/inputs/ps1-extracted/3_SCE.BIN').read_bytes()
        cls.window=cls.sce[BEGIN:END]
    def test_original_gates(self):self.assertTrue(validate(self.exe,self.sce))
    def test_six_byte_allowlist(self):
        out=redirect_copy(self.window)
        self.assertEqual([i+BEGIN for i,(a,b) in enumerate(zip(self.window,out)) if a!=b],[x[0] for x in PATCH])
    def test_six_flow_boundaries(self):
        out=redirect_copy(self.window)
        for index in range(1,7):
            for depth in [0,1,7,15]:
                original=model_case(self.window,index,depth);candidate=model_case(out,index,depth)
                self.assertTrue(original.pop('voice'));self.assertFalse(candidate.pop('voice'))
                self.assertEqual(original,candidate)
    def test_cleanup_cases_unchanged(self):
        out=redirect_copy(self.window)
        for i in [0,7]:self.assertEqual(model_case(self.window,i),model_case(out,i))
    def test_hash_rejects_every_window_corruption(self):
        for i in range(len(self.window)):
            bad=bytearray(self.window);bad[i]^=1
            with self.assertRaises(ValueError):redirect_copy(bad)
    def test_wrong_exe_and_sce_hashes(self):
        for e,s in [(self.exe+b'x',self.sce),(self.exe,self.sce+b'x')]:
            with self.assertRaises(ValueError):validate(e,s)
    def test_no_double_patch(self):
        with self.assertRaises(ValueError):redirect_copy(redirect_copy(self.window))
    def test_truncated_windows(self):
        for n in range(len(self.window)):
            with self.assertRaises(ValueError):redirect_copy(self.window[:n])
    def test_wrong_voice_operands_deep_gate(self):
        for address in [0x3284,0x3286,0x3287,0x3288,0x32ac,0x32b0]:
            bad=bytearray(self.window);bad[address-BEGIN]^=1
            with patch('contract.sha',return_value=WINDOW_SHA):
                with self.assertRaises(ValueError):validate_window(bad)
    def test_wrong_return_landing_deep_gate(self):
        for address in [0x3289,0x328a,0x328b,0x32b1,0x32b2,0x32b3]:
            bad=bytearray(self.window);bad[address-BEGIN]^=1
            with patch('contract.sha',return_value=WINDOW_SHA):
                with self.assertRaises(ValueError):validate_window(bad)
    def test_wrong_cleanup_deep_gate(self):
        for address in range(0x32b4,0x32b8):
            bad=bytearray(self.window);bad[address-BEGIN]^=1
            with patch('contract.sha',return_value=WINDOW_SHA):
                with self.assertRaises(ValueError):validate_window(bad)
    def test_off_by_one_redirect_model_rejects(self):
        for slot,old,new in PATCH:
            out=bytearray(redirect_copy(self.window));out[slot-BEGIN]=new+1
            with self.assertRaises(ValueError):model_case(out,(slot-0x3274)//2)
    def test_missing_cleanup_model_rejects(self):
        bad=bytearray(self.window);bad[0x32b4-BEGIN]=0
        with self.assertRaises(ValueError):model_case(bad,7)
    def test_bad_signal_bounds(self):
        for i in [-1,8,True,'1']:
            with self.assertRaises(ValueError):model_case(self.window,i)
    def test_output_guard_outside_private(self):
        for p in [ROOT/'private/inputs',HERE/'results/new',HERE/'private']:
            with self.assertRaises(ValueError):fresh_output(p,[__file__])
    def test_output_guard_existing_and_alias(self):
        with tempfile.TemporaryDirectory(dir=HERE/'private') as d:
            with self.assertRaises(ValueError):fresh_output(d,[__file__])
            link=HERE/'private'/'negative-symlink'
            try:
                link.symlink_to(d)
                with self.assertRaises(ValueError):fresh_output(link,[__file__])
            finally:link.unlink()
    def test_lua_escaping(self):self.assertEqual(lua('x"y\\z'),'"x\\"y\\\\z"')
    def test_reject_error_not_assert(self):
        with self.assertRaises(ValueError):require(False,'explicit')

if __name__=='__main__':unittest.main()
