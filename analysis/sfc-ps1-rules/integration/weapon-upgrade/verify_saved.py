# SPDX-License-Identifier: MIT
"""Public saved-evidence replay. Original/source snapshots need the separate audits."""
import hashlib,importlib.util,json,struct
from pathlib import Path
from verify_static import run as static_run, require, SHA
ROOT=Path(__file__).resolve().parent

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load('saved_contract_builder',ROOT/'runtime-contracts/build_fixture.py')
R=load('saved_route_models',ROOT/'routes/inspect_routes.py')
def digest(data):return hashlib.sha256(data).hexdigest()

def validate_runtime(e,m,a):
 require(e['passed'] is True and a['passed'] is True,'Missing bounded pass')
 require(e['source_sha256']==m['source_sha256']==a['source_sha256']==SHA,'Source mismatch')
 require(e['fixture_sha256']==m['fixture_sha256']==a['fixture_sha256'],'Fixture mismatch')
 require(e['observation_sha256']==a['observations_sha256'],'Observation mismatch')
 require(m['cases']==B.CASES and len(e['cases'])==len(a['cases'])==9,'Case schema mismatch')
 require((e['case_count'],e['checkpoint_count'],a['case_count'],a['checkpoint_count'])==(8,9,8,9),'Coverage mismatch')
 require(len(m['source_ranges'])==a['source_slice_count']==23 and sum(x['bytes'] for x in m['source_ranges'])==a['source_slice_bytes']==8058,'Source range coverage mismatch')
 require(sum(x['bytes'] for x in m['source_ranges'] if x['kind']=='code')==a['source_code_bytes']==7244,'Code byte coverage mismatch')
 require(e['source_code_slices_unmodified'] is True and e['source_delay_slots_preserved'] is True,'Original slice changed')
 require(m['candidate_cost']['code_bytes']==8 and m['candidate_cost']['dispatch_pointer_bytes_changed']==4 and m['candidate_cost']['additional_persistent_data_bytes']==m['candidate_cost']['additional_stack_bytes']==0,'Candidate budget changed')
 candidate=next(x for x in m['adapters'] if x['name']=='excluded_commit_6001')
 require(candidate['sha256']==a['candidate_sha256']==digest(struct.pack('<II',0x03e00008,0x24026001)) and candidate['bytes']==8,'Candidate code identity changed')
 require(e['all_artificial_row_bytes_checked']==a['raw_bytes_compared_per_checkpoint']==3480 and e['artificial_currency_state_bytes_checked']==a['state_bytes_compared_per_checkpoint']==64,'Full span observation mismatch')
 require(a['boundary_guard_bytes_per_checkpoint']==64 and a['vm_stack_neighbor_guard_cells']==3 and a['cpu_stack_guard_words']==2,'Guard observation mismatch')
 sequence=[(i,'final') for i in range(7)]+[(7,'yield'),(7,'final')]
 for j,(index,phase) in enumerate(sequence):
  c=B.CASES[index];raw,state=B.initial(c);before_raw=bytes(raw);before_state=bytes(state);changed=[]
  money=c['money']
  if c['kind']=='weapon' and not c['excluded']:
   money=(money-c['cost'])&0xffffff
   for row in [0,1]:
    piece=R.replace_stage(bytes(raw[30*row:30*(row+1)]),c['slot'],c['stage']+1)
    raw[30*row:30*(row+1)]=piece
   changed=[7,37]
  elif c['kind']=='machine':
   money-=3000;struct.pack_into('<H',raw,2,0x2000);changed=[3]
  state[22:25]=money.to_bytes(3,'little')
  if c['kind']=='weapon':vm=('0x800142d6','0xa9',0)
  elif c['kind']=='machine':vm=('0x8001401e','0xfe',0)
  elif phase=='yield':vm=('0x80014300','0x8',1)
  else:vm=('0x80014004','0xfe',0)
  expected=dict(name=c['name'],phase=phase,money=money,changed_raw_offsets=changed,raw_before_sha256=digest(before_raw),raw_after_sha256=digest(raw),state_before_sha256=digest(before_state),state_after_sha256=digest(state),vm_pointer=vm[0],vm_opcode=vm[1],vm_depth=vm[2],passed=True)
  require(e['cases'][j]==expected,'Saved case/hash replay mismatch')
  require(a['cases'][j]==dict(index=index,phase=phase,money=money,changed_raw_offsets=changed,vm_argument_pointer=vm[0],vm_opcode=vm[1],vm_depth=vm[2]),'Independent case mismatch')
 require(e['machine_input_observations']=={'before_input_hp_stage':0,'before_commit_hp_stage':1,'money_before_commit':20000,'money_after_commit':17000,'changed_raw_byte_offsets':[3],'full_rows_and_state_verified':True},'Machine preparation/payment contract changed')
 require(a['machine_probe_count']==2 and a['machine_stage_change']==[0,1],'Independent machine input mismatch')
 met=e['metrics'];require(met['returncode']==0 and met['timed_out'] is False and met['interpreter'] is True and met['retail_bios_used'] is False and met['game_save_or_disc_loaded'] is False,'Emulator/source scope mismatch')
 require(e['host_negative_control_tests']['normal']==e['host_negative_control_tests']['optimized']==23,'Runtime test count mismatch')
 require(m['normal_exit_uses_artificial_idle_fade'] is True and m['saved_inputs_loaded'] is False and m['retail_entry_executed'] is False,'Artificial scope changed')
 return {'bounded_runtime_cases':8,'return_checkpoints':9,'native_machine_input_observations':2,'public_case_hash_replay':'passed','natural_ui_or_complete_removal_proved':False,'new_emulator_execution_by_this_validator':False}

def run():
 static=static_run()
 e=json.loads((ROOT/'runtime-contracts/evidence.json').read_text());m=json.loads((ROOT/'runtime-contracts/source-manifest.json').read_text());a=json.loads((ROOT/'runtime-review/audit-evidence.json').read_text())
 result=validate_runtime(e,m,a)
 require(digest((ROOT/'runtime-contracts/source-manifest.json').read_bytes())==a['manifest_sha256'],'Reviewed manifest file changed')
 for group in ['runtime-contracts','runtime-review']:
  for line in (ROOT/group/'SHA256SUMS').read_text().splitlines():
   expected,name=line.split('  ',1);require(digest((ROOT/group/name).read_bytes())==expected,'Runtime package checksum mismatch')
 for key,name in [('build_sha256','build_fixture.py'),('observe_sha256','observe.lua'),('runner_sha256','run_fixture.py')]:require(digest((ROOT/'runtime-contracts'/name).read_bytes())==m[key],'Fixture producer changed')
 return {'static':static,'runtime':result,'exact_source_and_private_observations_rechecked':False}
if __name__=='__main__':print(json.dumps(run(),indent=2))
