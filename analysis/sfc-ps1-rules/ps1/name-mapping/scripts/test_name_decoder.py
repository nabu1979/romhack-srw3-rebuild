# SPDX-License-Identifier: MIT
"""Tests only the intentionally small own-code glyph decoder, no game input."""
import unittest
from inspect_names import decode_small, GLYPHS
class NameDecoderTests(unittest.TestCase):
    def test_empty(self):self.assertEqual(decode_small(b'\xff'),'')
    def test_gundam(self):self.assertEqual(decode_small(bytes.fromhex('9bdfafcfff')),'ガンダム')
    def test_amuro(self):self.assertEqual(decode_small(bytes.fromhex('91cfdce3db93ff')),'アムロ＝レイ')
    def test_rifle(self):self.assertEqual(decode_small(bytes.fromhex('c211cfd893c4daff')),'ビームライフル')
    def test_vulcan(self):self.assertEqual(decode_small(bytes.fromhex('bfda9adfff')),'バルカン')
    def test_unknown_control(self):
        with self.assertRaises(ValueError):decode_small(b'\xec\xff')
    def test_unknown_glyph(self):
        with self.assertRaises(ValueError):decode_small(b'\x00\xff')
    def test_missing_terminator(self):
        with self.assertRaises(ValueError):decode_small(b'\x91')
    def test_bounded_map(self):self.assertEqual(len(GLYPHS),18)
    def test_terminator_stops(self):self.assertEqual(decode_small(b'\x91\xff\x00'),'ア')
if __name__=='__main__':unittest.main()
