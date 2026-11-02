"""Authored MIPS-I MAP numeric controller emitter; unlinked, native run unverified.
Caller owns authenticated calculation/postlude/commit receipt and bank lifetime.
No media reader, loader, original data payload or host-runtime dependency here.
"""
from pathlib import Path
import importlib.util,hashlib,struct
P=Path(__file__).resolve().parents[2]/'episode-title/index-cache-native/native_cache.py'
s=importlib.util.spec_from_file_location('owned_mips_assembler',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE_BYTES=4608
DESC_BYTES=644
META_BYTES=DESC_BYTES+1088
RAW=4480;TOKEN=4544
MISS_SCRIPT=bytes((0xfb,0,1,0xbf,3,0xc0,0xb5,0xc3,45,0xf5,0x80,0xff))

def miss_descriptors():
 """Authored F 3x5 MISS runs, native atlas white/black; no game pixel payload."""
 rows=((5,7,7,5,5),(7,2,2,2,7),(7,4,7,1,7),(7,4,7,1,7))
 out=bytearray()
 for foreground in range(2):
  for c,letter in enumerate(rows):
   for y,bits in enumerate(letter):
    x=0
    while x<3:
     if not bits&(4>>x):x+=1;continue
     w=1
     while x+w<3 and bits&(4>>(x+w)):w+=1
     out.extend(struct.pack("<HH4BhhH",5,13,99,230 if foreground else 231,w,1,7-c*4-x-(1-foreground),10-y-(1-foreground),1));x+=w
 out[-2:]=b"\0\0"
 assert len(out)==DESC_BYTES
 return bytes(out)
# Request: two 12-byte Side {actor:u16,damage:u16,hp:u16,miss:u16,raw:u32};
# display mask +24, recovery mask +28, caller generation +32, token +36,
# pointer to private original descriptor238+palette544 payload +40.
REQUEST_BYTES=44
PHASE=0;TICKS=4;DELAY=8;SEEN=12;SIDE=16;MASK=20;RECOVERY=24
REQUEST=32;GLOBALS=80;RESULTS=144;SELECTED=160;POOL=176;META=2736
LEASED=[(0x80156a68,8),(0x8013bfd0,1),(0x8013c068,4),(0x8013beb0,12),(0x8013c118,8),(0x801574e2,6),(0x8013bfac,1),(0x8013c030,4)]
# Full descriptor-chain lease, palettes, raw snapshots and token do not alias.
assert META+META_BYTES<=RAW and RAW+64<=TOKEN and TOKEN+4<=STATE_BYTES

def emit(code_base,state_base,payload_base=None):
 if payload_base is None:payload_base=state_base+STATE_BYTES
 if code_base%4 or state_base%16:raise ValueError('code/state alignment')
 a=m.Assembler(code_base)
 def ld(r,off=0,b='t0',width=4):a.i({1:36,2:37,4:35}[width],r,b,off,'load');a.nop()
 def st(r,off=0,b='t0',width=4):a.i({1:40,2:41,4:43}[width],r,b,off,'store')
 def eq(x,y,l):a.b(4,x,y,l);a.nop()
 def ne(x,y,l):a.b(5,x,y,l);a.nop()
 def jump(l):a.j(l);a.nop()
 def call(l):a.j(l,True);a.nop()
 def constcheck(r,v,l='reject'):a.li('t9',v);ne(r,'t9',l)
 def readabs(r,addr,width=4):a.li('t0',addr);ld(r,0,'t0',width)
 def writeabs(r,addr,width=4):a.li('t0',addr);st(r,0,'t0',width)
 def setabs(addr,v,width=4):a.li('t1',v);writeabs('t1',addr,width)
 def copy(dst,src,n):a.li('a0',dst);a.li('a1',src);a.li('a2',n);call('copy')
 def mask(r,n):a.i(12,r,r,n,'andi')
 # o32 frame: outgoing args16 + preserved s0..s5,ra28 + padding4.
 a.label('step');a.add('sp','sp',-48)
 for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):st(r,16+4*i,'sp')
 a.li('s0',state_base);a.add('s1','s0',REQUEST);ld('t1',REQUEST+32,'s0');ne('a0','t1','fault');ld('s2',PHASE,'s0');eq('s2','zero','start')
 # Ownership cannot change during an active display. Do not restore unknown state.
 ld('t1',32,'s1');ld('t2',REQUEST+32,'s0');ne('t1','t2','fault')
 ld('t1',36,'s1');ld('t2',REQUEST+36,'s0');ne('t1','t2','fault')
 a.li('t1',7);eq('s2','t1','done');a.li('t1',8);eq('s2','t1','fault')
 ld('t1',TICKS,'s0');a.add('t1','t1',1);st('t1',TICKS,'s0');a.i(11,'t2','t1',3601,'sltiu');eq('t2','zero','fault')
 # Original result bytes remain immutable until the caller executes89/05.
 a.li('t0',0x8013c108);a.add('t3','s0',RESULTS)
 for off in range(0,16,4):ld('t1',off,'t0');ld('t2',off,'t3');ne('t1','t2','fault')
 # Preserve the two raw records through asynchronous original scripts.
 for j in range(2):
  ld('t0',REQUEST+12*j+8,'s0');a.add('t3','s0',RAW+j*32);a.li('t4',30);a.label(f'raw_check_{j}')
  ld('t1',0,'t0',1);ld('t2',0,'t3',1);ne('t1','t2','fault');a.add('t0','t0',1);a.add('t3','t3',1);a.add('t4','t4',-1);ne('t4','zero',f'raw_check_{j}')
 readabs('t1',0x8015bd3c);constcheck('t1',0x8005be78,'fault')
 readabs('t1',0x80153360);constcheck('t1',0x8018661c,'fault')
 readabs('t1',0x80153352,2);constcheck('t1',64,'fault')
 call('scan');# v0 live; v1 observed gauge/number/MISS mask
 a.mov('s3','v0');ld('t1',SEEN,'s0');a.rr(37,'t1','t1','v1','or');st('t1',SEEN,'s0')
 for phase,label in [(1,'gauge'),(2,'number_start'),(3,'number'),(4,'retire'),(5,'miss')]:a.li('t1',phase);eq('s2','t1',label)
 jump('fault')
 a.label('start')
 ld('t1',24,'s1');eq('t1','zero','empty_display')
 call('preflight');eq('v0','zero','reject')
 for j in range(2):
  ld('t0',8+j*12,'s1');ld('t1',0x16,'t0',2);ld('t2',4+j*12,'s1',2);ne('t1','t2','reject')
 ld('t1',24,'s1');mask('t1',3);eq('t1','zero','reject');st('t1',MASK,'s0');ld('t1',28,'s1');st('t1',RECOVERY,'s0')
 a.add('a0','s0',REQUEST);a.mov('a1','s1');a.li('a2',REQUEST_BYTES);call('copy')
 copy(state_base+POOL,0x8018661c,2560)
 copy(state_base+META,0x8018ee02,DESC_BYTES);copy(state_base+META+DESC_BYTES,0x8018d4dc,544);copy(state_base+META+DESC_BYTES+544,0x8019e000,544)
 a.li('a0',0);call('lease_globals');off=sum(n for _,n in LEASED)
 readabs('t1',0x80153554);mask('t1',7);st('t1',GLOBALS+off,'s0')
 copy(state_base+RESULTS,0x8013c108,16)
 for j in range(2):
  a.add('a0','s0',RAW+j*32);ld('a1',REQUEST+12*j+8,'s0');a.li('a2',30);call('copy')

 # Install caller-provided, offline-authenticated original metadata. No pixels copied.
 ld('s4',REQUEST+40,'s0');a.li('a0',0x8018ee02);a.mov('a1','s4');a.li('a2',238);call('copy')
 a.li('a0',0x8018d4dc);a.add('a1','s4',238);a.li('a2',544);call('copy')
 a.li('a0',0x8019e000);a.add('a1','s4',238);a.li('a2',512);call('copy')
 # Exact original task reset routine; callee-saved loop registers survive original ABI.
 a.li('s4',0x8018661c);a.li('s5',64);a.label('reset_pool');a.mov('a0','s4');call(0x8005ee90);a.add('s4','s4',40);a.add('s5','s5',-1);ne('s5','zero','reset_pool')
 setabs(0x8015bd3c,0x8005be78);readabs('t1',0x80153350,2);a.i(13,'t1','t1',1,'ori');writeabs('t1',0x80153350,2)
 st('zero',TICKS,'s0');st('zero',SIDE,'s0');ld('t1',MASK,'s0');mask('t1',1);ne('t1','zero','setup');a.li('t1',1);st('t1',SIDE,'s0')
 a.label('setup');st('zero',SEEN,'s0');st('zero',DELAY,'s0');ld('s4',SIDE,'s0');a.shift(0,'t1','s4',3,'sll');a.shift(0,'t2','s4',2,'sll');a.rr(33,'s5','t1','t2','addu');a.add('s5','s5',REQUEST);a.rr(33,'s5','s5','s0','addu')
 ld('t1',2,'s5',2);ld('t2',RECOVERY,'s0');a.emit(m.R['s4']<<21|m.R['t2']<<16|m.R['t2']<<11|6,'srlv t2,t2,s4');mask('t2',1);ne('t2','zero','entry_positive');a.rr(35,'t1','zero','t1','subu');a.label('entry_positive');writeabs('t1',0x80156a68);ld('t1',0,'s5',2);writeabs('t1',0x80156a6c,2);setabs(0x80156a6e,0x37,2)
 for addr,val,w in [(0x8013bfac,1,1),(0x8013c030,0x110230d2,4),(0x8013bfd0,0x38,1),(0x8013c068,0x10d830d7,4)]:setabs(addr,val,w)
 readabs('t1',0x80153554);a.li('t2',0xfffffff8);a.rr(36,'t1','t1','t2','and');writeabs('t1',0x80153554)
 # Each side starts from authenticated F metadata, including after a MISS chain.
 ld('a1',REQUEST+40,'s0');a.li('a0',0x8018ee02);a.li('a2',238);call('copy')
 ld('t1',6,'s5',2);ne('t1','zero','begin_miss');ld('t1',2,'s5',2);eq('t1','zero','number_start');a.li('t1',1);st('t1',PHASE,'s0');a.li('a0',0x801c15b1);call('enqueue');eq('v0','zero','fault');jump('wait')
 a.label('begin_miss');a.li('a0',0x8018ee02);a.addr('a1','miss_descriptors');a.li('a2',DESC_BYTES);call('copy')
 a.li('a0',0x30);a.li('a1',0xd2);call(0x8005fd10);a.mov('a1','v0');a.li('a0',0x1102);a.li('a2',1);call(0x8005f84c)
 a.li('t1',5);st('t1',PHASE,'s0');a.addr('a0','miss_script');call('enqueue');eq('v0','zero','fault');jump('wait')
 a.label('gauge');ld('t1',SEEN,'s0');mask('t1',2);eq('t1','zero','wait');readabs('t1',0x80153554);mask('t1',2);eq('t1','zero','wait');a.li('a0',0x31);a.li('a1',0);call(0x8005fd10);a.mov('a1','v0');a.li('a0',0x1100);a.li('a2',0x10);call(0x8005f84c);a.li('t1',2);st('t1',PHASE,'s0');jump('wait')
 a.label('number_start');a.li('a0',0x801c133a);call('enqueue');eq('v0','zero','fault');a.li('t1',3);st('t1',PHASE,'s0');jump('wait')
 a.label('miss');ld('t1',SEEN,'s0');mask('t1',4);eq('t1','zero','wait');jump('number_complete')
 a.label('number');ld('t1',SEEN,'s0');mask('t1',1);eq('t1','zero','wait');a.label('number_complete');readabs('t1',0x80153554);mask('t1',1);eq('t1','zero','wait');a.li('a0',0x30);a.li('a1',0xe2);call(0x8005fd10);a.mov('a1','v0');a.li('a0',0x1102);a.li('a2',1);call(0x8005f84c);a.li('t1',4);st('t1',PHASE,'s0');st('zero',DELAY,'s0');jump('wait')
 a.label('retire');a.li('t2',10)
 a.label('retire_common');ld('t1',DELAY,'s0');a.add('t1','t1',1);st('t1',DELAY,'s0');a.rr(43,'t3','t1','t2','sltu');ne('t3','zero','wait');ne('s3','zero','wait');readabs('t1',0x80153758,1);ne('t1','zero','wait')
 ld('t1',SIDE,'s0');ne('t1','zero','restore');ld('t1',MASK,'s0');mask('t1',2);eq('t1','zero','restore');a.li('t1',1);st('t1',SIDE,'s0');jump('setup')
 a.label('restore');copy(0x8018661c,state_base+POOL,2560)
 a.li('a0',1);call('lease_globals');off=sum(n for _,n in LEASED)
 readabs('t1',0x80153554);a.li('t2',0xfffffff8);a.rr(36,'t1','t1','t2','and');ld('t2',GLOBALS+off,'s0');a.rr(37,'t1','t1','t2','or');writeabs('t1',0x80153554)
 setabs(0x8015bd3c,0);readabs('t1',0x80153350,2);a.li('t2',0xfffe);a.rr(36,'t1','t1','t2','and');writeabs('t1',0x80153350,2)
 copy(0x8018ee02,state_base+META,DESC_BYTES);copy(0x8018d4dc,state_base+META+DESC_BYTES,544);copy(0x8019e000,state_base+META+DESC_BYTES+544,544)
 a.li('t1',15);st('t1',28,'s0');a.li('t1',7);st('t1',PHASE,'s0');jump('wait') # one normal frame for CLUT restoration before commit
 a.label('empty_display');a.li('t1',7);st('t1',PHASE,'s0');a.li('v0',1);jump('return')
 a.label('done');a.li('v0',1);jump('return')
 a.label('reject');a.li('v0',2);jump('return')
 a.label('fault');a.li('t1',8);st('t1',PHASE,'s0');a.li('v0',3);jump('return')
 a.label('wait');a.li('v0',0)
 a.label('return')
 for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):ld(r,16+4*i,'sp')
 a.add('sp','sp',48);a.jr('ra');a.nop()
 # Table-driven original-global backup/restore; no additional writable ranges.
 a.label('lease_globals');a.add('sp','sp',-40)
 for i,r in enumerate(['s2','s3','s4','s5','ra']):st(r,16+4*i,'sp')
 a.mov('s2','a0');a.li('s3',len(LEASED));a.addr('s4','global_spans');a.add('s5','s0',GLOBALS)
 a.label('global_loop');ld('t2',0,'s4');ld('a2',4,'s4');eq('s2','zero','global_save');a.mov('a0','t2');a.mov('a1','s5');jump('global_copy');a.label('global_save');a.mov('a0','s5');a.mov('a1','t2');a.label('global_copy');a.rr(33,'s5','s5','a2','addu');call('copy');a.add('s4','s4',8);a.add('s3','s3',-1);ne('s3','zero','global_loop')
 for i,r in enumerate(['s2','s3','s4','s5','ra']):ld(r,16+4*i,'sp')
 a.add('sp','sp',40);a.jr('ra');a.nop()
 # Leaf bytecopy supports unaligned descriptor addresses.
 a.label('copy');eq('a2','zero','copy_done');a.label('copy_loop');ld('t1',0,'a1',1);st('t1',0,'a0',1);a.add('a0','a0',1);a.add('a1','a1',1);a.add('a2','a2',-1);ne('a2','zero','copy_loop');a.label('copy_done');a.jr('ra');a.nop()
 # Exact F2B4 pending-record shape; untouched tail bytes14/15.
 a.label('enqueue');readabs('t1',0x80153758,1);a.i(11,'t2','t1',32,'sltiu');eq('t2','zero','q_failure');a.li('t0',0x80153558);a.li('t3',32);a.li('t2',255);a.label('q_find');ld('t1',1,'t0',1);eq('t1','t2','q_free');a.add('t0','t0',16);a.add('t3','t3',-1);ne('t3','zero','q_find');a.label('q_failure');a.li('v0',0);a.jr('ra');a.nop()
 a.label('q_free');a.li('t1',0x8000);st('t1',0,'t0');st('a0',4,'t0');st('zero',8,'t0');a.li('t1',0xf011);st('t1',12,'t0',2);a.li('t0',0x80153758);ld('t1',0,'t0',1);a.add('t1','t1',1);st('t1',0,'t0',1);a.li('v0',1);a.jr('ra');a.nop()
 # Active pool may contain only our original MAP roots/descendants. No original task deletion.
 a.label('scan');a.li('v0',0);a.li('v1',0);a.li('t0',0x8018661c);a.li('t3',64)
 a.label('scan_row');ld('t1',0,'t0');mask('t1',1);eq('t1','zero','scan_next');a.li('v0',1);ld('t4',16,'t0');ld('t5',20,'t0')
 # A task must have at least one live stream in one of the three bounded roots.
 a.li('t6',0)
 for reg in ['t4','t5']:
  for idx,(lo,hi,bit) in enumerate([(0x801c133a,0x801c13f0,1),(0x801c15b1,0x801c1653,2),("miss_script","miss_script_end",4)]):
   nxt=f'scan_{reg}_{idx}';(a.addr if isinstance(lo,str) else a.li)('t7',lo);a.rr(43,'t8',reg,'t7','sltu');ne('t8','zero',nxt);(a.addr if isinstance(hi,str) else a.li)('t7',hi);a.rr(43,'t8',reg,'t7','sltu');eq('t8','zero',nxt);a.li('t6',1);a.i(13,'v1','v1',bit,'ori');a.label(nxt)
 eq('t6','zero','scan_bad')
 a.label('scan_next');a.add('t0','t0',40);a.add('t3','t3',-1);ne('t3','zero','scan_row')
 a.li('t0',0x80153558);a.li('t3',32);a.li('t2',255);a.label('scan_queue');ld('t1',1,'t0',1);eq('t1','t2','scan_queue_next');a.li('v0',1);ld('t4',4,'t0');a.li('t6',0)
 for idx,(lo,hi) in enumerate([(0x801c133a,0x801c13f0),(0x801c15b1,0x801c1653),("miss_script","miss_script_end")]):
  nxt=f'queue_range_{idx}';(a.addr if isinstance(lo,str) else a.li)('t7',lo);a.rr(43,'t8','t4','t7','sltu');ne('t8','zero',nxt);(a.addr if isinstance(hi,str) else a.li)('t7',hi);a.rr(43,'t8','t4','t7','sltu');eq('t8','zero',nxt);a.li('t6',1);a.label(nxt)
 eq('t6','zero','scan_bad');a.label('scan_queue_next');a.add('t0','t0',16);a.add('t3','t3',-1);ne('t3','zero','scan_queue');a.jr('ra');a.nop()
 a.label('scan_bad');# tail exit via controller frame; do not overwrite foreign state
 jump('fault')
 a.label('preflight')
 # Reject before any mutation if original renderer/queue is owned or disabled.
 readabs('t1',0x8015bd3c);ne('t1','zero','preflight_no')
 readabs('t1',0x80153350,2);mask('t1',1);ne('t1','zero','preflight_no')
 readabs('t1',0x80153360);constcheck('t1',0x8018661c,'preflight_no')
 readabs('t1',0x80153352,2);constcheck('t1',64,'preflight_no')
 readabs('t1',0x80153758,1);ne('t1','zero','preflight_no')
 readabs('t1',0x80155800);mask('t1',0x34);ne('t1','zero','preflight_no')
 readabs('t1',0x80156cb8);mask('t1',0x200);eq('t1','zero','preflight_no')
 readabs('t0',0x8013bd3c);a.li('t2',0x80000000);a.rr(43,'t1','t0','t2','sltu');ne('t1','zero','preflight_no');a.li('t2',0x801fff5f);a.rr(43,'t1','t2','t0','sltu');ne('t1','zero','preflight_no');ld('t1',0xa0,'t0',1);mask('t1',4);ne('t1','zero','preflight_no')
 # No pre-existing active task or occupied queue may be borrowed.
 a.li('t0',0x8018661c);a.li('t3',64);a.label('check_pool');ld('t1',0,'t0');mask('t1',1);ne('t1','zero','preflight_no');a.add('t0','t0',40);a.add('t3','t3',-1);ne('t3','zero','check_pool')
 a.li('t0',0x80153558);a.li('t3',32);a.li('t2',255);a.label('check_queue');ld('t1',1,'t0',1);ne('t1','t2','preflight_no');a.add('t0','t0',16);a.add('t3','t3',-1);ne('t3','zero','check_queue')
 # Original metadata layout required by existing number/gauge scripts.
 for addr,value,width in [(0x8015336c,0x8018e41c,4),(0x80153370,0x8018d41c,4),(0x801533b0,0,2),(0x80153430,0x60,2),(0x8013bd24,0x8019c000,4)]:readabs('t1',addr,width);constcheck('t1',value,'preflight_no')
 readabs('t1',0x801533f0,2);a.i(11,'t2','t1',0xc6,'sltiu');ne('t2','zero','preflight_no');readabs('t1',0x80155800);mask('t1',0x2000);ne('t1','zero','preflight_no')
 a.li('v0',1);a.jr('ra');a.nop();a.label('preflight_no');a.li('v0',0);a.jr('ra');a.nop()
 # Prepare executes before D0 override. Failed classification leaves original route intact.
 # a0 resident owner pointer; return v0 bool. No game-state stores here.
 a.label('prepare');a.add('sp','sp',-48)
 for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):st(r,16+4*i,'sp')
 a.li('s0',state_base);a.mov('s1','a0');ld('t1',PHASE,'s0');eq('t1','zero','prepare_idle');a.li('t2',7);ne('t1','t2','prepare_no')
 a.label('prepare_idle');call('preflight');eq('v0','zero','prepare_no');ld('t1',TOKEN,'s0');a.li('t2',0xffffffff);eq('t1','t2','prepare_no');readabs('t1',0x8013c0ac,1);a.i(11,'t2','t1',32,'sltiu');eq('t2','zero','prepare_no')
 readabs('s4',0x8013c0ad,1);a.i(11,'t2','s4',32,'sltiu');ne('t2','zero','counter_ordinary')
 a.add('t2','s4',-251);a.i(11,'t2','t2',3,'sltiu');eq('t2','zero','prepare_no')
 readabs('t1',0x8013c108,2);ne('t1','zero','prepare_no');readabs('t1',0x8013c10a,2);ne('t1','zero','prepare_no')
 a.label('counter_ordinary')
 readabs('s2',0x8013bd28);readabs('s3',0x8013bd34)
 # Fixed known-format bounds, not arbitrary host pointers.
 for reg,extent in [('s2',74*16),('s3',74*30)]:
  a.li('t1',0x80000000);a.rr(43,'t2',reg,'t1','sltu');ne('t2','zero','prepare_no');a.li('t1',0x80200000-extent);a.rr(43,'t2','t1',reg,'sltu');ne('t2','zero','prepare_no')
 # Same five ownership intervals, table-driven without weakening the predicates.
 for reg,extent in [('s2',74*16),('s3',74*30)]:
  a.addr('t0','owned_ranges');a.li('t3',5);a.add('t4',reg,extent);a.label('alias_loop_'+reg)
  ld('t1',4,'t0');a.rr(43,'t2',reg,'t1','sltu');eq('t2','zero','alias_next_'+reg);ld('t1',0,'t0');a.rr(43,'t2','t1','t4','sltu');ne('t2','zero','prepare_no');a.label('alias_next_'+reg);a.add('t0','t0',8);a.add('t3','t3',-1);ne('t3','zero','alias_loop_'+reg)
 # Each Side names the opposite original actor. No linked/alternative recipients.
 for side in range(2):
  readabs('t1',0x8013bffc+1-side,1);a.i(11,'t2','t1',74,'sltiu');eq('t2','zero','prepare_no');st('t1',REQUEST+side*12,'s0',2);a.shift(0,'t1','t1',4,'sll');a.rr(33,'t0','s2','t1','addu')
  ld('t1',0,'t0',1);a.li('t2',255);eq('t1','t2','prepare_no');ld('t1',8,'t0',1);ne('t1','t2','prepare_no');ld('t1',4,'t0');a.li('t2',0x10000004);a.rr(36,'t1','t1','t2','and');ne('t1','zero','prepare_no')
  ld('t1',2,'t0',1);a.i(11,'t2','t1',74,'sltiu');eq('t2','zero','prepare_no');a.shift(0,'t2','t1',5,'sll');a.shift(0,'t1','t1',1,'sll');a.rr(35,'t2','t2','t1','subu');a.rr(33,'t0','s3','t2','addu');st('t0',REQUEST+side*12+8,'s0');ld('t1',0x16,'t0',2);eq('t1','zero','prepare_no');st('t1',REQUEST+side*12+4,'s0',2)
  readabs('t2',0x8013c110-side*8+2,2);st('t2',REQUEST+side*12+2,'s0',2);st('zero',REQUEST+side*12+6,'s0',2)
 ld('t1',REQUEST,'s0',2);ld('t2',REQUEST+12,'s0',2);eq('t1','t2','prepare_no');ld('t1',REQUEST+8,'s0');ld('t2',REQUEST+20,'s0');eq('t1','t2','prepare_no')
 a.li('s5',0) # display mask
 for side in range(2):
  end=f'class_end{side}';miss=f'class_miss{side}';hit=f'class_hit{side}';lethal=f'class_lethal{side}'
  if side==1:
   a.i(11,'t1','s4',32,'sltiu');eq('t1','zero',end)
  readabs('t1',0x8013c110-side*8,2);ld('t2',REQUEST+side*12+2,'s0',2);ld('t3',REQUEST+side*12+4,'s0',2)
  if side==0:
   a.li('t4',0xfc);ne('s4','t4','not_guard');a.i(14,'t1','t1',0x20,'xori');jump('category_ready');a.label('not_guard');a.li('t4',0xfd);ne('s4','t4','category_ready');a.i(14,'t1','t1',0x30,'xori');a.label('category_ready')
  a.i(12,'t4','t1',0xfffe,'andi');eq('t4','zero',miss)
  a.i(12,'t4','t1',0xfffa,'andi');a.li('t6',2);eq('t4','t6',hit);a.li('t6',10);eq('t4','t6',lethal);jump('prepare_no')
  a.label(miss);ne('t2','zero','prepare_no');a.li('t4',1);st('t4',REQUEST+side*12+6,'s0',2);a.i(13,'s5','s5',1<<side,'ori');jump(end)
  a.label(hit);a.rr(43,'t4','t2','t3','sltu');eq('t4','zero','prepare_no');a.i(13,'s5','s5',1<<side,'ori');jump(end)
  a.label(lethal);ne('t2','t3','prepare_no');a.i(13,'s5','s5',1<<side,'ori')
  if side==0:
   # Primary death suppresses the counter's HP impact; originalcommit still owns resources.
   jump('primary_dead')
  a.label(end)
 jump('prepare_yes')
 a.label('primary_dead');a.li('s5',1)
 readabs('t1',0x8013c108,2);ld('t2',REQUEST+14,'s0',2);ld('t3',REQUEST+16,'s0',2);a.i(12,'t4','t1',0xfffe,'andi');eq('t4','zero','suppressed_miss');a.i(12,'t4','t1',0xfffa,'andi');a.li('t5',2);ne('t4','t5','prepare_no');a.rr(43,'t4','t3','t2','sltu');ne('t4','zero','prepare_no');jump('prepare_yes');a.label('suppressed_miss');ne('t2','zero','prepare_no')
 a.label('prepare_yes');st('s5',REQUEST+24,'s0');st('zero',REQUEST+28,'s0');st('s1',REQUEST+32,'s0');ld('t1',TOKEN,'s0');a.add('t1','t1',1);st('t1',TOKEN,'s0');st('t1',REQUEST+36,'s0');a.li('t1',payload_base);st('t1',REQUEST+40,'s0');st('zero',PHASE,'s0');a.li('v0',1);jump('prepare_return')
 a.label('prepare_no');a.li('v0',0)
 a.label('prepare_return')
 for i,r in enumerate(['s0','s1','s2','s3','s4','s5','ra']):ld(r,16+4*i,'sp')
 a.add('sp','sp',48);a.jr('ra');a.nop()
 # Background builder callback at7152C, after original yield, before row0.
 # Wrapper must only call while this bank/state generation is resident.
 a.label('window_template');a.add('sp','sp',-64)
 regs=['v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','t8','t9']
 for i,r in enumerate(regs):st(r,4*i,'sp')
 a.li('t0',state_base);ld('t1',PHASE,'t0');a.li('t2',7);ne('t1','t2','window_return');ld('t1',28,'t0');eq('t1','zero','window_return');ne('s5','zero','window_return') # s5 is original row index21
 a.i(11,'t2','s6',2,'sltiu');eq('t2','zero','window_return') # s6=window22
 readabs('t2',0x8013c060);a.i(11,'t3','t2',2,'sltiu');eq('t3','zero','window_return')
 a.shift(0,'t3','s6',1,'sll');a.rr(33,'t3','t3','t2','addu');a.li('t4',1);a.emit(m.R['t3']<<21|m.R['t4']<<16|m.R['t4']<<11|4,'sllv t4,t4,t3');a.rr(36,'t5','t1','t4','and');eq('t5','zero','window_return')
 a.shift(0,'t3','t3',2,'sll');a.li('t5',0x8012252c);a.rr(33,'t5','t5','t3','addu');ld('t5',0,'t5');ne('t5','s2','window_return') # s2 original packet pointer18
 # Verify current pointer equals its fixed known table entry, not arbitrary RAM.
 a.li('t6',0x80182f1c);a.li('t7',0);eq('t3','t7','window_pointer_check');a.li('t6',0x8017e91c);a.li('t7',4);eq('t3','t7','window_pointer_check');a.li('t6',0x8018ce1c);a.li('t7',8);eq('t3','t7','window_pointer_check');a.li('t6',0x8018881c)
 a.label('window_pointer_check');ne('t5','t6','window_return');a.li('t7',0);a.mov('t8','t5')
 a.label('window_row');a.li('t6',0)
 a.label('window_col');a.li('t9',3);st('t9',3,'t8',1);a.li('t9',0x75);st('t9',7,'t8',1);st('t6',8,'t8',2);st('t7',10,'t8',2);a.add('t8','t8',16);a.add('t6','t6',8);a.li('t9',320);ne('t6','t9','window_col');a.add('t7','t7',8);a.li('t9',224);ne('t7','t9','window_row')
 a.li('t0',state_base);ld('t1',28,'t0');a.rr(38,'t1','t1','t4','xor');st('t1',28,'t0')
 a.label('window_return')
 for i,r in enumerate(regs):ld(r,4*i,'sp')
 a.add('sp','sp',64);a.jr('ra');a.nop()
 a.label('global_spans')
 for addr,n in LEASED:a.emit(addr,'.word global address');a.emit(n,'.word global size')
 a.label('owned_ranges')
 for lo,hi in [(0x8018661c,0x8018701c),(0x8018d4dc,0x8018d6fc),(0x8018ee02,0x8018ee02+DESC_BYTES),(0x8019e000,0x8019e220),(0x801c0000,0x801d0000)]:a.emit(lo,'.word interval lo');a.emit(hi,'.word interval hi')
 a.label('miss_script')
 for off in range(0,len(MISS_SCRIPT),4):a.emit(int.from_bytes(MISS_SCRIPT[off:off+4],'little'),'.word authored MISS script')
 a.label('miss_script_end');a.label('miss_descriptors')
 desc=miss_descriptors()
 for off in range(0,len(desc),4):a.emit(int.from_bytes(desc[off:off+4],'little'),'.word authored MISS descriptor')
 code=a.finish()
 spans=[(code_base,len(code)),(state_base,STATE_BYTES),(payload_base,782)]
 for i,(start,size) in enumerate(spans):
  if not (0x80200000<=start<start+size<=0x80800000):raise ValueError('8MiB expansion owner range')
  for old_start,old_size in spans[:i]:
   if start<old_start+old_size and old_start<start+size:raise ValueError('code/state/payload overlap')
 return {'code':code,'rows':a.rows,'entries':a.labels,'state_bytes':STATE_BYTES,'request_bytes':REQUEST_BYTES,'native_execution':False,'incomplete':['resident receipt integration and native execution of original task descendants','metadata payload provenance/pixel readiness','resident display callback/generation lifecycle','native window hook/residency integration','native runtime unverified']}
if __name__=='__main__':
 x=emit(0x80200000,0x80204000,0x80206000);print({'code_bytes':len(x['code']),'state_bytes':x['state_bytes'],'combined':len(x['code'])+x['state_bytes'],'incomplete':x['incomplete']})
