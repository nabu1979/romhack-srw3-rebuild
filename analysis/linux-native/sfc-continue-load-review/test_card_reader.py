#!/usr/bin/env python3
"""Synthetic host-only reader tests. No card or guest is run/written."""
import struct
import unittest
import zlib
from compare_cards import card, checksum, changed_ranges, state_ram, saved_rifle_fields, CARD_SIZE

def blank_card():
    data = bytearray(CARD_SIZE)
    data[:2] = b'MC'
    for n in range(1,16):
        data[n*128] = 0xa0
        data[n*128+8:n*128+10] = b'\xff\xff'
        data[n*128+127] = 0xa0
    return data

def state(ram=None, compressed=True):
    if ram is None:
        ram = bytes(0x200000)
    data = bytearray(struct.pack('<9I',0x50535842,9,0,0,0,0,0,19,0))
    for tag in range(1,20):
        raw = ram if tag == 2 else b''
        flag = int(compressed and tag == 2)
        if flag:
            raw = struct.pack('<I',len(raw)) + zlib.compress(raw)
        data += struct.pack('<IIQ',tag,flag,len(raw)) + raw
    return bytes(data)

class Reader(unittest.TestCase):
    def test_blank_is_not_file(self):
        data=blank_card(); before=bytes(data)
        result=card(data)
        self.assertTrue(result['all_directory_free'])
        self.assertEqual(result['sys_first_blocks'],[])
        self.assertEqual(bytes(data),before)
    def test_orphan_payload_not_promoted(self):
        data=blank_card();data[8192:8194]=b'SC';data[8192+0x218]=1
        payload=bytearray(data[8192:8192+0x1e80])
        struct.pack_into('<4H',payload,0x200,*checksum(payload))
        data[8192:8192+0x1e80]=payload
        result=card(data)
        self.assertTrue(result['block1']['sc_signature'])
        self.assertTrue(result['block1']['checksum_valid'])
        self.assertFalse(result['block1']['is_named_sys_file'])
    def test_named_entry_required(self):
        data=blank_card();data[128]=0x51;data[132:136]=struct.pack('<I',8192)
        name=b'BISLPS-02530SRW3SYS';data[138:138+len(name)]=name
        xor=0
        for v in data[128:255]:xor ^= v
        data[255]=xor
        self.assertEqual(card(data)['sys_first_blocks'],[1])
    def test_invalid_card_input(self):
        for data in [b'',bytes(CARD_SIZE),blank_card()[:-1],blank_card()+b'x']:
            with self.subTest(size=len(data)),self.assertRaises(ValueError):card(data)
    def test_directory_checksum_bad(self):
        data=blank_card();data[129]^=1
        with self.assertRaises(ValueError):card(data)
    def test_checksum_uses_initial_constants(self):
        data=bytearray(0x1e80);data[0x200:0x208]=bytes(range(8));before=bytes(data)
        self.assertEqual(checksum(data),[1020,64515,0,65535])
        self.assertEqual(data,before)
        with self.assertRaises(ValueError):checksum(data[:-1])
    def test_changes(self):
        self.assertEqual(changed_ranges(b'abcde',b'aXYdZ'),[
            {'start':'0x1','end_exclusive':'0x3','before':'6263','after':'5859'},
            {'start':'0x4','end_exclusive':'0x5','before':'65','after':'5a'}])
        with self.assertRaises(ValueError):changed_ranges(b'a',b'')
    def test_pst_compressed_and_plain(self):
        for compressed in [False,True]:
            with self.subTest(compressed=compressed):self.assertEqual(state_ram(state(compressed=compressed)),bytes(0x200000))
    def test_pst_missing_ram(self):
        data=bytearray(state());struct.pack_into('<I',data,52,22)
        with self.assertRaises(ValueError):state_ram(data)
    def test_pst_duplicate(self):
        data=bytearray(state());struct.pack_into('<I',data,52,1)
        with self.assertRaises(ValueError):state_ram(data)
    def test_pst_bad_flags(self):
        data=bytearray(state());struct.pack_into('<I',data,56,2)
        with self.assertRaises(ValueError):state_ram(data)
    def test_pst_truncated_or_trailing(self):
        data=state()
        for bad in [data[:35],data[:-1],data+b'x']:
            with self.subTest(size=len(bad)),self.assertRaises(ValueError):state_ram(bad)
    def test_pst_inflate_limit(self):
        data=bytearray(state());struct.pack_into('<I',data,68,8*1024*1024+1)
        with self.assertRaises(ValueError):state_ram(data)
    def test_pst_raw_length(self):
        data=bytearray(state());struct.pack_into('<I',data,68,0x200001)
        with self.assertRaises(ValueError):state_ram(data)
    def test_saved_rifle_requires_named_file(self):
        with self.assertRaises(ValueError):saved_rifle_fields(blank_card())
    def test_saved_rifle_layout(self):
        data=blank_card();data[128]=0x51;data[132:136]=struct.pack('<I',8192)
        name=b'BISLPS-02530SRW3SYS';data[138:138+len(name)]=name
        xor=0
        for v in data[128:255]:xor ^= v
        data[255]=xor
        payload=bytearray(0x1e80);payload[:2]=b'SC';payload[0x218]=1
        payload[0x314:0x314+74]=bytes([255]*74)
        payload[0x5f8+16*62+2]=22
        struct.pack_into('<H',payload,0x1008,1)
        struct.pack_into('<H',payload,0x1008+22*30,224)
        struct.pack_into('<H',payload,0x1008+22*30+22,75)
        def attach():
            struct.pack_into('<4H',payload,0x200,*checksum(payload))
            data[8192:8192+0x1e80]=payload
        attach()
        self.assertEqual(saved_rifle_fields(data)['actors'][1]['hp'],75)
        payload[0x314:0x314+19]=bytes(19);attach()
        with self.assertRaises(ValueError):saved_rifle_fields(data)
    def test_pst_wrong_ram_size(self):
        with self.assertRaises(ValueError):state_ram(state(ram=b'x'))

if __name__=='__main__':unittest.main(verbosity=2)
