"""Synthetic emitted-instruction test; original functions stubbed, no game execution."""
import importlib.util,json
from pathlib import Path
from collections import defaultdict
import native_display as n
R=Path(__file__).resolve().parents[4]
s=importlib.util.spec_from_file_location('model',R/'analysis/ps1-ui/opening-telop/native-fastforward-review/mips_model.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
BASE=0x80200000;STATE=0x80220000;PAYLOAD=0x80204000;OWNER=0x80205100;END=0x8ffffff0
x=n.emit(BASE,STATE,PAYLOAD)
class CPU(m.Machine):
 def step(self):
  w=self.code[self.pc]
  if w>>26==0 and w&63 in (4,6):
   assert self.pending_load is None
   rs,rt,rd=(w>>21)&31,(w>>16)&31,(w>>11)&31
   self.r[rd]=((self.r[rt]<<(self.r[rs]&31)) if w&63==4 else self.r[rt]>>(self.r[rs]&31))&0xffffffff
   self.pc,self.next_pc=self.next_pc,self.next_pc+4;return
  super().step()
def fresh(flags=3,damage=12):
 c=CPU(m.words(x['code'],BASE),BASE,[0]*32);c.memory=defaultdict(int)
 for a,w in c.code.items():c.put(a,w)
 for a,v in {0x80153360:0x8018661c,0x80153352:64,0x80156cb8:0x200,0x8013bd3c:0x80100000,0x8015336c:0x8018e41c,0x80153370:0x8018d41c,0x80153430:0x60,0x8013bd24:0x8019c000,0x801533f0:0xc6,0x8013bd28:0x80110000,0x8013bd34:0x80120000}.items():c.put(a,v)
 c.put(0x8013bffc,0,1);c.put(0x8013bffd,1,1);c.put(0x8013c0ac,1,1);c.put(0x8013c0ad,0xfc,1)
 for i in range(2):
  c.put(0x80110000+16*i+2,i,1);c.put(0x80110000+16*i+8,255,1);c.put(0x80120000+30*i+0x16,100,2)
 for i in range(32):c.put(0x80153558+16*i+1,255,1)
 c.put(0x8013c110,flags|0x20,2);c.put(0x8013c112,damage,2)
 for i in range(2560):c.put(0x8018661c+i,(i*6)&254,1)
 for i in range(64):c.put(0x8018661c+40*i,0)
 for i in range(782):c.put(PAYLOAD+i,i&255,1)
 return c
def run(c,entry):
 c.pc=x['entries'][entry];c.next_pc=c.pc+4;c.pending_load=None;c.r[4]=OWNER;c.r[29]=0x801ff000;c.r[31]=END
 saved=list(c.r[16:24]);limit=400000
 while c.pc!=END and limit:
  limit-=1
  if c.pc==0x8005ee90:
   p=c.r[4];f=c.get(p)&0x200;a=c.get(p+28,1);b=c.get(p+30,1)
   for i in range(40):c.put(p+i,0,1)
   c.put(p,f);c.put(p+12,256,2);c.put(p+14,256,2);c.put(p+28,a,1);c.put(p+30,b,1)
   c.pc=c.r[31];c.next_pc=c.pc+4
  elif c.pc in (0x8005fd10,0x8005f84c,0x80056db8):
   c.r[2]=0;c.pc=c.r[31];c.next_pc=c.pc+4
  else:c.step()
 assert limit and c.r[16:24]==saved and c.r[29]==0x801ff000 and not c.load_hazards
 return c.r[2]
c=fresh(0,0);assert run(c,'prepare')==1;assert c.get(STATE+n.REQUEST+6,2)==1;assert c.get(STATE+n.REQUEST+24)==1;assert run(c,'step')==0 and c.get(STATE)==5
assert c.get(0x80153558+4)==x['entries']['miss_script']
assert bytes(c.get(0x8018ee02+i,1) for i in range(n.DESC_BYTES))==n.miss_descriptors()
c=fresh(2,0);assert run(c,'prepare')==1;assert c.get(STATE+n.REQUEST+6,2)==0;assert run(c,'step')==0 and c.get(STATE)==3
assert c.get(0x80153558+4)==0x801c133a
c=fresh();assert run(c,'prepare')==1;c.put(0x8015bd3c,123);before=dict(c.memory);assert run(c,'step')==2;assert c.get(STATE)==0
c=fresh();assert run(c,'prepare')==1
pool=bytes(c.get(0x8018661c+i,1) for i in range(2560));meta=[bytes(c.get(a+i,1) for i in range(z)) for a,z in [(0x8018ee02,n.DESC_BYTES),(0x8018d4dc,544),(0x8019e000,544)]]
assert run(c,'step')==0 and c.get(STATE)==1
assert c.get(0x80156a68)==0xfffffff4
# Synthetic task engine consumes queue, reports gauge then number completion.
def clearq():
 for i in range(32):c.put(0x80153558+16*i+1,255,1)
 c.put(0x80153758,0,1)
clearq();c.put(STATE+n.SEEN,2);c.put(0x80153554,2)
assert run(c,'step')==0 and c.get(STATE)==2
assert run(c,'step')==0 and c.get(STATE)==3
clearq();c.put(STATE+n.SEEN,3);c.put(0x80153554,3)
assert run(c,'step')==0 and c.get(STATE)==4
for _ in range(10):assert run(c,'step')==0
assert c.get(STATE)==7
assert bytes(c.get(0x8018661c+i,1) for i in range(2560))==pool
assert [bytes(c.get(a+i,1) for i in range(z)) for a,z in [(0x8018ee02,n.DESC_BYTES),(0x8018d4dc,544),(0x8019e000,544)]]==meta
assert run(c,'step')==1
print(json.dumps({'synthetic_emitted_mips':'PASS','cases':['miss_descriptor_chain_and_script','hit_zero_numeric_root','prelease_reject','positive_start_wait','stubbed_retirement_exact_restore_next_tick_ready'],'original_game_functions':'ABI stubs','game_execution':False}))
# MISS -> hit-0: exercise the authored stream allowlist, per-side descriptor reset,
# completion signal/10-tick lifetime, exact enlarged lease restore and no SE call.
c=fresh(0,0);c.put(0x8013c0ad,1,1);c.put(0x8013c110,0,2);c.put(0x8013c108,2,2)
for i in range(n.DESC_BYTES):c.put(0x8018ee02+i,(i*7+19)&255,1)
before=bytes(c.get(0x8018ee02+i,1)for i in range(n.DESC_BYTES))
assert run(c,'prepare')==1 and c.get(STATE+n.REQUEST+24)==3
assert run(c,'step')==0 and c.get(STATE)==5
assert run(c,'step')==0 and c.get(STATE)==5  # queued private MISS is an allowed stream
clearq();c.put(STATE+n.SEEN,4);c.put(0x80153554,1)
assert run(c,'step')==0 and c.get(STATE)==4
for _ in range(9):assert run(c,'step')==0 and c.get(STATE)==4
assert run(c,'step')==0 and c.get(STATE)==3 and c.get(STATE+n.SIDE)==1
assert bytes(c.get(0x8018ee02+i,1)for i in range(238))==bytes(c.get(PAYLOAD+i,1)for i in range(238))
assert c.get(0x80153558+4)==0x801c133a
clearq();c.put(STATE+n.SEEN,1);c.put(0x80153554,1)
assert run(c,'step')==0 and c.get(STATE)==4
for _ in range(10):assert run(c,'step')==0
assert c.get(STATE)==7 and bytes(c.get(0x8018ee02+i,1)for i in range(n.DESC_BYTES))==before
assert run(c,'step')==1
# Primary death still suppresses the counter display; no fabricated MISS for no counter.
c=fresh(10,100);c.put(0x8013c0ad,1,1);c.put(0x8013c110,10,2)
assert run(c,'prepare')==1 and c.get(STATE+n.REQUEST+24)==1
# Active result changes and foreign task streams fault, never silently restore/commit.
c=fresh(0,0);assert run(c,'prepare')==1 and run(c,'step')==0
c.put(0x8013c112,1,2);assert run(c,'step')==3
c=fresh(0,0);assert run(c,'prepare')==1 and run(c,'step')==0
c.put(0x80153558+4,0x801c16bf);assert run(c,'step')==3
print(json.dumps({'f_style_extended_model':'PASS','cases':['MISS_then_hit0','10_tick_retire','restore644','primary_death_suppression','active_result_fault','foreign_stream_fault'],'game_execution':False}))
