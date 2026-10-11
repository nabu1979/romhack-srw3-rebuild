# SPDX-License-Identifier: MIT
import json,struct,unittest
from pathlib import Path
from inspect_save_boundary import checksum_model,signed16
from effective_address import lui_memory_address,AddressProofError
R=Path(__file__).resolve().parent
class SaveTests(unittest.TestCase):
    def test_evidence_state_range(self):
        d=json.loads((R/'evidence.json').read_text())['direct_state_copy']
        self.assertEqual(d['length'],0x10c)
        self.assertEqual(int(d['selector12_file_offset'],16)-d['output_offset'],0x12)
        self.assertEqual(int(d['flag68_file_offset'],16)-d['output_offset'],0xa8)
    def test_saved_copy_tail(self):
        d=json.loads((R/'evidence.json').read_text())['additional_copies'][1]
        self.assertEqual((d['loop_length'],d['tail_length'],d['length']),(0xd90,8,0xd98))
        self.assertEqual(d['length'],116*0x1e)
    def test_saved_audit_pointers(self):
        d=json.loads((R/'evidence.json').read_text());self.assertEqual(len(d['lui_address_audit']),6)
        self.assertEqual({x['effective_address'] for x in d['lui_address_audit']},{'0x8013bd3c','0x8013bd28','0x8013bd34'})
    def test_signed_offset_negative_control(self):
        self.assertEqual(lui_memory_address([0x3c048016,0xac82bd40]),0x8015bd40)
        self.assertNotEqual(lui_memory_address([0x3c048016,0xac82bd40]),0x8013bd40)
    def test_other_base_rejected(self):
        with self.assertRaises(AddressProofError):lui_memory_address([0x3c048014,0x8cc6bd3c])
    def test_zero_buffer_checksum(self):
        d=checksum_model(bytes(0x1e80));self.assertEqual(struct.unpack_from('<4H',d,0x200),(1020,64515,0,65535))
    def test_checksum_self_slot_is_reseeded(self):
        d=bytearray((i*17+3)&255 for i in range(0x1e80));a=checksum_model(d);d[0x200:0x208]=b'abcdefgh';self.assertEqual(checksum_model(d),a)
    def test_checksum_complements_and_nonmutation(self):
        d=bytearray((i*13)&255 for i in range(0x1e80));before=d[:];a=checksum_model(d);x=struct.unpack_from('<4H',a,0x200);self.assertEqual(x[0]^x[1],65535);self.assertEqual(x[2]^x[3],65535);self.assertEqual(d,before)
    def test_bad_checksum_slot(self):
        with self.assertRaises(ValueError):checksum_model(bytes(10))
if __name__=='__main__':unittest.main()
