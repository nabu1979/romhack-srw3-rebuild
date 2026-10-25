"""Focused synthetic emitted bridge checks; original loader/draw are ABI stubs."""
from pathlib import Path
import importlib.util,json
from collections import defaultdict
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'music-resident-native/shared_pool'))
import face_bridge as bridge,face_adapter as adapter,shared_pool as pool
p=Path(__file__).resolve().parents[2]/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('model',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
S=0x8021c100;END=0x8ffffff0
shared=pool.emit();po=adapter.emit(shared['entries']);br=bridge.emit(0x8020c000,S,po['entries'],{x:0x8020d000 for x in ['decode','descriptor','pixel','palette','fail']});code=m.words(po['code'],0x8020e000)|m.words(shared['code'],0x80209000)|m.words(br['code'],0x8020c000)
c=m.Machine(code,0,[0]*32);c.memory=defaultdict(int);c.r[28]=0x80150000;calls=[];readresult=40

def invoke(entry,args=(),fifth=0):
 c.pc=entry;c.next_pc=entry+4;c.pending_load=None;c.r[29]=0x801ff000;c.r[31]=END
 for i,z in enumerate(args):c.r[4+i]=z
 c.put(c.r[29]+16,fifth);saved=c.r[16:24];limit=500000
 while c.pc!=END and limit:
  limit-=1
  if c.pc==0x800585a0:c.r[2]=0
  elif c.pc==0x8006eac8:
   calls.append(('draw_or_load',tuple(c.r[4:8]),c.get(c.r[29]+16)));c.r[2]=0
  elif c.pc==0x80058fe8:
   calls.append(('sync_read',tuple(c.r[4:8]),c.get(c.r[29]+16)));c.r[2]=readresult&0xffffffff
   if readresult>0:c.put(c.r[7],0x5870,2)
  else:c.step();continue
  c.pc=c.r[31];c.next_pc=c.pc+4
 assert limit and c.r[16:24]==saved and c.r[29]==0x801ff000 and not c.load_hazards
 return c.r[2]
invoke(shared['entries']['init']);invoke(po['entries']['init']);c.put(0x8013bd30,0x80102000);c.put(0x80150d5c,1)
# Cold miss original loader unchanged; allocation observer tracks reuse.
c.put(0x80214040,1)
assert invoke(br['entries']['load'],(0,3,7,7),0x80)==0
assert calls[-1][0]=='draw_or_load' and calls[-1][2]==0x80 and c.get(S)==1
# Create representative successful original job; stale generation disables capture.
job=0x801562a0
for off,z in [(0,0x8a),(4,1),(12,5),(20,0xffffffff),(24,100),(28,0x801c0000),(32,0x801d0000)]:c.put(job+off,z)
c.put(0x80102028,7<<17);c.put(0x80214040,2)
invoke(br['entries']['draw'],(0,3,7,0x801c0000),0);assert c.get(S+56)==0
# Publish synthetic normalized unit7, then stage0 hit avoids original loader.
c.put(0x801c0000,0x5870,2)
for i in range(64):c.put(0x801d0002+i,i,1)
assert invoke(po['entries']['publish'],(7,0x801c0000,0x801d0002,64))>=0x80300000
calls.clear();invoke(br['entries']['load'],(0,3,7,7),0x80);assert not calls and c.get(S)==2 and c.get(0x80102028)==7<<17
ptr=c.get(S+8);invoke(br['entries']['draw'],(0,3,7,0x801c0000),0)
assert calls==[('draw_or_load',(0,3,7,ptr),0)] and c.get(0x8021c000)==0
# Guard change after hit: original synchronous read into ROBOT buffer, not FACE.
calls.clear();invoke(br['entries']['load'],(0,3,7,7),0x80);c.put(0x80102028,8<<17);c.put(0x801c8000,0x11223344)
invoke(br['entries']['draw'],(0,3,7,0x801c0000),0)
assert calls[0]==('sync_read',(5,0xffffffff,8,0x801c0000),0x801d0000)
assert calls[1]==('draw_or_load',(0,3,7,0x801c0000),0) and c.get(0x801c8000)==0x11223344
for failure in (-1,0):
 calls.clear();readresult=failure;invoke(br['entries']['load'],(0,3,7,7),0x80);c.put(0x80102028,8<<17)
 assert invoke(br['entries']['draw'],(0,3,7,0x801c0000),0)==0xffffffff
 assert len(calls)==1 and calls[0][0]=='sync_read' and c.get(0x8021c000)==0
r={'status':'synthetic_bridge_PASS','cases':['allocation_generation','cold_original_route','stale_generation_no_capture','resident_hit_no_load','resident_pointer_draw','posthit_guard_reacquire_face_buffer','robot_buffer_preserved','failed_or_empty_reacquire_no_draw'],'original_functions':'loader/draw ABI stubs','game_execution':False,'bridge_bytes':len(br['code'])}
Path(__file__).with_name('BRIDGE_MODEL_RESULT.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
