#!/usr/bin/env python3
# Private authored offline synthetic source test; no new license grant.
import json,unittest
from concrete_source import Machine,boot_source,ROOT
BOOT=boot_source()
SPANS=((0x800813b8,0x80081758),(0x8008ff00,0x800934fc),(0x800799e0,0x80079b3c))
META=0x80180000;MAP=0x80181000;WORK=0x80183000;ROSTER=0x80184000;ACTOR=10;ID=9

def fixture(dx=0,dy=-1,length=2):
 m=Machine(BOOT,SPANS);m.put(0x8013bd28,META);m.put(0x80152a38,MAP);m.put(0x8013bd2c,WORK);m.put(0x8013bd34,ROSTER)
 m.put(0x8013c13c,ACTOR,1);m.put(META+16*ACTOR,8,1);m.put(META+16*ACTOR+1,8,1);m.put(META+16*ACTOR+2,ID,1)
 m.mem[MAP-0x80000000:MAP-0x80000000+4096]=b'\xff'*4096;m.put(MAP+8*64+8,ACTOR,1)
 m.put(WORK+24,80,2);m.put(ROSTER+30*ID+24,80,2)
 m.put(0x8013bfa4,8,1);m.put(0x8013bfa5,8,1)
 x,y=8+dx*length,8+dy*length;m.put(0x801503ec,x,1);m.put(0x801503ed,y,1)
 # Explicit synthetic board dimensions and renderer viewport. No game fixture.
 m.put(0x801503dc,64,1);m.put(0x801503dd,64,1)
 m.put(0x801503de,0,1);m.put(0x801503df,0,1)
 for yy in range(64):
  for xx in range(64):m.put(0x801ce000+128*yy+2*xx,abs(xx-8)+abs(yy-8),2)
 m.put(0x80169618+64*y+x,5,1)
 m.put(0x8013bf78,0x80011aa3)
 return m,x,y

def selected(m):return bytes(m.mem[META-0x80000000+ACTOR*16:META-0x80000000+(ACTOR+1)*16])
def owned(m):return selected(m),bytes(m.mem[MAP-0x80000000:MAP-0x80000000+4096]),m.get(WORK+24,2),m.get(ROSTER+30*ID+24,2)

class Effects(unittest.TestCase):
 def test_destination_and_planner(self):
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   for length in (0,1,2,5):
    m,x,y=fixture(dx,dy,length);before=owned(m)
    self.assertEqual(m.call(0x80091eec),0x6002);self.assertEqual((m.get(0x8013bf90,1),m.get(0x8013bf91,1)),(x,y));self.assertEqual(owned(m),before)
    self.assertEqual(m.call(0x800925b8),0x6001);self.assertEqual(m.get(0x8013bf00),0x80168618);self.assertEqual(owned(m),before)
    direction={(1,0):8,(-1,0):4,(0,1):2,(0,-1):1}[dx,dy]
    self.assertEqual(bytes(m.mem[0x168618:0x168618+length+1]),bytes([direction]*length+[255]))
 def test_nonterminal_tick_terminal_cancel(self):
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   m,x,y=fixture(dx,dy,2);initial=owned(m);m.call(0x80091eec);m.call(0x800925b8)
   for step in range(2):
    self.assertEqual(m.call(0x80092638),0x5003)
    self.assertEqual(m.get(0x8013bf00),0x80168618+step+1)
    self.assertEqual((m.get(0x8013bf04,1),m.get(0x8013bf05,1)),(dx&255,dy&255))
    self.assertEqual(m.get(MAP+8*64+8,1),255)
    waits=0
    while True:
     raw=m.call(0x80092bb4)
     if raw==0x6001:break
     self.assertEqual(raw,0);waits+=1;self.assertLess(waits,20)
    self.assertEqual(selected(m)[:2],bytes([8+dx*(step+1),8+dy*(step+1)]))
   self.assertEqual(m.call(0x80092638),0x5001)
   self.assertEqual(selected(m)[:2],bytes([x,y]));self.assertEqual(m.get(MAP+y*64+x,1),ACTOR)
   self.assertEqual((m.get(WORK+24,2),m.get(ROSTER+30*ID+24,2)),(75,75))
   self.assertEqual(m.call(0x80093100),0x6001)
   expected=bytearray(initial[0]);expected[3]|=4
   self.assertEqual(owned(m),(bytes(expected),initial[1],80,80))
if __name__=='__main__':unittest.main()
