"""Authored MIPS-I fixed-request raw cache. No media I/O or original bytes.
Adapter must authenticate the sole ordinary data worker and normal data mode.
"""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('cache_asm',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
SLOTS=20;SLOT_BYTES=256*1024;PAYLOAD_BYTES=SLOTS*SLOT_BYTES
# Header magic/clock/pending(slot+1)/pending kind(1miss,2accepted,3hit).
# Pending immutable request40B at16; entries64B from64.
# Request key32B: media/source/readmode/CDloc/offset/logical length/sectors/jobmode.
# Then staging destination32 and job identity36. Both identity-only, not cache key.
META_BYTES=64+64*SLOTS;MAGIC=0x43444331

def emit(base=0x80206800,meta=0x80210000,payload=0x80300000):
 if not (0x80208000<=meta and meta+META_BYTES<=payload and payload+PAYLOAD_BYTES<=0x80800000):raise ValueError('allocation')
 a=m.Assembler(base)
 def ld(r,o,b):a.i(35,r,b,o,'lw');a.nop()
 def st(r,o,b):a.i(43,r,b,o,'sw')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def j(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def frame(name):
  a.label(name);a.add('sp','sp',-48)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):st(r,16+4*i,'sp')
  a.li('s0',meta);a.mov('s1','a0')
 def end():
  a.label('return')
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):ld(r,16+4*i,'sp')
  a.add('sp','sp',48);a.jr('ra');a.nop()
 def ready():ld('t0',0,'s0');a.li('t1',MAGIC);ne('t0','t1','no')
 # Init invalidates metadata only. Does not clear5MiB payload or game RAM.
 frame('init');a.mov('t0','s0');a.li('t1',META_BYTES//4);a.label('init_loop');st('zero',0,'t0');a.add('t0','t0',4);a.add('t1','t1',-1);ne('t1','zero','init_loop');a.li('t0',MAGIC);st('t0',0,'s0');j('yes')
 frame('begin');ready();ld('t0',8,'s0');ne('t0','zero','no')
 # Bounds: whole sectors only, destination aligned and exclusively original RAM.
 ld('s5',24,'s1');eq('s5','zero','no');a.i(11,'t0','s5',129,'sltiu');eq('t0','zero','no');a.shift(0,'s5','s5',11,'sll')
 ld('t0',32,'s1');a.i(12,'t1','t0',3,'andi');ne('t1','zero','no');a.li('t1',0x80000000);a.rr(43,'t2','t0','t1','sltu');ne('t2','zero','no');a.rr(33,'t2','t0','s5','addu');a.li('t1',0x80200000);a.rr(43,'t3','t1','t2','sltu');ne('t3','zero','no')
 # Logical range must fit exactly in the requested physical payload.
 ld('t0',16,'s1');a.i(11,'t1','t0',2048,'sltiu');eq('t1','zero','no');ld('t1',20,'s1');eq('t1','zero','no');a.rr(33,'t2','t0','t1','addu');a.rr(43,'t3','t2','t1','sltu');ne('t3','zero','no');a.rr(43,'t3','s5','t2','sltu');ne('t3','zero','no')
 # Clock wrap fails closed until next cold init; never invert LRU age order.
 ld('t0',4,'s0');a.add('t0','t0',1);eq('t0','zero','no');st('t0',4,'s0')
 a.add('s2','s0',64);a.li('s3',0);a.li('s4',-1);a.li('t7',0xffffffff);a.label('scan')
 ld('t0',0,'s2');eq('t0','zero','candidate_free')
 # Exact eight-word key, not pointer identity, filename or decoded content.
 for o in range(0,32,4):ld('t0',8+o,'s2');ld('t1',o,'s1');ne('t0','t1','candidate_age')
 j('hit')
 a.label('candidate_age');ld('t0',4,'s2');a.rr(43,'t1','t0','t7','sltu');eq('t1','zero','scan_next');a.mov('t7','t0');a.mov('s4','s3');j('scan_next')
 a.label('candidate_free');a.mov('t7','zero');a.mov('s4','s3')
 a.label('scan_next');a.add('s3','s3',1);a.add('s2','s2',64);a.i(11,'t0','s3',SLOTS,'sltiu');ne('t0','zero','scan')
 a.li('t0',-1);eq('s4','t0','no');a.mov('s3','s4');a.shift(0,'t0','s3',6,'sll');a.add('s2','s0',64);a.rr(33,'s2','s2','t0','addu');st('zero',0,'s2');a.li('s4',1);j('pending')
 a.label('hit');a.li('s4',3)
 a.label('pending');a.add('t0','s3',1);st('t0',8,'s0');st('s4',12,'s0')
 for o in range(0,40,4):ld('t0',o,'s1');st('t0',16+o,'s0')
 a.li('t0',3);ne('s4','t0','no')
 ld('t0',4,'s0');st('t0',4,'s2');ld('a0',32,'s1');a.shift(0,'t0','s3',18,'sll');a.li('a1',payload);a.rr(33,'a1','a1','t0','addu');a.mov('a2','s5');call('copy');j('yes')
 # Check exact pending key+destination+job before overriding any original sync.
 frame('is_hit');ready();call('matches');eq('v0','zero','no');ld('t0',12,'s0');a.li('t1',3);ne('t0','t1','no');j('yes')
 # original CdRead result passed in a1. Failure never publishes data.
 frame('started');a.mov('s5','a1');ready();call('matches');eq('v0','zero','no');ld('t0',12,'s0');a.li('t1',1);ne('t0','t1','no');a.li('t0',1);ne('s5','t0','abort');a.li('t0',2);st('t0',12,'s0');j('yes')
 # original sync result passed in a1; returns unchanged (hit caller supplies0).
 frame('complete');a.mov('s5','a1');ld('t0',0,'s0');a.li('t1',MAGIC);ne('t0','t1','complete_return');call('matches');eq('v0','zero','complete_return');a.li('t0',-1);eq('s5','t0','complete_abort');ne('s5','zero','complete_return');ld('t0',12,'s0');a.li('t1',3);eq('t0','t1','complete_abort');a.li('t1',2);ne('t0','t1','complete_abort')
 ld('s3',8,'s0');a.add('s3','s3',-1);a.shift(0,'t0','s3',6,'sll');a.add('s2','s0',64);a.rr(33,'s2','s2','t0','addu');a.shift(0,'t0','s3',18,'sll');a.li('a0',payload);a.rr(33,'a0','a0','t0','addu');ld('a1',32,'s1');ld('a2',24,'s1');a.shift(0,'a2','a2',11,'sll');call('copy')
 for o in range(0,32,4):ld('t0',o,'s1');st('t0',8+o,'s2')
 ld('t0',4,'s0');st('t0',4,'s2');a.li('t0',1);st('t0',0,'s2') # publish LAST, after complete byte copy/key
 a.label('complete_abort');st('zero',8,'s0');st('zero',12,'s0')
 a.label('complete_return');a.mov('v0','s5');j('return')
 a.label('abort');st('zero',8,'s0');st('zero',12,'s0');j('no')
 a.label('yes');a.li('v0',1);j('return');a.label('no');a.li('v0',0);end()
 a.label('matches');ld('t0',8,'s0');eq('t0','zero','not_match');a.i(11,'t1','t0',SLOTS+1,'sltiu');eq('t1','zero','not_match')
 for o in range(0,40,4):ld('t0',o,'s1');ld('t1',16+o,'s0');ne('t0','t1','not_match')
 a.li('v0',1);a.jr('ra');a.nop();a.label('not_match');a.li('v0',0);a.jr('ra');a.nop()
 a.label('copy');eq('a2','zero','copy_done');a.label('copy_loop');ld('t0',0,'a1');st('t0',0,'a0');a.add('a0','a0',4);a.add('a1','a1',4);a.add('a2','a2',-4);ne('a2','zero','copy_loop');a.label('copy_done');a.jr('ra');a.nop()
 blob=a.finish()
 if base<0x80200000 or base+len(blob)>0x80208000:raise ValueError('code outside fixed core')
 return {'code':blob,'rows':a.rows,'entries':{k:a.labels[k] for k in ['init','begin','is_hit','started','complete']},'meta_bytes':META_BYTES,'payload_bytes':PAYLOAD_BYTES}
