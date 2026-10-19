#!/usr/bin/env python3
# Private authored offline source test; no new license grant.
"""Original MIPS over synthetic memory. No game process or save input."""
import sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from concrete_source import Machine,boot_source
META=0x80180000;MAP=0x80181000;WORK=0x80183000
LIST=0x80185000;MODE=0x80186000;TARGETS=0x80187000;ACTOR=10

def fixture():
 m=Machine(boot_source(),((0x80098430,0x8009857c),(0x8008cc18,0x8008d91c)))
 for a,v in ((0x8013bd28,META),(0x80152a38,MAP),(0x8013bd2c,WORK),(0x8013bd74,LIST),(0x8013bd3c,MODE),(0x8013bd78,TARGETS)) :m.put(a,v)
 m.put(0x8013c13c,ACTOR,1);m.put(META+16*ACTOR,8,1);m.put(META+16*ACTOR+1,8,1)
 m.put(MAP+8*64+8,ACTOR,1);m.put(LIST+256,1,1);m.put(LIST,0,2)
 m.put(0x8013bf78,0x8001181f) # Source command 92/00/07, original operand pointer.
 return m

def prefix(m,slot):
 # Evaluate the real post-movement weapon branch, stopping before target search.
 # This is a local branch proof, not a replacement for the full original helper.
 m.r=[0]*32;m.r[4]=slot;m.r[29]=0x801ff000;m.pending=None;m.steps=0;m.stores=[]
 pc=0x8008cf04
 while pc not in (0x8008cf78,0x8008d658):
  if m.steps>=100:raise ValueError('bounded source prefix')
  target=m.instruction(pc)
  if target is None:pc+=4
  else:m.instruction(pc+4,True);pc=target
 return pc

class Source(unittest.TestCase):
 def test_attack_callback_predicates(self):
  for second in (0,1):
   for marked in (0,0x08000000):
    for global_block in (0,0x80):
     for word in (0,0x400,0x1000,0x1400,62<<2,63<<2):
      m=fixture();m.put(META+16*ACTOR+4,marked);m.put(MODE+0xb6,global_block,1);m.put(WORK+50,word,2)
      before=bytes(m.mem)
      expected=int(not global_block and (second or not marked) and not(word&0x1000) and ((word>>2)&63) not in (62,63))
      self.assertEqual(m.call(0x80098430,{4:second}),expected)
      self.assertEqual(bytes(m.mem),before);self.assertEqual(m.stores,[])
  m=fixture();m.put(LIST+256,0,1);self.assertEqual(m.call(0x80098430,{4:1}),0)
  m=fixture();m.put(MAP+8*64+8,255,1);self.assertEqual(m.call(0x80098430,{4:1}),0)
  # First excluded entry followed by a legal entry must still expose Attack.
  m=fixture();m.put(LIST+256,2,1);m.put(LIST+2,2,2);m.put(WORK+50,0x1000,2)
  self.assertEqual(m.call(0x80098430,{4:1}),1)
 def test_moved_weapon_prefix(self):
  for marked in (0,0x08000000):
   for word in (0,0x400,0x1000,0x1400):
    for slot in (0,17):
     m=fixture();m.put(META+16*ACTOR+4,marked);m.put(WORK+20*slot+50,word,2)
     before=bytes(m.mem)
     self.assertEqual(prefix(m,slot),0x8008d658 if marked and not word&0x400 else 0x8008cf78)
     self.assertEqual(bytes(m.mem),before);self.assertEqual(m.stores,[])
 def test_no_targets_excludes_weapon_then_attack(self):
  for marked,postmove in ((0,0),(0x08000000,0),(0x08000000,0x400)):
   m=fixture();m.put(META+16*ACTOR+4,marked)
   # Type 2 follows the original no-target exit without extra helper calls.
   # Zero synthetic range-grid cells produce no target candidates.
   m.put(WORK+50,2|postmove,2)
   owned=bytes(m.mem[META-0x80000000:META-0x80000000+74*16])
   m.call(0x8008cc18,budget=200000)
   self.assertEqual(m.get(WORK+50,2),2|postmove|0x1000)
   self.assertEqual(m.get(TARGETS+1024,1),0)
   self.assertEqual(bytes(m.mem[META-0x80000000:META-0x80000000+74*16]),owned)
   self.assertEqual(m.call(0x80098430,{4:1}),0)
if __name__=='__main__':unittest.main()
