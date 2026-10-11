# SPDX-License-Identifier: MIT
import json
import os
import tempfile
import unittest
from pathlib import Path
from inspect_state_lifetime import constant_from_lui, constant_in_jal_delay, overlap, overlap_independent
from safe_output import write_json


class ArithmeticTests(unittest.TestCase):
    def test_constant_signed_offset(self):
        self.assertEqual(constant_from_lui([0x3c028016,0x2442d970]),0x8015d970)

    def test_constant_positive_ori(self):
        self.assertEqual(constant_from_lui([0x3c14801c,0x36946000]),0x801c6000)

    def test_constant_register_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            constant_from_lui([0x3c14801c,0x36526000])

    def test_constant_clobber_rejected(self):
        with self.assertRaises(ValueError):
            constant_from_lui([0x3c14801c,0x26940004,0x36946000])

    def test_jal_delay_constant(self):
        self.assertEqual(constant_in_jal_delay(0x3c060002,0x0c0429f8,0x34c6ebe4),0x2ebe4)
        with self.assertRaises(ValueError):
            constant_in_jal_delay(0x3c1f0002,0x0c0429f8,0x37ffebe4)

    def test_interval_boundaries(self):
        pairs=[((10,20),(20,30),0),((10,20),(18,30),2),((10,20),(11,13),2),
               ((10,20),(1,30),10),((10,20),(10,20),10),((10,10),(10,20),0)]
        for a,b,n in pairs:
            self.assertEqual(overlap(a,b),n)
            self.assertEqual(overlap_independent(a,b),n)


class OutputProtectionTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.root=Path(self.directory.name)
        self.input=self.root/'dummy.input'
        self.input.write_bytes(b'self-authored dummy, never a game input')
        self.original=self.input.read_bytes()

    def tearDown(self):
        self.assertEqual(self.input.read_bytes(),self.original)
        self.directory.cleanup()

    def test_same_path_rejected(self):
        with self.assertRaises(ValueError):
            write_json(self.input,{'bad':True},[self.input])

    def test_symlink_to_input_rejected(self):
        link=self.root/'alias.json';link.symlink_to(self.input)
        with self.assertRaises(ValueError):
            write_json(link,{'bad':True},[self.input])
        self.assertTrue(link.is_symlink())

    def test_hardlink_to_input_rejected(self):
        link=self.root/'hardlink.json';os.link(self.input,link)
        with self.assertRaises(ValueError):
            write_json(link,{'bad':True},[self.input])
        self.assertEqual(link.read_bytes(),self.original)

    def test_input_symlink_target_rejected(self):
        alias=self.root/'input-alias';alias.symlink_to(self.input)
        with self.assertRaises(ValueError):
            write_json(self.input,{'bad':True},[alias])

    def test_valid_output_and_replace(self):
        output=self.root/'result.json'
        write_json(output,{'version':1},[self.input])
        write_json(output,{'version':2},[self.input])
        self.assertEqual(json.loads(output.read_text()),{'version':2})
        self.assertEqual(sorted(p.name for p in self.root.iterdir()),['dummy.input','result.json'])


if __name__=='__main__':
    unittest.main()
