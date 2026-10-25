"""Emitted MIPS face selected-range adapter tests; synthetic bytes only."""
from pathlib import Path
from collections import defaultdict
import importlib.util,sys,json,hashlib
import face_adapter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'music-resident-native/shared_pool'))
import shared_pool,image_adapter
f=root.parent/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('face_model',f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
p=shared_pool.emit();face=face_adapter.emit(p['entries']);robot=image_adapter.emit(p['entries']);code={}
for x in [p,face,robot]:code.update({r['pc']:r['word'] for r in x['rows']})
v=m.Machine(code,face['entries']['init'],[0]*32);v.memory=defaultdict(int)
SOURCE=0x80100001;PREFIX=0x80100000;KEY=0x8021d000;STACK=0x801ff000;END=0x8ffffff0
# Prefix and body deliberately disjoint, so unaligned byte copies are exercised.
BODY=0x80100101

def run(x,name,*args):
 v.pc=x['entries'][name];v.next_pc=v.pc+4;v.pending_load=None;v.r[29]=STACK;v.r[31]=END
 for i in range(4):v.r[4+i]=args[i] if i<len(args) else 0
 v.put(STACK+16,args[4] if len(args)>4 else 0)
 old=v.r[16:24];n=1000000
 while v.pc!=END and n:v.step();n-=1
 assert n and v.r[16:24]==old and v.r[29]==STACK and not v.load_hazards
 return v.r[2],v.r[3]
def key(namespace,id,offset=0,length=0):
 for i,z in enumerate([namespace,id,offset,length,1]):v.put(KEY+4*i,z)
 return KEY
def publish(id,start,body):
 for i,z in enumerate(b'PX'):v.put(PREFIX+i,z,1)
 for i,z in enumerate(body):v.put(BODY+i,z,1)
 ptr=run(face,'publish',id,PREFIX,BODY,len(body),start)[0];assert ptr
 assert bytes(v.get(ptr+i,1) for i in range(len(body)+2))==b'PX'+body
 return ptr
assert run(p,'init')[0]==1 and run(face,'init')[0]==1 and run(robot,'init')[0]==1
# Independent active robot and music entries plus a new music reservation.
hr,pr=run(p,'reserve',key(1,9),64);assert hr;run(p,'publish',hr)
hm,pm=run(p,'reserve',key(2,9,123,77),128);assert hm;run(p,'publish',hm)
hload,pload=run(p,'reserve',key(2,10,456,91),128);assert hload

def refs(h):return v.get(0x80218000+32+((h&127)-1)*48+20)
assert refs(hr)==refs(hm)==refs(hload)==1
# Face ID/start A-B-A, with a separate selected range of the same face.
a=publish(7,0,b'face A range0');b=publish(8,0,b'face B range0');a2=publish(7,2,b'face A range2')
assert a!=b and a2!=a
assert run(face,'lookup',7,0)[0]==a
assert run(face,'lookup',7,2)[0]==0 # must not replace its live face pin
assert run(face,'release')[0]==1
assert run(face,'lookup',8,0)[0]==b;assert run(face,'release')[0]==1
assert run(face,'lookup',7,0)[0]==a;assert run(face,'release')[0]==1
assert run(face,'lookup',7,2)[0]==a2;assert run(face,'release')[0]==1
assert run(face,'lookup',7,1)[0]==0
# Same numeric ID in namespace1/2 cannot be released by face adapter.
assert refs(hr)==refs(hm)==refs(hload)==1
assert run(face,'release')[0]==1 and refs(hr)==refs(hm)==refs(hload)==1
assert run(p,'abort',hload)[0]==1 and refs(hr)==refs(hm)==1
# Reject invalid body bounds without reserving/publishing an entry.
assert run(face,'publish',50,PREFIX,0x801fffff,2,0)[0]==0
assert run(face,'lookup',50,0)[0]==0
assert run(face,'publish',51,PREFIX,BODY,0,0)[0]==0
assert run(face,'publish',52,PREFIX,BODY,0x30000,0)[0]==0
# Every branch/load has a safe explicit delay slot, and all three code spans differ.
for x in [face]:
 for i,r in enumerate(x['rows']):
  w=r['word'];op=w>>26
  if op in(35,36,2,3,4,5) or(op==0 and w&63 in(8,9)):assert x['rows'][i+1]['word']==0
assert len(code)==sum(len(x['rows']) for x in [p,face,robot])
print(json.dumps({'status':'PASS','code_bytes':len(face['code']),'state_bytes':face['state_bytes'],'cases':['face_ID_start_A_B_A','same_ID_different_start','only_own_pin_release','robot_music_pins_unchanged','music_loading_reservation_unchanged','lowRAM_size_bounds','MIPS_ABI_fifth_argument_delay'],'game_execution':False,'source_sha256':hashlib.sha256(Path(face_adapter.__file__).read_bytes()).hexdigest()}))
