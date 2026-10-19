#!/usr/bin/env python3
# Private authored original-instruction tests; no new license grant.
"""Authenticated original instructions over newly allocated synthetic RAM only."""
import sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from test_effects import fixture,META,MAP,WORK,ROSTER,ACTOR,ID,owned,selected
MODE=0x80186000

def source_mark(m,mode):
 m.spans+=((0x8007c064,0x8007c100),)
 m.put(0x8013bd3c,MODE);m.put(MODE+0xa0,mode,1)
 m.put(0x8013bf78,0x800111fa)
 return m.call(0x8008ff00)

class PostMark(unittest.TestCase):
 def test_all_mode_bytes_actor_bounds_and_record_bits(self):
  for mode in range(256):
   for actor in (0,10,73):
    for flags in (0,4,8,255):
     m,_,_=fixture();m.put(0x8013c13c,actor,1)
     for i in range(74*16):m.put(META+i,(i*53+mode)&255,1)
     m.put(META+16*actor+3,flags,1);m.put(META+16*actor+7,255-flags,1)
     before=bytes(m.mem[META-0x80000000:META-0x80000000+74*16]);expect=bytearray(before)
     if not mode&8:expect[16*actor+3]&=~4;expect[16*actor+7]|=8
     board=bytes(m.mem[MAP-0x80000000:MAP-0x80000000+4096]);energy=(m.get(WORK+24,2),m.get(ROSTER+30*ID+24,2))
     self.assertEqual(source_mark(m,mode),0x6002)
     self.assertEqual(m.get(0x8013bf78),0x800111fa)
     self.assertEqual(bytes(m.mem[META-0x80000000:META-0x80000000+74*16]),bytes(expect))
     self.assertEqual(bytes(m.mem[MAP-0x80000000:MAP-0x80000000+4096]),board)
     self.assertEqual((m.get(WORK+24,2),m.get(ROSTER+30*ID+24,2)),energy)
     self.assertEqual(m.get(MODE+0xa0,1),mode)
     self.assertEqual(m.get(0x8013c13c,1),actor)
     # Only the dispatcher operand store, two stack saves and the exact two
     # actor words may be written. The helper's skipped branch has no actor store.
     actor_writes=[(pc,a,n) for pc,a,n in m.stores if META<=a<META+74*16]
     expected=[] if mode&8 else [(0x8007c0f0,META+16*actor+4,4),(0x8007c0f4,META+16*actor,4)]
     self.assertEqual(actor_writes,expected)
 def test_mark_then_original_cancel(self):
  for mode in (0,8,247,255):
   m,x,y=fixture(0,-1,2);m.put(META+16*ACTOR+3,4,1)
   m.call(0x80091eec);m.call(0x800925b8)
   while m.call(0x80092638)==0x5003:
    while m.call(0x80092bb4)==0:pass
   before=owned(m);self.assertEqual(source_mark(m,mode),0x6002)
   after=owned(m);expect=bytearray(before[0])
   if not mode&8:expect[3]&=~4;expect[7]|=8
   self.assertEqual(after[0],bytes(expect))
   self.assertEqual(m.call(0x80093100),0x6001)
   expect[0]=expect[1]=8;expect[3]|=4
   self.assertEqual(selected(m),bytes(expect));self.assertEqual(m.get(MAP+8*64+8,1),ACTOR)
   self.assertEqual((m.get(WORK+24,2),m.get(ROSTER+30*ID+24,2)),(80,80))
if __name__=='__main__':unittest.main()
