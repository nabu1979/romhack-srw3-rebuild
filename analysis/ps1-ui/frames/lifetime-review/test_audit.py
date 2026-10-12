# SPDX-License-Identifier: MIT
"""Synthetic/mutation tests only; no game execution or filesystem mutation."""
import copy
import unittest
from pathlib import Path
import json
import audit_boundary as a

class AuditTests(unittest.TestCase):
    def test_signed_low_offset(self):
        self.assertEqual(a.signed16(0xBD24),-17116)
        self.assertEqual(a.lui_offset(0x8014,0xBD24),0x8013BD24)
        self.assertNotEqual(a.lui_offset(0x8014,0xBD24),0x8014BD24)
    def test_adjusted_bank8_and_above_route_extra(self):
        self.assertEqual(a.map_lane(0x7001),'normal')
        self.assertEqual(a.map_lane(0x8001),'extra')
        self.assertEqual(a.map_lane(0xB001),'extra')
        self.assertEqual(a.map_lane(0x7001,0x1000),'extra')
        self.assertEqual(a.map_lane(0xF001,0x1000),'normal')
    def test_signed_endpoints(self):
        for src,expected in [(0,0),(0x7FFF,32767),(0x8000,-32768),(0xFFFF,-1)]:
            self.assertEqual(a.signed16(src),expected)
    def test_literal_decoder(self):
        self.assertEqual(a.decode(b'\xff12345678\x40\0\0\0'),b'12345678')
    def test_overlapping_copy_decoder(self):
        # literal A; short copy length=2 distance=1; long terminator.
        self.assertEqual(a.decode(bytes([0x82,65,255,0,0,0])),b'AAA')
    def test_decoder_bounds(self):
        for data in (b'',b'\xff',b'\x40\0\0',b'\0\xff'):
            with self.assertRaises(ValueError):a.decode(data)
        with self.assertRaises(ValueError):a.decode(b'\xff12345678\x40\0\0\0',4)
    def test_identity_denial(self):
        with self.assertRaises(ValueError):a.audit_static(b'',b'')
    def test_short_map_denial(self):
        with self.assertRaises(ValueError):a.cells(b'')
    def test_truncated_atlas_denial(self):
        with self.assertRaises(ValueError):a.pixels(bytes(16))
    def test_event_continuity(self):
        with self.assertRaises(ValueError):a.trace_counts([{'seq':2,'kind':'complete','frame':1}])
    def test_certificate_and_mutations(self):
        r=json.loads(Path(__file__).with_name('audit.json').read_text())
        a.validate_certificate(r)
        for section,key,value in [('trace','palette_calls_visible',1388),('static','other_entries_intersect_f',69),
                                  ('instructions','font_clut_bank',0),('boundaries','safe_tile_or_clut_ownership_proven',True)]:
            broken=copy.deepcopy(r);broken[section][key]=value
            with self.assertRaises(ValueError):a.validate_certificate(broken)
    def test_certificate_claims_not_full_replay(self):
        r=json.loads(Path(__file__).with_name('audit.json').read_text())
        self.assertFalse(r['boundaries']['cold_boot_observed'])
        self.assertFalse(r['boundaries']['tail_payload_captured'])
        self.assertFalse(r['boundaries']['replacement_implemented'])
        self.assertIn('inference',r['boundaries']['vram_only_loss'])
    def test_no_optimization_dependent_assertions(self):
        import ast
        tree=ast.parse(Path(a.__file__).read_text())
        self.assertFalse(any(isinstance(n,ast.Assert)for n in ast.walk(tree)))

if __name__=='__main__':unittest.main()
