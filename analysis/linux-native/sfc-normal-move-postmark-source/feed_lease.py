#!/usr/bin/env python3
# Private authored source-effect feed; no new license grant.
import struct,sys
from postmark import fixture,source_mark,META,ACTOR
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('old_feed',Path(__file__).resolve().parents[1]/'sfc-normal-move-effects-source/feed_lease.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);pack=old.pack

def cases():
 all_cases=[]
 for mode in (0,8):
  for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
   for length in (0,1,2,5):
    for cost in (0,5,255):
     m,x,y=fixture(dx,dy,length);m.put(0x80169618+64*y+x,cost,1)
     m.put(META+16*ACTOR+3,4,1)
     frames=[pack(m,0,0),pack(m,1,0)]
     frames.append(pack(m,2,m.call(0x80091eec)));frames.append(pack(m,3,0x5003))
     frames.append(pack(m,4,m.call(0x800925b8)))
     while True:
      raw=m.call(0x80092638);frames.append(pack(m,5,raw))
      if raw==0x5001:break
      waits=0
      while True:
       raw=m.call(0x80092bb4);frames.append(pack(m,6,raw))
       if raw==0x6001:break
       waits+=1
       if waits>20:raise ValueError('synthetic interpolation bound')
     raw=source_mark(m,mode)
     if raw!=0x6002:raise ValueError('original mark raw')
     frames.append(pack(m,9 if mode&8 else 8,raw))
     frames.append(pack(m,7,m.call(0x80093100)));all_cases.append(frames)
 return all_cases
if __name__=='__main__':
 values=cases();out=sys.stdout.buffer;out.write(struct.pack('<I',len(values)))
 for frames in values:
  out.write(struct.pack('<I',len(frames)))
  for frame in frames:out.write(frame)

