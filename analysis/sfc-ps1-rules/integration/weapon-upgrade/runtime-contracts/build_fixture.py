# SPDX-License-Identifier: MIT
"""One isolated, artificial-state PS1 weapon-exclusion/VM contract fixture.

This is not a game patch. Source input is hash-bound and read-only. Generated
executables contain private source slices and must not be distributed.
"""
import argparse, hashlib, json, struct
from pathlib import Path
SOURCE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE=0x80010000; ENTRY=0x80170000; FRAME=0x801fe000; GP=0x8013bcf0
RAW=0x801d0000; EFFECT=0x801d2000; STATE=0x801d3000; SELECT=0x801d3100; INDEX=0x801e0000
NOP_COMMIT=0x80161000; STOP=0x80161020; CALLER=0x80014000; MACHINE_SCRIPT=0x80014010
SLICES=[
 ('vm_return_table',0x80010490,0x800104d0,'data'),
 ('local_weapon_script',0x800141e4,0x80014382,'data'),
 ('machine_cost_pointer',0x80033d74,0x80033d78,'data'),
 ('machine_cost_table',0x80033de4,0x80033e48,'data'),
 ('a9_table',0x8005290c,0x800529cc,'mutable_data'),
 ('machine_cost_jump_table',0x80052a1c,0x80052a30,'data'),
 ('machine_input_jump_table',0x80052a34,0x80052a48,'data'),
 ('vm_interpreter_call_jump_return',0x80069aac,0x80069f50,'code'),
 ('window_dispatch',0x8006a2e0,0x8006a324,'code'),
 ('window_hide',0x8006a4b8,0x8006a5cc,'code'),
 ('menu_dispatch_and_reset',0x8006a5cc,0x8006a72c,'code'),
 ('menu_choice',0x8006ae90,0x8006aec8,'code'),
 ('menu_visibility',0x8006b31c,0x8006b430,'code'),
 ('a9_dispatch',0x800a5d84,0x800a5e04,'code'),
 ('machine_commit_cost_predicate',0x800a7e60,0x800a868c,'code'),
 ('machine_stage_input',0x800a868c,0x800a8aa0,'code'),
 ('weapon_commit',0x800a9adc,0x800a9e6c,'code'),
 ('linked_row_lookup',0x800ab684,0x800ab6e0,'code'),
 ('weapon_stage_getter',0x800b8a14,0x800b8a5c,'code'),
 ('fade_dispatch',0x800d46d4,0x800d4718,'code'),
 ('fade_command',0x800d9b48,0x800d9d00,'code'),
 ('sound_dispatch',0x800dcce8,0x800dcd2c,'code'),
 ('sound_commands_4_5',0x800dce64,0x800dced4,'code'),
]
# No natural special purchaser is claimed; every row below is artificial.
CASES=[dict(name='original_weapon_even_linked',kind='weapon',excluded=False,slot=0,stage=3,neighbor=7,money=20000,cost=8000),
 dict(name='excluded_weapon_even_linked',kind='weapon',excluded=True,slot=0,stage=3,neighbor=7,money=20000,cost=8000),
 dict(name='original_weapon_odd_stage10_artificial',kind='weapon',excluded=False,slot=1,stage=10,neighbor=11,money=100000,cost=90000),
 dict(name='excluded_weapon_odd_stage10_artificial',kind='weapon',excluded=True,slot=1,stage=10,neighbor=11,money=100000,cost=90000),
 dict(name='original_weapon_insufficient_direct_commit',kind='weapon',excluded=False,slot=0,stage=3,neighbor=7,money=50,cost=8000),
 dict(name='excluded_weapon_insufficient',kind='weapon',excluded=True,slot=0,stage=3,neighbor=7,money=50,cost=8000),
 dict(name='retained_machine_purchase_native_cost',kind='machine',excluded=True,slot=0,stage=3,neighbor=7,money=20000,cost=8000),
 dict(name='native_nonpurchase_exit_artificial_idle_display',kind='exit',excluded=True,slot=0,stage=3,neighbor=7,money=20000,cost=8000)]

def require(p,msg):
 if not p: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def reject_aliases(inputs,outputs):
 for i,d in enumerate(map(Path,outputs)):
  for s in list(map(Path,inputs))+list(map(Path,outputs[:i])):
   require(d.resolve()!=s.resolve() and not(d.exists() and s.exists() and d.samefile(s)), 'Output aliases input or output')

