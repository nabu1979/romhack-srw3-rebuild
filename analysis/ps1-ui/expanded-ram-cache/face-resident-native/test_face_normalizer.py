"""Original-versus-clone synthetic MIPS comparison. Private BOOT input only.
No real game, image parser, CHD mutation, emulator provisioning or output assets.
"""
from pathlib import Path
import importlib.util,struct,json,argparse,hashlib
from collections import defaultdict
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'image-resident-native'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'music-resident-native/shared_pool'))
import normalizer_clone as n,face_bridge as bridge,face_adapter as adapter,shared_pool as pool
p=Path(__file__).resolve().parents[2]/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('model',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
STATE=0x8021c100;END=0x8ffffff0
class CPU(m.Machine):
 def __init__(self,*args):super().__init__(*args);self.memory=defaultdict(int);self.hi=self.lo=0;self.uploads=[];self.decodes=0
 def step(self):
  w=self.code[self.pc];fn=w&63
  if w>>26==0 and fn in (16,18,24,25,26,27):
   rs,rt,rd=(w>>21)&31,(w>>16)&31,(w>>11)&31;x,y=self.r[rs],self.r[rt]
   if fn in (24,26):x,y=m.signed(x),m.signed(y)
   value=None
   if fn in (24,25):z=x*y;self.lo=z&0xffffffff;self.hi=(z>>32)&0xffffffff
   elif fn in (26,27):assert y;z=abs(x)//abs(y)*(1 if (x<0)==(y<0) else -1);self.lo=z&0xffffffff;self.hi=(x-z*y)&0xffffffff
   else:value=self.hi if fn==16 else self.lo
   if self.pending_load:
    r,v=self.pending_load
    if r and not(value is not None and r==rd):self.r[r]=v
   if value is not None and rd:self.r[rd]=value
   self.pending_load=None;self.pc,self.next_pc=self.next_pc,self.next_pc+4;return
  super().step()
def body(seed):
 b=bytearray(158);b[0:2]=(1).to_bytes(2,'big');b[2:6]=(128).to_bytes(4,'big')
 for off,v in [(10,8),(12,8),(14,0),(16,0)]:b[off:off+2]=v.to_bytes(2,'big')
 b[18:22]=(16).to_bytes(4,'big')
 for i in range(16):b[22+i*2:24+i*2]=(i*129+seed).to_bytes(2,'big')
 b[126:158]=bytes((i+seed)&255 for i in range(32));return bytes(b)
def run(c,entry,args=(),stackargs=(),data=None):
 c.pc=entry;c.next_pc=entry+4;c.pending_load=None;c.r[29]=0x801ff000;c.r[31]=END
 for i,v in enumerate(args):c.r[4+i]=v
 for i,v in enumerate(stackargs):c.put(c.r[29]+16+i*4,v)
 saved=c.r[16:24];limit=500000
 while c.pc!=END and limit:
  limit-=1;pc=c.pc
  if pc==0x80054538:
   assert data is not None;c.decodes+=1;dst=c.r[5]
   for i,v in enumerate(data):c.put(dst+i,v,1)
   c.r[2]=len(data)
  elif pc==0x80104d78:
   rect=tuple(c.get(c.r[4]+i*2,2) for i in range(4));z=rect[2]*rect[3]*2;assert z<0x10000
   c.uploads.append((rect,bytes(c.get(c.r[5]+i,1) for i in range(z))));c.r[2]=0
  elif pc==0x80104acc:c.r[2]=0
  elif pc==0x8010a7d0:
   dst,src,z=c.r[4:7];assert z<0x10000
   for i in range(z):c.put(dst+i,c.get(src+i,1),1)
   c.r[2]=dst
  else:c.step();continue
  c.pc=c.r[31];c.next_pc=c.pc+4
 assert limit and c.r[16:24]==saved and c.r[29]==0x801ff000
 return c.r[2]
def main(boot):
 raw=boot.read_bytes();assert hashlib.sha256(raw).hexdigest()=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
 def source(lo,hi):return raw[lo-0x80010000+2048:hi-0x80010000+2048]
 src=source(n.START,n.END);shared=pool.emit();po=adapter.emit(shared['entries']);dummy=n.emit(src,0x8020d000,{k:0x80207000 for k in n.POINTS});br=bridge.emit(0x8020c000,STATE,po['entries'],dummy['skips']);cl=n.emit(src,0x8020d000,{k:br['entries'][k] for k in n.POINTS})
 code=m.words(src,n.START)|m.words(source(0x8007884c,0x800788d8),0x8007884c)|m.words(po['code'],0x8020e000)|m.words(shared['code'],0x80209000)|m.words(br['code'],0x8020c000)|m.words(cl['code'],0x8020d000)
 def fresh():
  c=CPU(code,n.START,[0]*32)
  for i,v in enumerate([2,8,4]):c.put(0x8013bd70+i,v,1)
  c.put(0x801c0000,0x5870,2);run(c,shared['entries']['init']);run(c,po['entries']['init']);return c
 args=(0x80100000,0x801c0000,0x801d0000,0);extra=(1,0x1da,0,0x80100200,0x80100400)
 original=fresh();ret=run(original,n.START,args,extra,body(3));assert ret==1
 fallback=fresh();fallback.put(STATE,1);fallback.put(STATE+4,9);fallback.put(STATE+56,1);assert run(fallback,0x8020d000,(args[0],args[1],args[2],1),extra,body(3))==0xffffffff;assert run(fallback,0x8020d000,args,extra,body(3))==ret;assert run(fallback,po['entries']['lookup'],(9,1))==0;assert run(fallback,po['entries']['lookup'],(9,0))>=0x80300000
 cold=fresh();cold.put(STATE,1);cold.put(STATE+4,7);cold.put(STATE+56,1);assert run(cold,0x8020d000,args,extra,body(3))==ret
 assert cold.uploads==original.uploads
 for a,z in [(0x80100000,80),(0x80100200,8),(0x80100400,32)]:assert bytes(cold.get(a+i,1) for i in range(z))==bytes(original.get(a+i,1) for i in range(z))
 # Second normalized image B shares the resident arena before switching back A.
 original_b=fresh();assert run(original_b,n.START,args,extra,body(8))==ret
 cold.put(STATE,1);cold.put(STATE+4,8);cold.put(STATE+56,1);cold.uploads=[]
 assert run(cold,0x8020d000,args,extra,body(8))==ret
 assert cold.uploads==original_b.uploads
 cold.put(STATE+4,7)
 ptr=run(cold,po['entries']['lookup'],(7,0));assert ptr>=0x80300000
 cold.put(STATE,2);cold.put(STATE+8,ptr);cold.put(STATE+56,1);cold.uploads=[];before=cold.decodes
 assert run(cold,0x8020d000,(args[0],ptr,args[2],0),extra,None)==ret
 assert cold.decodes==before and cold.uploads==original.uploads
 for a,z in [(0x80100000,80),(0x80100200,8),(0x80100400,32)]:assert bytes(cold.get(a+i,1) for i in range(z))==bytes(original.get(a+i,1) for i in range(z))
 # Unrelated raw caller during a pending hit must retain original normalization.
 cold.put(STATE,2);cold.put(STATE+56,0);cold.uploads=[];before=cold.decodes
 assert run(cold,0x8020d000,args,extra,body(3))==ret
 assert cold.decodes==before+1 and cold.uploads==original.uploads
 # Invalid selected range on an actual normalized pointer must never decode it.
 cold.put(STATE+56,1);cold.uploads=[];before=cold.decodes
 assert run(cold,0x8020d000,(args[0],ptr,args[2],1),extra,None)==0xffffffff
 assert cold.decodes==before and not cold.uploads
 # A genuine selected subimage1 succeeds and caches a distinct partial normalization.
 two=bytearray(190);one=body(5);two[:2]=(2).to_bytes(2,'big');two[2:18]=one[2:18];two[18:34]=one[2:18];two[18:22]=(160).to_bytes(4,'big');two[34:38]=(32).to_bytes(4,'big')
 for i in range(32):two[38+i*2:40+i*2]=(i*31+7).to_bytes(2,'big')
 two[126:158]=bytes(range(32));two[158:190]=bytes(range(32,64))
 selected_args=(args[0],args[1],args[2],1);orig1=fresh();assert run(orig1,n.START,selected_args,extra,bytes(two))==1
 sel=fresh();sel.put(STATE,1);sel.put(STATE+4,11);sel.put(STATE+40,1);sel.put(STATE+56,1);assert run(sel,0x8020d000,selected_args,extra,bytes(two))==1;assert sel.uploads==orig1.uploads
 selectedptr=run(sel,po['entries']['lookup'],(11,1));assert selectedptr>=0x80300000
 sel.put(STATE,2);sel.put(STATE+8,selectedptr);sel.put(STATE+56,1);sel.uploads=[];count=sel.decodes;assert run(sel,0x8020d000,(args[0],selectedptr,args[2],1),extra,None)==1;assert sel.uploads==orig1.uploads and sel.decodes==count
 report={'status':'synthetic_original_vs_normalized_hit_PASS','source_sha256':cl['source_sha256'],'actual_inverse_relocation_equal':cl['inverse_equal'],'pool_bytes':len(po['code']),'clone_bytes':len(cl['code']),'bridge_bytes':len(br['code']),'normalization_repeated_on_hit':False,'GPU_upload_arguments_and_bytes_equal':True,'palette_and_packet_output_equal':True,'game_execution':False,'original_decoder':'synthetic decompressed body stub','actual_assets_decoded':False,'two_assets_A_B_A':True,'selected_start_fallback0_key_distinct':True,'selected_start1_original_output_equal':True,'unrelated_raw_caller_preserved':True,'invalid_normalized_range_never_decoded':True}
 Path(__file__).with_name('NORMALIZER_MODEL_RESULT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('--boot',type=Path,required=True);main(p.parse_args().boot)
