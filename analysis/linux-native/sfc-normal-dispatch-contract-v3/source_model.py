#!/usr/bin/env python3
# Private authored offline source model; no new license grant.
"""Bounded MIPS-I source evaluation. Never attaches to a guest or reads a save."""
from pathlib import Path
from collections import deque
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
MASK=0xffffffff
UNKNOWN=None
MAX_SET=512
BOOT_SHA='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
def singleton(x):return frozenset((x&MASK,))
def joined(a,b):
 if a==b:return a
 if a==frozenset():return b
 if b==frozenset():return a
 if a is None or b is None:return None
 c=a|b;return c if len(c)<=16 else None
def unary(a,fn):return None if a is None else frozenset(fn(x)&MASK for x in a)
def binary(a,b,fn):
 if a is None or b is None or len(a)*len(b)>MAX_SET:return None
 c=frozenset(fn(x,y)&MASK for x in a for y in b);return c if len(c)<=MAX_SET else None
def signed(x):return x if x<0x80000000 else x-0x100000000
def imm16(x):return x if x<0x8000 else x-0x10000
def bitand(a,b):
 if a is None and b is not None and len(b)==1:
  mask=next(iter(b));bits=[1<<i for i in range(32) if mask>>i&1]
  if len(bits)<=9:
   vals={0}
   for bit in bits:vals|={x|bit for x in vals}
   return frozenset(vals)
 if b is None:return bitand(b,a) if a is not None else None
 return binary(a,b,lambda x,y:x&y)
def accesses(w):
 """Integer register read/write sets, also used to reject load-delay hazards."""
 op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63
 if not w:return set(),set()
 if op==0:
  if fn in (0,2,3):return {rt},{rd}
  if fn in (4,6,7,32,33,34,35,36,37,38,39,42,43):return {rs,rt},{rd}
  if fn==8:return {rs},set()
  if fn==9:return {rs},{rd}
  if fn in (16,18):return set(),{rd}
  if fn in (17,19):return {rs},set()
  if fn in (24,25,26,27):return {rs,rt},set()
  return set(),set()
 if op==2:return set(),set()
 if op==3:return set(),{31}
 if op in (1,6,7):return {rs},set()
 if op in (4,5):return {rs,rt},set()
 if op in (8,9,10,11,12,13,14):return {rs},{rt}
 if op==15:return set(),{rt}
 if op in (32,33,34,35,36,37,38):return {rs},{rt}
 if op in (40,41,42,43,46):return {rs,rt},set()
 raise ValueError('unknown instruction register effects')

def clear_facts(mem,writes):
 for i in writes:
  mem.pop((-1-i,0),None);mem.pop((-100-i,0),None)
 for key,val in list(mem.items()):
  if -131<=key[0]<=-100 and val is not None and any(x>>33 in writes for x in val):mem.pop(key)

def clear_memory_origins(mem,addresses=None,n=0):
 for key,value in list(mem.items()):
  if -32<=key[0]<=-1:
   if addresses is None or value is None or any((fact>>3)<a+n and a<(fact>>3)+(fact&7) for fact in value for a in addresses):mem.pop(key)

