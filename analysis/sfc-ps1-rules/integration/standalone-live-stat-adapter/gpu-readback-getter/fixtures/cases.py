"""Bounded self-authored MIPS and expected cases. No external binary reads."""
BASE=0x80010000;OWNER=(0x40000,0x40340);CARRIER=(0x50000,0x50400);MARK=0x20000
PIXELS=list(range(0x1001,0x100b));WORDS=[PIXELS[i]|PIXELS[i+1]<<16 for i in range(0,10,2)]
def ins(op,rs,rt,imm):return op<<26|rs<<21|rt<<16|(imm&65535)
def li(r,v):return[ins(15,0,r,v>>16),ins(13,r,r,v)]
def sw(rt,rs,off=0):return ins(43,rs,rt,off)
def lw(rt,rs,off=0):return ins(35,rs,rt,off)
def configs():
 out=[]
 def add(name,f=8,target=0x30000,bcr=0x10004,expected=True,reason=None,**kw):out.append(dict(name=name,fifo_bytes=f,target=target,bcr=bcr,expected_allow=expected,reject_reason=reason,kind='dma',**kw))
 add('f0_owner_before',0,OWNER[0]-16);add('f8_owner_after',8,OWNER[1]);add('f16_ram_exact_end',16,0x1ffff0)
 add('f20_excess',20,expected=False,reason='fifo_excess')
 add('f18_fraction',18,expected=False,reason='fifo_alignment')
 for f in(0,8,16,20):out.append(dict(name='consume_f'+str(f),fifo_bytes=f,target=0x30000,bcr=0x10004,expected_allow=True,kind='consume'))
 for name,target,bcr in [('owner_left',OWNER[0]-8,0x10004),('owner_right',OWNER[1]-8,0x10004),('owner_inside',OWNER[0]+4,0x10004),('owner_containment',OWNER[0]-4,0x10100),('source_carrier',CARRIER[0],0x10004)]:add(name,target=target,bcr=bcr,expected=False,reason='protected_overlap')
 for name,inj,reason in [('unknown','unknown','fifo_unknown_or_error'),('getter_error','error','fifo_unknown_or_error'),('stale','stale','fifo_stale'),('changed','changed','fifo_changed')]:add(name,expected=False,reason=reason,injection=inj)
 add('zero_hi',bcr=4,expected=False,reason='zero_count');add('zero_lo',bcr=0x10000,expected=False,reason='zero_count');add('count_overflow',bcr=0xffffffff,expected=False,reason='count_overflow')
 add('ram_wrap',target=0x1ffff4,expected=False,reason='ram_wrap');add('raw_domain',target=0x00800000,expected=False,reason='madr_domain');add('unaligned',target=0x30001,expected=False,reason='madr_alignment')
 add('disabled_handle',expected=False,reason='disabled_handle',disable_handle=True)
 add('wrong_chcr',expected=False,reason='chcr_mode',chcr=0x01000201)
 return out

def fixture(case,build_kind):
 cfg=dict(case,base=BASE,marker=MARK,protected=[{'start':a,'stop':b}for a,b in(OWNER,CARRIER)],build_kind=build_kind,repeat_getter=64 if build_kind=='getter'else 0)
 w=[0]+li(15,0x1f801810)
 for value in [0xa0000000,0,0x1000a]+WORDS:
  w+=li(9,value)+[sw(9,15)]
 # Set read-return fill word deterministically to drawing-area start (zero).
 w+=li(9,0x10000003)+[sw(9,15,4)]
 if cfg['fifo_bytes']:
  for value in[0xc0000000,0,0x10000+cfg['fifo_bytes']//2]:w+=li(9,value)+[sw(9,15)]
 w += [lw(20,15,4),0]
 cfg['probe_pc']=BASE+len(w)*4;w += [lw(21,15,4),0]
 cfg['read_points']=[]
 if cfg['kind']=='consume':
  for i in range(cfg['fifo_bytes']//4+2):
   w += [lw(22,15),0]
   cfg['read_points'].append(BASE+len(w)*4)
   w += [0]
  cfg['end_pc']=BASE+len(w)*4
 else:
  w+=li(8,0x1f8010a0)+li(9,cfg['target'])+[sw(9,8)]+li(9,cfg['bcr'])+[sw(9,8,4)]
  w+=li(10,0x1f8010f0)+li(9,0x800)+[sw(9,10)]+li(9,cfg.get('chcr',0x01000200))
  cfg['start_pc']=BASE+len(w)*4;w+=[sw(9,8,8)];cfg['end_pc']=BASE+len(w)*4
 w+=li(11,0x80000000+MARK)+li(12,0x12345678)+[sw(12,11),0]
 end=BASE+len(w)*4;w+=[0x08000000|((end>>2)&0x03ffffff),0]
 cfg['code']=w;return cfg
