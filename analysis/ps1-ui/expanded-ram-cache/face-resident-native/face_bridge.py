"""Authored scoped P_FACE selection/normalizer bridge. No game bytes.
Only original window callsites9910C/99084 are adapted; robot path unchanged.
"""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('face_bridge_asm',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE_BYTES=128
# mode0none/1cold/2hit, ID4, ptr8, job12, generation16, active24,
# decodedLen28, decodedPtr32, prefixPtr52, stage1 flag56, generations64..95.
def emit(base,state,pool,skips):
 a=m.Assembler(base)
 def ld(r,o,b,w=4):a.i({1:36,2:37,4:35}[w],r,b,o,'load');a.nop()
 def st(r,o,b,w=4):a.i({1:40,2:41,4:43}[w],r,b,o,'store')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def j(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def frame(name):
  a.label(name);a.add('sp','sp',-80)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):st(r,48+4*i,'sp')
  a.li('s0',state)
 def ret(label):
  a.label(label)
  for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):ld(r,48+4*i,'sp')
  a.add('sp','sp',80);a.jr('ra');a.nop()
 frame('allocated');call(0x800585a0);a.i(11,'t0','v0',8,'sltiu');eq('t0','zero','allocated_ret');a.shift(0,'t0','v0',2,'sll');a.add('t0','t0',64);a.rr(33,'t0','t0','s0','addu');ld('t1',0,'t0');a.add('t1','t1',1);st('t1',0,'t0');ret('allocated_ret')
 frame('load')
 for i,r in enumerate(['a0','a1','a2','a3']):st(r,24+4*i,'sp')
 # Fifth argument comes from caller stack; known caller uses0x80.
 ld('s4',96,'sp');a.mov('s1','a3');ld('t0',24,'s0');ne('t0','zero','load_original')
 ld('t0',0,'s0');a.li('t1',2);ne('t0','t1','load_clear');call(pool['release']);a.label('load_clear');st('zero',0,'s0');st('zero',56,'s0')
 a.li('t0',0x80150d5c);ld('t0',0,'t0');a.li('t1',1);ne('t0','t1','load_original');a.i(11,'t0','s1',512,'sltiu');eq('t0','zero','load_original');a.i(12,'t0','s4',0xfffc,'andi');a.li('t1',0x80);ne('t0','t1','load_original');a.i(12,'t0','s4',3,'andi');st('t0',40,'s0')
 st('s1',4,'s0');a.mov('a0','s1');ld('a1',40,'s0');call(pool['lookup']);eq('v0','zero','load_miss');st('v0',8,'s0');a.li('t0',2);st('t0',0,'s0');a.li('v0',0);j('load_ret')
 a.label('load_miss');a.li('t0',1);st('t0',0,'s0')
 a.label('load_original')
 for i,r in enumerate(['a0','a1','a2','a3']):ld(r,24+4*i,'sp')
 st('s4',16,'sp');call(0x8006eac8);a.mov('s5','v0');ld('t0',0,'s0');a.li('t1',1);ne('t0','t1','load_return_value');a.i(11,'t0','v0',8,'sltiu');eq('t0','zero','load_invalid');st('v0',12,'s0');a.shift(0,'t0','v0',2,'sll');a.li('t1',0x80214040);a.rr(33,'t0','t0','t1','addu');ld('t1',0,'t0');eq('t1','zero','load_invalid');st('t1',16,'s0');j('load_return_value')
 a.label('load_invalid');st('zero',0,'s0');a.label('load_return_value');a.mov('v0','s5');ret('load_ret')
 frame('draw')
 for i,r in enumerate(['a0','a1','a2','a3']):st(r,24+4*i,'sp')
 ld('s4',96,'sp');st('zero',56,'s0');a.li('t0',0x80150d5c);ld('t0',0,'t0');a.li('t1',1);ne('t0','t1','draw_guard_fail');a.li('t0',0x801c0000);ne('a3','t0','draw_guard_fail');a.li('t0',0x8013bd30);ld('t0',0,'t0');ld('t0',40,'t0');a.shift(2,'t0','t0',17,'srl');a.i(12,'t0','t0',511,'andi');ld('t1',4,'s0');ne('t0','t1','draw_guard_fail');ld('t0',40,'s0');ne('s4','t0','draw_guard_fail');ld('t0',0,'s0');a.li('t1',2);eq('t0','t1','draw_hit');a.li('t1',1);ne('t0','t1','draw_guard_fail')
 # Same allocated slot generation, successful nonempty original job only.
 ld('t0',12,'s0');a.i(11,'t1','t0',8,'sltiu');eq('t1','zero','draw_guard_fail');a.shift(0,'t1','t0',2,'sll');a.li('t2',0x80214040);a.rr(33,'t2','t2','t1','addu');ld('t2',0,'t2');ld('t3',16,'s0');ne('t2','t3','draw_guard_fail');a.shift(0,'t1','t0',5,'sll');a.shift(0,'t2','t0',2,'sll');a.rr(33,'t1','t1','t2','addu');a.li('t2',0x801562a0);a.rr(33,'t2','t2','t1','addu')
 for off,value,width in [(0,0x8a,4),(4,1,4),(12,5,2),(20,0xffffffff,4),(28,0x801c0000,4),(32,0x801d0000,4)]:ld('t0',off,'t2',width);a.li('t1',value);ne('t0','t1','draw_guard_fail')
 ld('t0',24,'t2');eq('t0','zero','draw_guard_fail');j('draw_enable')
 a.label('draw_hit');ld('t0',8,'s0');ld('t1',0,'t0',1);a.li('t2',0x50);eq('t1','t2','draw_prefix');a.li('t2',0x70);ne('t1','t2','draw_guard_fail');a.label('draw_prefix');ld('t1',1,'t0',1);a.li('t2',0x58);ne('t1','t2','draw_guard_fail');st('t0',36,'sp')
 a.label('draw_enable');a.li('t0',1);st('t0',56,'s0');j('draw_original')
 a.label('draw_guard_fail');ld('t0',0,'s0');a.li('t1',2);ne('t0','t1','draw_original');a.li('t0',0x8013bd30);ld('t0',0,'t0');ld('t0',40,'t0');a.shift(2,'t0','t0',17,'srl');a.i(12,'t0','t0',511,'andi');a.i(11,'t1','t0',512,'sltiu');eq('t1','zero','draw_invalid');a.mov('s2','t0');call(pool['release']);st('zero',0,'s0');a.li('a0',5);a.li('a1',-1);a.mov('a2','s2');a.li('a3',0x801c0000);a.li('t0',0x801d0000);st('t0',16,'sp');call(0x80058fe8);a.rr(42,'t0','zero','v0','slt');eq('t0','zero','draw_failed');a.li('t0',0x801c0000);st('t0',36,'sp');a.label('draw_original')
 for i,r in enumerate(['a0','a1','a2','a3']):ld(r,24+4*i,'sp')
 st('s4',16,'sp');call(0x8006eac8);a.mov('s5','v0');ld('t0',0,'s0');a.li('t1',2);ne('t0','t1','draw_clear');call(pool['release']);a.label('draw_clear');st('zero',0,'s0');st('zero',24,'s0');st('zero',56,'s0');a.mov('v0','s5');j('draw_ret');a.label('draw_invalid');call(pool['release']);st('zero',0,'s0');st('zero',24,'s0');st('zero',56,'s0');a.label('draw_failed');a.li('v0',-1);ret('draw_ret')
 # Clone callouts: preserve all volatile registers/RA; original function saves its
 # own caller RA before these points. Deliberate overrides write saved registers.
 regs=['v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','t8','t9','ra']
 def gate(name):
  a.label(name);a.add('sp','sp',-80)
  for i,r in enumerate(regs):st(r,4*i,'sp')
  a.li('t0',state)
 def gate_end(label):
  a.label(label)
  for i,r in enumerate(regs):ld(r,4*i,'sp')
  a.add('sp','sp',80);a.jr('ra');a.nop()
 def hit_or_return(label):ld('t1',24,'t0');eq('t1','zero',label);ld('t1',0,'t0');a.li('t2',2);ne('t1','t2',label)
 def skip(name):a.li('t1',skips[name]);st('t1',64,'sp')
 gate('enter');st('zero',24,'t0');st('zero',28,'t0');ld('t1',56,'t0');eq('t1','zero','enter_check_fail');ld('t1',0,'t0');a.li('t2',2);eq('t1','t2','enter_expected_hit');a.li('t2',0x801c0000);j('enter_expected');a.label('enter_expected_hit');ld('t2',8,'t0');a.label('enter_expected');ne('fp','t2','enter_check_fail')
 ld('t1',80+0x20,'sp',2);a.i(11,'t2','t1',4,'sltiu');eq('t2','zero','enter_check_fail');st('t1',60,'t0');ld('t2',0,'t0');a.li('t3',2);ne('t2','t3','enter_start_ok');ld('t2',40,'t0');ne('t1','t2','enter_check_fail');a.label('enter_start_ok');ld('t1',80+0x28,'sp',2);a.li('t2',1);ne('t1','t2','enter_check_fail')
 ld('t1',0,'fp',1);a.li('t2',0x50);eq('t1','t2','enter_type');a.li('t2',0x70);ne('t1','t2','enter_check_fail');a.label('enter_type');ld('t1',1,'fp',1);a.li('t2',0x58);ne('t1','t2','enter_check_fail');st('fp',52,'t0');a.li('t1',1);st('t1',24,'t0');a.label('enter_check_fail');ld('t1',0,'t0');a.li('t2',2);ne('t1','t2','enter_ret');ld('t1',8,'t0');ne('fp','t1','enter_ret');ld('t1',24,'t0');ne('t1','zero','enter_ret');a.li('s3',-1);skip('fail');gate_end('enter_ret')
 gate('decode');hit_or_return('decode_ret');ld('t1',8,'t0');a.add('s2','t1',2);a.mov('fp','s2');a.add('s0','s0',2);a.li('t1',-2);st('t1',12,'sp');skip('decode');gate_end('decode_ret')
 gate('decoded');ld('t1',24,'t0');eq('t1','zero','decoded_ret');ld('t1',0,'sp');eq('t1','zero','decoded_invalid');a.li('t2',0x2ffff);a.rr(43,'t3','t1','t2','sltu');eq('t3','zero','decoded_invalid');a.li('t2',0x801d0002);ne('s0','t2','decoded_invalid');st('t1',28,'t0');st('s0',32,'t0');j('decoded_ret');a.label('decoded_invalid');st('zero',24,'t0');gate_end('decoded_ret')
 gate('descriptor');hit_or_return('descriptor_ret');ld('t1',2,'s0',2);st('t1',0,'sp');skip('descriptor');gate_end('descriptor_ret')
 gate('pixel');hit_or_return('pixel_ret');a.add('s2','s2',16);skip('pixel');gate_end('pixel_ret')
 gate('palette');hit_or_return('palette_ret');skip('palette');gate_end('palette_ret')
 gate('complete');ld('t1',24,'t0');eq('t1','zero','complete_ret');st('zero',24,'t0');ld('t1',0,'t0');a.li('t2',1);ne('t1','t2','complete_ret');ld('t1',0,'sp');ne('t1','zero','complete_ret');a.i(11,'t1','s3',3,'sltiu');eq('t1','zero','complete_ret');eq('s3','zero','complete_ret');ld('a3',28,'t0');eq('a3','zero','complete_ret');ld('a0',4,'t0');ld('a1',52,'t0');ld('a2',32,'t0');ld('t1',16,'sp');st('t1',68,'sp');ld('t1',60,'t0');st('t1',16,'sp');call(pool['publish']);ld('t1',68,'sp');st('t1',16,'sp');gate_end('complete_ret')
 blob=a.finish();return {'code':blob,'entries':{k:a.labels[k] for k in ['allocated','load','draw','enter','decode','decoded','descriptor','pixel','palette','complete']},'rows':a.rows,'state_bytes':STATE_BYTES}
