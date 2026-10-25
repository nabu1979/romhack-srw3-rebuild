"""Synthetic emitted-MIPS A-B-A music owner test. SDK/CD/copy calls are stubs.
No emulator/game execution or data output. Real shared allocator instructions run.
"""
from pathlib import Path
from collections import defaultdict
import importlib.util,sys,json
import music_bridge as b
sys.path.insert(0,str(Path(__file__).parent/'shared_pool'))
import shared_pool as p
f=Path(__file__).resolve().parents[2]/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('music_model',f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
BASE=0x8020b000;STATE=0x8021b000;GEN=0x80214040;END=0x8ffffff0;S=b.SOUND
po=p.emit();br=b.emit(BASE,STATE,po['entries']);c=m.Machine(m.words(po['code'],0x80209000)|m.words(br['code'],BASE),BASE,[0]*32);c.memory=defaultdict(int)
reads=[];copies=[];opens=[];closes=[];step_status=1;next_handle=0;actual_stage=False

def invoke(entry,args=(),stack=(),original_read=False):
 global next_handle
 c.pc=entry;c.next_pc=entry+4;c.pending_load=None;c.r[29]=0x801ff000;c.r[31]=END
 for i in range(4):c.r[4+i]=args[i] if i<len(args) else 0
 for i,x in enumerate(stack):c.put(c.r[29]+16+4*i,x)
 if original_read:c.r[17]=0x801c0000;c.r[18]=0x30000
 before=c.r[16:24];limit=2000000
 while c.pc!=END and limit:
  limit-=1;pc=c.pc
  if pc==0x8005865c:
   length=c.get(c.r[29]+16);dst=c.get(c.r[29]+20);reads.append((tuple(c.r[4:8]),length,dst))
   job=0x801562a0;c.put(GEN,c.get(GEN)+1)
   for off,value in [(0,0x83),(4,1),(12,0x6006),(16,c.r[6]),(20,0xffffffff),(24,length),(28,dst),(32,dst)]:c.put(job+off,value)
   c.r[2]=0
  elif pc==0x8005ae74:c.r[2]=0 if c.r[4]>=8 or c.get(0x801562a0+36*c.r[4]) in(0x80,0x81,0x8a) else 0xffffffff
  elif pc==0x80054c6c:
   copies.append(tuple(c.r[4:8]));_,dst,src,n=c.r[4:8]
   for i in range(n):c.put(dst+i,c.get(src+i,1),1)
   c.r[2]=8
  elif pc==0x800f1808:closes.append(c.r[4]);c.r[2]=0
  elif pc==0x800f1e6c:opens.append(tuple(c.r[4:8]));c.r[2]=next_handle;next_handle+=1
  elif pc==0x80054d48:c.r[2]=0
  elif pc==0x800fc08c:c.r[2]=1
  elif pc==0x800fc84c:c.r[2]=1
  elif pc==0x800fcacc:c.r[2]=1
  elif pc in (0x800f635c,0x800f671c,0x800f43fc):c.r[2]=0
  elif pc==0x800556bc and not actual_stage:c.put(S+330,step_status,1);c.r[2]=1
  else:c.step();continue
  c.pc=c.r[31];c.next_pc=c.pc+4
 assert limit and c.r[29]==0x801ff000 and not c.load_hazards
 after=c.r[16:24]
 assert after[:1]+after[3:]==before[:1]+before[3:] if original_read else after==before
 return c.r[2]

def body(n=4000,seq=32,header=128):
 z=bytearray((i*17+11)&255 for i in range(n));z[:4]=seq.to_bytes(4,'little');z[4:8]=(header-4).to_bytes(4,'little');return z

def start(id,offset,raw):
 c.put(S+328,id,1);c.put(0x8011cfd4+id,id,1);leading=offset&2047;aligned=offset&~2047;total=leading+len(raw)
 for off,value in [(292,total),(300,leading),(296,min(total,0x30000))]:c.put(S+off,value)
 old=len(reads);job=invoke(br['entries']['read'],(1,0x6006,aligned,0xffffffff),(min(total,0x30000),0x801c0000,0x801c0000),True)
 base=c.r[17];assert base>=0x80300000
 if len(reads)>old:
  assert reads[-1][1:]==(total,base)
  for i,x in enumerate(raw):c.put(base+leading+i,x,1)
  c.put(0x801562a0,0x8a)
 assert invoke(br['entries']['poll'],(job,))==0
 record=base+leading;seq=int.from_bytes(raw[:4],'little');header=int.from_bytes(raw[4:8],'little')+4
 c.put(S+330,2,1)
 assert invoke(br['entries']['copy'],(0,0x801a0000,record,header))==8
 assert copies[-1]==(0,0x801a0000+seq,record+seq,header-seq)
 sdk=invoke(br['entries']['open'],(0x801a0008,4))
 assert opens[-1][0]==record+8 and c.get(STATE)==0
 return sdk,record

invoke(po['entries']['init'])
rawA=body();rawB=body(7000,48,160)
a,pa=start(1,500,rawA);assert len(reads)==1
# Old active remains pinned while new record is being requested; original close
# is invoked before the original command opens the next sequence.
invoke(br['entries']['close'],(a,));bb,pb=start(2,12000,rawB);assert len(reads)==2
invoke(br['entries']['close'],(bb,));aa,pa2=start(1,500,rawA);assert len(reads)==2 and pa==pa2
assert bytes(c.get(pa+i,1) for i in range(len(rawA)))==rawA
# Mutable bank work copy may change without changing resident source.
c.put(0x801a0000+32+8,0xaabbccdd);assert bytes(c.get(pa+i,1) for i in range(len(rawA)))==rawA
invoke(br['entries']['close'],(aa,));assert c.get(STATE+64)==0
# All three same-owner callsites use the identical close wrapper. Exercise
# each call's identical wrapper after checking its original JAL preimage.
# No claim of executing the entire reset/stop handlers; SDK close is stubbed.
boot_path=Path(__file__).resolve().parents[4]/'private/derived-ui/inputs/SLPS_025.30'
import struct,hashlib
boot_bytes=boot_path.read_bytes();assert hashlib.sha256(boot_bytes).hexdigest()=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
for closepc in (0x800557cc,0x8005534c,0x80055ff0):
 off=closepc-0x80010000+2048
 assert struct.unpack_from('<I',boot_bytes,off)[0]==0x0c000000|((0x800f1808>>2)&0x3ffffff)
 sdk,ptr=start(1,500,rawA);assert c.get(STATE+64)!=0
 # Both reset and stop call with the same signed S+332 SDK handle.
 invoke(br['entries']['close'],(sdk,));assert c.get(STATE+64)==0
 sdk2,ptr2=start(2,12000,rawB);assert opens[-1][0]==ptr2+8
 invoke(br['entries']['close'],(sdk2,));assert c.get(STATE+64)==0
assert len(reads)==2
# Success is sealed at the real worker boundary, before a completed slot can
# be reused. Observer reproduces status=8A and resumes at original5A900.
c.code[0x8005a900]=0x03e00008;c.code[0x8005a904]=0
c.put(S+328,4,1);c.put(0x8011cfd4+4,4,1);c.put(S+292,4096);c.put(S+300,0);c.put(S+296,4096)
invoke(br['entries']['read'],(1,0x6006,24000,0xffffffff),(4096,0x801c0000,0x801c0000),True)
rr=c.get(STATE+12);c.put(rr,32);c.put(rr+4,124)
# Wrong job and wrong generation do not acquire a receipt.
c.r[2]=0x801562a0+36;invoke(br['entries']['completed']);assert c.get(STATE+104)==0
savedgen=c.get(GEN);c.put(GEN,savedgen+1);c.r[2]=0x801562a0;invoke(br['entries']['completed']);assert c.get(STATE+104)==0
c.put(GEN,savedgen);c.r[2]=0x801562a0;invoke(br['entries']['completed']);assert c.get(STATE+104)==1 and c.get(0x801562a0)==0x8a
# The old slot is now an unrelated unfinished job; our own source is complete.
c.put(GEN,savedgen+1);c.put(0x801562a0,0x83)
handle=c.get(STATE+4);c.put(STATE+4,handle+128)
assert invoke(br['entries']['poll'],(0,))==0xffffffff and c.get(STATE)==1
c.put(STATE+4,handle)
assert invoke(br['entries']['poll'],(0,))==0 and c.get(STATE)==2 and c.get(rr)==32
# Repeated original stage polls remain complete despite the unrelated new job.
assert invoke(br['entries']['poll'],(0,))==0
# Connect original stage machine and sequence-open command, not just wrappers.
for lo,hi in [(0x800556bc,0x80055c58),(0x80055c58,0x80055d80)]:c.code.update(m.words(boot_bytes[lo-0x80010000+2048:hi-0x80010000+2048],lo))
for pc,name in [(0x80055734,'poll'),(0x8005583c,'copy'),(0x800557cc,'close'),(0x80055cd0,'open')]:c.code[pc]=0x0c000000|((br['entries'][name]>>2)&0x3ffffff)
c.put(S,0);c.put(S+330,1,1);c.put(S+331,0x80,1);c.put(S+329,2,1);c.put(S+20,S+24);c.put(S+24,0x01000000);c.put(S+28,0x02000000)
c.put(S+280,rr);c.put(S+284,c.get(STATE+24)+2048);c.put(S+292,0);c.put(S+296,4096);c.put(S+300,0)
actual_stage=True
c.put(S+12,c.get(c.get(S+20)));invoke(br['entries']['step']);assert c.get(S+330,1)==1 and c.get(c.get(S+20))==0x01010000
c.put(S+12,c.get(c.get(S+20)));invoke(br['entries']['step']);assert c.get(S+330,1)==2 and c.get(S+329,1)==1
c.put(S+12,c.get(c.get(S+20)));sdk_before=next_handle;invoke(0x80055c58)
assert opens[-1][0]==rr+8 and c.get(S+329,1)==0 and c.get(S+331,1)==0x81
actual_stage=False
invoke(br['entries']['close'],(sdk_before,));assert c.get(STATE+64)==0
# Oversize request falls back unchanged to original chunk read.
c.put(S+292,0x100001);c.put(S+300,0);c.put(S+296,0x30000)
invoke(br['entries']['read'],(1,0x6006,0,0xffffffff),(0x30000,0x801c0000,0x801c0000),True)
assert reads[-1][1:]==(0x30000,0x801c0000) and c.r[17]==0x801c0000
# Failed/reused original job cannot publish a newly reserved source.
c.put(S+328,3,1);c.put(0x8011cfd4+3,3,1);c.put(S+292,4096);c.put(S+300,0);c.put(S+296,4096)
invoke(br['entries']['read'],(1,0x6006,18000,0xffffffff),(4096,0x801c0000,0x801c0000),True)
c.put(0x801562a0,0x8a);c.put(GEN,c.get(GEN)+1)
invoke(br['entries']['poll'],(0,));assert c.get(STATE)==3
step_status=0;invoke(br['entries']['step']);assert c.get(STATE)==0
# Execute the original finite failure branch (private BOOT instructions), with
# only original helper/SDK calls stubbed. Partial read + reused generation cannot
# be consumed; foreign physical DMA keeps reservation pinned until idle.
boot=Path(__file__).resolve().parents[4]/'private/derived-ui/inputs/SLPS_025.30'
import hashlib,struct
rawboot=boot.read_bytes();assert hashlib.sha256(rawboot).hexdigest()=='2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
def original(lo,hi):return rawboot[lo-0x80010000+2048:hi-0x80010000+2048]
c.code.update(m.words(original(0x800556bc,0x80055c58),0x800556bc))
c.code[0x80055734]=0x0c000000|((br['entries']['poll']>>2)&0x3ffffff)
c.put(S+328,4,1);c.put(0x8011cfd4+4,4,1);c.put(S+292,4096);c.put(S+300,0);c.put(S+296,4096)
invoke(br['entries']['read'],(1,0x6006,20000,0xffffffff),(4096,0x801c0000,0x801c0000),True)
record=c.get(STATE+12);c.put(record,32);c.put(record+4,124);c.put(0x801562a0,0x8a);c.put(GEN,c.get(GEN)+1)
c.put(S,0);c.put(S+12,0x01000000);c.put(S+20,S+24);c.put(S+24,0x01000000);c.put(S+329,1,1);c.put(S+330,1,1);c.put(S+331,0x80,1);c.put(S+280,record);c.put(S+300,0)
c.put(0x80125994,1);actual_stage=True
invoke(br['entries']['step']);assert c.get(STATE)==1 and c.get(S+329,1)==1 and c.get(record)==32
c.put(0x80125994,0);open_count=len(opens)
invoke(br['entries']['step']);assert c.get(STATE)==0 and c.get(S+329,1)==0 and c.get(record)==0 and len(opens)==open_count
actual_stage=False
# A preexisting active pin prevents sequence-copy elision.
c.put(STATE+64,123);c.put(STATE,2);c.put(STATE+12,pa);c.put(STATE+52,len(rawA))
invoke(br['entries']['copy'],(0,0x801a0000,pa,128));assert copies[-1]==(0,0x801a0000,pa,128) and c.get(STATE+72)==0
# An impossible-but-defensive active-owner change after copy never releases
# the source passed to a newly opened SDK handle.
c.put(STATE+64,0);c.put(STATE+52,len(rawA));invoke(br['entries']['copy'],(0,0x801a0000,pa,128))
c.put(STATE+64,123);invoke(br['entries']['open'],(0x801a0008,4));assert c.get(STATE)==4
step_status=0;invoke(br['entries']['step']);assert c.get(STATE)==4
report={'status':'synthetic_emitted_music_PASS','code_bytes':len(br['code']),'A_B_A_real_read_count':2,'sequence_direct_pointer':True,'mutable_bank_copy_only':True,'immutable_source_preserved':True,'original_close_release':True,'all_three_same_owner_close_next_song':True,'success_then_slot_reuse_preserved_and_opened':True,'original_stage_queue_drained_playstate81':True,'wrong_job_generation_allocation_receipt_rejected':True,'oversize_original_chunk_fallback':True,'stale_job_no_publication':True,'partial_read_original_error_no_consume':True,'DMA_busy_wait_pin':True,'unexpected_active_pin_not_released':True,'original_calls':'CD/SDK/copy/stage ABI stubs','game_execution':False,'actual_SPU_or_DMA_execution':False}
print(json.dumps(report,indent=2));Path(__file__).with_name('MODEL_RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
