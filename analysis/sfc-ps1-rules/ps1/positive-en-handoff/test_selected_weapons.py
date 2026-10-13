# SPDX-License-Identifier: MIT
"""Synthetic tables only. No proprietary input is required by these tests."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import extract_selected_weapons as m

class SelectedWeaponTests(unittest.TestCase):
    def setUp(self):
        self.b=bytearray(0x800+1228800);self.b[:8]=b'PS-X EXE'
        self.b[0x18:0x1c]=(0x80010000).to_bytes(4,'little');self.b[0x1c:0x20]=(1228800).to_bytes(4,'little')
        self.robot_table=0x80050000;self.weapon_table=0x80052000
        self.put(0x80021458,self.robot_table,4);self.put(0x8002bd58,self.weapon_table,4)
        self.put(self.robot_table,300*4,4);self.put(self.weapon_table,1000*4,4)
        self.records=[]
        for index,(rid,slot,wid,cost,power) in enumerate([(30,0,120,5,400),(234,3,869,10,700)]):
            r=0x80055000+index*0x100;w=0x80056000+index*0x100
            self.put(self.robot_table+4*rid,r-(self.robot_table+4*rid),4)
            self.put(self.weapon_table+4*wid,w-(self.weapon_table+4*wid),4)
            self.put(r+0x30,(slot<<11)|wid,2);self.put(w+5,power,2);self.put(w+0x0d,cost,2)
            self.records.append((r,w))
    def put(self,a,v,n):
        off=a-0x80010000+0x800;self.b[off:off+n]=v.to_bytes(n,'little')
    def run_model(self):
        data=bytes(self.b)
        with patch.object(m,'EXE_SHA256',hashlib.sha256(data).hexdigest()):return m.extract(data)
    def test_two_selected_rows(self):
        rows=self.run_model()['selected'];self.assertEqual([(r['weapon_id'],r['base_en']) for r in rows],[(120,5),(869,10)])
    def test_wrong_hash(self):
        with self.assertRaises(ValueError):m.extract(bytes(self.b))
    def test_wrong_header_even_with_matching_hash(self):
        self.b[0]=0
        with self.assertRaises(ValueError):self.run_model()
    def test_wrong_layout(self):
        self.b[0x18]=1
        with self.assertRaises(ValueError):self.run_model()
    def test_wrong_selected_id(self):
        self.put(self.records[0][0]+0x30,121,2)
        with self.assertRaises(ValueError):self.run_model()
    def test_duplicate_slot(self):
        r,_=self.records[0];self.put(r+0x34,120,2)
        with self.assertRaises(ValueError):self.run_model()
    def test_missing_slot(self):
        self.put(self.records[0][0]+0x30,0,2)
        with self.assertRaises(ValueError):self.run_model()
    def test_unterminated_list(self):
        r,_=self.records[0]
        for i in range(1,32):self.put(r+0x30+4*i,(1<<11)|1,2)
        with self.assertRaises(ValueError):self.run_model()
    def test_bad_pointer(self):
        self.put(0x80021458,0x80700000,4)
        with self.assertRaises(ValueError):self.run_model()
    def test_field_width_and_condition_split(self):
        r,w=self.records[0];self.put(w+0x0d,0x1234,2);self.put(r+0x32,0xc3,1)
        row=self.run_model()['selected'][0];self.assertEqual((row['base_en'],row['equipment_group'],row['list_condition_mask']),(0x1234,3,0xc0))
    def test_existing_output_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input';dst=Path(d)/'output';src.write_bytes(bytes(self.b));dst.write_bytes(b'keep')
            with patch('sys.argv',['extract','--exe',str(src),'--output',str(dst)]):
                with self.assertRaises(ValueError):m.main()
            self.assertEqual(dst.read_bytes(),b'keep')
    def test_input_alias_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'input';src.write_bytes(bytes(self.b));before=src.read_bytes()
            with patch('sys.argv',['extract','--exe',str(src),'--output',str(src)]):
                with self.assertRaises(ValueError):m.main()
            self.assertEqual(src.read_bytes(),before)

if __name__=='__main__':unittest.main()
