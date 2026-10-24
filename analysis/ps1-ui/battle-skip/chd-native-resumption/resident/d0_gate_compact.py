"""Same original D0 branch gate, looped owner check for bank/resident budget."""
from d0_gate import m,need
STATE_BYTES=32
def emit(base,state):
 for x in (base,state):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Explicit aligned symbolic binding')
 a=m.Assembler(base);regs=['t0','t1','t2','t3','t4']
 def ld(r,o,b):a.lw(r,o,b);a.nop()
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 a.add('sp','sp',-24)
 for i,r in enumerate(regs):a.sw(r,4*i,'sp')
 a.li('t0',state);ld('t1',0,'t0');a.li('t2',1);ne('t1','t2','original')
 a.li('t1',0x8013bf78);ld('t1',0,'t1');a.li('t2',0x80011e52);ne('t1','t2','cancel')
 a.li('t1',0x8013bf98);ld('t1',0,'t1');ld('t2',4,'t0');ne('t1','t2','cancel')
 a.li('t2',1);eq('t1','t2','bounded');a.li('t2',6);ne('t1','t2','cancel')
 a.label('bounded');a.add('t2','t0',8);a.li('t3',0x80150d08)
 a.label('prefix');ld('t0',0,'t2');ld('t4',0,'t3');ne('t0','t4','cancel');a.add('t2','t2',4);a.add('t3','t3',4);a.add('t1','t1',-1);ne('t1','zero','prefix')
 a.li('t0',state);a.li('t1',2);a.sw('t1',0,'t0');a.j('true');a.nop()
 a.label('cancel');a.li('t0',state);a.sw('zero',0,'t0')
 a.label('original');eq('v0','zero','false')
 for label,target in [('true',0x800b9f04),('false',0x800b9f14)]:
  a.label(label)
  for i,r in enumerate(regs):ld(r,4*i,'sp')
  a.add('sp','sp',24);a.j(target);a.nop()
 code=a.finish();need(base+len(code)<=0x90000000 and state+32<=0x90000000,'No wrapped code/state extent');need(not(base<state+32 and state<base+len(code)),'No code/state overlap')
 return code,a.rows
