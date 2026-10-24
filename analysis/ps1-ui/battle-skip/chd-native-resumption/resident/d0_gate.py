"""Unlinked D0 gate prototype. No loader, input issuer, media or runtime-ready patch.
State phase=1 MUST only be issued after authentic confirmation AND calculation.
Default state is zero. Addresses supplied by model are not deployment allocations.
"""
from pathlib import Path
import hashlib,importlib.util
def need(condition,reason):
 if not condition:raise ValueError(reason)
P=Path(__file__).resolve().parents[3]/'episode-title/index-cache-native/native_cache.py'
need(hashlib.sha256(P.read_bytes()).hexdigest()=='4fecb919ca95a50b64ea9d781ea1d181c01c9f1971dd88a6716d088b73bd2e96','Authored assembler source pin')
s=importlib.util.spec_from_file_location('owned_assembler',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE_BYTES=32 # phase, route depth, six prefix words; zero by default

def emit(code_base,state_base):
 need(isinstance(code_base,int) and isinstance(state_base,int),'Integer symbolic addresses')
 need(code_base%4==state_base%4==0,'Word alignment')
 need(code_base>>28==0x8 and code_base+928<0x90000000,'Same MIPS J region with nonwrapping resident budget')
 need(0<=state_base<=0x100000000-STATE_BYTES,'Nonwrapping state extent')
 a=m.Assembler(code_base)
 def load(t,o,s):a.lw(t,o,s);a.nop()
 def neq(s,t,label):a.b(5,s,t,label);a.nop()
 def eq(s,t,label):a.b(4,s,t,label);a.nop()
 a.add('sp','sp',-16)
 for i,r in enumerate(['t0','t1','t2']):a.sw(r,4*i,'sp')
 a.li('t0',state_base);load('t1',0,'t0');a.li('t2',1);neq('t1','t2','original')
 # Exact D0/sub02 script operand. Opcode/sub/table pin proof belongs to integration.
 a.li('t1',0x8013bf78);load('t1',0,'t1');a.li('t2',0x80011e52);neq('t1','t2','cancel')
 a.li('t1',0x8013bf98);load('t1',0,'t1');load('t2',4,'t0');neq('t1','t2','cancel')
 a.li('t2',1);eq('t1','t2','player')
 a.li('t2',6);neq('t1','t2','cancel')
 # Enemy complete six-word prefix, not just last return.
 for i in range(1,6):
  a.li('t1',0x80150d08+4*i);load('t1',0,'t1');load('t2',8+4*i,'t0');neq('t1','t2','cancel')
 a.label('player');a.li('t1',0x80150d08);load('t1',0,'t1');load('t2',8,'t0');neq('t1','t2','cancel')
 a.li('t1',2);a.sw('t1',0,'t0') # consumed: original call still performs all side effects
 a.j('true');a.nop()
 a.label('cancel');a.sw('zero',0,'t0')
 a.label('original');eq('v0','zero','false')
 a.label('true')
 for i,r in enumerate(['t0','t1','t2']):load(r,4*i,'sp')
 a.add('sp','sp',16);a.j(0x800b9f04);a.nop()
 a.label('false')
 for i,r in enumerate(['t0','t1','t2']):load(r,4*i,'sp')
 a.add('sp','sp',16);a.j(0x800b9f14);a.nop()
 code=a.finish();need(len(code)+STATE_BYTES<=928,'Resident partial size ceiling')
 need(code_base+len(code)<=state_base or state_base+STATE_BYTES<=code_base,'Code/state nonoverlap')
 return code,a.rows
