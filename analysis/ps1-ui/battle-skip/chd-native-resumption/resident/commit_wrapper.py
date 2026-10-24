"""Relocatable real 89/05 entry wrapper, NOT a media installer.
The selected bank entry must be resident/loaded and attested by the loader BEFORE
this wrapper is installed. No guessed allocation or fallback bank address exists.
Only original table sub5 is replaced, leaving original 957A8 entry untouched.
"""
from d0_gate import m,need,STATE_BYTES
ORIGINAL=0x800957a8
CALLER_SAVED=['a0','a1','a2','a3','ra'] # original call arguments + return; standard o32 caller-saved may change
FRAME=48 # o32 argument area16, saved args/RA20, status4, alignment8

def emit(code_base,state_base,bank_step):
 for a in (code_base,state_base,bank_step):need(isinstance(a,int) and 0x80000000<=a<0x90000000 and a%4==0,'Aligned explicit same-J-region binding')
 need(state_base+STATE_BYTES<=0x90000000,'State extent')
 a=m.Assembler(code_base)
 def load(r,o,b):a.lw(r,o,b);a.nop()
 def read(r,p):a.li('t3',p);load(r,0,'t3')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def neq(x,y,l):a.b(5,x,y,l);a.nop()
 a.add('sp','sp',-FRAME)
 for i,r in enumerate(CALLER_SAVED):a.sw(r,16+4*i,'sp')
 a.li('t0',state_base);load('t1',0,'t0');a.li('t2',2);neq('t1','t2','original')
 read('t1',0x8013bf78);a.li('t2',0x80011eef);neq('t1','t2','wait')
 load('t1',4,'t0');a.li('t2',1);eq('t1','t2','depth_ok');a.li('t2',6);neq('t1','t2','wait')
 a.label('depth_ok');a.add('t2','t1',1);read('t1',0x8013bf98);neq('t1','t2','wait')
 # Validate complete captured prefix and the canonical shared-call return.
 load('t1',4,'t0');a.li('t2',0x80150d08);a.add('t0','t0',8)
 a.label('prefix');load('a0',0,'t0');load('a1',0,'t2');neq('a0','a1','wait')
 a.add('t0','t0',4);a.add('t2','t2',4);a.add('t1','t1',-1);neq('t1','zero','prefix')
 load('a0',0,'t2');a.li('a1',0x80011e8a);neq('a0','a1','wait')
 a.li('a0',state_base);a.j(bank_step,True);a.nop()
 a.li('t0',1);eq('v0','t0','safe_commit');a.li('t0',2);neq('v0','t0','wait') # 2 is proved pre-lease rejection, never active failure
 a.label('safe_commit')
 a.li('t0',state_base);a.sw('zero',0,'t0') # mark consumed before original, no second call
 a.label('original');a.li('t0',1);a.sw('t0',36,'sp');a.j('restore');a.nop()
 a.label('wait');a.sw('zero',36,'sp')
 a.label('restore')
 # t0 is ordinary caller-saved, so one shared restoration suffices.
 load('t0',36,'sp')
 for i,r in enumerate(CALLER_SAVED):load(r,16+4*i,'sp')
 a.add('sp','sp',FRAME);eq('t0','zero','yield_tail');a.j(ORIGINAL);a.nop()
 a.label('yield_tail');a.mov('v0','zero');a.jr('ra');a.nop()
 code=a.finish();need(code_base+len(code)<=0x90000000 and state_base+32<=0x90000000,'No wrapped code/state extent');need(not(code_base<state_base+STATE_BYTES and state_base<code_base+len(code)),'No code/state overlap')
 need(not(code_base<=bank_step<code_base+len(code)),'Bank entry outside wrapper')
 return code,a.rows
