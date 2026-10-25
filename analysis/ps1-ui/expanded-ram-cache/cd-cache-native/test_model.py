"""Synthetic emitted MIPS tests only; no original media or SDK execution."""
from pathlib import Path
import importlib.util,json,hashlib
from collections import defaultdict
import controller as c
p=Path(__file__).resolve().parents[2]/'opening-telop/native-fastforward-review/mips_model.py'
s=importlib.util.spec_from_file_location('mips_model',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
BASE=0x80206800;META=0x80210000;PAYLOAD=0x80300000;REQ=0x80211000;DST=0x80100000;END=0x8ffffff0
x=c.emit(BASE,META,PAYLOAD)
v=m.Machine(m.words(x['code'],BASE),BASE,[0]*32);v.memory=defaultdict(int)
def invoke(name,arg=0):
 v.pc=x['entries'][name];v.next_pc=v.pc+4;v.pending_load=None;v.r[4]=REQ;v.r[5]=arg;v.r[29]=0x801ff000;v.r[31]=END
 old=v.r[16:24];limit=1000000
 while v.pc!=END and limit: v.step();limit-=1
 assert limit and v.r[16:24]==old and v.r[29]==0x801ff000 and not v.load_hazards
 return v.r[2]
def request(i=1,dst=DST,offset=0,length=2048,sectors=1):
 for j,z in enumerate([1,6,0x80,i,offset,length,sectors,0x6006,dst,0x801562a0]):v.put(REQ+j*4,z)
def data(dst,seed):
 for j in range(2048):v.put(dst+j,(j*7+seed)&255,1)
def bytesat(dst):return bytes(v.get(dst+j,1) for j in range(2048))
def fill(i):
 request(i);data(DST,i);assert invoke('begin')==0;assert invoke('started',1)==1;assert invoke('complete',0)==0
assert invoke('init')==1
# Coldmiss notvisible untilaccepted+sync0; pending sync preservesinflight.
request();data(DST,1);expected=bytesat(DST);assert invoke('begin')==0;assert invoke('is_hit')==0
assert invoke('started',1)==1;assert invoke('complete',2)==2
assert all(v.get(META+64+j*64)==0 for j in range(c.SLOTS))
assert invoke('begin')==0 # inflight cannot be evicted or replaced
assert invoke('complete',0)==0
# Repeat hit may target another aligned original-RAM destination.
request(dst=DST+4096);assert invoke('begin')==1;assert bytesat(DST+4096)==expected
assert invoke('is_hit')==1;assert invoke('complete',0)==0;assert invoke('is_hit')==0
# Source/key differences miss; failed read never publishes.
request(2);assert invoke('begin')==0;assert invoke('started',0)==0;assert v.get(META+8)==0
request(3);assert invoke('begin')==0;assert invoke('started',1)==1;assert invoke('complete',0xffffffff)==0xffffffff;assert v.get(META+8)==0
# Conservative range checks; sector offset need not align, entire payload copied.
request(4,offset=3,length=2045);assert invoke('begin')==0;assert v.get(META+8)!=0;assert invoke('started',0)==0
for kw in [{'dst':DST+1},{'sectors':129},{'offset':2048},{'offset':3,'length':2046},{'dst':0x80200000}]:
 request(5,**kw);assert invoke('begin')==0 and v.get(META+8)==0
# Exact LRU at20entries; touch oldest then overflow evicts nextoldest.
invoke('init')
for i in range(1,21):fill(i)
request(1);assert invoke('begin')==1;assert invoke('complete',0)==0
fill(21)
request(1);assert invoke('begin')==1;assert invoke('complete',0)==0
request(2);assert invoke('begin')==0;assert invoke('started',0)==0
# Wrong completion identity cannot publish/release another pending request.
request(30);assert invoke('begin')==0;assert invoke('started',1)==1
request(31);assert invoke('complete',0)==0 and v.get(META+8)!=0
request(30);assert invoke('complete',0xffffffff)==0xffffffff and v.get(META+8)==0
# Everyload/control has an explicit delay slot; memory never overlaps core.
for i,r in enumerate(x['rows']):
 w=r['word'];op=w>>26
 if op in (35,36,37,2,3,4,5) or(op==0 and w&63 in (8,9)):assert x['rows'][i+1]['word']==0
assert META>=0x80208000 and META+c.META_BYTES<=REQ and PAYLOAD+c.PAYLOAD_BYTES==0x80800000
report={'status':'synthetic_emitted_MIPS_PASS','code_bytes':len(x['code']),'metadata_bytes':c.META_BYTES,'payload_bytes':c.PAYLOAD_BYTES,'slots':c.SLOTS,'max_request_bytes':c.SLOT_BYTES,'cases':['first_success_publish','repeat_other_destination','inflight_no_evict','pending_sync','CdRead_failure','ReadSync_failure','unaligned_offset_whole_sector','unaligned_destination_fallback','over_capacity_fallback','LRU_eviction','wrong_completion_identity'],'sdk_hooks_verified':False,'game_executed':False,'speed_measured':False,'source_sha256':hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest()}
Path(__file__).with_name('MODEL_RESULT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
