"""Original D0/sub02 table adapter, bank prepare before unchanged original body."""
from d0_gate import m,need
ORIGINAL=0x800b9ed4

def emit(base,state,prepare):
 for x in(base,state,prepare):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Explicit aligned binding')
 a=m.Assembler(base)
 def ld(r,o,b):a.lw(r,o,b);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 a.add('sp','sp',-40)
 for i,r in enumerate(['a0','a1','a2','a3','ra']):a.sw(r,16+4*i,'sp')
 a.li('t0',state);ld('t1',0,'t0');a.li('t2',1);ne('t1','t2','original')
 a.li('t1',0x8013bf78);ld('t1',0,'t1');a.li('t2',0x80011e52);ne('t1','t2','cancel')
 a.mov('a0','t0');a.j(prepare,True);a.nop();a.li('t2',1);a.b(4,'v0','t2','original');a.nop()
 a.label('cancel');a.li('t0',state);a.sw('zero',0,'t0')
 a.label('original')
 for i,r in enumerate(['a0','a1','a2','a3','ra']):ld(r,16+4*i,'sp')
 a.add('sp','sp',40);a.j(ORIGINAL);a.nop()
 code=a.finish();need(base+len(code)<=0x90000000 and state+32<=0x90000000,'Nonwrapping');need(not(base<state+32 and state<base+len(code)),'No code/state alias');return code,a.rows
