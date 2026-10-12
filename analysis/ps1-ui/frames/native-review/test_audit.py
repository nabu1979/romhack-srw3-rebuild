#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Synthetic-only decisive tests. No original data bytes or execution."""
import copy,struct,unittest
import audit_native as a

class Gates(unittest.TestCase):
 def test_literal_decode(self):self.assertEqual(a.decode(bytes((0xa0,65,0,0,0)),a.DELTA),(b'A',5))
 def test_overlapping_short_decode(self):self.assertEqual(a.decode(bytes((0x82,65,255,0,0,0)),a.DELTA),(b'AAA',6))
 def test_truncated_decode(self):
  with self.assertRaises(ValueError):a.decode(bytes((0xa0,65)),a.DELTA)
 def test_invalid_backreference(self):
  with self.assertRaises(ValueError):a.decode(bytes((0,255)),a.DELTA)
 def test_address_bounds(self):
  with self.assertRaises(ValueError):a.read(b'12',a.DELTA-1,1)
 def test_primitive_roundtrip(self):
  b=struct.pack('<4I',1,2,3,4)+bytes(4);self.assertEqual(a.primitives(b),[(1,2,3,bytes(4))])
 def test_primitive_remainder(self):
  with self.assertRaises(ValueError):a.primitives(struct.pack('<4I',1,2,3,8)+bytes(4))
 def test_normalization_scope(self):
  self.assertEqual(a.normalize({'font':0x80038148,'other':0x80038148},{}),{'font':0x80037fa4,'other':0x80038148})
 def test_async_only_pc_allowance(self):
  b=[{'seq':1,'frame':2,'kind':'controller','pc':1,'down':True}];n=copy.deepcopy(b);n[0]['pc']=2
  self.assertEqual(a.compare_events(b,n,{})['asynchronous_pc_differences'],1)
  n[0]['down']=False
  with self.assertRaises(ValueError):a.compare_events(b,n,{})
 def test_fixed_instruction_pc_rejected(self):
  b=[{'seq':1,'frame':2,'kind':'vm_fetch','pc':1}];n=copy.deepcopy(b);n[0]['pc']=2
  with self.assertRaises(ValueError):a.compare_events(b,n,{})
 def test_capture_hard_gates(self):
  p=bytearray(148480);struct.pack_into('<H',p,(8*320)*2,1);pal=bytearray(16384);struct.pack_into('<H',pal,0x1262,7)
  m={'state':{'layers':{'0':{'active':False},'1':{'active':True}}}};args=(bytes(p),bytes(p),m,bytes(pal),bytes(pal),[(0,0,1)])
  self.assertEqual(a.capture_gate(*args)['borders'],1)
  for pos in [0,(8*320)*2,(20*320+8)*2]:
   bad=bytearray(p);bad[pos]^=1
   with self.assertRaises(ValueError):a.capture_gate(args[0],bad,*args[2:])
 def test_text_bidirectional_gate(self):
  p=bytearray(148480);pal=bytearray(16384);struct.pack_into('<H',pal,0x1262,7);m={'state':{'layers':{'0':{'active':False},'1':{'active':True}}}}
  for side in (0,1):
   b,n=bytearray(p),bytearray(p);struct.pack_into('<H',(b,n)[side],(20*320+64)*2,7)
   with self.assertRaises(ValueError):a.capture_gate(b,n,m,pal,pal,[])

if __name__=='__main__':unittest.main()
