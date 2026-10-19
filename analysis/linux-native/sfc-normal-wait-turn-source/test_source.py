#!/usr/bin/env python3
# Private authored offline source tests; no new license grant.
import sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
sys.path.insert(0,str(ROOT/'public/sfc-normal-dispatch-contract-v3'))
from concrete_source import Machine,boot_source
from source_model import Model

class Source(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.boot=boot_source();cls.model=Model(cls.boot)
 def transition(self,script,raw,target,known=None):
  m=self.model;handler=m.word(0x8011dc08+4*m.raw(script,1)[0]);r=m.evaluate(handler,script,known=known or {})
  self.assertFalse(r['unknown_return']);self.assertFalse(r['unresolved']);self.assertIn(hex(raw),r['returns'])
  terms=[x for x in r['terminals'] if hex(raw) in x['raw']]
  self.assertTrue(terms)
  for term in terms:
   self.assertIsNotNone(term['operand'])
   for post in term['operand']:
    post=int(post,16);n=post
    if raw>>12==5:
     n=post+(raw&4095);n+=int.from_bytes(m.raw(n,2),'little',signed=True)
    elif raw>>12 in (6,8,13):n+=raw&4095
    elif raw!=0xf000:raise ValueError('unmodeled raw')
    self.assertEqual(n,target)
    q=m.evaluate(0x80069af4,script,known={(0x8013bf78,4):post},entry_regs={2:raw,16:0x80010490,17:0x8011dc08},stops=(0x80069ad4,0x80069d48))
    self.assertFalse(q['unresolved']);self.assertFalse(q['opaque_calls'])
    self.assertEqual({tuple(x['operand'] or []) for x in q['terminals']},{(hex(target+1),)})
 def test_wait_original_mapping_and_branch(self):
  m=Machine(self.boot,((0x8006aec8,0x8006af08),(0x8006a23c,0x8006a250)))
  m.put(0x8013c12c,2,1);m.put(0x8015616a,4,1);m.put(0x80152664,18,1)
  self.assertEqual(m.call(0x8006aec8),0x6001);self.assertEqual(m.get(0x8013c0fd,1),19)
  self.assertEqual(m.call(0x8006a23c),0x5026)
  self.transition(0x80011204,0x5026,0x80011263,{(0x8013c0fd,1):19})
  self.transition(0x80011263,0xf000,0x80012779)
  self.transition(0x80011276,0xf000,0x8001714e)
 def test_saved_logical_selection(self):
  # Actual D1/00, D1/01 helpers: no guessed initial role or AI decision.
  m=Machine(self.boot,((0x800b2084,0x800b20b0),))
  for value in (0,1,2,255):
   m.put(0x8013c0fd,value,1);m.put(0x8013c0fe,77,1)
   self.assertEqual(m.call(0x800b2084),0x6001);self.assertEqual(m.get(0x8013c0fe,1),value)
   m.put(0x8013c0fd,83,1)
   self.assertEqual(m.call(0x800b209c),0x6001);self.assertEqual(m.get(0x8013c0fd,1),value)
 def test_finite_ordinary_enemy_join(self):
  # One source-qualified ordinary branch. Other AI decisions are not coerced.
  steps=[(0x17355,0x6001,0x17357),(0x17357,0x6001,0x17359),
   (0x17359,0x5002,0x1737f),(0x1737f,0xf000,0x1741e),
   (0x1741e,0x6001,0x17421),(0x17421,0x6001,0x17423),
   (0x17423,0xf000,0x17383),(0x17383,0x6001,0x17385),
   (0x17385,0x5002,0x1738c),(0x1738c,0x6001,0x1738f),
   (0x1738f,0x6002,0x17392),(0x17392,0xd002,0x17395),
   (0x17395,0x5004,0x173a4),(0x173a4,0x6002,0x173a7),
   (0x173a7,0xd002,0x173aa),(0x173aa,0x6001,0x173ac),
   (0x173ac,0xf000,0x11ba5),(0x11ba5,0x5002,0x11c4f),
   (0x11c4f,0x5006,0x11c5a),(0x11c5a,0x5006,0x11c79)]
  for p,r,n in steps:self.transition(0x80000000+p,r,0x80000000+n,{(0x8013c0fd,1):1} if p in (0x17385,0x11ba5) else {})
  # Ordinary and special branches are distinct, despite a shared caller.
  self.transition(0x80011ba5,0x5004,0x80011e95,{(0x8013c0fd,1):2})
  self.assertEqual(self.model.word(0x8011dc08+0x89*4),0x800934f4)
  self.assertEqual(self.model.word(0x80122760+4*4),0x8009426c)
 def test_manual_selected_weapon_writer(self):
  m=Machine(self.boot,((0x80093bc4,0x80093c88),))
  # Real 89/02/01 command, real paging/list formula; synthetic UI data only.
  m.put(0x8013bf78,0x80011d8a);m.put(0x8013c0b8,0x80184000)
  m.put(0x80184004,1,1);m.put(0x80184005,8,1);m.put(0x8013bd74,0x80183000)
  for slot in (0,1,17):
   m.put(0x8013c12c,2,1);m.put(0x801575a2,1,1);m.put(0x8015616a,3,1);m.put(0x80183006,slot*2,2)
   m.put(0x8013c0ac,7,1);m.put(0x8013c0ad,255,1)
   self.assertEqual(m.call(0x80093bc4),0x6002)
   self.assertEqual(m.get(0x8013c0ac,1),7);self.assertEqual(m.get(0x8013c0ad,1),slot)
if __name__=='__main__':unittest.main()
