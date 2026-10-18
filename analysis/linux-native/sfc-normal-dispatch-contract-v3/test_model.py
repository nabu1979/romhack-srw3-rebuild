#!/usr/bin/env python3
# Private authored offline tests; no new license grant.
import unittest
from source_model import Model, singleton, accesses
BASE=0x80020000;SCRIPT=0x80012000;STOP=0x80069af4

def r(rs,rt,rd,fn,sh=0):return rs<<21|rt<<16|rd<<11|sh<<6|fn

def i(op,rs,rt,imm):return op<<26|rs<<21|rt<<16|(imm&65535)

def j(op,target):return op<<26|(target>>2&0x3ffffff)

class Synthetic(Model):
 def __init__(self,words):self.code={BASE+4*n:w for n,w in enumerate(words)}
 def raw(self,a,n):
  if a==SCRIPT and n==1:return b'\x51'
  if a in self.code and n==4:return self.code[a].to_bytes(4,'little')
  return None

def evaluate(words,**kw):return Synthetic(words).evaluate(BASE,SCRIPT,**kw)

class Tests(unittest.TestCase):
 def test_delay_slot_return_overwrite(self):
  x=evaluate([i(9,0,2,4),i(4,2,0,2),i(9,0,2,0x6001),r(31,0,0,8),0])
  self.assertEqual(x['returns'],['0x6001'])
 def test_branch_uses_pre_delay_condition(self):
  x=evaluate([i(9,0,2,0),i(4,2,0,2),i(9,0,2,0x6001),i(9,0,2,0x6002),r(31,0,0,8),0])
  self.assertEqual(x['returns'],['0x6001'])
 def test_jalr_captures_target_before_delay(self):
  target=BASE+7*4
  words=[i(15,0,8,target>>16),i(13,8,8,target&65535),r(8,0,31,9),i(9,0,8,0),j(2,STOP),0,0,i(9,0,2,0x6003),r(31,0,0,8),0]
  self.assertEqual(evaluate(words,follow=[target])['returns'],['0x6003'])
 def test_destructive_slti_is_not_index_relation(self):
  x=evaluate([i(9,0,2,7),i(11,2,2,3),i(4,2,0,2),0,i(9,0,2,99),r(31,0,0,8),i(9,0,2,0x6002)])
  self.assertEqual(x['returns'],['0x6002'])
 def test_non_destructive_slti_relation(self):
  words=[i(12,4,4,7),i(11,4,2,3),i(4,2,0,3),0,r(4,0,2,33),r(31,0,0,8),0,r(31,0,0,8),i(9,0,2,99)]
  self.assertEqual(evaluate(words)['returns'],['0x0','0x1','0x2','0x63'])
 def test_no_backward_load_inference_across_jump(self):
  # The skipped load cannot establish a memory fact merely because it is close.
  words=[j(2,BASE+12),0,i(35,4,8,0),i(4,8,0,2),0,i(9,0,2,1),r(31,0,0,8),0]
  x=evaluate(words);self.assertTrue(x['unknown_return'])
 def test_load_delay_rejected(self):
  with self.assertRaisesRegex(ValueError,'load-delay'):
   evaluate([i(35,4,2,0),r(2,0,3,33),r(31,0,0,8),0])
 def test_load_delay_in_jump_slot_rejected(self):
  with self.assertRaisesRegex(ValueError,'load-delay'):
   evaluate([j(2,BASE+12),i(35,4,2,0),0,r(2,0,3,33),r(31,0,0,8),0])
 def test_load_with_independent_delay(self):
  x=evaluate([i(15,0,4,0x8014),i(35,4,2,0),0,r(31,0,0,8),0],known={(0x80140000,4):0x6001})
  self.assertEqual(x['returns'],['0x6001'])
 def test_signed_exact_memory(self):
  x=evaluate([i(15,0,4,0x8014),i(32,4,2,0),0,r(31,0,0,8),0],known={(0x80140000,1):255})
  self.assertEqual(x['returns'],['0xffffffff'])
 def test_signextended_mask_is_not_return(self):
  x=evaluate([i(9,0,2,0xdfff),r(31,0,0,8),i(9,0,2,0x6002)])
  self.assertEqual(x['returns'],['0x6002'])
 def test_unknown_call_recorded_not_claimed_proven(self):
  x=evaluate([j(3,0x80030000),0,j(2,STOP),i(9,0,2,0x6001)])
  self.assertEqual(x['opaque_calls'],['0x80030000']);self.assertEqual(x['returns'],['0x6001'])
 def test_break_rejects_success(self):
  x=evaluate([13,r(31,0,0,8),i(9,0,2,0x6001)])
  self.assertEqual(x['returns'],[]);self.assertEqual(x['source_break_paths'],[hex(BASE)])
 def test_empty_loop_is_unresolved(self):
  x=evaluate([j(2,BASE),0]);self.assertEqual(x['returns'],[]);self.assertIn('no reachable return established',x['unresolved'])
 def test_branch_relation_survives_boolean_delay_write(self):
  words=[i(12,4,4,7),i(11,4,2,3),i(4,2,0,3),i(9,0,2,99),r(4,0,2,33),r(31,0,0,8),0,r(31,0,0,8),i(9,0,2,99)]
  self.assertEqual(evaluate(words)['returns'],['0x0','0x1','0x2','0x63'])
 def test_memory_origin_store_alias(self):
  for offset,expected in ((0,'0x7'),(4,'0x0')):
   words=[i(15,0,4,0x8014),i(9,0,9,7),i(35,4,8,0),0,i(4,8,0,4),i(43,4,9,offset),i(9,0,2,99),j(2,STOP),0,i(35,4,2,0),0,r(31,0,0,8),0]
   self.assertEqual(evaluate(words)['returns'],[expected,'0x63'] if int(expected,16)<99 else ['0x63',expected])
 def test_original_identity_mandatory(self):
  with self.assertRaisesRegex(ValueError,'BOOT identity'):Model(bytes(1232896))
if __name__=='__main__':unittest.main()
