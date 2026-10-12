# SPDX-License-Identifier: MIT
"""Narrow MIPS-I contract machine with real branch/load delay scheduling.

Callees are adversarial ABI stubs, not game emulation. Optional original-EXE
comparison reads the supplied input; no copyrighted machine code is embedded.
"""
import collections,random,struct,unittest
from build_hook import generate,START,END,require
MASK=0xffffffff
GP=0x8013bcf0;VP=0x801670e8;RP=0x80151000;PAD=0x801557e0
CALLEES={0x80104fb8,0x80069758,0x800ea350,0x800e9d2c,0x800e9ad0,0x800e9e4c,0x80109750,0x800ee234,0x80109790}
def signed(v):return v-0x100000000 if v&0x80000000 else v
class Machine:
 def __init__(self,code,*,held=0,pressed=0,signal=0,threadpc=0x8016b928,initial_count=16,palette=1,dynamic=None):
  self.code=code;self.mem={};self.r=[0]+[0x44550000+i for i in range(1,32)];self.r[28]=GP;self.r[29]=0x801ffe00;self.r[31]=0x80004000
  self.initial=self.r[:];self.pc=START;self.branch=None;self.load=None;self.calls=[];self.steps=0;self.updates=0;self.render=0;self.signal=signal;self.threadpc=threadpc;self.dynamic=dynamic;self.vm_visits=0;self.endpoint=[]
  self.put(GP+0x370,0);self.put(GP+0x374,VP);self.put(GP+0x314,RP);self.put(VP,initial_count,2);self.put(VP+0xa24,palette,2);self.put(VP+0xa38,0x80160000);self.put(VP+0xf4,threadpc)
  self.put(RP+12,0x80152000);self.put(RP+20,0x80153000);self.put(RP+28,0x80154000);self.put(PAD+2,pressed,2);self.put(PAD+4,held,2)
 def put(self,a,v,n=4):
  for i in range(n):self.mem[(a+i)&MASK]=(v>>(8*i))&255
 def get(self,a,n=4):return sum(self.mem.get((a+i)&MASK,0)<<(8*i)for i in range(n))
 def callee(self):
  pc=self.pc;args=self.r[4:8];self.calls.append((pc,tuple(args[:3]if pc==0x80109790 else args[:2]if pc in (0x80104fb8,0x80069758,0x80109750)else [])))
  if pc==0x800ea350:
   self.vm_visits+=1;self.calls[-1]=(pc,(self.get(GP+0x368),))
   if self.dynamic:self.dynamic(self)
  if pc==0x800e9e4c:
   self.updates+=1;vp=self.get(GP+0x374);self.put(vp+0xa28,self.signal);self.put(vp+0xf4,self.threadpc);self.endpoint.append(self.r[29])
  if pc==0x800ee234:self.render+=1
  # Emulate an ABI-compliant callee with hostile caller-saved outputs.
  for i in list(range(1,16))+[24,25]:self.r[i]=(0xabc00000+pc+i)&MASK
  self.pc=self.r[31]
 def run(self,limit=20000):
  while self.pc!=self.initial[31]:
   self.steps+=1;require(self.steps<=limit,'Execution step bound')
   if self.pc in CALLEES:
    require(self.load is None and self.branch is None,'Pending delay at callee boundary');self.callee();continue
   require(START<=self.pc<START+len(self.code)and self.pc%4==0,'PC outside owned callback')
   w=struct.unpack_from('<I',self.code,self.pc-START)[0];op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63;sh=w>>6&31;imm=w&65535;im=imm-65536 if imm&32768 else imm
   oldbranch=self.branch;oldload=self.load;self.branch=None;self.load=None;writes={}
   def wr(r,v):
    if r:writes[r]=v&MASK
   def br(dest):
    require(oldbranch is None,'Control transfer in delay slot');self.branch=dest&MASK
   x,y=self.r[rs],self.r[rt]
   if op==0:
    if fn==0:wr(rd,y<<sh)
    elif fn==2:wr(rd,y>>sh)
    elif fn==3:wr(rd,signed(y)>>sh)
    elif fn==8:br(x)
    elif fn==33:wr(rd,x+y)
    elif fn==36:wr(rd,x&y)
    elif fn==37:wr(rd,x|y)
    elif fn==38:wr(rd,x^y)
    elif fn==42:wr(rd,int(signed(x)<signed(y)))
    else:raise ValueError('Unsupported SPECIAL')
   elif op in (2,3):
    if op==3:wr(31,self.pc+8)
    br((self.pc+4)&0xf0000000|(w&0x3ffffff)<<2)
   elif op in (4,5,6,7):
    taken={4:x==y,5:x!=y,6:signed(x)<=0,7:signed(x)>0}[op];br(self.pc+4+im*4 if taken else self.pc+8)
   elif op==9:wr(rt,x+im)
   elif op==10:wr(rt,int(signed(x)<im))
   elif op==12:wr(rt,x&imm)
   elif op==13:wr(rt,x|imm)
   elif op==15:wr(rt,imm<<16)
   elif op in (33,35,37):
    val=self.get((x+im)&MASK,4 if op==35 else 2)
    if op==33 and val&32768:val|=0xffff0000
    self.load=(rt,val)
   elif op==43:self.put((x+im)&MASK,y)
   else:raise ValueError('Unsupported opcode')
   if oldload and oldload[0]not in writes:self.r[oldload[0]]=oldload[1]
   for r,v in writes.items():self.r[r]=v
   self.r[0]=0;self.pc=oldbranch if oldbranch is not None else self.pc+4
  require(self.branch is None and self.load is None,'Pending state at callback return')
  require(all(self.r[i]==self.initial[i]for i in list(range(16,24))+[28,29,30,31]),'Callee-save/SP/RA contract')
  require(len(set(self.endpoint))<=1,'Stack changes across inner updates')
  require(self.updates<=2 and self.render<=1,'Callback update/render bound')
  return self
