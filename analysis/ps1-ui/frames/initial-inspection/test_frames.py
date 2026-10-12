# SPDX-License-Identifier: MIT
import json
import os
import tempfile
import unittest
from pathlib import Path
from inspect_frames import decompress, identity, write_new, border_match, sha

class FrameTests(unittest.TestCase):
    def test_literal_and_terminator(self):
        out, used = decompress(b'\xff12345678\x40\0\0\0')
        self.assertEqual(out,b'12345678')
        self.assertEqual(used,13)
    def test_truncation(self):
        for data in (b'',b'\xff',b'\x40\0\0'):
            with self.assertRaises(ValueError):decompress(data)
    def test_bad_backref_and_limits(self):
        with self.assertRaises(ValueError):decompress(b'\0\xff')
        with self.assertRaises(ValueError):decompress(b'\xff12345678\x40\0\0\0',max_output=4)
        with self.assertRaises(ValueError):decompress(b'\xff12345678\x40\0\0\0',max_input=2)
    def test_identity(self):
        identity(b'ab',2,sha(b'ab'))
        with self.assertRaises(ValueError):identity(b'ac',2,sha(b'ab'))
        with self.assertRaises(ValueError):identity(b'ab',3,sha(b'ab'))
    def test_output_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input';p.write_bytes(b'original')
            hard=Path(d)/'hard';os.link(p,hard)
            sym=Path(d)/'sym';sym.symlink_to(p)
            for target in (p,hard,sym):
                with self.assertRaises(ValueError):write_new(target,[p],{})
            self.assertEqual(p.read_bytes(),b'original')
    def test_new_only_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'result.json';write_new(p,[],{'checked':True})
            self.assertEqual(json.loads(p.read_text()),{'checked':True})
            with self.assertRaises(FileExistsError):write_new(p,[],{})
    def test_pixel_comparison_detects_difference(self):
        palette=[0,31]+[0]*14
        atlas=bytes(32)+b'\x11'*32
        capture=bytearray(320*232*2)
        for y in range(152,216):
            for x in range(320):capture[(y*320+x)*2]=31
        result=border_match([1]*320,palette,atlas,capture)
        self.assertEqual(result['matched_opaque_pixels'],5888)
        self.assertEqual(result['mismatched_opaque_pixels'],0)
        capture[152*320*2]=0
        self.assertEqual(border_match([1]*320,palette,atlas,capture)['mismatched_opaque_pixels'],1)
        with self.assertRaises(ValueError):border_match([1]*320,palette,atlas,b'')

if __name__=='__main__':unittest.main()
