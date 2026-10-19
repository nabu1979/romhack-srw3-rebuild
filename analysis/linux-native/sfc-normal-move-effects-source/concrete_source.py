#!/usr/bin/env python3
# Private authored offline synthetic source test; no new license grant.
"""Concrete, bounded MIPS-I evaluation of authenticated source over synthetic RAM.
No process attachment, save input, runtime logging, or device emulation exists.
"""
from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parents[2]
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
MASK=0xffffffff
STOP=0xf0000000

def sign(v,bits=32):
 v&=(1<<bits)-1
 return v-(1<<bits) if v>>(bits-1) else v

class Machine:
 def __init__(self,boot,spans):
  if hashlib.sha256(boot).hexdigest()!=BOOT_SHA:raise ValueError('source identity')
  self.boot=boot;self.spans=tuple(spans);self.mem=bytearray(0x200000)
  self.mem[0x10000:0x10000+len(boot)-0x800]=boot[0x800:]
  self.r=[0]*32;self.hi=self.lo=0;self.pending=None;self.stores=[];self.steps=0
 def offset(self,a,n):
  if not 0x80000000<=a<=0x80200000-n:raise ValueError('synthetic memory bounds '+hex(a))
  return a-0x80000000
 def get(self,a,n=4):
  o=self.offset(a,n)
  if n>1 and a%n:raise ValueError('unaligned synthetic read')
  return int.from_bytes(self.mem[o:o+n],'little')
 def put(self,a,v,n=4):
  o=self.offset(a,n)
  if n>1 and a%n:raise ValueError('unaligned synthetic write')
  self.mem[o:o+n]=(v&((1<<(8*n))-1)).to_bytes(n,'little')
 def fetch(self,pc):
  if pc&3 or not any(a<=pc<=b-4 for a,b in self.spans):raise ValueError('outside named source scope '+hex(pc))
  w=int.from_bytes(self.boot[pc-0x8000f800:pc-0x8000f800+4],'little')
  if self.get(pc)!=w:raise ValueError('source changed')
  return w
 def instruction(self,pc,delay=False):
  w=self.fetch(pc);r=self.r;op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;sh=w>>6&31;fn=w&63;im=w&65535
  x,y=r[rs],r[rt];writes={};load=None;target=None
  def wr(i,v):
   if i:writes[i]=v&MASK
  def signed(v):
   if not -(1<<31)<=v<(1<<31):raise ValueError('signed arithmetic overflow')
   return v
  if op==0:
   if fn==0:wr(rd,y<<sh)
   elif fn==2:wr(rd,y>>sh)
   elif fn==3:wr(rd,sign(y)>>sh)
   elif fn==4:wr(rd,y<<(x&31))
   elif fn==6:wr(rd,y>>(x&31))
   elif fn==7:wr(rd,sign(y)>>(x&31))
   elif fn in (8,9):
    target=x
    if fn==9:wr(rd,pc+8)
   elif fn==16:wr(rd,self.hi)
   elif fn==18:wr(rd,self.lo)
   elif fn==17:self.hi=x
   elif fn==19:self.lo=x
   elif fn in (24,25):
    v=(sign(x)*sign(y) if fn==24 else x*y)&0xffffffffffffffff;self.lo=v&MASK;self.hi=v>>32
   elif fn in (26,27):
    if y==0:raise ValueError('synthetic division by zero')
    a,b=(sign(x),sign(y)) if fn==26 else (x,y)
    q=abs(a)//abs(b);q=-q if (a<0)!=(b<0) else q
    self.lo=q&MASK;self.hi=(a-q*b)&MASK
   elif fn in (32,33):wr(rd,signed(sign(x)+sign(y)) if fn==32 else x+y)
   elif fn in (34,35):wr(rd,signed(sign(x)-sign(y)) if fn==34 else x-y)
   elif fn==36:wr(rd,x&y)
   elif fn==37:wr(rd,x|y)
   elif fn==38:wr(rd,x^y)
   elif fn==39:wr(rd,~(x|y))
   elif fn==42:wr(rd,int(sign(x)<sign(y)))
   elif fn==43:wr(rd,int(x<y))
   else:raise ValueError('unsupported SPECIAL '+hex(pc)+' '+str(fn))
  elif op in (2,3):
   target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
   if op==3:wr(31,pc+8)
  elif op in (1,4,5,6,7):
   if op==1:
    if rt not in (0,1):raise ValueError('unsupported REGIMM')
    take=sign(x)<0 if rt==0 else sign(x)>=0
   else:take={4:x==y,5:x!=y,6:sign(x)<=0,7:sign(x)>0}[op]
   target=pc+4+4*sign(im,16) if take else pc+8
  elif op in (8,9):wr(rt,signed(sign(x)+sign(im,16)) if op==8 else x+sign(im,16))
  elif op==10:wr(rt,int(sign(x)<sign(im,16)))
  elif op==11:wr(rt,int(x<(sign(im,16)&MASK)))
  elif op==12:wr(rt,x&im)
  elif op==13:wr(rt,x|im)
  elif op==14:wr(rt,x^im)
  elif op==15:wr(rt,im<<16)
  elif op in (32,33,35,36,37):
   n={32:1,33:2,35:4,36:1,37:2}[op];v=self.get((x+sign(im,16))&MASK,n)
   load=(rt,(sign(v,n*8) if op in (32,33) else v)&MASK)
  elif op in (40,41,43):
   n={40:1,41:2,43:4}[op];a=(x+sign(im,16))&MASK;self.put(a,y,n);self.stores.append((pc,a,n))
  else:raise ValueError('unsupported opcode '+str(op)+' '+hex(pc))
  if delay and target is not None:raise ValueError('control instruction in delay slot')
  # R3000 load becomes visible after the next instruction consumes old operands.
  # A direct write by that instruction wins for the same destination register.
  if self.pending and self.pending[0] and self.pending[0] not in writes:r[self.pending[0]]=self.pending[1]
  for i,v in writes.items():r[i]=v
  self.pending=load;r[0]=0;self.steps+=1
  return target
 def call(self,entry,registers=None,budget=100000):
  self.r=[0]*32;self.r[28]=0x8013bcf0;self.r[29]=0x801ff000;self.r[31]=STOP
  if registers:
   for i,v in registers.items():self.r[i]=v&MASK
  self.pending=None;self.stores=[];self.steps=0;pc=entry
  while pc!=STOP:
   if self.steps>=budget:raise ValueError('source evaluation budget')
   target=self.instruction(pc)
   if target is None:pc+=4
   else:self.instruction(pc+4,True);pc=target
  if self.pending:raise ValueError('unresolved load at return')
  return self.r[2]

def boot_source():return (ROOT/'private/project/disc/SLPS_025.30').read_bytes()
