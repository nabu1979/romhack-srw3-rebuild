"""Guarded resident ingress; loader owns valid=1 publication AFTER code verification.
This emitter neither publishes validity nor guesses any allocation. No installer.
Bank entries must begin with an instruction independent of t0 (generated adapters
start with addiu sp); restored t0 is the R3000 load in jump delay slot.
"""
from d0_gate import m,need
KINDS=('dispatch','player','enemy','d0','commit','root')
def emit(base,valid,entries):
 need(set(entries)==set(KINDS),'All six explicit bank entry bindings')
 for x in [base,valid,*entries.values()]:need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Explicit aligned same-J-region bindings')
 a=m.Assembler(base)
 for kind in KINDS:
  a.label(kind);a.add('sp','sp',-16)
  for i,r in enumerate(['t0','t1','t2']):a.sw(r,4*i,'sp')
  a.li('t0',entries[kind]);a.addr('t1','original_'+kind);a.j('guard');a.nop()
 a.label('guard');a.li('t2',valid);a.lw('t2',0,'t2');a.nop();a.add('t2','t2',-1);a.b(4,'t2','zero','selected');a.nop();a.mov('t0','t1')
 a.label('selected');a.lw('t1',4,'sp');a.lw('t2',8,'sp');a.add('sp','sp',16);a.jr('t0');a.lw('t0',-16,'sp')
 a.label('original_dispatch');a.jr('v0');a.nop()
 a.label('original_player');a.i(15,'v0','zero',0x8014,'lui v0,8014');a.lw('v0',-16520,'v0');a.j(0x8006b6bc);a.nop()
 a.label('original_enemy');a.rr(37,'s0','s3','v0','or s0,s3,v0');a.i(12,'v0','s0',0x20,'andi v0,s0,20');a.j(0x8006a7b0);a.nop()
 a.label('original_d0');a.b(4,'v0','zero','original_false');a.nop();a.j(0x800b9f04);a.nop();a.label('original_false');a.j(0x800b9f14);a.nop()
 a.label('original_commit');a.j(0x800957a8);a.nop()
 a.label('original_root');a.i(15,'v0','zero',0x8001,'lui v0,8001');a.lw('v0',0x614,'v0');a.j(0x80069858);a.nop()
 code=a.finish();need(len(code)<=928,'Resident ceiling including later loader code still UNRESOLVED')
 need(not(base<=valid<base+len(code)),'Validity separate from executable code')
 need(all(not(base<=x<base+len(code)) for x in entries.values()),'Bank entries outside resident')
 return code,a.rows,a.labels
