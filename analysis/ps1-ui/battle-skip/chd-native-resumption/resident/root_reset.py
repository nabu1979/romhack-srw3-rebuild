"""Authentic VM root initialization invalidates old request, not guest data.
Must be entered only through an authenticated resident/bank ingress. This is not
a foreign display-lease rollback: unexpected root replacement during display is
an unresolved failure path, not a normal successful restore.
"""
from d0_gate import m,need

def emit(base,state):
 for x in(base,state):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Aligned explicit binding')
 a=m.Assembler(base);a.add('sp','sp',-8);a.sw('t0',0,'sp');a.li('t0',state);a.sw('zero',0,'t0');a.lw('t0',0,'sp');a.add('sp','sp',8)
 a.i(15,'v0','zero',0x8001,'original lui v0,8001');a.lw('v0',0x614,'v0');a.j(0x80069858);a.nop()
 code=a.finish();need(base+len(code)<=0x90000000 and state+32<=0x90000000,'No wrapped code/state extent');need(not(base<state+32 and state<base+len(code)),'No code/state overlap');return code,a.rows