def initial(c):
 rows=bytearray(116*30)
 for j,ident in enumerate([3,2,9]):
  struct.pack_into('<H',rows,j*30,ident)
  rows[j*30+7:j*30+16]=bytes([0x9c+j]*9)
  struct.pack_into('<HH',rows,j*30+22,1234+j,567+j)
 rows[7]=(c['stage']<<4|c['neighbor']) if c['slot']==0 else (c['neighbor']<<4|c['stage'])
 if c['kind']=='machine':
  struct.pack_into('<H',rows,0,1)
 state=bytearray([0xa5]*64);state[22:25]=c['money'].to_bytes(3,'little')
 return rows,state

class Asm:
 def __init__(self,base):self.base=base;self.words=[]
 @property
 def pc(self):return self.base+len(self.words)*4
 def emit(self,w):self.words.append(w)
 def imm(self,op,rt,rs,n):self.emit(op<<26|rs<<21|rt<<16|(n&65535))
 def addr(self,r,v):self.imm(15,r,0,(v&0xffffffff)>>16);self.imm(13,r,r,v&65535)
 def li(self,r,v):self.imm(9,r,0,v)
 def move(self,d,s):self.emit(s<<21|d<<11|33)
 def nop(self):self.emit(0)
 def call(self,p):self.emit(3<<26|((p>>2)&0x3ffffff));self.nop()
 def jump(self,p):self.emit(2<<26|((p>>2)&0x3ffffff));self.nop()
 def store(self,p,v,op=43):self.addr(8,p);self.addr(9,v);self.imm(op,9,8,0)
 def load_data(self,p,data):
  require(len(data)%4==0,'unaligned data')
  for i in range(0,len(data),4):self.store(p+i,int.from_bytes(data[i:i+4],'little'))
 def bytes(self):return b''.join(struct.pack('<I',w) for w in self.words)

def builder_adapter():
 # Bounded raw->effective bridge, not the original robot/stat builder.
 a=Asm(0x800b627c)
 a.emit(5<<16|8<<11|4<<6);a.emit(8<<21|5<<16|8<<11|35);a.emit(8<<16|8<<11|1<<6)
 a.addr(9,RAW);a.emit(8<<21|9<<16|8<<11|33)
 for i in range(9):a.imm(36,10,8,7+i);a.nop();a.imm(40,10,4,6+i)
 for src,dst in [(22,26),(24,28)]:a.imm(37,10,8,src);a.nop();a.imm(41,10,4,dst)
 a.imm(43,0,4,0x198);a.emit(0x03e00008);a.move(2,4)
 return a.bytes()

