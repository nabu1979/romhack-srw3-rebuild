"""Two music read callsites only. Original low-RAM read/SDK ownership retained.
Cache entries are successful, sector-rounded raw chunks, never SDK pointers.
"""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('chunk_asm',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE_BYTES=80
# pending0, job4, generation8, dst12, logical16, span20, offset24, key32..51

def emit(base,state,pool,generations=0x80214040):
 a=m.Assembler(base)
 def ld(r,o,b,w=4):a.i({1:36,2:37,4:35}[w],r,b,o,'load');a.nop()
 def st(r,o,b):a.sw(r,o,b)
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def j(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def copy(label,dst,src,n):
  a.label(label);ld('t0',0,src);st('t0',0,dst);a.add(src,src,4);a.add(dst,dst,4);a.add(n,n,-4);ne(n,'zero',label)
 regs=['s0','s1','s2','s3','s4','s5','s6','s7','ra']
 a.label('read');a.add('sp','sp',-112)
 for i,r in enumerate(regs):st(r,64+4*i,'sp')
 for i,r in enumerate(['a0','a1','a2','a3']):st(r,32+4*i,'sp')
 a.li('s6',state);st('zero',0,'s6')
 # No persistent reservation exists while an original CD job is pending.
 a.li('t0',0x80057314);eq('ra','t0','scope');a.li('t0',0x80055a0c);ne('ra','t0','original')
 a.label('scope')
 for r,v in [('a0',1),('a1',0x6006),('a3',0xffffffff)]:a.li('t0',v);ne(r,'t0','original')
 a.i(12,'t0','a2',2047,'andi');ne('t0','zero','original')
 ld('s0',128,'sp');eq('s0','zero','original');a.li('t0',0x30000);a.rr(43,'t1','t0','s0','sltu');ne('t1','zero','original')
 ld('s1',132,'sp');ld('t0',136,'sp');ne('s1','t0','original');a.i(12,'t0','s1',3,'andi');ne('t0','zero','original')
 a.li('t0',0x801c0000);a.rr(43,'t1','s1','t0','sltu');ne('t1','zero','original');a.li('t0',0x801f0000);a.rr(43,'t1','s1','t0','sltu');eq('t1','zero','original')
 a.add('s2','s0',2047);a.li('t0',0xfffff800);a.rr(36,'s2','s2','t0','and');a.rr(33,'t0','s1','s2','addu');a.li('t1',0x801f0000);a.rr(43,'t0','t1','t0','sltu');ne('t0','zero','original')
 st('s1',12,'s6');st('s0',16,'s6');st('s2',20,'s6');st('a2',24,'s6')
 for off,val in [(32,4),(36,6),(48,1)]:a.li('t0',val);st('t0',off,'s6')
 st('a2',40,'s6');st('s0',44,'s6')
 # A hit must not overtake an earlier read into shared original staging.
 for addr in (0x80150d54,0x80125994):a.li('t0',addr);ld('t0',0,'t0');ne('t0','zero','miss')
 a.add('a0','s6',32);a.mov('a1','s2');call(pool['lookup']);eq('v0','zero','miss')
 a.mov('s3','v0');a.mov('s4','v1');copy('hit_copy','s1','s4','s2');a.mov('a0','s3');call(pool['release']);a.li('v0',8);j('return')
 a.label('miss');a.li('t0',1);st('t0',0,'s6')
 a.label('original')
 for i,r in enumerate(['a0','a1','a2','a3']):ld(r,32+4*i,'sp')
 for off in (16,20,24):ld('t0',112+off,'sp');st('t0',off,'sp')
 call(0x8005865c);a.mov('s5','v0');ld('t0',0,'s6');eq('t0','zero','return_value');a.i(11,'t0','v0',8,'sltiu');eq('t0','zero','read_failed')
 st('v0',4,'s6');a.shift(0,'t0','v0',2,'sll');a.li('t1',generations);a.rr(33,'t1','t1','t0','addu');ld('t0',0,'t1');st('t0',8,'s6');j('return_value')
 a.label('read_failed');st('zero',0,'s6')
 a.label('return_value');a.mov('v0','s5')
 a.label('return')
 for i,r in enumerate(regs):ld(r,64+4*i,'sp')
 a.add('sp','sp',112);a.jr('ra');a.nop()
 # Completion occurs before queue decrement and job-slot reuse. Only this
 # successful no-decode seam may publish. Failure/retry paths are untouched.
 a.label('completed');a.li('v1',0x8a);st('v1',0,'v0');a.add('sp','sp',-128)
 allregs=['v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','t8','t9','s0','s1','s2','s3','s4','s5','s6','s7','ra']
 for i,r in enumerate(allregs):st(r,16+4*i,'sp')
 a.li('s6',state);ld('t0',0,'s6');a.li('t1',1);ne('t0','t1','complete_return')
 ld('t0',4,'s6');a.shift(0,'t1','t0',2,'sll');a.shift(0,'t2','t0',5,'sll');a.rr(33,'t2','t2','t1','addu');a.li('t3',0x801562a0);a.rr(33,'s5','t2','t3','addu');ne('v0','s5','complete_return')
 a.li('t2',generations);a.rr(33,'t2','t2','t1','addu');ld('t0',0,'t2');ld('t1',8,'s6');ne('t0','t1','complete_return')
 for off,val,w in [(4,1,4),(12,0x6006,2),(20,0xffffffff,4)]:ld('t0',off,'s5',w);a.li('t1',val);ne('t0','t1','complete_return')
 for jo,so in [(16,24),(24,16),(28,12),(32,12)]:ld('t0',jo,'s5');ld('t1',so,'s6');ne('t0','t1','complete_return')
 st('zero',0,'s6');a.add('a0','s6',32);ld('a1',20,'s6');call(pool['reserve']);eq('v0','zero','complete_return')
 a.mov('s3','v0');a.mov('s1','v1');ld('s4',12,'s6');ld('s2',20,'s6');copy('capture_copy','s1','s4','s2')
 a.mov('a0','s3');call(pool['publish']);eq('v0','zero','abort');a.mov('a0','s3');call(pool['release']);j('complete_return')
 a.label('abort');a.mov('a0','s3');call(pool['abort'])
 a.label('complete_return')
 for i,r in enumerate(allregs):ld(r,16+4*i,'sp')
 a.add('sp','sp',128);a.j(0x8005a900);a.nop()
 code=a.finish()
 # All added code and the current pool use no HI/LO writing operations.
 return dict(code=code,rows=a.rows,state_bytes=STATE_BYTES,entries={n:a.labels[n] for n in ('read','completed')})
