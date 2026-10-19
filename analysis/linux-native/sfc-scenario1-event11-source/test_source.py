#!/usr/bin/env python3
# Private authored original-instruction tests; no new license grant.
import hashlib,json,sys,unittest
from pathlib import Path
from read_source import read_scenario
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
for name,digest in json.loads((HERE/'source-pins.json').read_text())['files'].items():
 if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('source pin '+name)
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from concrete_source import Machine
BASE=0x8019141c;EVENT=0x80192844
SPANS=((0x800c02a8,0x800c0664),(0x800697bc,0x80069810),(0x800c1f00,0x800c1f44),(0x800c21a4,0x800c2200),(0x800c06ac,0x800c088c),(0x800c1d34,0x800c1d6c),(0x800c8c9c,0x800c8f80),(0x800b4b78,0x800b4bcc),(0x800b48d8,0x800b4974),(0x800c1a58,0x800c1ae4))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
  _,data=read_scenario(ROOT/'private/decoded/SRW3_UI_20261013.bin')
  if hashlib.sha256(data).hexdigest()!='64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5':raise ValueError('resource')
  a=8+int.from_bytes(data[8:12],'little');z=12+int.from_bytes(data[12:16],'little')
  if (a,z)!=(0x23bc,0x4e3c):raise ValueError('bounds')
  cls.scene=data[a:z]
  if hashlib.sha256(cls.scene).hexdigest()!='2b816a321e8b20a5a2bd9d6a74d3c4b0ac62f6a140e4a42e6a65641c48d84ece':raise ValueError('scene')
 def machine(self):
  x=Machine(self.boot,SPANS);x.mem[BASE-0x80000000:BASE-0x80000000+len(self.scene)]=self.scene
  x.put(0x8013bd3c,0x80187000);x.put(0x80187012,1,1);x.put(0x8013bd40,BASE)
  x.put(0x8013bd38,0x8019a6b8);x.put(0x8013bd34,0x8019ac28);x.put(0x8013bd28,0x80199800)
  for i in range(74):x.put(0x80199800+16*i,255,1)
  x.put(0x8013bffc,62,1);x.put(0x8013bffd,7,1)
  return x
 def test_source_entry(self):
  x=self.machine();self.assertEqual(BASE+44+x.get(BASE+44),EVENT)
  self.assertEqual(x.get(0x8011dc08+0xeb*4),0x800c06ac)
  self.assertEqual(x.get(0x80122c64+4),0x800c0758)
  self.assertEqual(x.get(0x8011dc08+0xf0*4),0x800c1a58)
  self.assertEqual(x.get(0x80192862,2),0x03e7)
  for p,ids in ((0x80192844,(164,153)),(0x8019284e,(153,164)),(0x80192858,(169,181))):
   self.assertEqual((x.get(p+2,2),x.get(p+4,2)),ids)
 def test_non_dialogue_path(self):
  for depth in (0,1,2,15):
   x=self.machine();x.put(0x801564ac,0xffff);x.put(0x8013bf98,depth)
   x.put(0x8013bf78,0x8001700d);self.assertEqual(x.call(0x800c02a8),0x6002);self.assertEqual(x.get(0x80156488),EVENT)
   x.put(0x8013bf78,0x80017010);self.assertEqual(x.call(0x800c02a8),0xf000);self.assertEqual(x.get(0x801564ac),0xf0ff)
   for p in (0x80192844,0x8019284e,0x80192858):
    x.put(0x8013bf78,p+1);self.assertEqual(x.call(0x800c06ac),0x6005)
    self.assertEqual(x.get(0x8013bf78),p+1);self.assertEqual(x.get(0x801564ac),0xf1ff)
    q=p+6;x.put(0x8013bf78,q+1);self.assertEqual(x.call(0x800c1a58),0x6002)
    self.assertEqual(x.get(0x8013bf78),q+2);self.assertEqual(x.get(0x801564ac),0xf1ff)
   x.put(0x8013bf78,0x80192863);self.assertEqual(x.call(0x800c1f00),0xf000)
   self.assertEqual(x.get(0x80156488),0x80192863);self.assertEqual(x.get(0x8013bf78),0x80017012)
   self.assertEqual(x.get(0x8013bf98),depth);self.assertEqual(x.get(0x80150d08+4*depth),0);self.assertEqual(x.get(0x801564ac),0xf1ff)
 def test_matching_branch_is_other_path(self):
  for p,target in ((0x8019284a,0x80192864),(0x80192854,0x80192864),(0x8019285e,0x801928ad)):
   x=self.machine();x.put(0x801564ac,0xf0ff);x.put(0x8013bf78,p+1)
   self.assertEqual(x.call(0x800c1a58),0xf000);self.assertEqual(x.get(0x8013bf78),target)
if __name__=='__main__':unittest.main()
