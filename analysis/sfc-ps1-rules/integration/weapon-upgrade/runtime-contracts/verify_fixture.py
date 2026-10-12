# SPDX-License-Identifier: MIT
"""Independently verify native-runtime results and read-only source slices."""
import argparse,copy,hashlib,json,struct
from pathlib import Path
SOURCE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(p,msg):
 if not p:raise ValueError(msg)
def verify_data(m,o):
 require(o['runtime_code_identity_verified'] and o['identity_checks']>=2,'Runtime identity missing')
 require(len(m['cases'])==8 and len(o['points'])==9 and len(o['hits'])==8,'Case coverage mismatch')
 require(len(m['checkpoints'])==9,'Manifest checkpoint coverage mismatch')
 require([(r['index'],r['phase']) for r in m['checkpoints']]==[(i,'final') for i in range(7)]+[(7,'yield'),(7,'final')],'Manifest checkpoint sequence')
 require(len(set(cp['pc'] for cp in m['checkpoints']))==9 and all(0x80170000<=cp['pc']<0x801d0000 and cp['pc']%4==0 for cp in m['checkpoints']),'Manifest checkpoint addresses')
 require([(r['index'],r['phase']) for r in o['points']]==[(i,'final') for i in range(7)]+[(7,'yield'),(7,'final')],'Checkpoint sequence')
 summary=[]
 for p,cp in zip(o['points'],m['checkpoints']):
  c=m['cases'][p['index']];rows=bytearray(116*30)
  for j,id in enumerate([3,2,9]):
   struct.pack_into('<H',rows,j*30,id);rows[j*30+7:j*30+16]=bytes([0x9c+j])*9
   struct.pack_into('<HH',rows,j*30+22,1234+j,567+j)
  rows[7]=((c['stage']<<4)|c['neighbor']) if not c['slot'] else ((c['neighbor']<<4)|c['stage'])
  if c['kind']=='machine':struct.pack_into('<H',rows,0,1)
  initial_rows=bytes(rows);initial_state=bytearray([0xa5]*64);initial_state[22:25]=c['money'].to_bytes(3,'little')
  money=c['money'];changed=[]
  if c['kind']=='weapon' and not c['excluded']:
   money=(money-c['cost'])%0x1000000;shift=4 if c['slot']==0 else 0
   for off in (7,37):rows[off]=(rows[off]&~(15<<shift))|((c['stage']+1)<<shift)
   changed=[7,37]
  elif c['kind']=='machine':money-=3000;changed=[3];struct.pack_into('<H',rows,2,0x2000)
  state=bytearray([0xa5]*64);state[22:25]=money.to_bytes(3,'little')
  require(bytes.fromhex(p['rows_hex'])==rows,'Raw row preservation/mutation mismatch at '+c['name'])
  require(bytes.fromhex(p['state_hex'])==state and p['money']==money,'Currency state mismatch at '+c['name'])
  for reg in range(16,24):require(p['registers']['s'+str(reg-16)]==0x31410000+reg,'Callee-save register mismatch')
  for n,v in [('s8',0x3141001e),('gp',0x8013bcf0),('sp',0x801fe000),('ra',cp['pc'])]:require(p['registers'][n]==v,'CPU return contract '+n)
  require(p['stack_lower_guard']==0x13579bdf and p['stack_upper_guard']==0x2468ace0,'Stack reservation overwritten')
  require(all(p[k]=='d15ea5ed'*4 for k in ['raw_before_guard','raw_after_guard','state_before_guard','state_after_guard']),'Artificial state boundary guard overwritten')
  require(p['vm_stack_previous_guard']==0x13572468 and p['vm_stack_second_guard']==0x11223344,'VM adjacent slots overwritten')
  require(p['vm_stack_guard']==0xcafebabe and p['vm_state']==0,'VM guard/state mismatch')
  hit=o['hits'][p['index']]
  if c['kind']=='weapon':
   require((p['vm_pointer'],p['vm_opcode'],p['vm_depth'],p['vm_stack_first'])==(0x800142d6,0xa9,0,0xdeadbeef),'0x6001 next-opcode ABI')
   expected_hits={'excluded_commit':1} if c['excluded'] else dict(weapon_commit=1,weapon_money_low=1,weapon_money_high=1,
    selected_stage_clear=1,selected_stage_set=1,linked_stage_clear=1,linked_stage_set=1,builder_adapter=2)
   require(hit==expected_hits,'Weapon write-site execution mismatch')
  elif c['kind']=='machine':
   require((p['vm_pointer'],p['vm_opcode'],p['vm_depth'])==(0x8001401e,0xfe,0),'Machine branch ABI')
   require(hit==dict(machine_input=1,machine_stage_store=1,machine_commit=1,machine_money_low=1,machine_money_high=1,native_machine_cost=1,builder_adapter=1),'Machine native path missing')
   require(struct.unpack_from('<H',rows,2)[0]==0x2000,'Prepared machine HP stage lost')
   probes=o['machine_probes'];require(len(probes)==2,'Machine input probe coverage')
   for j,probe in enumerate(probes):
    require((probe['index'],probe['phase'],probe['hp_stage'])==(6,['before_input','before_commit'][j],j),'Machine stage increment missing')
    pre=bytearray(rows);struct.pack_into('<H',pre,2,0x2000*j)
    prestate=bytearray(state);prestate[22:25]=c['money'].to_bytes(3,'little')
    require(bytes.fromhex(probe['rows_hex'])==pre and bytes.fromhex(probe['state_hex'])==prestate,'Machine input changed unrelated bytes or paid early')
  else:
   require(hit==dict(vm_call=1,vm_return=1,choice=1,menu_visibility=1,fade=1,menu_reset=1,window_hide=1,sound_adapter=1),'Exit path coverage')
   require(p['vm_stack_first']==0x80014003,'Call saved wrong return address')
   expected=(0x80014300,8,1) if p['phase']=='yield' else (0x80014004,0xfe,0)
   require((p['vm_pointer'],p['vm_opcode'],p['vm_depth'])==expected,'Yield/resume/pop contract')
   require((p['window_flags'],p['fade_flags'],p['menu_first'],p['selection_first'])==(0x1234,0x01000000,0,0),'Native cleanup state mismatch')
  summary.append(dict(name=c['name'],phase=p['phase'],money=money,changed_raw_offsets=changed,
   raw_before_sha256=sha(initial_rows),raw_after_sha256=sha(rows),state_before_sha256=sha(initial_state),state_after_sha256=sha(state),
   vm_pointer=hex(p['vm_pointer']),vm_opcode=hex(p['vm_opcode']),vm_depth=p['vm_depth'],passed=True))
 expected_events=[]
 for i in range(6):expected_events +=[(i,0xa9,0x800142d4,0),(i,0xa9,0x800142d6,0)]
 expected_events +=[(6,0xa9,0x80014011,0),(6,0xa9,0x80014018,0),(6,0xfe,0x8001401e,0)]
 expected_events +=[(7,op,ptr,depth) for op,ptr,depth in [(5,0x80014001,0),(0x51,0x800142a9,1),(0x61,0x800142eb,1),
  (0x61,0x800142ee,1),(3,0x800142f1,1),(0x51,0x800142f4,1),(0x70,0x800142f7,1),
  (0x51,0x800142fa,1),(0x50,0x800142fd,1),(8,0x80014300,1),(0xfe,0x80014004,0)]]
 require([(x['index'],x['opcode'],x['argument_pointer'],x['depth']) for x in o['events']]==expected_events,'VM sequence mismatch')
 return summary