class Model:
 def __init__(self,boot,asset=b''):
  if hashlib.sha256(boot).hexdigest()!=BOOT_SHA:raise ValueError('BOOT identity')
  self.boot=boot;self.asset=asset
  carrier=boot[0x12cbcc:0x12cbcc+244]
  if hashlib.sha256(carrier).hexdigest()!='442b82374b5956e778449c48f2d6b8e4c8ecfdaa34cc447c62ccd2508b847cad':raise ValueError('copied VM-scope identity')
  self.scope=carrier
 def raw(self,a,n):
  if 0x8015dd00<=a<=0x8015dd00+len(self.scope)-n:return self.scope[a-0x8015dd00:a-0x8015dd00+n]
  if 0x80010000<=a<=0x80130000-n:return self.boot[a-0x8000f800:a-0x8000f800+n]
  if 0x801c0000<=a<=0x801c0000+len(self.asset)-n:return self.asset[a-0x801c0000:a-0x801c0000+n]
  return None
 def word(self,a):
  raw=self.raw(a,4)
  if raw is None or len(raw)!=4:raise ValueError('instruction outside authenticated source '+hex(a))
  return int.from_bytes(raw,'little')
 def load(self,mem,addresses,n,sign=False):
  if addresses is None:return None
  out=frozenset()
  for a in addresses:
   if (a,n) in mem:
    v=mem[a,n]
    if sign:v=unary(v,lambda x:x-(1<<(n*8)) if x>>(n*8-1) else x)
   elif any(b<=a and a+n<=b+width for b,width in mem):
    b,width=next((b,width) for b,width in mem if b<=a and a+n<=b+width)
    v=unary(mem[b,width],lambda x:(x>>(8*(a-b)))&((1<<(8*n))-1))
    if sign:v=unary(v,lambda x:x-(1<<(n*8)) if x>>(n*8-1) else x)
   else:
    raw=self.raw(a,n);v=None if raw is None else singleton(int.from_bytes(raw,'little',signed=sign))
   out=joined(out,v)
  return out
 def store(self,mem,addresses,n,value):
  if addresses is None:return
  for a in addresses:
   v=unary(value,lambda x:x&((1<<(8*n))-1))
   if len(addresses)>1:v=joined(mem.get((a,n)),v)
   for key in list(mem):
    b,width=key
    if a<b+width and b<a+n:del mem[key]
   mem[a,n]=v
 def evaluate(self,entry,script,follow=(),known=None,budget=50000,entry_regs=None,stops=(0x80069af4,)):
  # Callee scope: original command and explicitly selected constructors. Other
  # calls are recorded as unresolved side-effect dependencies, never executed.
  r=[None]*32;r[0]=singleton(0);r[29]=singleton(0x801ff000);r[28]=singleton(0x8013bcf0);r[31]=singleton(0x80069af4)
  if entry_regs:
   for i,v in entry_regs.items():r[i]=singleton(v)
  initial={(0x8013bf78,4):singleton(script+1),(0x8013bf7c,4):singleton(self.raw(script,1)[0])}
  initial[(0x8013c0fd,1)]=frozenset(range(256))
  if known:initial.update({k:singleton(v) for k,v in known.items()})
  queue=deque([(entry,tuple(r),initial)]);seen={};returns=set();offsets=set();unknown_returns=False;calls=set();stores=set();steps=0;unresolved=[];terminals=[];traps=set()
  follow=set(follow)
  def state_key(pc,regs):
   # Original 19-entry first-menu capability-check loop. Keeping its concrete
   # iteration counter avoids losing the source-bounded table cursor relation.
   return (pc,regs[16]) if 0x800994d0<=pc<0x80099588 and regs[16] is not None and len(regs[16])==1 else (pc,None)
  def put(pc,regs,mem):
   key=state_key(pc,regs)
   prior=seen.get(key)
   if prior:
    oldr,oldm=prior;regs=tuple(joined(a,b) for a,b in zip(oldr,regs));keys=oldm.keys()|mem.keys();mem={k:joined(oldm.get(k,frozenset() if k==(-300,0) else None),mem.get(k,frozenset() if k==(-300,0) else None)) for k in keys}
    if regs==oldr and mem==oldm:return
   seen[key]=(regs,mem);queue.append((pc,regs,mem))
  def consume_load_delay(pc,mem):
   pending=mem.get((-300,0))
   if pending:
    reads,_=accesses(self.word(pc))
    if reads&pending:raise ValueError('unsupported load-delay hazard at '+hex(pc))
   mem=dict(mem);mem.pop((-300,0),None);return mem
  def plain(pc,regs,mem):
   mem=consume_load_delay(pc,mem)
   w=self.word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;sh=w>>6&31;fn=w&63;im=w&65535;r=list(regs);m=dict(mem)
   if w==0:return tuple(r),m
   _,writes=accesses(w);clear_facts(m,writes)
   if op==0:
    if fn==0:r[rd]=unary(r[rt],lambda x:x<<sh)
    elif fn==2:r[rd]=unary(r[rt],lambda x:x>>sh)
    elif fn==3:r[rd]=unary(r[rt],lambda x:signed(x)>>sh)
    elif fn in (4,6,7):r[rd]=binary(r[rt],r[rs],lambda x,y:(x<<(y&31)) if fn==4 else (x>>(y&31)) if fn==6 else (signed(x)>>(y&31)))
    elif fn in (32,33):r[rd]=binary(r[rs],r[rt],lambda x,y:x+y)
    elif fn in (34,35):r[rd]=binary(r[rs],r[rt],lambda x,y:x-y)
    elif fn==36:r[rd]=bitand(r[rs],r[rt])
    elif fn==37:r[rd]=binary(r[rs],r[rt],lambda x,y:x|y)
    elif fn==38:r[rd]=binary(r[rs],r[rt],lambda x,y:x^y)
    elif fn==39:r[rd]=binary(r[rs],r[rt],lambda x,y:~(x|y))
    elif fn in (42,43):r[rd]=binary(r[rs],r[rt],lambda x,y:int(signed(x)<signed(y)) if fn==42 else int(x<y)) or frozenset((0,1))
    elif fn in (16,18):r[rd]=None
    elif fn in (17,19,24,25,26,27):pass # HI/LO results remain unknown.
    elif fn==13:traps.add(pc);return None,None
    else:raise ValueError('unsupported instruction '+hex(pc)+' function '+str(fn))
   elif op in (8,9):r[rt]=unary(r[rs],lambda x:x+imm16(im))
   elif op in (10,11):
    r[rt]=binary(r[rs],singleton(imm16(im)),lambda x,y:int(signed(x)<signed(y)) if op==10 else int(x<y)) or frozenset((0,1))
    if rs!=rt:m[-100-rt,0]=frozenset(((rs<<33)|((op==10)<<32)|(imm16(im)&MASK),))
   elif op==12:r[rt]=bitand(r[rs],singleton(im))
   elif op==13:r[rt]=binary(r[rs],singleton(im),lambda x,y:x|y)
   elif op==14:r[rt]=binary(r[rs],singleton(im),lambda x,y:x^y)
   elif op==15:r[rt]=singleton(im<<16)
   elif op in (32,33,35,36,37):
    n={32:1,33:2,35:4,36:1,37:2}[op];addr=unary(r[rs],lambda x:x+imm16(im));r[rt]=self.load(m,addr,n,op in (32,33))
    m[-300,0]=singleton(rt) if rt else frozenset()
    if addr is not None and len(addr)==1:m[-1-rt,0]=frozenset(((next(iter(addr))<<3)|n,))
   elif op in (34,38):r[rt]=None;m[-300,0]=singleton(rt) if rt else frozenset() # unaligned dynamic payload is deliberately not guessed.
   elif op in (40,41,43):
    stores.add(pc);n={40:1,41:2,43:4}[op];addr=unary(r[rs],lambda x:x+imm16(im));clear_memory_origins(m,addr,n);self.store(m,addr,n,r[rt])
   elif op in (42,46):stores.add(pc);clear_memory_origins(m) # unaligned stores are unresolved payload effects.
   else:raise ValueError('unsupported opcode '+str(op)+' at '+hex(pc))
   r[0]=singleton(0);return tuple(r),m
  while queue:
   pc,regs,mem=queue.popleft()
   if state_key(pc,regs) in seen and seen[state_key(pc,regs)]!=(regs,mem):continue
   steps+=1
   if steps>budget:unresolved.append('fixed-point budget');break
   if pc in stops:
    terminals.append({"raw":None if regs[2] is None else [hex(x) for x in sorted(regs[2])],"stop":hex(pc),"operand":None if mem.get((0x8013bf78,4)) is None else [hex(x) for x in sorted(mem[0x8013bf78,4])],"opcode":None if mem.get((0x8013bf7c,4)) is None else sorted(mem[0x8013bf7c,4])})
    val=regs[2]
    if val is None:unknown_returns=True
    else:returns.update(val)
    ptr=mem.get((0x8013bf78,4))
    if ptr is None:offsets.add('unknown')
    else:offsets.update(signed((x-(script+1))&MASK) for x in ptr)
    continue
   mem=consume_load_delay(pc,mem)
   w=self.word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63;im=w&65535
   if op in (2,3) or (op==0 and fn in (8,9)):
    call=op==3 or (op==0 and fn==9);targets=singleton(((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)) if op in (2,3) else regs[rs]
    r=list(regs)
    if call:r[31 if op==3 else rd]=singleton(pc+8)
    rr,mm=plain(pc+4,tuple(r),mem)
    if rr is None:continue
    if targets is None:unresolved.append('unresolved control target '+hex(pc));continue
    for target in targets:
     if target==0:raise ValueError("zero control target from "+hex(pc))
     if call and target not in follow and not (op==0 and fn==9 and entry<=pc<entry+0x44):
      calls.add(target);rr=list(rr)
      for i in list(range(2,16))+[24,25]:rr[i]=None
      clear_facts(mm,set(list(range(2,16))+[24,25]));clear_memory_origins(mm)
      put(pc+8,tuple(rr),mm)
     else:put(target,rr,mm)
    continue
   if op in (1,4,5,6,7):
    if op==1:
     if rt not in (0,1):unresolved.append('unsupported conditional link '+hex(pc));continue
     pred=lambda x,y:signed(x)<0 if rt==0 else signed(x)>=0;left,right=regs[rs],singleton(0)
    elif op in (4,5):pred=lambda x,y:x==y if op==4 else x!=y;left,right=regs[rs],regs[rt]
    else:pred=lambda x,y:signed(x)<=0 if op==6 else signed(x)>0;left,right=regs[rs],singleton(0)
    possibilities={False,True} if left is None or right is None else {pred(x,y) for x in left for y in right}
    rr,mm=plain(pc+4,regs,mem)
    if rr is None:continue
    for taken in possibilities:
     refined=list(rr);branchmem=dict(mm)
     if left is not None and right is not None and rr[rs]==regs[rs]:
      refined[rs]=frozenset(x for x in left if any(pred(x,y)==taken for y in right))
     if op in (4,5) and rr[rs]==regs[rs] and right is not None and len(right)==1 and ((op==4 and taken) or (op==5 and not taken)):
      refined[rs]=right
      # A load-origin fact is carried in the abstract state and invalidated
      # by register assignment, intervening stores, calls, or ambiguous joins.
      origin=branchmem.get((-1-rs,0))
      if origin is not None and len(origin)==1:
       fact=next(iter(origin));addr=fact>>3;n=fact&7
       branchmem[addr,n]=unary(right,lambda x:x&((1<<(8*n))-1))
     # A non-destructive slti(u) relation is carried in the state, rather
     # than guessed by looking backwards across an arbitrary control edge.
     relation=mem.get((-100-rs,0))
     if op in (4,5) and rt==0 and relation is not None and len(relation)==1:
      fact=next(iter(relation));index=fact>>33;sgn=fact>>32&1;bound=fact&MASK
      if regs[index] is not None and rr[index]==regs[index]:
       vals=frozenset(x for x in regs[index] if pred(int(signed(x)<signed(bound)) if sgn else int(x<bound),0)==taken)
       if vals:refined[index]=vals
       else:refined=None
     if refined is not None:put(pc+4+imm16(im)*4 if taken else pc+8,tuple(refined),branchmem)
    continue
   rr,mm=plain(pc,regs,mem)
   if rr is not None:put(pc+4,rr,mm)
  if not terminals:unresolved.append('no reachable return established')
  return {'returns':[hex(v) for v in sorted(returns)],'unknown_return':unknown_returns,'operand_offsets':sorted(offsets,key=str),'opaque_calls':[hex(a) for a in sorted(calls)],'direct_store_sites':[hex(a) for a in sorted(stores)],'unresolved':sorted(set(unresolved)),'abstract_steps':steps,'terminals':terminals,'source_break_paths':[hex(x) for x in sorted(traps)]}
