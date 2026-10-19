#!/usr/bin/env python3
# Private authored source verification; no new license grant.
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def verify():
 p=json.loads((HERE/'source-pins.json').read_text());n=0
 def need(ok,why):
  nonlocal n;n+=1
  if not ok:raise ValueError(why)
 for name,h in p['files'].items():need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,'file '+name)
 b=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
 def data(a,size):return b[a-0x8000f800:a-0x8000f800+size]
 def w(a):return int.from_bytes(data(a,4),'little')
 for s in p['spans']:
  a,z=int(s['begin'],16),int(s['end_exclusive'],16)
  need(hashlib.sha256(data(a,z-a)).hexdigest()==s['sha256'],'span '+s['name'])
 need(data(0x80011815,19)==bytes.fromhex('92000189000089010092000782010053000201'),'second menu source setup')
 need(w(0x801227a4)==0x80098430,'logical Attack callback')
 def ins(a,op,rs,rt,imm):
  x=w(a);need((x>>26,x>>21&31,x>>16&31,x&65535)==(op,rs,rt,imm&65535),'instruction '+hex(a))
 def branch(a,target):
  x=w(a);s=x&65535;s=s if s<32768 else s-65536
  need(x>>26 in (4,5) and a+4+4*s==target,'branch '+hex(a))
 ins(0x80098494,5,7,0,8);branch(0x80098494,0x800984b8)
 ins(0x8008cf20,15,0,3,0x800);branch(0x8008cf28,0x8008cf78)
 ins(0x8008cf50,12,2,2,1);need((w(0x8008cf4c)>>6)&31==10,'post-move weapon bit 10')
 branch(0x8008cf54,0x8008cf78);branch(0x8008cf70,0x8008d658)
 ins(0x8008cf6c,9,0,2,5);need(data(0x80011820,1)==b'\x07','finite actual mode is 7, not exception 5')
 ins(0x8008d674,36,2,2,1024);branch(0x8008d67c,0x8008d730)
 ins(0x8008d6a4,13,3,7,0x1000);ins(0x8008d6a8,41,2,7,50)
 ins(0x80098518,12,2,2,1);need((w(0x80098514)>>6)&31==12,'Attack consumes exclusion bit 12')
 branch(0x8009851c,0x80098538)
 need(not any(w(a)>>26 in (40,41,43) for a in range(0x80098430,0x8009857c,4)),'Attack callback has no stores')
 return {'source_checks':n,'game_execution':False,'save_inputs':False,'branch_only_scope':True,'native_ready':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