def build(source,out=None):
 source=Path(source)
 if out is not None:
  out=Path(out)
  require(not out.exists() and not out.is_symlink(),'Use fresh nonexistent output dir')
  reject_aliases([source,Path(__file__)],[out/'probe.exe',out/'probe-manifest.json',out/'probe-cases.lua'])
 b=source.read_bytes();require(sha(b)==SOURCE_SHA,'Source hash mismatch')
 require(b[:8]==b'PS-X EXE' and struct.unpack_from('<II',b,0x18)==(BASE,1228800),'Wrong source layout')
 read=lambda p,n:b[p-BASE+2048:p-BASE+2048+n]
 source_ranges=[dict(name=n,start=hex(a),end_exclusive=hex(z),bytes=z-a,sha256=sha(read(a,z-a)),kind=k) for n,a,z,k in SLICES]
 # Exact source data anchors required by the bounded environment.
 for p,v in [(0x80052984,0x800a9adc),(0x80052924,0x800a7e60),(0x8011e02c,0x8006ae90),
             (0x8012329c,0x800d9b48),(0x80123554,0x800dce64),(0x80123558,0x800dce84)]:
  require(int.from_bytes(read(p,4),'little')==v,'Dispatch anchor mismatch')
 require(int.from_bytes(read(0x80033de4+60,2),'little')==3000,'Machine HP cost anchor')
 a=Asm(ENTRY);a.emit(0x40806000);a.nop();a.nop();checkpoints=[]
 for i,c in enumerate(CASES):
  rows,state=initial(c)
  a.addr(28,GP);a.addr(29,FRAME)
  for reg in range(16,24):a.addr(reg,0x31410000+reg)
  a.addr(30,0x3141001e)
  a.store(INDEX,i);a.load_data(RAW,bytes(rows));a.load_data(STATE,bytes(state))
  a.load_data(EFFECT,bytes(0x1b0))
  for boundary in [RAW-16,RAW+3480,STATE-16,STATE+64]:a.load_data(boundary,bytes.fromhex('d15ea5ed')*4)
  for p,v,w in [(0x8013bd2c,EFFECT,43),(0x8013bd34,RAW,43),(0x8013bd3c,STATE,43),(0x8013bd74,SELECT,43),
       (GP+0x244,c['cost'],43),(GP+0x24d,0,40),(GP+0x24e,0,40),(GP+0x24f,5,40),(GP+0x251,c['slot'],40),
       (0x8013c800,0,40),(GP+0x2a8,0,43),(GP+0x2b0,0,43),(0x8013bf80,0,41),(0x8013c12c,0,40),
       (0x80156168,0,40),(0x80152660,1,40),(SELECT,0,41),(0x80150d08,0xdeadbeef,43),
       (0x80150d04,0x13572468,43),(0x80150d0c,0xcafebabe,43),(0x80150d10,0x11223344,43),
       (0x801548cc,0x05001234,43),(0x80155800,0,43),
       (FRAME-0x1000,0x13579bdf,43),(FRAME,0x2468ace0,43)]:a.store(p,v,w)
  # Route only the disposable fixture's A9/1E table cell to the self-authored candidate.
  a.store(0x80052984,NOP_COMMIT if c['excluded'] else 0x800a9adc)
  if c['kind']=='weapon':op,p=0xa9,0x800142d4
  elif c['kind']=='machine':op,p=0xa9,MACHINE_SCRIPT+1
  else:op,p=5,CALLER+1
  a.store(GP+0x28c,op);a.store(GP+0x288,p)
  a.call(0x80069aac)
  checkpoints.append(dict(pc=a.pc,index=i,phase='yield' if c['kind']=='exit' else 'final'))
  a.nop()
  if c['kind']=='exit':
   a.call(0x80069aac);checkpoints.append(dict(pc=a.pc,index=i,phase='final'));a.nop()
 done=a.pc;a.jump(done)
 own=a.bytes();require(ENTRY+len(own)<RAW,'Bootstrap overlaps artificial state')
 payload=bytearray(ENTRY-BASE+len(own));payload[ENTRY-BASE:]=own
 for n,p,z,k in SLICES:payload[p-BASE:z-BASE]=read(p,z-p)
 adapters=[dict(name='excluded_commit_6001',start=NOP_COMMIT,code=struct.pack('<II',0x03e00008,0x24026001)),
           dict(name='bounded_stop',start=STOP,code=struct.pack('<II',0x03e00008,0x00001021)),
           dict(name='artificial_raw_effective_builder',start=0x800b627c,code=builder_adapter()),
           dict(name='sound_hardware_neutral',start=0x80056db8,code=struct.pack('<II',0x03e00008,0x00001021))]
 for x in adapters:payload[x['start']-BASE:x['start']-BASE+len(x['code'])]=x['code']
 # Keep source dispatcher code and native return table; bind only used commands.
 bindings={0x8011dc08+3*4:0x80069d60,0x8011dc08+5*4:0x80069de0,0x8011dc08+8*4:0x80069f18,
  0x8011dc08+0xa9*4:0x800a5d84,0x8011dc08+0x50*4:0x8006a2e0,0x8011dc08+0x51*4:0x8006a5cc,
  0x8011dc08+0x61*4:0x800dcce8,0x8011dc08+0x70*4:0x800d46d4,0x8011dc08+0xfe*4:STOP,
  0x8011e01c+4:0x8006a4b8,0x8011e024:0x8006a610,0x8011e024+8:0x8006ae90,0x8011e024+40:0x8006b31c,
  0x80123180+0x47*4:0x800d9b48,0x80123544+4*4:0x800dce64,0x80123544+5*4:0x800dce84,
  0x8005290c+0x1c*4:STOP}
 for p,v in bindings.items():struct.pack_into('<I',payload,p-BASE,v)
 payload[CALLER-BASE:CALLER-BASE+4]=bytes([5])+struct.pack('<h',0x800142a8-(CALLER+1))+bytes([0xfe])
 payload[MACHINE_SCRIPT-BASE:MACHINE_SCRIPT-BASE+14]=bytes([0xa9,7,1])+struct.pack('<hh',4,8)+bytes([0xa9,6])+struct.pack('<hh',4,2)+bytes([0xfe])
 payload.extend(bytes((-len(payload))%2048));header=bytearray(2048);header[:8]=b'PS-X EXE'
 struct.pack_into('<IIII',header,0x10,ENTRY,0,BASE,len(payload));struct.pack_into('<II',header,0x30,FRAME,0)
 fixture=bytes(header)+payload
 identity=[(p,z) for n,p,z,k in SLICES if k=='code']+[(x['start'],x['start']+len(x['code'])) for x in adapters]+[(ENTRY,ENTRY+len(own))]
 m=dict(schema_version=1,scope='One bounded independent artificial-state fixture; no permanent patch or natural UI claim',source_sha256=SOURCE_SHA,
  fixture_sha256=sha(fixture),build_sha256=sha(Path(__file__).read_bytes()),
  observe_sha256=sha(Path(__file__).with_name('observe.lua').read_bytes()),
  runner_sha256=sha(Path(__file__).with_name('run_fixture.py').read_bytes()),source_ranges=source_ranges,source_bytes_copied=sum(x['bytes'] for x in source_ranges),
  adapters=[dict(name=x['name'],address=hex(x['start']),bytes=len(x['code']),sha256=sha(x['code'])) for x in adapters],
  bindings={hex(p):hex(v) for p,v in bindings.items()},cases=CASES,checkpoints=checkpoints,entry=ENTRY,done=done,index=INDEX,
  identity_ranges=identity,raw=RAW,state=STATE,effect=EFFECT,frame=FRAME,gp=GP,bootstrap_bytes=len(own),
  saved_inputs_loaded=False,retail_entry_executed=False,retail_bios_used=False,normal_exit_uses_artificial_idle_fade=True)
 def lua(v):
  if isinstance(v,bool):return 'true' if v else 'false'
  if isinstance(v,int):return str(v)
  if isinstance(v,str):return json.dumps(v)
  if isinstance(v,(list,tuple)):return '{'+','.join(lua(x) for x in v)+'}'
  return '{'+','.join('['+lua(k)+']='+lua(x) for k,x in v.items())+'}'
 m['source_slice_mutations']={
  'code_slices_patched':False,'all_source_delay_slots_preserved':True,
  'fixture_only_copied_data_edits':[{'address':'0x8005297c','bytes':4,'purpose':'stop after observed next eligibility opcode'},
    {'address':'0x80052984','bytes':4,'purpose':'bootstrap selects original weapon commit or 8-byte exclusion candidate'}]}
 m['candidate_cost']={'code_bytes':8,'dispatch_pointer_bytes_changed':4,'additional_persistent_data_bytes':0,
  'additional_stack_bytes':0,'placement':'0x80161000 in artificial fixture only; no real-game free-space allocation proved'}
 m['fixture_memory']={'loaded_payload_bytes':len(payload),'bootstrap_bytes':len(own),
  'self_authored_adapter_bytes':sum(len(x['code']) for x in adapters),'raw_rows_bytes':3480,
  'effective_builder_scratch_bytes':432,'currency_state_bytes':64,'selection_list_bytes':2,
  'case_index_bytes':4,'guarded_stack_reservation_bytes':4096,
  'maximum_expected_tested_native_stack_use_bytes':1160,
  'warning':'Harness reservations and loaded payload are not the RAM cost of a finished game patch.'}
 m['side_effect_observation']={'raw_rows':{'address':hex(RAW),'bytes':3480,'comparison':'all 116 rows, byte-for-byte'},
  'currency_state':{'address':hex(STATE),'bytes':64,'comparison':'entire artificial state; money is bytes 22..24'},
  'boundary_guards':{'raw_and_state_bytes_each_side':16,'vm_stack_neighbor_cells':3},
  'vm':['argument pointer','current opcode','depth','state','first return slot','previous slot guard','next two slot guards'],
  'cpu':['s0..s7','fp','gp','sp','return address','stack reservation guards'],
  'ui_state':['window visibility flags','fade flags','menu/selection first entries'],
  'write_site_execution':['weapon money','selected weapon nibble','ID-linked weapon nibble','machine money'],
  'not_observed':['all RAM writes','natural rendering','save/load','map/deployment','top menu reachability','classification-linked synchronization']}
 cfg={k:m[k] for k in ['done','index','raw','state','effect','frame','gp','identity_ranges','checkpoints']}
 require(sha(source.read_bytes())==SOURCE_SHA,'Source changed during build')
 config='return '+lua(cfg)+'\n'
 if out is None:return m,fixture,config
 out.mkdir(parents=True)
 for name,data in [('probe.exe',fixture),('probe-manifest.json',(json.dumps(m,indent=2)+'\n').encode()),('probe-cases.lua',config.encode())]:
  with (out/name).open('xb') as f:f.write(data)
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 m=build(a.source,a.output);print(json.dumps({k:m[k] for k in ['fixture_sha256','source_bytes_copied','bootstrap_bytes']},indent=2))
