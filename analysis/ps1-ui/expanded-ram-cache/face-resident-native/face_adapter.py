"""Face selected-range ABI over shared typed pool. Authored MIPS, no asset data.
Face owns one explicit lookup handle; robot/music pins are never released here.
Cold publication copies prefix2 + normalized body and releases its own publish pin.
"""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('shared_face_asm',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE_BYTES=16

def emit(pool,base=0x8020e000,state=0x8021c000):
 a=m.Assembler(base)
 def ld(r,o,b):a.i(35,r,b,o,'lw');a.nop()
 def st(r,o,b):a.i(43,r,b,o,'sw')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def j(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def frame(name):
  a.label(name);a.add('sp','sp',-96)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','s6','s7','ra']):st(r,48+4*i,'sp')
  a.li('s0',state)
 def key():
  a.li('t0',3);st('t0',16,'sp');st('s1',20,'sp');st('s7',24,'sp');st('zero',28,'sp');a.li('t0',1);st('t0',32,'sp');a.add('a0','sp',16)
 frame('init');st('zero',0,'s0');a.li('v0',1);j('return')
 frame('release');ld('a0',0,'s0');eq('a0','zero','release_empty');call(pool['release']);eq('v0','zero','return');st('zero',0,'s0');a.label('release_empty');a.li('v0',1);j('return')
 frame('lookup');a.mov('s1','a0');a.mov('s7','a1');ld('t0',0,'s0');ne('t0','zero','no');key();a.mov('a1','zero');call(pool['lookup']);eq('v0','zero','no');st('v0',0,'s0');a.mov('v0','v1');j('return')
 frame('publish');a.mov('s1','a0');a.mov('s2','a1');a.mov('s3','a2');a.mov('s4','a3');ld('s7',112,'sp') # caller fifth argument: selected start
 eq('s4','zero','no');a.li('t0',0x2fffe);a.rr(43,'t1','t0','s4','sltu');ne('t1','zero','no')
 for reg,size in [('s2',2),('s3',None)]:
  a.li('t0',0x80000000);a.rr(43,'t1',reg,'t0','sltu');ne('t1','zero','no')
  if size:a.add('t1',reg,size)
  else:a.rr(33,'t1',reg,'s4','addu')
  a.rr(43,'t2','t1',reg,'sltu');ne('t2','zero','no');a.li('t0',0x80200000);a.rr(43,'t2','t0','t1','sltu');ne('t2','zero','no')
 key();a.add('a1','s4',2);call(pool['reserve']);eq('v0','zero','no');a.mov('s5','v0');a.mov('s6','v1')
 a.mov('a0','s6');a.mov('a1','s2');a.li('a2',2);call('copy');a.add('a0','s6',2);a.mov('a1','s3');a.mov('a2','s4');call('copy')
 a.mov('a0','s5');call(pool['publish']);eq('v0','zero','abort');a.mov('a0','s5');call(pool['release']);eq('v0','zero','no');a.mov('v0','s6');j('return')
 a.label('abort');a.mov('a0','s5');call(pool['abort']);j('no')
 a.label('no');a.mov('v0','zero')
 a.label('return')
 for i,r in enumerate(['s0','s1','s2','s3','s4','s5','s6','s7','ra']):ld(r,48+4*i,'sp')
 a.add('sp','sp',96);a.jr('ra');a.nop()
 a.label('copy');a.i(36,'t0','a1',0,'lbu');a.nop();a.i(40,'t0','a0',0,'sb');a.add('a0','a0',1);a.add('a1','a1',1);a.add('a2','a2',-1);ne('a2','zero','copy');a.jr('ra');a.nop()
 code=a.finish()
 if not (0x80208000<=base and base+len(code)<=0x80210000 and 0x80210000<=state and state+STATE_BYTES<=0x80300000):raise ValueError('placement')
 return dict(code=code,rows=a.rows,entries={k:a.labels[k] for k in ['init','lookup','release','publish']},state=state,state_bytes=STATE_BYTES)
