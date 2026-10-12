# SPDX-License-Identifier: MIT
"""Bounded original-handler interpreter tests, with MIPS-I load/branch delays.

Reads existing private pinned inputs; publishes only counts and hashes. It is not
an IRQ/GPU/CD scheduler model or a runtime equivalence claim.
"""
import hashlib, importlib.util, json, struct, sys
from pathlib import Path
from native_fades import generate, GATES, require
ROOT=Path(__file__).resolve().parents[3]
EXE=ROOT/'private/inputs/ps1-extracted/boot.exe'
RAM=ROOT/'episode-title/japanese-title-audio/private/av-01/background-entry.ram'
MASK=0xffffffff; STOP=0xbfcf0000; ARG=0x8013bf78; PHASE=0x8013bfa0; FLAG=0x80155800
X=generate()
def s32(v):return v-(1<<32)if v&0x80000000 else v
def s16(v):return v-65536 if v&32768 else v
class Machine:
 def __init__(self,ram,patches=None):
  self.ram=bytearray(ram);self.exe=EXE.read_bytes();self.patches=patches or {};self.writes=set();self.trace=[];self.steps=0
  require(hashlib.sha256(self.exe).hexdigest()=='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7','Original EXE identity')
 def code(self,a):
  if a in self.patches:return self.patches[a]
  if X['labels']['shim46']<=a<X['labels']['shim46']+len(X['helper']):return struct.unpack_from('<I',X['helper'],a-X['labels']['shim46'])[0]
  return struct.unpack_from('<I',self.exe,a-0x8000f800)[0]
 def read(self,a,n=4,signed=False):
  o=a&0x1fffffff;require(0<=o<=len(self.ram)-n,'RAM read range');return int.from_bytes(self.ram[o:o+n],'little',signed=signed)&MASK
 def write(self,a,v,n=4):
  o=a&0x1fffffff;require(0<=o<=len(self.ram)-n,'RAM write range');self.ram[o:o+n]=(v&((1<<(n*8))-1)).to_bytes(n,'little');self.writes.update(range(a,a+n))
 def call(self,entry):
  r=[(i*0x31415927+0x76543210)&MASK for i in range(32)];r[0]=0;r[29]=0x801f8000;r[31]=STOP;initial=list(r)
  pc,npc=entry,entry+4;lo=0x98374650;hi=0x12847632;pending=None
  while pc!=STOP:
   self.steps+=1;require(self.steps<3000000,'Instruction bound');w=self.code(pc);op,rs,rt,rd,sh,fn,imm=w>>26,w>>21&31,w>>16&31,w>>11&31,w>>6&31,w&63,w&65535;si=s16(imm);following=(npc+4)&MASK;loaded=None;dst=None;val=None
   if op==0:
    if fn==0:dst,val=rd,r[rt]<<sh
    elif fn==2:dst,val=rd,r[rt]>>sh
    elif fn==3:dst,val=rd,s32(r[rt])>>sh
    elif fn==8:following=r[rs]
    elif fn in (32,33):dst,val=rd,r[rs]+r[rt]
    elif fn==35:dst,val=rd,r[rs]-r[rt]
    elif fn==36:dst,val=rd,r[rs]&r[rt]
    elif fn==37:dst,val=rd,r[rs]|r[rt]
    elif fn==43:dst,val=rd,int(r[rs]<r[rt])
    elif fn==24:v=s32(r[rs])*s32(r[rt]);lo,hi=v&MASK,v>>32&MASK
    elif fn==18:dst,val=rd,lo
    elif fn==16:dst,val=rd,hi
    else:raise ValueError(('SPECIAL',hex(pc),hex(w)))
   elif op in (2,3):
    following=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
    if op==3:dst,val=31,pc+8
   elif op==1:
    require(rt in (0,1),'REGIMM');following=(pc+4+si*4)&MASK if (s32(r[rs])<0)==(rt==0)else following
   elif op in (4,5):following=(pc+4+si*4)&MASK if (r[rs]==r[rt])==(op==4)else following
   elif op==9:dst,val=rt,r[rs]+si
   elif op==10:dst,val=rt,int(s32(r[rs])<si)
   elif op==11:dst,val=rt,int(r[rs]<(si&MASK))
   elif op==12:dst,val=rt,r[rs]&imm
   elif op==13:dst,val=rt,r[rs]|imm
   elif op==15:dst,val=rt,imm<<16
   elif op in (32,33,35,36,37):
    n={32:1,33:2,35:4,36:1,37:2}[op];loaded=(rt,self.read((r[rs]+si)&MASK,n,op in (32,33)))
   elif op in (40,41,43):self.write((r[rs]+si)&MASK,r[rt],{40:1,41:2,43:4}[op])
   else:raise ValueError(('opcode',hex(pc),hex(w)))
   if pending and pending[0]!=dst:r[pending[0]]=pending[1]&MASK
   if dst is not None:r[dst]=val&MASK
   r[0]=0;pending=loaded;pc,npc=npc,following
  require(r[29]==initial[29]and r[31]==initial[31],'Original SP/RA restored')
  require(r[16:24]==initial[16:24]and r[28]==initial[28]and r[30]==initial[30],'Saved registers restored')
  self.last_gpr=r;self.last_hilo=[hi,lo];return r[2]
 def run(self,entry,arg,cmd,display,mutations):
  self.write(ARG,arg);self.write(PHASE,0);self.write(FLAG,self.read(FLAG)&~0x2001|display);self.write(arg-1,int.from_bytes(cmd,'little'),3)
  for a,v,n in mutations:self.write(a,v,n)
  self.writes.clear()
  for _ in range(32):
   ret=self.call(entry);self.trace.append([ret,self.read(PHASE),self.read(FLAG)])
   if ret==0x6002:return self
   require(ret==0,'Original return protocol')
  raise ValueError('Call bound')