def verify(source,root):
 source,root=Path(source),Path(root);b=source.read_bytes();require(sha(b)==SOURCE_SHA,'Wrong source hash')
 m=json.loads((root/'probe-manifest.json').read_text());o=json.loads((root/'observed.json').read_text());f=(root/'probe.exe').read_bytes()
 require(sha(f)==m['fixture_sha256'],'Fixture file identity')
 from build_fixture import build
 expected_manifest,expected_fixture,expected_config=build(source)
 require(m==json.loads(json.dumps(expected_manifest)),'Manifest does not match deterministic source-bound construction')
 require(f==expected_fixture and (root/'probe-cases.lua').read_text()==expected_config,'Fixture/config reconstruction mismatch')
 require(m['source_sha256']==SOURCE_SHA,'Manifest source')
 require(sha(Path(__file__).with_name('build_fixture.py').read_bytes())==m['build_sha256'],'Build source changed after final fixture')
 for r in m['source_ranges']:
  a=int(r['start'],16)-0x80010000+2048;z=a+r['bytes'];require(sha(b[a:z])==r['sha256'],'Source slice mismatch')
  if r['kind']!='mutable_data':require(f[a:z]==b[a:z],'Copied source slice patched: '+r['name'])
 for a,z in m['identity_ranges']:
  require(0x80010000<=a<z<=0x80200000,'Bad identity range')
 summary=verify_data(m,o)
 metrics=json.loads((root/'run.json').read_text());require(metrics['returncode']==0 and not metrics['timed_out'],'Runtime did not finish')
 require(metrics['interpreter'] and not metrics['retail_bios_used'] and not metrics['game_save_or_disc_loaded'],'Unexpected runtime inputs')
 require(sha(source.read_bytes())==SOURCE_SHA,'Original changed')
 return dict(passed=True,case_count=8,checkpoint_count=9,source_sha256=SOURCE_SHA,fixture_sha256=m['fixture_sha256'],
   source_code_slices_unmodified=True,source_delay_slots_preserved=True,all_artificial_row_bytes_checked=3480,
   artificial_currency_state_bytes_checked=64,cases=summary,metrics=metrics,
   limitations=['All state is artificial; no natural menu, save/load, map, deployment, whole-game or both-platform completion claim.',
    'Weapon candidate returns 0x6001 and continues success flow to next eligibility opcode; it is not cancellation.',
    'Known nonpurchase exit is a separate original path from a synthetic caller, not a proved redirect from purchase.',
    'Bounded raw/effective bridge replaces native stat builder; sound hardware is neutral; fade starts idle.',
    'ID-linked synchronization is exercised; classification-linked synchronization remains outside this fixture.',
    'Machine native HP input 0-to-1/cost 3000 is a nonregression control, not adoption of PS1 upgrades as final rules.',
    'Power consumers, upgrade display exclusion and full menu removal are not implemented by this candidate.'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('runtime');p.add_argument('--output',required=True);a=p.parse_args()
 out=Path(a.output);require(not out.exists() and not out.is_symlink(),'Output must be fresh')
 result=verify(a.source,a.runtime)
 with out.open('x') as f:f.write(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:result[k] for k in ['passed','case_count','checkpoint_count']}))
