# SPDX-License-Identifier: MIT
"""Independent read-only audit of a bounded artificial PS1 fixture.

Inputs stay private. Output is hashes, counts and narrowly selected scalar results.
This module does not import the fixture builder's arithmetic or expectation code.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

SOURCE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE, ENTRY, RAW, STATE = 0x80010000, 0x80170000, 0x801d0000, 0x801d3000
GP, FRAME = 0x8013bcf0, 0x801fe000
RANGES = [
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
 ('sound_commands_4_5',0x800dce64,0x800dced4,'code')]
BINDINGS = {0x8011dc14:0x80069d60,0x8011dc1c:0x80069de0,0x8011dc28:0x80069f18,
 0x8011deac:0x800a5d84,0x8011dd48:0x8006a2e0,0x8011dd4c:0x8006a5cc,
 0x8011dd8c:0x800dcce8,0x8011ddc8:0x800d46d4,0x8011e000:0x80161020,
 0x8011e020:0x8006a4b8,0x8011e024:0x8006a610,0x8011e02c:0x8006ae90,
 0x8011e04c:0x8006b31c,0x8012329c:0x800d9b48,0x80123554:0x800dce64,
 0x80123558:0x800dce84,0x8005297c:0x80161020}

def require(value, message):
 if not value: raise ValueError(message)
def digest(data): return hashlib.sha256(data).hexdigest()
def read(image, address, length):
 offset = address - BASE + 2048
 require(offset >= 2048 and offset + length <= len(image), 'image span outside payload')
 return image[offset:offset + length]
def u32(image, address): return struct.unpack('<I',read(image,address,4))[0]
def signed16(value): return value - 65536 if value & 32768 else value

def initial(index, machine_prepared=False):
 # The reviewer specifies cases independently of the manifest.
 stage, neighbor, money, slot = [(3,7,20000,0),(3,7,20000,0),(10,11,100000,1),
  (10,11,100000,1),(3,7,50,0),(3,7,50,0),(3,7,20000,0),(3,7,20000,0)][index]
 rows = bytearray(3480)
 for row_index, ident in enumerate((3,2,9)):
  off=row_index*30
  rows[off:off+2]=ident.to_bytes(2,'little')
  rows[off+7:off+16]=bytes((0x9c+row_index,))*9
  rows[off+22:off+24]=(1234+row_index).to_bytes(2,'little')
  rows[off+24:off+26]=(567+row_index).to_bytes(2,'little')
 rows[7]=16*stage+neighbor if slot==0 else 16*neighbor+stage
 if index==6:
  rows[0:2]=(1).to_bytes(2,'little')
  rows[2:4]=(0x2000 if machine_prepared else 0).to_bytes(2,'little')
 state=bytearray([0xa5]*64);state[22:25]=money.to_bytes(3,'little')
 return rows,state

def expected(index, machine_prepared=False):
 rows,state=initial(index,machine_prepared)
 money=int.from_bytes(state[22:25],'little')
 if index in (0,2,4):
  slot=1 if index==2 else 0
  stage=(rows[7]//(1 if slot else 16))%16
  for address in (7,37):
   lo,hi=rows[address]%16,rows[address]//16
   rows[address]=16*hi+stage+1 if slot else 16*(stage+1)+lo
  money=(money-(90000 if index==2 else 8000))%16777216
 if index==6:
  money=17000
  rows[2:4]=(0x2000).to_bytes(2,'little')
 state[22:25]=money.to_bytes(3,'little')
 return bytes(rows),bytes(state),money

def bootstrap_stores(fixture, manifest):
 """Decode self-authored initialization only; skip all native calls, never execute them."""
 registers=[0]*32; memory={};calls=[];stores=[]
 done=manifest['done']; require(manifest['entry']==ENTRY,'entry')
 for pc in range(ENTRY,done+8,4):
  word=u32(fixture,pc);op=word>>26;rs=word>>21&31;rt=word>>16&31;imm=word&65535
  if word in (0,0x40806000):continue
  if op==15:registers[rt]=imm<<16
  elif op==13:registers[rt]=registers[rs]|imm
  elif op==9:registers[rt]=(registers[rs]+signed16(imm))&0xffffffff
  elif op in (40,41,43):
   size={40:1,41:2,43:4}[op];address=(registers[rs]+signed16(imm))&0xffffffff
   require(address%size==0,'unaligned bootstrap store')
   data=(registers[rt]&(2**(size*8)-1)).to_bytes(size,'little')
   for k,v in enumerate(data):memory[address+k]=v
   stores.append((address,size))
  elif op==3:
   target=((pc+4)&0xf0000000)|((word&0x3ffffff)<<2)
   require(target==0x80069aac and u32(fixture,pc+4)==0,'bootstrap native call or delay slot changed')
   calls.append((pc+8,memory.copy()))
  elif op==2:
   require(pc==done and ((word&0x3ffffff)<<2|0x80000000)==done,'unexpected bootstrap jump')
  else:raise ValueError('unexpected self-authored bootstrap instruction')
  registers[0]=0
 return calls,stores

def audit(source, runtime):
 source,runtime=Path(source),Path(runtime)
 original=source.read_bytes();require(digest(original)==SOURCE_SHA,'original identity')
 m=json.loads((runtime/'probe-manifest.json').read_text())
 o=json.loads((runtime/'observed.json').read_text());f=(runtime/'probe.exe').read_bytes()
 run=json.loads((runtime/'run.json').read_text())
 for filename,key in [('build_fixture.py','build_sha256'),('observe.lua','observe_sha256'),('run_fixture.py','runner_sha256')]:
  require(digest((runtime.parent/filename).read_bytes())==m[key],'source seal changed: '+filename)
 require(m['source_sha256']==SOURCE_SHA and digest(f)==m['fixture_sha256'],'fixture/source hash')
 require(f[:8]==b'PS-X EXE' and struct.unpack_from('<II',f,0x18)==(BASE,len(f)-2048),'fixture executable header')
 actual=[(x['name'],int(x['start'],16),int(x['end_exclusive'],16),x['kind']) for x in m['source_ranges']]
 require(actual==RANGES,'source slice set differs from independently reviewed set')
 coverage=bytearray(len(f)-2048)
 spans=[]
 for descriptor,(name,start,end,kind) in zip(m['source_ranges'],RANGES):
  data=read(original,start,end-start)
  require(descriptor['bytes']==end-start and descriptor['sha256']==digest(data),'source slice metadata')
  expected_data=bytearray(data)
  if kind=='mutable_data':struct.pack_into('<I',expected_data,0x8005297c-start,0x80161020)
  require(read(f,start,end-start)==expected_data,'source slice modified outside known binding')
  spans.append((name,start,end))
 candidate=struct.pack('<II',0x03e00008,0x24026001)
 adapters=m['adapters']
 require([(x['name'],int(x['address'],16),x['bytes'],x['sha256']) for x in adapters]==[
  ('excluded_commit_6001',0x80161000,8,'e3dfbfa17f95d6bee420fa0e9c43cc44bdf815136901f2607d581220cacbe1eb'),
  ('bounded_stop',0x80161020,8,'207819bf4ebe30789debac4affc1a07c833e14f530eef04dc87a6cf369209b43'),
  ('artificial_raw_effective_builder',0x800b627c,168,'d0ea983f36eafc95bcb980d6802426da003c4ac89499303a8d393a16ebacbad2'),
  ('sound_hardware_neutral',0x80056db8,8,'207819bf4ebe30789debac4affc1a07c833e14f530eef04dc87a6cf369209b43')],'independently reviewed adapter set')
 for adapter in adapters:
  start=int(adapter['address'],16);end=start+adapter['bytes'];data=read(f,start,end-start)
  require(digest(data)==adapter['sha256'],'adapter hash')
  spans.append((adapter['name'],start,end))
 require(read(f,0x80161000,8)==candidate,'two-instruction exclusion candidate')
 require(read(f,0x80161020,8)==struct.pack('<II',0x03e00008,0x00001021),'bounded stop')
 require(read(f,0x80056db8,8)==struct.pack('<II',0x03e00008,0x00001021),'neutral sound adapter')
 require({int(k,16):int(v,16) for k,v in m['bindings'].items()}==BINDINGS,'binding set')
 for address,value in BINDINGS.items():
  require(u32(f,address)==value,'binding value')
  if address!=0x8005297c:spans.append(('binding',address,address+4))
 spans += [('bootstrap',ENTRY,ENTRY+m['bootstrap_bytes']),('caller',0x80014000,0x80014004),('machine_script',0x80014010,0x8001401e)]
 for i,(name,start,end) in enumerate(spans):
  require(BASE<=start<end<=BASE+len(coverage),'injection extent')
  for other,a,z in spans[:i]:require(end<=a or start>=z,'injection overlap: '+name+'/'+other)
  coverage[start-BASE:end-BASE]=b'\1'*(end-start)
 reservations=[('guarded_raw',RAW-16,RAW+3480+16),('effective',0x801d2000,0x801d21b0),('guarded_state',STATE-16,STATE+80),('selection',0x801d3100,0x801d3102),('index',0x801e0000,0x801e0004),('guarded_cpu_stack',FRAME-0x1000,FRAME+4)]
 for i,(name,start,end) in enumerate(reservations):
  require(BASE+len(coverage)<=start<end<=0x80200000,'fixture reservation overlaps loaded payload')
  for other,a,z in reservations[:i]:require(end<=a or start>=z,'fixture reservation overlap')
 require(all(v==0 or coverage[i] for i,v in enumerate(f[2048:])),'unlisted nonzero payload bytes')
 require(m['identity_ranges']==[[a,z] for n,a,z,k in RANGES if k=='code']+
  [[int(a['address'],16),int(a['address'],16)+a['bytes']] for a in adapters]+[[ENTRY,ENTRY+m['bootstrap_bytes']]],'runtime identity set')
 require(read(f,0x80014000,4)==bytes([5])+struct.pack('<h',0x2a7)+bytes([0xfe]),'synthetic caller')
 require(read(f,0x80014010,14)==bytes([0xa9,7,1,4,0,8,0,0xa9,6,4,0,2,0,0xfe]),'native input/commit artificial script')
 require(len(m['checkpoints'])==9 and len(o['points'])==9 and len(o['hits'])==8,'coverage lengths')
 calls,stores=bootstrap_stores(f,m)
 require(len(calls)==9,'native invocation count')
 for i,(pc,memory) in enumerate(calls):
  index=min(i,7);rows,state=initial(index)
  require(m['checkpoints'][i]=={'pc':pc,'index':index,'phase':'yield' if i==7 else 'final'},'checkpoint metadata')
  require(bytes(memory.get(RAW+k,0) for k in range(3480))==rows,'bootstrap row initializer')
  require(bytes(memory.get(STATE+k,0) for k in range(64))==state,'bootstrap currency initializer')
  for boundary in (RAW-16,RAW+3480,STATE-16,STATE+64):
   require(bytes(memory.get(boundary+k,0) for k in range(16))==bytes.fromhex('d15ea5ed')*4,'bootstrap boundary guard')
  target=int.from_bytes(bytes(memory.get(0x80052984+k,0) for k in range(4)),'little')
  require(target==(0x800a9adc if index in (0,2,4) else 0x80161000),'dynamic exclusion binding')
 code_spans=[(a,z) for n,a,z,k in RANGES if k=='code']
 for address,size in stores:
  require(all(address+size<=a or address>=z for a,z in code_spans),'bootstrap overwrites original code')
 require(o['runtime_code_identity_verified'] is True and o['identity_checks']==2,'runtime code identity observations')
 cases=[]
 for i,p in enumerate(o['points']):
  index=min(i,7);row_expected,state_expected,money=expected(index)
  require(p['index']==index and p['phase']==('yield' if i==7 else 'final'),'point sequence')
  require(bytes.fromhex(p['rows_hex'])==row_expected,'entire 3480-byte rows mismatch')
  require(bytes.fromhex(p['state_hex'])==state_expected and p['money']==money,'entire 64-byte state mismatch')
  for n in range(8):require(p['registers']['s'+str(n)]==0x31410010+n,'callee-save ABI')
  require({k:p['registers'][k] for k in ('s8','gp','sp','ra')}=={'s8':0x3141001e,'gp':GP,'sp':FRAME,'ra':calls[i][0]},'CPU return ABI')
  require(p['stack_lower_guard']==0x13579bdf and p['stack_upper_guard']==0x2468ace0,'stack guards')
  require(all(p[k]=='d15ea5ed'*4 for k in ('raw_before_guard','raw_after_guard','state_before_guard','state_after_guard')),'complete raw/state guards')
  require(p['vm_stack_previous_guard']==0x13572468 and p['vm_stack_second_guard']==0x11223344,'additional VM stack guards')
  require(p['vm_state']==0 and p['vm_stack_guard']==0xcafebabe,'VM state/next-cell guard')
  pointer,opcode,depth,slot=(0x800142d6,0xa9,0,0xdeadbeef) if index<6 else ((0x8001401e,0xfe,0,0xdeadbeef) if index==6 else ((0x80014300,8,1,0x80014003) if i==7 else (0x80014004,0xfe,0,0x80014003)))
  require(tuple(p[k] for k in ('vm_pointer','vm_opcode','vm_depth','vm_stack_first'))==(pointer,opcode,depth,slot),'VM continuation/return contract')
  ui=(0x1234,0x01000000,0,0) if index==7 else (0x05001234,0,1,0)
  require(tuple(p[k] for k in ('window_flags','fade_flags','menu_first','selection_first'))==ui,'UI scalar state')
  before,_=initial(index)
  cases.append({'index':index,'phase':p['phase'],'money':money,'changed_raw_offsets':[k for k,(a,b) in enumerate(zip(before,row_expected)) if a!=b],
   'vm_argument_pointer':hex(pointer),'vm_opcode':hex(opcode),'vm_depth':depth})
 require(len(o['machine_probes'])==2,'machine probe count')
 for j,probe in enumerate(o['machine_probes']):
  rows,state=initial(6);rows[2:4]=(0x2000*j).to_bytes(2,'little')
  require(probe['index']==6 and probe['phase']==('before_input' if j==0 else 'before_commit') and probe['hp_stage']==j,'machine input 0 to 1')
  require(bytes.fromhex(probe['rows_hex'])==rows and bytes.fromhex(probe['state_hex'])==state,'machine prepayment full rows and currency')
 expected_events=[]
 for i in range(6):expected_events.extend([(i,0xa9,0x800142d4,0),(i,0xa9,0x800142d6,0)])
 expected_events.extend([(6,0xa9,0x80014011,0),(6,0xa9,0x80014018,0),(6,0xfe,0x8001401e,0)])
 expected_events.extend([(7,op,ptr,depth) for op,ptr,depth in [(5,0x80014001,0),(0x51,0x800142a9,1),(0x61,0x800142eb,1),(0x61,0x800142ee,1),(3,0x800142f1,1),(0x51,0x800142f4,1),(0x70,0x800142f7,1),(0x51,0x800142fa,1),(0x50,0x800142fd,1),(8,0x80014300,1),(0xfe,0x80014004,0)]])
 require([(e['index'],e['opcode'],e['argument_pointer'],e['depth']) for e in o['events']]==expected_events,'independent full VM command trace')
 for index,hit in enumerate(o['hits']):
  expected_hit=({'excluded_commit':1} if index in (1,3,5) else dict(weapon_commit=1,weapon_money_low=1,weapon_money_high=1,selected_stage_clear=1,selected_stage_set=1,linked_stage_clear=1,linked_stage_set=1,builder_adapter=2)) if index<6 else (dict(machine_input=1,machine_stage_store=1,machine_commit=1,machine_money_low=1,machine_money_high=1,native_machine_cost=1,builder_adapter=1) if index==6 else dict(vm_call=1,vm_return=1,choice=1,window_hide=1,menu_visibility=1,menu_reset=1,fade=1,sound_adapter=1))
  require(hit==expected_hit,'independent executed route/write sites')
 require(run['returncode']==0 and run['timed_out'] is False and run['interpreter'] is True and not run['retail_bios_used'] and not run['game_save_or_disc_loaded'],'run status/input limits')
 require(digest(source.read_bytes())==SOURCE_SHA,'original modified during independent audit')
 return {'passed':True,'source_sha256':SOURCE_SHA,'fixture_sha256':digest(f),'manifest_sha256':digest((runtime/'probe-manifest.json').read_bytes()),
  'observations_sha256':digest((runtime/'observed.json').read_bytes()),'run_sha256':digest((runtime/'run.json').read_bytes()),
  'case_count':8,'checkpoint_count':9,'source_slice_count':len(RANGES),'source_slice_bytes':sum(z-a for n,a,z,k in RANGES),
  'source_code_bytes':sum(z-a for n,a,z,k in RANGES if k=='code'),'static_injection_regions_checked':len(spans),'nonoverlapping_artificial_memory_reservations':len(reservations),'candidate_bytes':8,'candidate_sha256':digest(candidate),
  'candidate_disassembly':['jr ra','addiu v0, zero, 0x6001 (return delay slot)'],
  'raw_bytes_compared_per_checkpoint':3480,'state_bytes_compared_per_checkpoint':64,'boundary_guard_bytes_per_checkpoint':64,'vm_stack_neighbor_guard_cells':3,'cpu_stack_guard_words':2,'machine_probe_count':2,'machine_stage_change':[0,1],
  'bootstrap_native_calls':len(calls),'bootstrap_stores':len(stores),'emulator_rerun_by_reviewer':False,
  'cases':cases,'limits':['Snapshot replay audit is not a fresh emulator run or cryptographic proof of execution.',
   'The candidate continues success-flow ABI; the separate cleanup case does not establish a purchase-to-exit redirect.',
   'Endpoint guards are not a trace of all memory writes. Unknown paths and natural UI are outside scope.']}

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('source',type=Path);parser.add_argument('runtime',type=Path);parser.add_argument('--output',type=Path)
 args=parser.parse_args();result=audit(args.source,args.runtime)
 if args.output:
  require(not args.output.exists() and not args.output.is_symlink(),'output must be new')
  with args.output.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
