# SPDX-License-Identifier: MIT
import json, unittest
from pathlib import Path
from compare_weapon_hit import s8, encode_equivalent_weapon_term, SFC_GATES, PS1_GATES
class TestWeaponHitEncoding(unittest.TestCase):
    def test_signed_byte(self):
        for raw in range(256):
            self.assertEqual(s8(raw),int.from_bytes(bytes([raw]),'little',signed=True))
    def test_representable_range(self):
        for source in range(228):
            self.assertEqual(100+s8(encode_equivalent_weapon_term(source)),source)
    def test_nonrepresentable_range(self):
        for source in range(228,256):
            with self.assertRaises(ValueError):encode_equivalent_weapon_term(source)
    def test_invalid_bytes(self):
        for source in [-1,256]:
            with self.assertRaises(ValueError):s8(source)
            with self.assertRaises(ValueError):encode_equivalent_weapon_term(source)
    def test_three_saved_samples(self):
        e=json.loads((Path(__file__).parent/'evidence.json').read_text());r=e['samples']
        self.assertEqual([x['sfc_unsigned_accuracy'] for x in r],[130,100,145])
        self.assertEqual([x['ps1_signed_correction'] for x in r],[30,0,45])
        self.assertEqual([x['hypothetical_sfc_byte_copied_to_ps1_term'] for x in r],[-26,200,-11])
        self.assertTrue(all(x['selected_weapon_terms_equal'] for x in r))
    def test_gate_count(self):
        e=json.loads((Path(__file__).parent/'evidence.json').read_text())
        self.assertEqual(len(SFC_GATES)+len(PS1_GATES),21)
        self.assertEqual(len(e['instruction_gates']),21)
        self.assertTrue(all(x['matches'] for x in e['instruction_gates']))
if __name__=='__main__':unittest.main()
