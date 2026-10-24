"""Native 89/sub04 table adapter: one original calculation, then owned receipt.
Confirmation/choice branches remain original script; no global VM wrapper needed.
Requires fixed source selection/cancellation graph and next-prompt invalidation.
"""
from d0_gate import m,need
ORIGINAL=0x8009426c

def emit(base,state):
 for x in(base,state):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Explicit aligned binding')
 a=m.Assembler(base)
 def ld(r,o,b):a.lw(r,o,b);a.nop()
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def ck(r,n,l):a.li('t2',n);ne(r,'t2',l)
 a.add('sp','sp',-40)
 for i,r in enumerate(['s0','s1','s2','s3','ra']):a.sw(r,16+4*i,'sp')
 a.li('s0',state);ld('s1',0,'s0');a.li('s2',0x8013bf78);ld('s2',0,'s2');a.li('s3',0x8013bf98);ld('s3',0,'s3')
 a.j(ORIGINAL,True);a.nop();a.sw('v0',36,'sp')
 a.li('t2',3);eq('s1','t2','pending');a.li('t2',4);ne('s1','t2','out')
 a.label('pending');ld('t0',0,'s0');ne('t0','s1','cancel');ck('s2',0x80011e50,'cancel');ck('v0',0x6001,'cancel')
 a.li('t0',0x8013bf78);ld('t0',0,'t0');ne('t0','s2','cancel')
 ld('t1',4,'s0');ne('s3','t1','cancel');a.li('t2',1);eq('t1','t2','bounded');a.li('t2',6);ne('t1','t2','cancel')
 a.label('bounded');a.li('t2',0x8013bf98);ld('t2',0,'t2');ne('t1','t2','cancel')
 a.li('t2',0x80150d08);a.add('t3','s0',8)
 a.label('prefix');ld('t4',0,'t2');ld('t5',0,'t3');ne('t4','t5','cancel');a.add('t2','t2',4);a.add('t3','t3',4);a.add('t1','t1',-1);ne('t1','zero','prefix')
 a.li('t0',1);a.sw('t0',0,'s0');a.j('out');a.nop()
 a.label('cancel');a.sw('zero',0,'s0')
 a.label('out');ld('v0',36,'sp')
 for i,r in enumerate(['s0','s1','s2','s3','ra']):ld(r,16+4*i,'sp')
 a.add('sp','sp',40);a.jr('ra');a.nop()
 code=a.finish();need(base+len(code)<=0x90000000 and state+32<=0x90000000,'Nonwrapping');need(not(base<state+32 and state<base+len(code)),'No code/state alias');return code,a.rows
