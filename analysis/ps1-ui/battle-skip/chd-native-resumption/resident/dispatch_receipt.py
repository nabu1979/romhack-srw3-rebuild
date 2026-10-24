"""Overlay-local VM dispatch-call adapter, symbolic/unlinked; original call ONCE.
Install via resident attested-bank gate at original69AEC jalr v0/nop.
Root-entry invalidation and bank lifetime are REQUIRED external bindings.
The original per-opcode dispatcher executes confirmation/calculation; this code
only checks original return values. It never calls calculation separately.
"""
from d0_gate import m,need

def emit(base,state,bank_prepare):
 for x in(base,state,bank_prepare):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Aligned explicit symbolic binding')
 a=m.Assembler(base)
 def load(r,o,b):a.lw(r,o,b);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ck(r,n,l):a.li('t2',n);ne(r,'t2',l)
 a.add('sp','sp',-64)
 for i,r in enumerate(['s0','s1','s2','s3','ra']):a.sw(r,16+4*i,'sp')
 a.sw('t0',56,'sp');a.sw('t2',60,'sp')
 a.mov('s1','v0');a.li('s0',0x8013bf78);load('s0',0,'s0');a.li('s2',state)
 a.li('s3',0x8013bf98);load('s3',0,'s3')
 # Only original source-audited prompt/calc/D0 functions are called with this
 # frame. Every unrelated opcode gets exactly the original SP/RA via tailcall.
 for idx,(op,target) in enumerate([(0x80011dcb,0x8006b608),(0x80011d56,0x8006a5cc),(0x80011d5f,0x8006a5cc),(0x80011e50,0x800934f4),(0x80011e52,0x800b9e28)]):
  ck('s0',op,'route_'+str(idx));ck('s1',target,'tail_original');a.j('known_call');a.nop();a.label('route_'+str(idx))
 a.label('tail_original');a.mov('v0','s1');load('t0',56,'sp');load('t2',60,'sp')
 for i,r in enumerate(['s0','s1','s2','s3','ra']):load(r,16+4*i,'sp')
 a.add('sp','sp',64);a.jr('v0');a.nop()
 a.label('known_call')
 # Preserve incoming original arguments around the admission-only bank call.
 for i,r in enumerate(['a0','a1','a2','a3']):a.sw(r,40+4*i,'sp')
 load('t0',0,'s2');a.li('t2',1);ne('t0','t2','original_call')
 ck('s0',0x80011e52,'original_call');ck('s1',0x800b9e28,'cancel_before_call')
 a.mov('a0','s2');a.j(bank_prepare,True);a.nop();a.li('t2',1);eq('v0','t2','original_call')
 a.label('cancel_before_call');a.sw('zero',0,'s2')
 a.label('original_call')
 for i,r in enumerate(['a0','a1','a2','a3']):load(r,40+4*i,'sp')
 a.emit(m.R['s1']<<21|m.R['ra']<<11|9,'jalr ra,s1');a.nop()
 a.sw('v0',36,'sp');load('t0',0,'s2')
 for phase,label in [(3,'player'),(4,'enemy'),(5,'choice'),(6,'calculation')]:
  a.li('t2',phase);eq('t0','t2',label)
 a.j('out');a.nop()
 for label,op,target,ret,nextphase in [('player',0x80011dcb,0x8006b608,0x5003,6),('enemy',0x80011d56,0x8006a5cc,0x5002,5),('choice',0x80011d5f,0x8006a5cc,0x5001,6),('calculation',0x80011e50,0x800934f4,0x6001,1)]:
  a.label(label)
  # Only the expected dispatch produces a receipt. Intermediate original script
  # commands while waiting choice/calculation do not fabricate a receipt.
  ck('s0',op,'out' if label in ('choice','calculation') else 'cancel')
  ck('s1',target,'cancel');ck('v0',ret,'cancel');a.li('t0',nextphase);a.j('owner');a.nop()
 a.label('owner');load('t1',4,'s2');ne('s3','t1','cancel');a.li('t2',1);eq('t1','t2','bounded');a.li('t2',6);ne('t1','t2','cancel');a.label('bounded')
 a.li('t2',0x8013bf98);load('t2',0,'t2');ne('t1','t2','cancel')
 a.li('t2',0x80150d08);a.add('t3','s2',8)
 a.label('prefix');load('t4',0,'t2');load('t5',0,'t3');ne('t4','t5','cancel');a.add('t2','t2',4);a.add('t3','t3',4);a.add('t1','t1',-1);ne('t1','zero','prefix')
 a.sw('t0',0,'s2');a.j('out');a.nop()
 a.label('cancel');a.sw('zero',0,'s2')
 a.label('out');load('v0',36,'sp')
 for i,r in enumerate(['s0','s1','s2','s3','ra']):load(r,16+4*i,'sp')
 a.add('sp','sp',64);a.jr('ra');a.nop()
 code=a.finish();need(base+len(code)<=0x90000000 and state+32<=0x90000000,'No wrapped code/state extent');need(not(base<state+32 and state<base+len(code)),'No code/state overlap')
 return code,a.rows
