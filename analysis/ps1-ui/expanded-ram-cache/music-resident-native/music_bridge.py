"""Music semantic resident bridge, MIPS-I recipe; no original game bytes.
Only original music callbacks/calls are adapted.  CD queue, copy queue and SDK
stop/open/upload/start remain original.  Source bytes are immutable after read.
"""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('music_asm',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE_BYTES=160
# state: mode0 none/1 reserved DMA/2 published source/3 uncacheable reservation;
# handle4/base8/record12/total16/leading20/span24/job28/generation32,
# key40..59, activeHandle64/activeSeq68, headerEnd72/seqEnd76.
SOUND=0x801564b0

def emit(base,state,pool,image_generations=0x80214040):
 a=m.Assembler(base)
 def ld(r,o,b,w=4):a.i({1:36,2:37,4:35}[w],r,b,o,'load');a.nop()
 def st(r,o,b,w=4):a.i({1:40,2:41,4:43}[w],r,b,o,'store')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def j(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def frame(n):
  a.label(n);a.add('sp','sp',-112)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','s6','s7','ra']):st(r,64+4*i,'sp')
  for i,r in enumerate(['a0','a1','a2','a3']):st(r,32+4*i,'sp')
  a.li('s6',state);a.li('s7',SOUND)
 def restore_args():
  for i,r in enumerate(['a0','a1','a2','a3']):ld(r,32+4*i,'sp')
 def ret(n):
  a.label(n)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','s6','s7','ra']):ld(r,64+4*i,'sp')
  a.add('sp','sp',112);a.jr('ra');a.nop()
 # Called only at5730C, in original571FC. s1/s2 deliberately overridden on
 # resident adoption by rewriting their saved values; caller owns this ABI.
 frame('read');ld('t0',0,'s6');ne('t0','zero','read_original')
 a.li('t0',1);ne('a0','t0','read_original');a.li('t0',0x6006);ne('a1','t0','read_original');a.li('t0',-1);ne('a3','t0','read_original')
 a.li('t0',0x801c0000);ne('s1','t0','read_original');a.li('t0',0x30000);ne('s2','t0','read_original')
 ld('t0',292,'s7');ld('t1',300,'s7');a.i(11,'t2','t1',2048,'sltiu');eq('t2','zero','read_original');a.add('t2','t1',8);a.rr(43,'t2','t0','t2','sltu');ne('t2','zero','read_original')
 a.li('t2',0x100000);a.rr(43,'t2','t2','t0','sltu');ne('t2','zero','read_original');st('t0',16,'s6');st('t1',20,'s6')
 a.add('t2','t0',2047);a.li('t3',0xfffff800);a.rr(36,'t2','t2','t3','and');st('t2',24,'s6')
 a.li('t3',2);st('t3',40,'s6');ld('t3',328,'s7',1);a.i(11,'t4','t3',96,'sltiu');eq('t4','zero','read_original');a.li('t4',0x8011cfd4);a.rr(33,'t4','t4','t3','addu');ld('t3',0,'t4',1);st('t3',44,'s6')
 a.rr(33,'t3','a2','t1','addu');st('t3',48,'s6');a.rr(35,'t3','t0','t1','subu');st('t3',52,'s6');a.li('t3',1);st('t3',56,'s6')
 a.add('a0','s6',40);ld('a1',24,'s6');call(pool['lookup']);ne('v0','zero','read_hit')
 a.add('a0','s6',40);ld('a1',24,'s6');call(pool['reserve']);eq('v0','zero','read_original');a.li('t0',1);st('t0',0,'s6');j('read_adopt')
 a.label('read_hit');a.li('t0',2);st('t0',0,'s6')
 a.label('read_adopt');st('zero',104,'s6');st('v0',4,'s6');st('v1',8,'s6');ld('t0',20,'s6');a.rr(33,'t0','v1','t0','addu');st('t0',12,'s6');st('v1',68,'sp');ld('t0',24,'s6');a.add('t0','t0',2048);st('t0',72,'sp');ld('t0',16,'s6');st('t0',296,'s7')
 ld('t1',0,'s6');a.li('t2',2);eq('t1','t2','read_hit_done')
 ld('t1',12,'s6');st('zero',0,'t1');st('zero',4,'t1')
 restore_args();st('t0',16,'sp');ld('t1',8,'s6');st('t1',20,'sp');st('t1',24,'sp');call(0x8005865c);a.mov('s5','v0');a.i(11,'t0','v0',8,'sltiu');eq('t0','zero','read_abort')
 st('v0',28,'s6');a.shift(0,'t0','v0',2,'sll');a.li('t1',image_generations);a.rr(33,'t1','t1','t0','addu');ld('t0',0,'t1');st('t0',32,'s6');a.mov('v0','s5');j('read_ret')
 a.label('read_abort');ld('a0',4,'s6');call(pool['abort']);st('zero',0,'s6');a.mov('v0','s5');j('read_ret')
 a.label('read_hit_done');a.li('v0',8);st('v0',28,'s6');j('read_ret')
 a.label('read_original');restore_args()
 for off in (16,20,24):ld('t0',112+off,'sp');st('t0',off,'sp')
 call(0x8005865c);ret('read_ret')
 # Music poll only: a hit has no CD job; original helper already treats>=8
 # as finished. All physical misses call the unchanged helper first.
 frame('poll');ld('t0',28,'s6');ne('a0','t0','poll_original');ld('t0',0,'s6');a.li('t1',2);eq('t0','t1','poll_owned_ready');a.li('t1',1);ne('t0','t1','poll_original');ld('t0',104,'s6');a.li('t1',1);ne('t0','t1','poll_original')
 for off,src in [(80,4),(84,8),(88,12),(92,16),(96,28),(100,32)]:ld('t0',off,'s6');ld('t1',src,'s6');ne('t0','t1','poll_original')
 ld('a0',4,'s6');call(pool['publish']);eq('v0','zero','poll_original');a.li('t0',2);st('t0',0,'s6')
 a.label('poll_owned_ready');a.mov('v0','zero');j('poll_ret')
 a.label('poll_original');restore_args();call(0x8005ae74);a.mov('s5','v0');ne('v0','zero','poll_ret_value');ld('t0',0,'s6');a.li('t1',1);ne('t0','t1','poll_ret_value')
 ld('t0',28,'s6');ld('t1',32,'sp');ne('t0','t1','poll_invalid');a.i(11,'t1','t0',8,'sltiu');eq('t1','zero','poll_invalid')
 a.shift(0,'t1','t0',2,'sll');a.li('t2',image_generations);a.rr(33,'t2','t2','t1','addu');ld('t2',0,'t2');ld('t3',32,'s6');ne('t2','t3','poll_invalid')
 a.shift(0,'t2','t0',5,'sll');a.rr(33,'t2','t2','t1','addu');a.li('t1',0x801562a0);a.rr(33,'t2','t2','t1','addu')
 for off,val,w in [(0,0x8a,4),(4,1,4),(12,0x6006,2),(20,0xffffffff,4)]:ld('t0',off,'t2',w);a.li('t1',val);ne('t0','t1','poll_invalid')
 ld('t0',28,'t2');ld('t1',8,'s6');ne('t0','t1','poll_invalid');ld('t0',24,'t2');ld('t1',16,'s6');ne('t0','t1','poll_invalid')
 ld('a0',4,'s6');call(pool['publish']);eq('v0','zero','poll_invalid');a.li('t0',2);st('t0',0,'s6');j('poll_ret_value')
 a.label('poll_invalid');a.li('t0',0x80125994);ld('t0',0,'t0');eq('t0','zero','poll_cancel_ready');a.li('s5',-1);j('poll_ret_value');a.label('poll_cancel_ready');ld('t0',12,'s6');st('zero',0,'t0');st('zero',4,'t0');a.li('t0',3);st('t0',0,'s6')
 a.label('poll_ret_value');a.mov('v0','s5');ret('poll_ret')
 # Copy only mutable bank header. Original sequence bytecode stays resident.
 frame('copy');ld('t0',64,'s6');ne('t0','zero','copy_original');ld('t0',0,'s6');a.li('t1',2);ne('t0','t1','copy_original');ld('t0',12,'s6');ne('a2','t0','copy_original');a.li('t1',0x801a0000);ne('a1','t1','copy_original')
 ld('s0',0,'t0');a.i(11,'t1','s0',9,'sltiu');ne('t1','zero','copy_original');ld('t1',4,'t0');a.add('s1','t1',4);ne('a3','s1','copy_original');a.rr(43,'t1','s1','s0','sltu');ne('t1','zero','copy_original');ld('t1',52,'s6');a.rr(43,'t1','t1','s1','sltu');ne('t1','zero','copy_original');a.li('t1',0x20000);a.rr(43,'t1','t1','s1','sltu');ne('t1','zero','copy_original');a.rr(35,'t1','s1','s0','subu');a.i(11,'t2','t1',32,'sltiu');ne('t2','zero','copy_original')
 st('s0',76,'s6');st('s1',72,'s6');a.rr(33,'a1','a1','s0','addu');a.rr(33,'a2','a2','s0','addu');a.mov('a3','t1');call(0x80054c6c);j('copy_ret')
 a.label('copy_original');st('zero',72,'s6');restore_args();call(0x80054c6c);ret('copy_ret')
 # Original sequence close is synchronous. Release exactly the matching active.
 frame('close');call(0x800f1808);a.mov('s5','v0');ld('t0',32,'sp');ld('t1',68,'s6');ne('t0','t1','close_return');ld('a0',64,'s6');eq('a0','zero','close_return');call(pool['release']);st('zero',64,'s6')
 a.label('close_return');a.mov('v0','s5');ret('close_ret')
 frame('open');ld('t0',0,'s6');a.li('t1',2);ne('t0','t1','open_original');ld('t0',72,'s6');eq('t0','zero','open_original');a.li('t0',0x801a0008);ne('a0','t0','open_original');ld('a0',12,'s6');a.add('a0','a0',8);call(0x800f1e6c);a.mov('s5','v0');a.li('t0',-1);eq('v0','t0','open_cleanup');ld('t0',64,'s6');ne('t0','zero','open_keep_both');ld('t0',4,'s6');st('t0',64,'s6');st('v0',68,'s6');st('zero',0,'s6');j('open_return')
 a.label('open_keep_both');a.li('t0',4);st('t0',0,'s6');j('open_return') # frozen held pin; never evict a new live source
 a.label('open_original');restore_args();call(0x800f1e6c);a.mov('s5','v0')
 a.label('open_cleanup');call('drop_pending')
 a.label('open_return');a.mov('v0','s5');ret('open_ret')
 # Called around original music command1 stage machine. On original error/pop,
 # no uploader/source remains active: discard only our outstanding source pin.
 frame('step');call(0x800556bc);a.mov('s5','v0');ld('t0',330,'s7',1);ne('t0','zero','step_return');call('drop_pending')
 a.label('step_return');a.mov('v0','s5');ret('step_ret')
 frame('drop_pending');ld('t0',0,'s6');eq('t0','zero','drop_return');a.li('t1',4);eq('t0','t1','drop_return');ld('a0',4,'s6');a.li('t1',2);eq('t0','t1','drop_valid');call(pool['abort']);j('drop_clear');a.label('drop_valid');call(pool['release']);a.label('drop_clear');st('zero',104,'s6');st('zero',0,'s6');st('zero',72,'s6');a.label('drop_return');ret('drop_ret')
 # Inline worker success observer: replace 5A8F8/FC, reproduce both original
 # instructions, seal before allocator can reuse the completed slot. No calls.
 a.label('completed');a.li('v1',0x8a);st('v1',0,'v0');a.add('sp','sp',-80)
 regs=['v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','t8','t9','ra']
 for i,r in enumerate(regs):st(r,4*i,'sp')
 a.li('t0',state);ld('t1',0,'t0');a.li('t2',1);ne('t1','t2','completed_return')
 ld('t1',28,'t0');a.i(11,'t2','t1',8,'sltiu');eq('t2','zero','completed_return');a.shift(0,'t2','t1',5,'sll');a.shift(0,'t3','t1',2,'sll');a.rr(33,'t2','t2','t3','addu');a.li('t4',0x801562a0);a.rr(33,'t2','t2','t4','addu');ne('v0','t2','completed_return')
 a.li('t4',image_generations);a.rr(33,'t4','t4','t3','addu');ld('t4',0,'t4');ld('t5',32,'t0');ne('t4','t5','completed_return')
 for off,val,w in [(4,1,4),(12,0x6006,2),(20,0xffffffff,4)]:ld('t3',off,'t2',w);a.li('t4',val);ne('t3','t4','completed_return')
 for jo,so in [(28,8),(24,16)]:ld('t3',jo,'t2');ld('t4',so,'t0');ne('t3','t4','completed_return')
 for dst,src in [(80,4),(84,8),(88,12),(92,16),(96,28),(100,32)]:ld('t3',src,'t0');st('t3',dst,'t0')
 a.li('t3',1);st('t3',104,'t0')
 a.label('completed_return')
 for i,r in enumerate(regs):ld(r,4*i,'sp')
 a.add('sp','sp',80);a.j(0x8005a900);a.nop()
 blob=a.finish();return {'code':blob,'rows':a.rows,'state_bytes':STATE_BYTES,'entries':{n:a.labels[n] for n in ['read','poll','copy','close','open','step','completed']}}
