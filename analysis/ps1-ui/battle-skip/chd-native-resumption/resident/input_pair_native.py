"""Native-script-owned sample adapters; pending request dies at next prompt. Exact original hook replay, no media I/O."""
from d0_gate import m,need

def emit(base,state):
 for x in(base,state):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Explicit aligned symbolic binding')
 a=m.Assembler(base);regs=['t0','t1','t2','t3','t4'];frame=24
 def load(r,o,b,w=4):a.mem({1:36,2:37,4:35}[w],r,o,b,width=w);a.nop()
 def read(r,p,w=4):a.li('t4',p);load(r,0,'t4',w)
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ck(r,n,l):a.li('t3',n);ne(r,'t3',l)
 for role in ['player','enemy']:
  a.label(role);a.add('sp','sp',-frame)
  for i,r in enumerate(regs):a.sw(r,4*i,'sp')
  a.li('t0',0 if role=='player' else 1);a.sw('t0',20,'sp');a.j('inspect');a.nop()
 a.label('inspect');a.li('t0',state);load('t1',0,'t0');eq('t1','zero','route')
 # A second genuine prompt sample means the previous native selection returned
 # to the prompt (cancel/ordinary retry). Never carry its Square into Circle.
 a.li('t3',3);eq('t1','t3','discard_pending');a.li('t3',4);eq('t1','t3','discard_pending');ck('t1',7,'out');a.j('route');a.nop()
 a.label('discard_pending');a.sw('zero',0,'t0')
 a.label('route');load('t1',20,'sp');ne('t1','zero','enemy_route')
 read('t1',0x8013bf78);ck('t1',0x80011dcb,'cancel');read('t1',0x8013bf98);ck('t1',1,'cancel')
 read('t1',0x80150d08);a.li('t3',0x80011375);eq('t1','t3','player_caller');ck('t1',0x8001128d,'cancel')
 a.label('player_caller');ne('a1','zero','cancel');read('t1',0x801557f4,2);ne('a0','t1','cancel');a.li('t2',10);a.j('menu');a.nop()
 a.label('enemy_route');read('t1',0x8013bf78);ck('t1',0x80011d56,'cancel');read('t1',0x8013bf98);ck('t1',6,'cancel')
 read('t1',0x80150d1c);ck('t1',0x800173b1,'cancel');ne('v0','zero','cancel');read('t1',0x801557f2,2);ne('s3','t1','cancel');a.li('t2',11)
 a.label('menu');read('t1',0x8013c12c,1);ne('t1','t2','cancel');a.li('t4',0x80156168);a.rr(33,'t4','t4','t2','addu');load('t1',0,'t4',1);ne('t1','zero','cancel')
 read('t1',0x80152660,1);ne('t1','zero','cancel')
 read('t1',0x801557f4,2);eq('t1','zero','arm')
 load('t1',0,'t0');ck('t1',7,'cancel');load('t1',4,'t0');read('t2',0x8013bf98);ne('t1','t2','cancel')
 # Original native mapped bank, not host physical/identity assertions.
 # F2 includes original repeat behavior; release-arm is consumed by first press.
 a.li('t4',0x801557f2)
 for off in (0,2):load('t1',off,'t4',2);ck('t1',0x80,'cancel')
 a.li('t1',0x80150d08);a.add('t2','t0',8);load('t4',4,'t0')
 a.label('owner');load('t3',0,'t1');load('t0',0,'t2');ne('t0','t3','cancel');a.add('t1','t1',4);a.add('t2','t2',4);a.add('t4','t4',-1);ne('t4','zero','owner')
 a.li('t0',state);load('t1',20,'sp');a.add('t2','t1',3);a.sw('t2',0,'t0');ne('t1','zero','enemy_accept');a.i(13,'a0','a0',0x20,'ori a0,a0,20');a.j('out');a.nop()
 a.label('enemy_accept');a.i(13,'s3','s3',0x20,'ori s3,s3,20');a.j('out');a.nop()
 a.label('arm');read('t1',0x8013bf98);a.sw('t1',4,'t0');a.li('t2',0x80150d08);a.add('t0','t0',8)
 a.label('capture');load('t3',0,'t2');a.sw('t3',0,'t0');a.add('t2','t2',4);a.add('t0','t0',4);a.add('t1','t1',-1);ne('t1','zero','capture')
 a.li('t0',state);a.li('t1',7);a.sw('t1',0,'t0');a.j('out');a.nop()
 a.label('cancel');a.li('t0',state);a.sw('zero',0,'t0')
 a.label('out');load('t1',20,'sp');ne('t1','zero','enemy_out')
 for role in ['player','enemy']:
  if role=='enemy':a.label('enemy_out')
  for i,r in enumerate(regs):load(r,4*i,'sp')
  a.add('sp','sp',frame)
  if role=='player':a.i(15,'v0','zero',0x8014,'lui v0,8014');a.lw('v0',-16520,'v0');a.j(0x8006b6bc);a.nop()
  else:a.rr(37,'s0','s3','v0','or s0,s3,v0');a.i(12,'v0','s0',0x20,'andi v0,s0,20');a.j(0x8006a7b0);a.nop()
 code=a.finish();need(base+len(code)<=0x90000000 and state+32<=0x90000000,'No wrapped code/state extent');need(not(base<state+32 and state<base+len(code)),'No code/state overlap')
 return code,a.rows,a.labels
