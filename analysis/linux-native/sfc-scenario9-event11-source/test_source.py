#!/usr/bin/env python3
# Private authored source tests; no new license grant.
import hashlib,json,sys,unittest
from pathlib import Path
from read_source import read_scenario
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-dispatch-contract-v3'))
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from source_model import Model
from concrete_source import Machine
BASE=0x8019141c;EVENT=0x801928ca
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  for name,digest in json.loads((HERE/'source-pins.json').read_text())['files'].items():
   if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('dependency identity '+name)
  cls.boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
  where,data=read_scenario(ROOT/'private/decoded/SRW3_UI_20261013.bin')
  if where!=(232093,684344) or hashlib.sha256(data).hexdigest()!='64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5':raise ValueError('scenario identity')
  a=72+int.from_bytes(data[72:76],'little');z=76+int.from_bytes(data[76:80],'little')
  if (a,z)!=(0x15850,0x1824c):raise ValueError('scene bounds')
  cls.scene=data[a:z]
  class SceneModel(Model):
   def raw(self,a,n):
    if BASE<=a<=BASE+len(cls.scene)-n:return cls.scene[a-BASE:a-BASE+n]
    return super().raw(a,n)
  cls.model=SceneModel(cls.boot)
 def test_selector_and_entry(self):
  m=self.model
  self.assertEqual(m.word(0x8011d138+14*4),0x80010200)
  self.assertEqual(m.raw(0x80010200,17),b'\\THIRD\\3_SCE.BIN\0')
  self.assertEqual(int.from_bytes(self.boot[0x8013bd40-0x8000f800:0x8013bd44-0x8000f800],'little'),BASE)
  self.assertEqual(BASE+44+int.from_bytes(self.scene[44:48],'little'),EVENT)
  self.assertEqual(m.raw(EVENT,2),bytes((0xe7,3)))
  self.assertEqual(m.word(0x80122c9c+3*4),0x800c21a4)
 def test_concrete_select_push_yield(self):
  # Only named original MIPS routines, synthetic RAM, no runtime/saved-state input.
  x=Machine(self.boot,((0x800c02a8,0x800c0664),(0x800697bc,0x80069810),(0x800c1f00,0x800c1f44),(0x800c21a4,0x800c2200)))
  off=BASE-0x80000000;x.mem[off:off+len(self.scene)]=self.scene
  for depth in (0,1,2,15):
   x.put(0x8013bd3c,0x80187000);x.put(0x80187012,9,1);x.put(0x8013bd40,BASE)
   x.put(0x8013bf78,0x8001700d);x.put(0x801564ac,0)
   self.assertEqual(x.call(0x800c02a8),0x6002);self.assertEqual(x.get(0x80156488),EVENT)
   x.put(0x8013bf78,0x80017010);x.put(0x8013bf98,depth);x.put(0x801564ac,0xffff)
   self.assertEqual(x.call(0x800c02a8),0xf000)
   self.assertEqual(x.get(0x8013bf98),depth+1);self.assertEqual(x.get(0x80150d08+depth*4),0x80017012)
   self.assertEqual(x.get(0x8013bf78),EVENT);self.assertEqual(x.get(0x801564ac),0xf0ff)
   # VM dispatch consumes E7 opcode and passes operand EVENT+1 to its handler.
   x.put(0x8013bf78,EVENT+1)
   self.assertEqual(x.call(0x800c1f00),0xf000)
   self.assertEqual(x.get(0x80156488),EVENT+1);self.assertEqual(x.get(0x8013bf78),0x80017012)
   self.assertEqual(x.get(0x8013bf98),depth);self.assertEqual(x.get(0x80150d08+depth*4),0)
   self.assertEqual(x.get(0x801564ac),0xf1ff)
 def test_abstract_dispatch(self):
  m=self.model
  cases=[(0x8001700c,0x6002,0x8001700d,{(0x8013bd3c,4):0x80187000,(0x80187012,1):9,(0x8013bd40,4):BASE},[0x800697bc]),(0x8001700f,0xf000,EVENT,{(0x8013bf98,4):2,(0x80156488,4):EVENT},[]),(EVENT,0xf000,0x80017012,{(0x8013bf98,4):3,(0x80150d10,4):0x80017012},[])]
  for p,ret,operand,known,follow in cases:
   r=m.evaluate(m.word(0x8011dc08+4*m.raw(p,1)[0]),p,known=known,follow=follow)
   self.assertFalse(r['unknown_return']);self.assertFalse(r['unresolved']);self.assertFalse(r['opaque_calls'])
   self.assertEqual(r['returns'],[hex(ret)]);self.assertEqual({tuple(t['operand']) for t in r['terminals']},{(hex(operand),)})
if __name__=='__main__':unittest.main()
