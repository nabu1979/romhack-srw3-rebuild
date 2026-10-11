"""Selected ROM identity checks and stored independent-runtime result checks."""
import argparse,hashlib,json,unittest
from pathlib import Path
from name_evidence import load_rom,evidence,resolve_name,SELECTIONS,cpu_to_rom
P=argparse.ArgumentParser();P.add_argument('--rom',required=True);A,REST=P.parse_known_args();D=load_rom(A.rom);HERE=Path(__file__).resolve().parent
class IdentityTests(unittest.TestCase):
    def test_reproducible_evidence(self):self.assertEqual(evidence(D),json.loads((HERE/'evidence.json').read_text()))
    def test_selected_readings(self):
        self.assertEqual([resolve_name(D,k)['text']for _,k in SELECTIONS],['アムロ レイ','アムロ','ガンダム','ビームサーベル','ビームライフル','バルカン'])
    def test_unit_and_weapon_ids(self):
        e=evidence(D);self.assertEqual(e['unit']['rom_offset'],'0x215dc');self.assertEqual([x['weapon_id']for x in e['gundam_weapon_entries']],[52,56,362,66,67]);self.assertEqual([x['power']for x in e['gundam_weapon_entries']][:3],[400,550,300])
    def test_different_same_named_weapon(self):
        # A same-name higher ID is not the Gundam's selected rifle record.
        a=resolve_name(D,0x1338);b=resolve_name(D,0x1406);self.assertEqual(a['text'],b['text']);self.assertNotEqual(a['string_cpu'],b['string_cpu'])
    def test_reject_unchecked_categories_and_glyphs(self):
        for k in [-1,65536,0x1500,0x0003,0x1201]:
            with self.assertRaises(ValueError):resolve_name(D,k)
        for a in [0x7e8000,0x008000-1]:
            with self.assertRaises(ValueError):cpu_to_rom(a)
    def test_runtime_result_integrity(self):
        e=json.loads((HERE/'bsnes_results.json').read_text());self.assertEqual(e['source_sha256'],hashlib.sha256(D).hexdigest());self.assertEqual(e['counts'],dict(name_pointer=6,unit_weapon_list=1,glyph_transfer=18));self.assertEqual(e['passed'],25);self.assertTrue(all(x['passed']for x in e['cases']))
        for s in e['spans'].values():
            lo=int(s['file_start'],16);hi=int(s['file_end_exclusive'],16);self.assertEqual(hashlib.sha256(D[lo:hi]).hexdigest(),s['source_sha256']);self.assertEqual(s['source_sha256'],s['fixture_sha256']);self.assertTrue(s['unchanged'])
    def test_template_pointer_slots(self):
        for slot,value in [(0x1bbfd,0xcc7e),(0x1bc03,0xd005),(0x1bb2f,0xbdf2),(0x1bc07,0xd32e),(0xc0c4,0xc8ee),(0xc0c8,0xcb09),(0xc0cc,0xcc32)]:
            self.assertEqual(int.from_bytes(D[slot:slot+2],'little'),value)
    def test_script_template_bridges(self):
        for off,expected in [(0x66a9,'32221a7700'),(0x66f8,'32241a7a00'),(0x63ab,'32001a1000'),(0x6719,'32261b7c00'),(0x1cdcb,'f6ff12'),(0x1cde4,'f6ff10'),(0x1d0e5,'f6ff10'),(0x1be58,'f6ff11'),(0x1be67,'f6ff12'),(0x1d346,'f6ffff')]:
            b=bytes.fromhex(expected);self.assertEqual(D[off:off+len(b)],b)
if __name__=='__main__':unittest.main(argv=[__file__,*REST])
