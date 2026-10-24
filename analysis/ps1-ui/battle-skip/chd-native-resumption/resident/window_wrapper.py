"""Native call adapter for original 7152C background builder point."""
from d0_gate import m,need

def emit(base,callback):
 for x in(base,callback):need(isinstance(x,int) and x%4==0 and 0x80000000<=x<0x90000000,'Explicit aligned binding')
 a=m.Assembler(base);a.add('sp','sp',-24);a.sw('ra',16,'sp');a.j(callback,True);a.nop();a.lw('ra',16,'sp');a.nop();a.add('sp','sp',24)
 a.emit(0x00009821,'original move s3,zero');a.emit(0x001e1080,'original sll v0,fp,2');a.j(0x80071534);a.nop()
 code=a.finish();need(base+len(code)<=0x90000000,'Nonwrapping');return code,a.rows
