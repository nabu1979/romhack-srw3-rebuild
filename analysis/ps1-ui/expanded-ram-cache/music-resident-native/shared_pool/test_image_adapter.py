"""Synthetic emitted-MIPS image compatibility + simultaneous music ownership."""
from pathlib import Path
from collections import defaultdict
import importlib.util,json,hashlib
import shared_pool as pool,image_adapter as adapter
q=Path(__file__).resolve().parents[3]/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('adapter_model',q);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
p=pool.emit();a=adapter.emit(p['entries']);code=m.words(p['code'],0x80209000);code.update(m.words(a['code'],0x8020a000));v=m.Machine(code,0x80209000,[0]*32);v.memory=defaultdict(int);END=0x8ffffff0

def run(entries,name,*args):
 v.pc=entries[name];v.next_pc=v.pc+4;v.pending_load=None;v.r[29]=0x801ff000;v.r[31]=END
 for i in range(4):v.r[4+i]=args[i] if i<len(args) else 0
 saved=v.r[16:24];limit=2000000
 while v.pc!=END and limit:v.step();limit-=1
 assert limit and v.r[16:24]==saved and v.r[29]==0x801ff000 and not v.load_hazards
 return v.r[2],v.r[3]
def key(id,length):
 for i,n in enumerate([2,id,id*2048,length,1]):v.put(0x80102000+4*i,n)
 return 0x80102000
def pub(id,n):
 v.put(0x80100000,ord('P'),1);v.put(0x80100001,ord('X'),1)
 data=bytes((id+i*7)&255 for i in range(n))
 for i,b in enumerate(data):v.put(0x80100100+i,b,1)
 ptr,_=run(a['entries'],'publish',id,0x80100000,0x80100100,n);assert ptr
 assert bytes(v.get(ptr+i,1) for i in range(n+2))==b'PX'+data
 return ptr
assert run(p['entries'],'init')[0]==1;assert run(a['entries'],'init')[0]==1
# Two music owners: old active published, new loading private. Image uses third pin.
h1,b1=run(p['entries'],'reserve',key(1,2048),2048);assert h1 and run(p['entries'],'publish',h1)[0]
h2,b2=run(p['entries'],'reserve',key(2,4096),4096);assert h2 and h2!=h1
ia=pub(7,31);ib=pub(8,51);assert ia!=ib
assert run(a['entries'],'lookup',7)[0]==ia
assert run(a['entries'],'lookup',8)[0]==0
assert run(a['entries'],'release')[0]==1
# Release image cannot release active music or loading reservation.
assert run(p['entries'],'lookup',key(1,2048),2048)[0]==h1
assert run(p['entries'],'release',h1)[0]
assert run(p['entries'],'lookup',key(2,4096),4096)[0]==0
assert run(p['entries'],'abort',h2)[0]
assert run(p['entries'],'publish',h2)[0]==0
assert run(a['entries'],'lookup',8)[0]==ib;run(a['entries'],'release')
assert run(a['entries'],'lookup',7)[0]==ia;run(a['entries'],'release')
# Failed source bounds and duplicate publication do not replace normalized A.
assert run(a['entries'],'publish',7,0x80100000,0x80100100,31)[0]==0
assert run(a['entries'],'publish',9,0x80100000,0x801fffff,31)[0]==0
assert run(a['entries'],'lookup',7)[0]==ia;run(a['entries'],'release')
assert run(p['entries'],'release',h1)[0]
r={'schema':'shared-pool-image-adapter-model-v1','status':'PASS','adapter_code_bytes':len(a['code']),'image_A_B_A':True,'active_music_loading_image_distinct_pins':True,'failed_loading_abort':True,'invalid_source_rejected':True,'original_image_source_changed':False,'game_executed':False,'assets':'synthetic only','source_sha256':hashlib.sha256(Path(__file__).with_name('image_adapter.py').read_bytes()).hexdigest()}
Path(__file__).with_name('IMAGE_ADAPTER_RESULT.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
