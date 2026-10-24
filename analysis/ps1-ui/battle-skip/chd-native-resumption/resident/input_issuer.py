"""SUPERSEDED SIZE EXPLORATION: do not integrate; use input_pair.py.
Original per-role emitter retained locally for size provenance.
"""
"""Overlay-local original-input sample adapters, symbolic/unlinked.
Original sample sites only; no input polling, VM handler call or calculation.
State: 0 phase,4 depth,8 prefix[6]. 7=release armed,3/4=await original
player/enemy confirmation. The dispatch receipt adapter must validate returns.
"""
from d0_gate import m,need

def emit(base,state,kind):
 need(kind in ('player','enemy'),'Known original sample site')
 for x in(base,state):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Aligned explicit symbolic binding')
 a=m.Assembler(base);regs=['t0','t1','t2','t3','t4'];frame=24
 def load(r,o,b,width=4):a.mem({1:36,2:37,4:35}[width],r,o,b,width=width);a.nop()
 def read(r,p,width=4):a.li('t4',p);load(r,0,'t4',width)
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def check(r,n,l):a.li('t3',n);ne(r,'t3',l)
 a.add('sp','sp',-frame)
 for i,r in enumerate(regs):a.sw(r,4*i,'sp')
 a.li('t0',state);load('t1',0,'t0');eq('t1','zero','inspect');a.li('t3',7);ne('t1','t3','out')
 a.label('inspect');read('t1',0x8013bf78);check('t1',0x80011dcb if kind=='player' else 0x80011d56,'cancel')
 read('t1',0x8013bf98);check('t1',1 if kind=='player' else 6,'cancel')
 read('t1',0x80150d08+(0 if kind=='player' else 20))
 if kind=='player':
  a.li('t3',0x80011375);eq('t1','t3','caller');check('t1',0x8001128d,'cancel')
 else:check('t1',0x800173b1,'cancel')
 a.label('caller');read('t1',0x8013c12c,1);check('t1',10 if kind=='player' else 11,'cancel')
 read('t1',0x80156168+(10 if kind=='player' else 11),1);ne('t1','zero','cancel')
 read('t1',0x80152660,1);ne('t1','zero','cancel')
 # Actual source registers and synthetic-input exclusion, never write bank RAM.
 if kind=='player':
  ne('a1','zero','cancel');read('t1',0x801557f4,2);ne('a0','t1','cancel')
 else:
  ne('v0','zero','cancel');read('t1',0x801557f2,2);ne('s3','t1','cancel')
 read('t1',0x801557e4,2);read('t2',0x801557f4,2);a.rr(37,'t1','t1','t2','or');eq('t1','zero','arm')
 load('t1',0,'t0');check('t1',7,'cancel');load('t1',4,'t0');check('t1',1 if kind=='player' else 6,'cancel')
 # Require the original six-bank edge publication, same captured prompt owner.
 for p,v in [(0x801557e2,0x80),(0x801557e4,0x80),(0x801557e6,0),(0x801557f2,0x80),(0x801557f4,0x80),(0x801557f6,0)]:
  read('t1',p,2);check('t1',v,'cancel')
 # Identity map: arbitrary remaps are not interpreted as Square.
 a.li('t1',0x80156010);a.li('t2',1);a.li('t4',16)
 a.label('mapping');load('t3',0,'t1',2);a.rr(38,'t3','t3','t2','xor');a.i(14,'t3','t3',65535,'xori');ne('t3','zero','cancel')
 a.emit(m.R['t2']<<16|m.R['t2']<<11|1<<6,'sll t2,t2,1');a.add('t1','t1',2);a.add('t4','t4',-1);ne('t4','zero','mapping')
 # Arm saved prefix cannot migrate to another instance of the prompt.
 a.li('t1',0x80150d08);a.add('t2','t0',8);a.li('t4',1 if kind=='player' else 6)
 a.label('owner');load('t3',0,'t1');load('t0',0,'t2');ne('t0','t3','cancel');a.add('t1','t1',4);a.add('t2','t2',4);a.add('t4','t4',-1);ne('t4','zero','owner')
 a.li('t0',state);a.li('t1',3 if kind=='player' else 4);a.sw('t1',0,'t0')
 if kind=='player':a.i(13,'a0','a0',0x20,'ori a0,a0,0x20')
 else:a.i(13,'s3','s3',0x20,'ori s3,s3,0x20') # source OR below consumes it; source delay later sets s3=s0
 a.j('out');a.nop()
 a.label('arm');a.li('t1',1 if kind=='player' else 6);a.sw('t1',4,'t0');a.li('t2',0x80150d08);a.add('t0','t0',8)
 a.label('capture');load('t3',0,'t2');a.sw('t3',0,'t0');a.add('t2','t2',4);a.add('t0','t0',4);a.add('t1','t1',-1);ne('t1','zero','capture')
 a.li('t0',state);a.li('t1',7);a.sw('t1',0,'t0');a.j('out');a.nop()
 a.label('cancel');a.li('t0',state);a.sw('zero',0,'t0')
 a.label('out')
 for i,r in enumerate(regs):load(r,4*i,'sp')
 a.add('sp','sp',frame)
 if kind=='player':
  a.i(15,'v0','zero',0x8014,'lui v0,8014');a.lw('v0',-16520,'v0');a.j(0x8006b6bc);a.nop()
 else:
  a.rr(37,'s0','s3','v0','or s0,s3,v0');a.i(12,'v0','s0',0x20,'andi v0,s0,20');a.j(0x8006a7b0);a.nop()
 code=a.finish();need(not(base<state+32 and state<base+len(code)),'No code/state overlap')
 return code,a.rows
