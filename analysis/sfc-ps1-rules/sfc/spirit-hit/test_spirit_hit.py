"""Small model boundaries, exact ROM-name evidence and stored runtime checks."""
from pathlib import Path
import argparse,hashlib,json,unittest
from spirit_hit_rules import effective_intuition,prepared_hit,adjusted_hit
from spirit_evidence import load_rom,extract,codes
p=argparse.ArgumentParser();p.add_argument('--rom',required=True);a,rest=p.parse_known_args();D=load_rom(a.rom);HERE=Path(__file__).resolve().parent
class SpiritHitTests(unittest.TestCase):
    def test_focus_all_byte_boundaries(self):
        for x in range(256):
            self.assertEqual(effective_intuition(x,0),x);self.assertEqual(effective_intuition(x,0x400),min(255,x+50))
    def test_override_precedence(self):
        for h in (0,1,99,100,200,255):
            for evade in (False,True):
                self.assertEqual(adjusted_hit(h,0x1000,0,evade=evade),100)
                self.assertEqual(adjusted_hit(h,0x1000,0x800,evade=evade),0)
                self.assertEqual(adjusted_hit(h,0,0x800,evade=evade),0)
        self.assertEqual(adjusted_hit(255,0,0,evade=True),127)
    def test_earlier_capability_zero(self):
        self.assertEqual(adjusted_hit(99,0,0,capability_zero=True),0)
        self.assertEqual(adjusted_hit(99,0x1000,0,capability_zero=True),100)
        self.assertEqual(adjusted_hit(99,0x1000,0x800,capability_zero=True),0)
    def test_reject_invalid_values(self):
        for x in (-1,256):
            with self.assertRaises(ValueError):effective_intuition(x,0)
            with self.assertRaises(ValueError):adjusted_hit(x,0,0)
        with self.assertRaises(ValueError):codes(bytes([0xf0]))
        with self.assertRaises(ValueError):codes(bytes([0x99]))
    def test_exact_selected_names(self):
        e=extract(D);self.assertEqual(e,json.loads((HERE/'evidence.json').read_text()));self.assertEqual([x['text']for x in e['spirits']],['必中','ひらめき','集中']);self.assertEqual([x['setter_cpu']for x in e['spirits']],['0x2e9d6','0x2e9ef','0x2ea21'])
    def test_selected_font_offsets_and_widths(self):
        e=extract(D);actual={g['code']:(g['file'],g['bytes'])for g in e['font']['selected_glyphs']}
        self.assertEqual(actual,{'0x4c':('0x80d16',16),'0x71':('0x80f66',16),'0x80':('0x81056',16),'0x88':('0x810d6',16),'0x158':('0x82356',32),'0x189':('0x82976',32),'0x2f5':('0x856f6',32)})
    def test_runtime_integrity(self):
        e=json.loads((HERE/'bsnes_results.json').read_text());self.assertEqual(e['source_sha256'],hashlib.sha256(D).hexdigest());self.assertEqual(e['case_count'],46);self.assertEqual(e['passed'],46);self.assertTrue(all(x['passed']for x in e['cases']))
        for x in e['spans'].values():
            lo=int(x['file_start'],16);hi=int(x['file_end_exclusive'],16);self.assertEqual(x['source_sha256'],hashlib.sha256(D[lo:hi]).hexdigest());self.assertEqual(x['source_sha256'],x['fixture_sha256']);self.assertTrue(x['unchanged'])
    def test_template_and_producer_operands(self):
        for off,h in [(0x169e3,'090010'),(0x169fc,'090008'),(0x16a2e,'090004'),(0xd43a,'6910'),(0x1e951,'f6ff19')]:
            b=bytes.fromhex(h);self.assertEqual(D[off:off+len(b)],b)
if __name__=='__main__':unittest.main(argv=[__file__,*rest])
