"""Authored variable-size normalized-image resident pool MIPS-I emitter.
No media reads, game data, normalization, GPU operations or original game writes.
Caller authenticates unit namespace/version/start0/count1 before using assetID.
"""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('image_pool_asm',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
SLOTS=64;RECORD=32;META_BYTES=32+SLOTS*RECORD;PAYLOAD_BYTES=5*1024*1024
MAGIC=0x49525031;MAX_BODY=0x2fffe
# Header magic0, clock4, pinned slot+1 at8, busy12. Entry valid0, ID4,
# offset8, aligned span12, actual prefix+body bytes16, age20;24/28reserved.
def emit(base=0x80203000,meta=0x80210000,payload=0x80300000):
 if base&3 or meta&15 or payload&15:raise ValueError('alignment')
 if not(0x80208000<=meta and meta+META_BYTES<=0x80214000 and meta+META_BYTES<=payload and payload+PAYLOAD_BYTES<=0x80800000):raise ValueError('owned allocation')
 a=m.Assembler(base)
 def ld(r,o,b):a.i(35,r,b,o,'lw');a.nop()
 def st(r,o,b):a.i(43,r,b,o,'sw')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def j(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def frame(name):
  a.label(name);a.add('sp','sp',-64)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','s6','s7','ra']):st(r,16+4*i,'sp')
  a.li('s0',meta)
 def ready():ld('t0',0,'s0');a.li('t1',MAGIC);ne('t0','t1','no');ld('t0',12,'s0');ne('t0','zero','no')
 def tick():ld('t0',4,'s0');a.add('t0','t0',1);eq('t0','zero','no');st('t0',4,'s0')
 frame('init');a.mov('t0','s0');a.li('t1',META_BYTES//4);a.label('init_loop');st('zero',0,'t0');a.add('t0','t0',4);a.add('t1','t1',-1);ne('t1','zero','init_loop');a.li('t0',MAGIC);st('t0',0,'s0');a.li('v0',1);j('return')
 frame('release');ready();st('zero',8,'s0');a.li('v0',1);j('return')
 frame('lookup');ready();ld('t0',8,'s0');ne('t0','zero','no');a.mov('s1','a0');tick();a.add('t0','s0',32);a.li('t1',1)
 a.label('lookup_loop');ld('t2',0,'t0');eq('t2','zero','lookup_next');ld('t2',4,'t0');ne('t2','s1','lookup_next');ld('t2',4,'s0');st('t2',20,'t0');st('t1',8,'s0');ld('v0',8,'t0');a.li('t2',payload);a.rr(33,'v0','v0','t2','addu');j('return')
 a.label('lookup_next');a.add('t0','t0',RECORD);a.add('t1','t1',1);a.i(11,'t2','t1',SLOTS+1,'sltiu');ne('t2','zero','lookup_loop');j('no')
 frame('publish');ready();a.mov('s1','a0');a.mov('s2','a1');a.mov('s3','a2');a.mov('s4','a3')
 eq('s4','zero','no');a.li('t0',MAX_BODY);a.rr(43,'t1','t0','s4','sltu');ne('t1','zero','no')
 for reg,size in [('s2',2),('s3',None)]:
  a.li('t0',0x80000000);a.rr(43,'t1',reg,'t0','sltu');ne('t1','zero','no')
  if size:a.add('t1',reg,size)
  else:a.rr(33,'t1',reg,'s4','addu')
  a.rr(43,'t2','t1',reg,'sltu');ne('t2','zero','no');a.li('t0',0x80200000);a.rr(43,'t2','t0','t1','sltu');ne('t2','zero','no')
 # Reject duplicate identity without touching the existing immutable entry.
 a.add('t0','s0',32);a.li('t1',SLOTS);a.label('duplicate_loop');ld('t2',0,'t0');eq('t2','zero','duplicate_next');ld('t2',4,'t0');eq('t2','s1','no');a.label('duplicate_next');a.add('t0','t0',RECORD);a.add('t1','t1',-1);ne('t1','zero','duplicate_loop')
 tick();a.add('s5','s4',17);a.li('t0',0xfffffff0);a.rr(36,'s5','s5','t0','and')
 # Retry after one LRU eviction. At most64evictions, since every retry invalidates one.
 a.label('retry');a.add('t0','s0',32);a.li('t1',1);a.mov('s6','zero');a.mov('t4','zero');a.li('t5',0xffffffff);ld('t7',8,'s0')
 a.label('slots_loop');ld('t2',0,'t0');ne('t2','zero','slots_live');a.mov('s6','t0');j('slots_next')
 a.label('slots_live');eq('t1','t7','slots_next');ld('t2',20,'t0');a.rr(43,'t3','t2','t5','sltu');eq('t3','zero','slots_next');a.mov('t5','t2');a.mov('t4','t0')
 a.label('slots_next');a.add('t0','t0',RECORD);a.add('t1','t1',1);a.i(11,'t2','t1',SLOTS+1,'sltiu');ne('t2','zero','slots_loop');eq('s6','zero','evict')
 # First fit: restart scan after advancing candidate beyond an overlapping extent.
 a.mov('s7','zero');a.label('fit_restart');a.rr(33,'t6','s7','s5','addu');a.li('t0',PAYLOAD_BYTES);a.rr(43,'t1','t0','t6','sltu');ne('t1','zero','evict');a.add('t0','s0',32);a.li('t1',SLOTS)
 a.label('fit_loop');ld('t2',0,'t0');eq('t2','zero','fit_next');ld('t2',8,'t0');ld('t3',12,'t0');a.rr(33,'t3','t2','t3','addu');a.rr(43,'t8','s7','t3','sltu');eq('t8','zero','fit_next');a.rr(43,'t8','t2','t6','sltu');eq('t8','zero','fit_next');a.mov('s7','t3');j('fit_restart')
 a.label('fit_next');a.add('t0','t0',RECORD);a.add('t1','t1',-1);ne('t1','zero','fit_loop');j('allocate')
 a.label('evict');eq('t4','zero','no');st('zero',0,'t4');j('retry')
 a.label('allocate');a.li('t0',1);st('t0',12,'s0');a.li('a0',payload);a.rr(33,'a0','a0','s7','addu');a.mov('a1','s2');a.li('a2',2);call('copy')
 a.li('a0',payload+2);a.rr(33,'a0','a0','s7','addu');a.mov('a1','s3');a.mov('a2','s4');call('copy')
 st('s1',4,'s6');st('s7',8,'s6');st('s5',12,'s6');a.add('t0','s4',2);st('t0',16,'s6');ld('t0',4,'s0');st('t0',20,'s6');a.li('t0',1);st('t0',0,'s6') # publishlast
 st('zero',12,'s0');a.li('v0',payload);a.rr(33,'v0','v0','s7','addu');j('return')
 a.label('no');a.li('v0',0)
 a.label('return')
 for i,r in enumerate(['s0','s1','s2','s3','s4','s5','s6','s7','ra']):ld(r,16+4*i,'sp')
 a.add('sp','sp',64);a.jr('ra');a.nop()
 a.label('copy');eq('a2','zero','copy_done');a.label('copy_loop');a.i(36,'t0','a1',0,'lbu');a.nop();a.i(40,'t0','a0',0,'sb');a.add('a0','a0',1);a.add('a1','a1',1);a.add('a2','a2',-1);ne('a2','zero','copy_loop');a.label('copy_done');a.jr('ra');a.nop()
 blob=a.finish()
 if base<0x80200000 or base+len(blob)>0x80208000:raise ValueError('codeoutsidecore')
 return {'code':blob,'rows':a.rows,'entries':{k:a.labels[k] for k in ['init','lookup','release','publish']},'meta_bytes':META_BYTES,'payload_bytes':PAYLOAD_BYTES,'max_body':MAX_BODY}