def main():
 raw=RAM.read_bytes();require(len(raw)==0x200000,'Checkpoint geometry')
 for a,w in GATES.items():require(struct.unpack_from('<I',EXE.read_bytes(),a-0x8000f800)[0]==w,'Original hook gate')
 base=[(0x8013bd3c,0x8019b9c0,4),(0x8019b9d0,1,1),(0x8019b9d2,1,1),(0x80150d54,0,4),(0x80150d50,2,4),(0x801503d8,1,4),(0x80157b23,0,1),(0x80157c4f,0,1)]
 host46={0x800d99b8:0x10000004,0x800d99d8:0x34820001,0x800d99e0:0x24020010};host47={0x800d9c28:0x24030100,0x800d9c58:0x2403ffff}
 summary=[];cases=0
 for sub,entry,arg,depth,display,host in [(0x46,0x800d9954,0x80010c7e,0,0,host46),(0x46,0x800d9954,0x80010c90,0,1,host46),(0x47,0x800d9b48,0x801c182f,3,1,host47)]:
  setup=base+[(0x8013bf98,depth,4)]
  def compare(label,left,right,argument=arg,command=None,extra=[]):
   nonlocal cases
   cmd=command or bytes([0x70,sub,0x10]);a=Machine(raw,left).run(entry,argument,cmd,display,setup+extra);b=Machine(raw,right).run(entry,argument,cmd,display,setup+extra)
   require(a.trace==b.trace,'Phase/flags/return equality '+label);require(a.writes==b.writes,'Original-only write set '+label)
   # Stack is scratch; changes there remain disclosed rather than masked as whole-RAM equivalence.
   stack=range(0x1f7fd8,0x1f8000);diff=[i for i,(x,y)in enumerate(zip(a.ram,b.ram))if x!=y];require(all(i in stack for i in diff),'Only original stack scratch may differ '+label)
   require(a.last_gpr==b.last_gpr and a.last_hilo==b.last_hilo,'Full terminal GPR/HI/LO '+label);cases+=1
   summary.append({'site':hex(arg),'case':label,'calls':len(b.trace),'stack_byte_differences':len(diff),'original_steps':a.steps,'native_steps':b.steps})
  compare('accepted_short',host,X['patch_words'])
  negatives=[('depth',[(0x8013bf98,depth+1,4)]),('state_pointer',[(0x8013bd3c,0x8019b9c4,4)]),('map',[(0x8019b9d0,2,1)]),('selector',[(0x8019b9d2,2,1)]),('CD_pending',[(0x80150d54,1,4)]),('CD_state',[(0x80150d50,1,4)]),('map_flag',[(0x801503d8,0,4)]),('overlay0',[(0x80157b23,1,1)]),('overlay1',[(0x80157c4f,1,1)])]
  for label,extra in negatives:compare('fallback_'+label,{},X['patch_words'],extra=extra)
  compare('fallback_address',{},X['patch_words'],argument=arg+0x100)
  compare('fallback_command_opcode',{},X['patch_words'],command=bytes([0x71,sub,0x10]))
  compare('fallback_command_sub',{},X['patch_words'],command=bytes([0x70,sub^1,0x10]))
  compare('fallback_operand',{},X['patch_words'],command=bytes([0x70,sub,0x20]))
 print(json.dumps({'passed':True,'cases':cases,'mips_branch_and_load_delays':True,'native_source_sha256':hashlib.sha256(Path(__file__).with_name('native_fades.py').read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256(X['helper']).hexdigest(),'tests':summary,'limits':['Fixed source memory within each handler call; IRQ-time changes of global ARG or other guard inputs are not modeled.','Palette math runs original instructions, but scheduler, GPU upload and CD/BGM output are outside this model.','Stack scratch differences are retained; this is not whole-RAM equality.']},indent=2))
if __name__=='__main__':main()
