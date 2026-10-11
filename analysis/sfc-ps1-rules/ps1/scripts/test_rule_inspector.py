# SPDX-License-Identifier: MIT
"""Synthetic parser tests: no game bytes, no emulator, no external dependencies."""
import unittest,struct
from inspect_srw3_rules import Image
class ReadOnlyImageTests(unittest.TestCase):
 def setUp(self):
  self.im=Image.__new__(Image);self.im.base=0x80010000;self.im.length=256
  self.data=bytearray(0x900);self.im.b=self.data
 def put32(self,addr,value):struct.pack_into('<I',self.data,addr-self.im.base+0x800,value)
 def test_forward_relative(self):
  self.put32(0x80010004,0x20);self.assertEqual(self.im.rel(0x80010000,1),0x80010024)
 def test_backward_relative(self):
  self.put32(0x80010020,0xffffffe0);self.assertEqual(self.im.rel(0x80010020,0),0x80010000)
 def test_u16_little_endian(self):
  self.data[0x800:0x802]=b'\x34\x12';self.assertEqual(self.im.u16(0x80010000),0x1234)
 def test_bounds(self):
  for a,n in [(0x8000ffff,1),(0x80010100,1),(0x80010000,-1),(0x800100ff,2)]:
   with self.assertRaises(ValueError):self.im.read(a,n)
 def test_bad_index(self):
  for i in (-1,65536):
   with self.assertRaises(ValueError):self.im.rel(0x80010000,i)
 def test_alias_table(self):
  self.put32(0x80010000,0x80010004);self.put32(0x80010004,12);self.put32(0x80010008,8);self.put32(0x8001000c,8)
  result=self.im.table(0x80010000);self.assertEqual(result['slot_count'],3);self.assertEqual(result['unique_records'],2)
 def test_non_gap_count_rejected(self):
  self.put32(0x80010000,0x80010004);self.put32(0x80010004,5)
  with self.assertRaises(ValueError):self.im.table(0x80010000)
if __name__=='__main__':unittest.main()
