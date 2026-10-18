#!/usr/bin/env python3
"""Static original-instruction/record checks; never execute guest instructions."""
from pathlib import Path
import hashlib
import struct
import unittest

ROOT=Path(__file__).resolve().parents[2]

class WriterFields(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
  if hashlib.sha256(cls.boot).hexdigest()!='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319':
   raise ValueError('UI BOOT identity')
  # Resolve the selected relative-table entry, rather than treating a prepared
  # frame in a saved checkpoint as a source record.
  def u32(p):return struct.unpack_from('<I',cls.boot,p)[0]
  cls.file_offset=staticmethod(lambda p:p-0x80010000+0x800)
  table=cls.file_offset(u32(cls.file_offset(0x8002bd58)))
  entry=table+4*2
  cls.record=entry+u32(entry)
  if cls.record!=0x1da39:raise ValueError('rifle source identity')

 def op(self,pc):
  word=struct.unpack_from('<I',self.boot,self.file_offset(pc))[0]
  if word==0:return ('nop',)
  code=word>>26;rs=(word>>21)&31;rt=(word>>16)&31;imm=word&65535
  if code in (0x24,0x25,0x28,0x29,0x0c):
   return ({0x24:'lbu',0x25:'lhu',0x28:'sb',0x29:'sh',0x0c:'and'}[code],rt,rs,imm)
  if code==0:
   rd=(word>>11)&31;sh=(word>>6)&31;fn=word&63
   if fn in (0,2) and rs==0:return ('sll' if fn==0 else 'srl',rd,rt,sh)
   if fn==0x25 and sh==0:return ('or',rd,rs,rt)
  raise ValueError('Unexpected source instruction kind')

 def chain(self,start,expected):
  for i,op in enumerate(expected):self.assertEqual(self.op(start+4*i),op)

 def test_context_selector_absorption_are_distinct(self):
  self.chain(0x800b85b4,[('lbu',3,19,0),('lhu',2,16,0x32),('srl',3,3,6),('and',2,2,0xfffc),('or',2,2,3),('sh',2,16,0x32)])
  self.chain(0x800b85e4,[('lbu',3,19,1),('and',2,2,0xfeff),('sll',3,3,4),('and',3,3,0x100),('or',2,2,3),('sh',2,16,0x32)])
  self.chain(0x800b85fc,[('lbu',3,19,1),('and',2,2,0xfdff),('srl',3,3,7),('sll',3,3,9),('or',2,2,3),('sh',2,16,0x32)])
  w=self.record
  context=self.boot[w+self.op(0x800b85b4)[3]]>>self.op(0x800b85bc)[3]
  selector=(self.boot[w+self.op(0x800b85e4)[3]]<<self.op(0x800b85ec)[3])&self.op(0x800b85f0)[3]
  absorption=(self.boot[w+self.op(0x800b85fc)[3]]>>self.op(0x800b8604)[3])<<self.op(0x800b8608)[3]
  self.assertEqual((context,selector,absorption),(0,0x100,0x200))
  self.assertEqual(context&1,0) # Primary result context is not selector bit8.

 def test_source_byte2_low6_is_not_range(self):
  self.chain(0x800b865c,[('lbu',2,19,2),('nop',),('and',2,2,0x3f),('sb',2,16,0x39)])
  value=self.boot[self.record+self.op(0x800b865c)[3]]&self.op(0x800b8664)[3]
  self.assertEqual(value,0)
  self.assertNotEqual(value,self.boot[self.record+10])

 def test_range_and_en_writers(self):
  self.chain(0x800b8730,[('lbu',2,19,14),('lbu',3,19,13),('sll',2,2,8),('or',3,3,2),('sh',3,16,0x36)])
  self.chain(0x800b8750,[('lbu',2,19,9),('nop',),('sb',2,16,0x3d),('lbu',2,19,10),('nop',),('sb',2,16,0x3e)])
  lower=self.boot[self.record+self.op(0x800b8750)[3]]
  upper=self.boot[self.record+self.op(0x800b875c)[3]]
  en=(self.boot[self.record+self.op(0x800b8730)[3]]<<self.op(0x800b8738)[3])|self.boot[self.record+self.op(0x800b8734)[3]]
  self.assertEqual((lower,upper,en),(1,4,0))

 def test_later_packed_byte38_writes_preserve_byte39(self):
  # The same halfword is subsequently updated at +38. Its masks affect only
  # low-byte pairs and therefore cannot turn source byte2 low6 into range.
  self.chain(0x800b86b8,[('lbu',3,19,11),('lhu',2,16,0x38),('srl',3,3,6),('and',2,2,0xfffc),('or',2,2,3),('sh',2,16,0x38)])
  for start,mask,keep,shift,amount in ((0x800b86d0,0xfff3,0x30,'srl',2),(0x800b86e8,0xffcf,0x0c,'sll',2),(0x800b8700,0xff3f,0x03,'sll',6)):
   self.chain(start,[('lbu',3,19,11),('and',2,2,mask),('and',3,3,keep),(shift,3,3,amount),('or',2,2,3),('sh',2,16,0x38)])
  for value in range(256):
   candidates=(value>>6,(value&0x30)>>2,(value&0x0c)<<2,(value&3)<<6)
   for replacement,mask in zip(candidates,(0xfffc,0xfff3,0xffcf,0xff3f)):
    self.assertEqual(replacement&0xff00,0);self.assertEqual(mask&0xff00,0xff00)


if __name__=='__main__':unittest.main()
