#!/usr/bin/env python3
# Private authored evaluator semantic tests; no new license grant.
import unittest
from concrete_source import Machine,STOP,boot_source
BASE=0x80010000

def i(op,rs=0,rt=0,im=0):return op<<26|rs<<21|rt<<16|(im&65535)
def r(fn,rs=0,rt=0,rd=0,sh=0):return rs<<21|rt<<16|rd<<11|sh<<6|fn
class Synthetic(Machine):
 # Test-only instruction provider; production evaluation always authenticates BOOT.
 def __init__(self,words):
  self.words=words;self.mem=bytearray(0x200000);self.r=[0]*32;self.hi=self.lo=0;self.pending=None;self.stores=[];self.steps=0
 def fetch(self,pc):
  if pc&3 or not BASE<=pc<BASE+len(self.words)*4:raise ValueError('synthetic instruction scope')
  return self.words[(pc-BASE)//4]
def run(words,registers=None):
 m=Synthetic(words);m.call(BASE,registers);return m
class Semantics(unittest.TestCase):
 def test_branch_uses_pre_delay_condition(self):
  for taken in (False,True):
   m=run([i(4,1,0,2),i(9,0,1,7),i(9,0,2,1),r(8,31),0],{1:0 if taken else 1})
   self.assertEqual(m.r[1],7);self.assertEqual(m.r[2],0 if taken else 1)
 def test_load_delay_and_store_uses_old_operand(self):
  m=Synthetic([i(35,1,2),i(43,1,2,4),i(9,2,3,1),r(8,31),0]);m.put(0x80180000,41);m.call(BASE,{1:0x80180000,2:7})
  self.assertEqual(m.get(0x80180004),7);self.assertEqual((m.r[2],m.r[3]),(41,42))
 def test_direct_write_overrides_pending_load(self):
  m=Synthetic([i(35,1,2),i(9,0,2,7),0,r(8,31),0]);m.put(0x80180000,41);m.call(BASE,{1:0x80180000});self.assertEqual(m.r[2],7)
 def test_load_in_delay_slot_remains_delayed_at_target(self):
  m=Synthetic([i(4,0,0,2),i(35,1,2),0,i(9,2,3,1),i(9,2,4,1),r(8,31),0]);m.put(0x80180000,41);m.call(BASE,{1:0x80180000,2:7});self.assertEqual((m.r[3],m.r[4]),(8,42))
 def test_jalr_captures_target_before_same_register_link(self):
  m=run([r(9,1,rd=1),i(9,0,2,7),0,r(33,1,0,3),r(8,31),0],{1:BASE+12});self.assertEqual(m.r[3],BASE+8);self.assertEqual(m.r[2],7)
 def test_jal_and_signed_hilo(self):
  m=run([r(33,31,0,5),3<<26|((BASE+16)>>2&0x3ffffff),0,0,r(26,1,2),r(18,rd=3),r(16,rd=4),r(8,5),0],{1:(-7)&0xffffffff,2:3})
  self.assertEqual((m.r[3],m.r[4]),(0xfffffffe,0xffffffff));self.assertEqual(m.r[31],BASE+12)
 def test_unsigned_multiply(self):
  m=run([r(25,1,2),r(18,rd=3),r(16,rd=4),r(8,31),0],{1:0xffffffff,2:2});self.assertEqual((m.r[3],m.r[4]),(0xfffffffe,1))
 def test_signed_loads_and_zero_register(self):
  m=Synthetic([i(32,1,2),i(33,1,3),0,i(9,0,0,7),r(8,31),0]);m.put(0x80180000,0xff80,2);m.call(BASE,{1:0x80180000});self.assertEqual((m.r[0],m.r[2],m.r[3]),(0,0xffffff80,0xffffff80))
 def test_unsupported_and_bad_geometry(self):
  for words in ([0xfc000000],[i(4,0,0,0),i(4,0,0,0)],[i(35,0,2,1)],[r(26,1,0)]):
   with self.assertRaises(ValueError):run(words)
  m=Synthetic([i(4,0,0,-1),0]);self.assertRaises(ValueError,m.call,BASE,None,10)
 def test_overflow_is_rejected_but_unsigned_wraps(self):
  for instruction in (i(8,1,2,1),r(32,1,2,3)):
   with self.assertRaises(ValueError):run([instruction,r(8,31),0],{1:0x7fffffff,2:1})
  m=run([i(9,1,2,1),r(8,31),0],{1:0xffffffff});self.assertEqual(m.r[2],0)
 def test_authenticated_source_and_current_bytes(self):
  boot=boot_source();self.assertRaises(ValueError,Machine,b'bad',((BASE,BASE+4),));m=Machine(boot,((BASE,BASE+4),));m.fetch(BASE);m.put(BASE,m.get(BASE)^1);self.assertRaises(ValueError,m.fetch,BASE);self.assertRaises(ValueError,m.fetch,BASE+4)
if __name__=='__main__':unittest.main()
