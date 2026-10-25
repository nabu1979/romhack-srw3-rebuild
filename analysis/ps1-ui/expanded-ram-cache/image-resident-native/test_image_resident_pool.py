"""Focused emitted MIPS-I tests with synthetic normalized bytes, no game code."""
from pathlib import Path
from collections import defaultdict
import importlib.util,json,hashlib
import image_resident_pool as p
q=Path(__file__).resolve().parents[2]/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('pool_model',q);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
BASE=0x80203000;META=0x80210000;PAYLOAD=0x80300000;PREFIX=0x80100000;BODY=0x80100100;END=0x8ffffff0
x=p.emit(BASE,META,PAYLOAD);v=m.Machine(m.words(x['code'],BASE),BASE,[0]*32);v.memory=defaultdict(int)
def run(name,*args):
 v.pc=x['entries'][name];v.next_pc=v.pc+4;v.pending_load=None;v.r[29]=0x801ff000;v.r[31]=END
 for i in range(4):v.r[4+i]=args[i] if i<len(args) else 0
 saved=v.r[16:24];n=1000000
 while v.pc!=END and n:v.step();n-=1
 assert n and v.r[16:24]==saved and v.r[29]==0x801ff000 and not v.load_hazards
 return v.r[2]
def source(n,seed):
 v.put(PREFIX,ord('P'),1);v.put(PREFIX+1,ord('X'),1)
 for i in range(n):v.put(BODY+i,(seed+i*3)&255,1)
 return b'PX'+bytes((seed+i*3)&255 for i in range(n))
def pub(id,n=31):
 expected=source(n,id);ptr=run('publish',id,PREFIX,BODY,n);assert ptr
 assert bytes(v.get(ptr+i,1) for i in range(n+2))==expected
 return ptr
assert run('init')==1
assert run('lookup',1)==0
# Variable-size A-B-A; original source may be replaced without changing resident A.
a=pub(1,17);b=pub(2,53);assert a!=b and b-a==32
assert run('lookup',1)==a
assert run('lookup',2)==0 # only one active source pin
assert run('publish',1,PREFIX,BODY,53)==0 # duplicate remains immutable
assert run('release')==1 and run('lookup',2)==b
run('release')
# Size and pointer rejection must not publish or modify metadata.
for args in [(3,PREFIX,BODY,0),(3,PREFIX,BODY,p.MAX_BODY+1),(3,0x7fffffff,BODY,5),(3,PREFIX,0x801ffffe,5),(3,0x80200000,BODY,5)]:
 before=bytes(v.get(META+i,1) for i in range(p.META_BYTES));assert run('publish',*args)==0;assert bytes(v.get(META+i,1) for i in range(p.META_BYTES))==before
# Slot-pressure LRU: first A pinned, next oldest B evicted, pin bytes unchanged.
for id in range(3,65):pub(id,9+(id%7))
assert run('lookup',1)==a;old=bytes(v.get(a+i,1) for i in range(19));pub(65,47)
assert bytes(v.get(a+i,1) for i in range(19))==old
run('release');assert run('lookup',2)==0;assert run('lookup',1)==a;run('release')
# Arena-pressure first-fit: synthetic valid metadata extents exhaust5MiB.
# Pins entry1; unpinned LRU entry2 has a gap large enough after eviction.
run('init');v.put(META+4,28)
for index in range(27):
 offset=index*0x30000;span=min(0x30000,p.PAYLOAD_BYTES-offset);age=index+1
 r=META+32+index*32
 for o,z in [(0,1),(4,100+index),(8,offset),(12,span),(16,span),(20,age)]:v.put(r+o,z)
v.put(META+8,1);source(31,7);ptr=run('publish',200,PREFIX,BODY,31)
assert ptr==PAYLOAD+0x30000 and v.get(META+32)==1
assert v.get(META+64)==0 # evicted entry2
assert v.get(META+8)==1
# Clock wrap is a non-mutating admission failure (existing entries remain).
run('release');v.put(META+4,0xffffffff);assert run('lookup',200)==0
# Static delay slots and external allocation limits.
for i,r in enumerate(x['rows']):
 w=r['word'];op=w>>26
 if op in (35,36,2,3,4,5) or(op==0 and w&63 in(8,9)):assert x['rows'][i+1]['word']==0
assert META+p.META_BYTES<=0x80214000 and PAYLOAD+p.PAYLOAD_BYTES==0x80800000
print(json.dumps({'status':'PASS','emitted_bytes':len(x['code']),'metadata_bytes':p.META_BYTES,'payload_bytes':p.PAYLOAD_BYTES,'cases':['variable_A_B_A','pin_no_secondlookup','duplicate_refusal','bounds_failure','LRU_entry_eviction','arena_firstfit_eviction_pin_preserved','clockwrap','MIPS_delay_ABI'],'game_execution':False,'source_sha256':hashlib.sha256(Path(p.__file__).read_bytes()).hexdigest()}))
