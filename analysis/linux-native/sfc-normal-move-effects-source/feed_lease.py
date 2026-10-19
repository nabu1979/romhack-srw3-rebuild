#!/usr/bin/env python3
# Private authored synthetic source-effect feed; no new license grant.
import struct,sys
from test_effects import fixture,selected,MAP,WORK,ROSTER,ACTOR,ID

def pack(m,op,raw):
 scalar=[op,raw,ACTOR,m.get(0x8013c13c,1),m.get(0x8013bfa4,1),m.get(0x8013bfa5,1),m.get(0x8013bf90,1),m.get(0x8013bf91,1),m.get(0x8013bf00),m.get(0x8013bf04,1),m.get(0x8013bf05,1),m.get(0x801503f0,2),m.get(0x801503f4,2),m.get(WORK+24,2),m.get(ROSTER+30*ID+24,2)]
 x,y=scalar[6:8];scalar.append(m.get(0x80169618+64*y+x,1) if x<64 and y<64 else 0)
 return struct.pack('<16I',*scalar)+selected(m)+bytes(m.mem[MAP-0x80000000:MAP-0x80000000+4096])+bytes(m.mem[0x168618:0x169618])

def cases():
 all_cases=[]
 for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
  for length in (0,1,2,5):
   for cost in (0,5,255):
    m,x,y=fixture(dx,dy,length);m.put(0x80169618+64*y+x,cost,1)
    frames=[pack(m,0,0),pack(m,1,0)] # caller qualification / original-origin writer precondition
    raw=m.call(0x80091eec);frames.append(pack(m,2,raw))
    frames.append(pack(m,3,0x5003)) # finite legal destination qualification precondition
    raw=m.call(0x800925b8);frames.append(pack(m,4,raw))
    while True:
     raw=m.call(0x80092638);frames.append(pack(m,5,raw))
     if raw==0x5001:break
     waits=0
     while True:
      raw=m.call(0x80092bb4);frames.append(pack(m,6,raw))
      if raw==0x6001:break
      waits+=1
      if waits>20:raise ValueError('synthetic interpolation bound')
    raw=m.call(0x80093100);frames.append(pack(m,7,raw))
    all_cases.append(frames)
 return all_cases
if __name__=='__main__':
 out=sys.stdout.buffer;values=cases();out.write(struct.pack('<I',len(values)))
 for frames in values:
  out.write(struct.pack('<I',len(frames)))
  for f in frames:out.write(f)
