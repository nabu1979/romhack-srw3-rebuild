#!/usr/bin/env python3
# Private authored static tests; no new license grant.
import hashlib,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for name,digest in json.loads((Path(__file__).parent/'source-pins.json').read_text())['files'].items():
 if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('source pin '+name)
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from concrete_source import Machine
class Copied(Machine):
 def fetch(self,pc):
  if 0x8015d9b4<=pc<0x8015e134:
   source=pc-0x8015d9b4+0x8013c080
   if not (0x8013c178<=source<0x8013c1dc or 0x8013c3b0<=source<0x8013c3b8):raise ValueError('outside finite file14 helper')
   return int.from_bytes(self.boot[source-0x8000f800:source-0x8000f800+4],'little')
  return super().fetch(pc)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
  if hashlib.sha256(cls.boot).hexdigest()!='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319':raise ValueError('BOOT identity')
 def test_bootstrap_copy_contract(self):
  x=Machine(self.boot,((0x8013c008,0x8013c034),))
  pc=0x8013c008
  while pc!=0x8013c034:
   if x.steps>3000:self.fail('budget')
   target=x.instruction(pc)
   if target is None:pc+=4
   else:x.instruction(pc+4,True);pc=target
  self.assertEqual(x.mem[0x15d9b4:0x15e134],self.boot[0x12c880:0x12d000])
 def test_file14_no_index_override(self):
  for index in (0,9,255):
   for table in (0xffffffff,0x80182000):
    x=Copied(self.boot,());x.r[29]=0x801ff000;x.r[4]=14;x.r[6]=index;x.r[8]=table
    for r in range(14,20):x.r[r]=0x12340000+r
    before=x.r[:];pc=0x8015daac
    while pc!=0x8005904c:
     if x.steps>60:self.fail('budget')
     target=x.instruction(pc)
     if target is None:pc+=4
     else:x.instruction(pc+4,True);pc=target
    self.assertEqual(x.r[8],table);self.assertEqual(x.r[2],0xffffffff)
    self.assertEqual(x.r[29],before[29]);self.assertEqual(x.r[14:20],before[14:20])
    self.assertTrue(all(0x801fefe8<=a<0x801ff000 for _,a,_ in x.stores))
if __name__=='__main__':unittest.main()