class NativeTests(unittest.TestCase):
 def test_size(self):self.assertEqual(len(generate()[0]),END-START)
 def test_policy(self):
  code=generate()[0]
  for held in (0,8,0x20,0x28,0x800,0x808,0x828,0x090f):
   for pressed in (0,8,0x20,0x800,0x820):
    for signal in (0,1,5,7):
     for pc in (0x8016b928,0x8016b939,0x8016b93c,0x8016b93e,0x8016b925,0):
      m=Machine(code,held=held,pressed=pressed,signal=signal,threadpc=pc).run()
      direct=held&0x90f==0x90f
      extra=bool(held&8 and not (held|pressed)&0x820 and signal==0 and pc==0x8016b928 and not direct)
      self.assertEqual(m.updates,0 if direct else 1+extra);self.assertEqual(m.render,0 if direct else 1)
 def test_dynamic_count(self):
  def change(m):
   if m.vm_visits==1:m.put(VP,3,2)
  m=Machine(generate()[0],dynamic=change).run();self.assertEqual(m.vm_visits,3)
 def test_dynamic_pointer(self):
  new=VP+0x2000
  def change(m):
   if m.vm_visits==1:
    m.put(GP+0x374,new);m.put(new,2,2);m.put(new+0xa24,0,2)
  m=Machine(generate()[0],dynamic=change).run();self.assertEqual([x[1][0]for x in m.calls if x[0]==0x800ea350],[VP+4,new+20])
 def test_count_and_palette(self):
  for count in (-1,0,1,2,16,31):
   for palette in (0,1):
    m=Machine(generate()[0],initial_count=count,palette=palette).run();self.assertEqual(m.vm_visits,max(count,0));ps=[x[1]for x in m.calls if x[0]==0x80109750]
    self.assertEqual(ps,[(0x80152000+d,0x80160000+24*i)for i,d in enumerate((12,12,20,20))]if palette else [])
 def test_stale_pc_inactive(self):
  for count in range(16):
   m=Machine(generate()[0],held=8,initial_count=count).run();self.assertEqual(m.updates,1)
 def test_loop_bound_negative(self):
  b,rows,labels=generate();bad=bytearray(b)
  # Remove the first endpoint's extra-used guard. Infinite re-entry is caught.
  i=next(i for i,r in enumerate(rows)if r['asm']=='or v0,v0,t2');struct.pack_into('<I',bad,4*i,0)
  with self.assertRaisesRegex(ValueError,'Execution step bound'):Machine(bytes(bad),held=8).run(3000)
if __name__=='__main__':unittest.main()
