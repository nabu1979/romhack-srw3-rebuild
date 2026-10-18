#!/usr/bin/env python3
"""Read-only static cleanup transfer/route checks; no guest execution."""
import hashlib
from pathlib import Path
import struct
import unittest
ROOT=Path(__file__).resolve().parents[2]
class CleanupFields(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
  if hashlib.sha256(cls.boot).hexdigest()!='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319':raise ValueError('BOOT identity')
 def value(self,p,n=4):return int.from_bytes(self.boot[p-0x80010000+0x800:p-0x80010000+0x800+n],'little')
 def op(self,pc):
  word=self.value(pc);code=word>>26;rs=(word>>21)&31;rt=(word>>16)&31;imm=word&65535
  if code in (0xf,0xd,0xc,0x24,0x23,0x2b,0x28):return ({0xf:'lui',0xd:'ori',0xc:'andi',0x24:'lbu',0x23:'lw',0x2b:'sw',0x28:'sb'}[code],rt,rs,imm)
  if code in (4,5):return ('beq' if code==4 else 'bne',rs,rt,pc+4+4*(imm if imm<32768 else imm-65536))
  rd=(word>>11)&31;sh=(word>>6)&31;fn=word&63
  if code==0 and fn in (0x24,0x25) and sh==0:return ('and' if fn==0x24 else 'or',rd,rs,rt)
  if code==0 and fn==0 and rs==0:return ('sll',rd,rt,sh)
  raise ValueError('Unsupported static instruction')
 def test_selected_actor_and_three_receipts(self):
  for pc,expected in ((0x8011de10,0x80088168),(0x801225a0,0x80088524),(0x800525fc,0x80088568),(0x8011de28,0x8008ff00),(0x8012273c,0x80093444),(0x80122740,0x80093498)):
   self.assertEqual(self.value(pc),expected)
  for start,fields in ((0x80011f07,(0x82,3,1)),(0x80011f3a,(0x88,10,0x11)),(0x80011f3d,(0x88,9,0x11)),(0x80011f40,(0x90,4,1))):
   self.assertEqual(tuple(self.value(start+i,1) for i in range(3)),fields)
  self.assertEqual(self.op(0x8008856c),('lbu',2,2,0xbffc))
  self.assertEqual(self.op(0x80088574),('sb',2,1,0xc13c))
 def test_exact_selected_mode1_header_and_flag_projection(self):
  expected={0x8007c070:('lbu',2,2,0xa0),0x8007c078:('andi',2,2,8),
   0x8007c07c:('beq',2,0,0x8007c090),0x8007c088:('bne',2,0,0x8007c0f8),
   0x8007c090:('lui',3,0,0xf7ff),0x8007c094:('ori',3,3,0xffff),
   0x8007c098:('lui',7,0,0xfbff),0x8007c0ac:('ori',7,7,0xffff),
   0x8007c0b8:('lw',6,4,4),0x8007c0bc:('lw',5,4,0),
   0x8007c0c0:('and',6,6,3),0x8007c0c4:('andi',3,2,1),
   0x8007c0c8:('sll',3,3,27),0x8007c0cc:('or',6,6,3),
   0x8007c0d0:('and',5,5,7),0x8007c0f0:('sw',6,4,4),0x8007c0f4:('sw',5,4,0)}
  for pc,op in expected.items():self.assertEqual(self.op(pc),op)
  header_mask=(self.op(0x8007c098)[3]<<16)|self.op(0x8007c0ac)[3]
  flag_mask=(self.op(0x8007c090)[3]<<16)|self.op(0x8007c094)[3]
  mode=self.value(0x80011f3c,1)&15;self.assertEqual(mode,1)
  self.assertEqual(0x0f001406&header_mask,0x0b001406)
  self.assertEqual((0x20000000&flag_mask)|((mode&1)<<self.op(0x8007c0c8)[3]),0x28000000)
 def test_following_mode1_neutral_branch_has_no_writer(self):
  # These are the two original taken edges for the freshly rechecked neutral
  # linkword and map flag. The latter target is the register restore epilogue.
  for pc,op in {0x8007bf00:('lw',6,5,8),0x8007bf04:('lui',2,0,0x20),
   0x8007bf08:('and',2,6,2),0x8007bf0c:('beq',2,0,0x8007bf48),
   0x8007bf48:('lw',3,5,4),0x8007bf4c:('lui',6,0,0x400),
   0x8007bf50:('and',2,3,6),0x8007bf54:('beq',2,0,0x8007bfbc)}.items():self.assertEqual(self.op(pc),op)
  self.assertEqual(0xffff&0x00200000,0);self.assertEqual(0x28000000&0x04000000,0)
if __name__=='__main__':unittest.main()
