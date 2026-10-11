"""Raw/display identity, actual-ROM growth and independent-bsnes result tests."""
from pathlib import Path
import argparse,hashlib,json,unittest
from level_rules import load_rom,display_level,decimal_queue,level_glyph_stream,amuro_stats
from level_evidence import extract
p=argparse.ArgumentParser();p.add_argument('--rom',required=True);a,rest=p.parse_known_args();D=load_rom(a.rom);HERE=Path(__file__).resolve().parent
class LevelTests(unittest.TestCase):
    def test_small_level_domain(self):
        for raw in range(100):
            self.assertEqual(display_level(raw),raw);digits=str(raw).encode();self.assertEqual(decimal_queue(raw),bytes([len(digits)])+digits);self.assertEqual(level_glyph_stream(raw),bytes([0])*(2-len(digits))+digits)
    def test_reject_flagged_and_outside_display_domain(self):
        for raw in (-1,100,127,128,129,255):
            with self.assertRaises(ValueError):display_level(raw)
    def test_amuro_zero_and_first_steps(self):
        self.assertEqual(list(amuro_stats(D,0).values()),[35,56,16,60,70]);self.assertEqual(list(amuro_stats(D,1).values()),[36,59,18,62,72]);self.assertEqual(list(amuro_stats(D,2).values()),[38,61,21,63,74])
    def test_evidence_reproduction(self):self.assertEqual(extract(D),json.loads((HERE/'evidence.json').read_text()))
    def test_saved_level_addresses(self):
        e=extract(D)['normal_save'];self.assertEqual(e['slot_bases'],['0x700329','0x700620','0x700917']);self.assertEqual(e['roster_slot0_level_addresses'],['0x700417','0x70070e','0x700a05'])
    def test_template_label_and_commands(self):
        for off,h in [(0x1d0fc,'dbc8da00f582'),(0xcb23,'b98715228bab00'),(0x26c9,'a51329ff008506'),(0x2585,'a5129d8615')]:
            b=bytes.fromhex(h);self.assertEqual(D[off:off+len(b)],b)
    def test_independent_runtime(self):
        e=json.loads((HERE/'bsnes_results.json').read_text());self.assertEqual(e['source_sha256'],hashlib.sha256(D).hexdigest());self.assertEqual(e['case_count'],8);self.assertEqual(e['passed'],8);self.assertTrue(all(c['passed']for c in e['cases']))
        for c in e['cases']:self.assertEqual(c['actual_bsnes'][0:2],[c['raw_roster_level']]*2)
        for x in e['spans'].values():
            lo=int(x['file_start'],16);hi=int(x['file_end_exclusive'],16);self.assertEqual(hashlib.sha256(D[lo:hi]).hexdigest(),x['source_sha256']);self.assertEqual(x['fixture_sha256'],x['source_sha256']);self.assertTrue(x['unchanged'])
if __name__=='__main__':unittest.main(argv=[__file__,*rest])
