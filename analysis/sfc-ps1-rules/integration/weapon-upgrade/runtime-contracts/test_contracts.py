# SPDX-License-Identifier: MIT
"""Negative controls for the bounded verifier; no emulator reruns or source edits."""
import copy,json,os,shutil,tempfile,unittest
from pathlib import Path
from build_fixture import build,SOURCE_SHA,sha
from verify_fixture import verify,verify_data
HERE=Path(__file__).resolve().parent
SOURCE=Path(os.environ.get('PS1_EXE',HERE.parents[1]/'private/inputs/ps1-extracted/boot.exe'))
RUN=Path(os.environ.get('PS1_RUNTIME',HERE/'private-runtime-05'))
class Contracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=json.loads((RUN/'probe-manifest.json').read_text());cls.o=json.loads((RUN/'observed.json').read_text())
 def reject_data(self,edit):
  m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);edit(m,o)
  with self.assertRaises((ValueError,KeyError,TypeError)):verify_data(m,o)
 def test_complete_real_observation(self):self.assertTrue(verify(SOURCE,RUN)['passed'])
 def test_exclusion_money_mutation(self):self.reject_data(lambda m,o:o['points'][1].update(money=12000))
 def test_exclusion_raw_mutation(self):
  def edit(m,o):
   r=bytearray.fromhex(o['points'][1]['rows_hex']);r[7]=0x47;o['points'][1]['rows_hex']=r.hex()
  self.reject_data(edit)
 def test_linked_row_loss(self):
  def edit(m,o):
   r=bytearray.fromhex(o['points'][0]['rows_hex']);r[37]=0x9d;o['points'][0]['rows_hex']=r.hex()
  self.reject_data(edit)
 def test_unrelated_row_corruption(self):
  def edit(m,o):
   r=bytearray.fromhex(o['points'][1]['rows_hex']);r[-1]=1;o['points'][1]['rows_hex']=r.hex()
  self.reject_data(edit)
 def test_state_guard_corruption(self):self.reject_data(lambda m,o:o['points'][1].update(raw_after_guard='00'*16))
 def test_currency_unrelated_byte_corruption(self):
  def edit(m,o):
   r=bytearray.fromhex(o['points'][1]['state_hex']);r[63]=0;o['points'][1]['state_hex']=r.hex()
  self.reject_data(edit)
 def test_wrong_vm_next_pointer(self):self.reject_data(lambda m,o:o['points'][1].update(vm_pointer=0x800142d5))
 def test_noop_still_calls_original_writer(self):self.reject_data(lambda m,o:o['hits'][1].update(weapon_money_low=1))
 def test_missing_stack_pop(self):self.reject_data(lambda m,o:o['points'][8].update(vm_depth=1))
 def test_cpu_stack_corruption(self):self.reject_data(lambda m,o:o['points'][0]['registers'].update(sp=0x801fdff0))
 def test_callee_save_corruption(self):self.reject_data(lambda m,o:o['points'][0]['registers'].update(s4=0))
 def test_empty_checkpoints(self):self.reject_data(lambda m,o:m.update(checkpoints=[]))
 def test_missing_machine_stage_increment(self):self.reject_data(lambda m,o:o['machine_probes'][1].update(hp_stage=0))
 def test_machine_payment_only_is_failure(self):
  def edit(m,o):
   r=bytearray.fromhex(o['points'][6]['rows_hex']);r[3]=0;o['points'][6]['rows_hex']=r.hex()
  self.reject_data(edit)
 def test_machine_input_early_payment(self):
  def edit(m,o):
   r=bytearray.fromhex(o['machine_probes'][1]['state_hex']);r[22:25]=(17000).to_bytes(3,'little');o['machine_probes'][1]['state_hex']=r.hex()
  self.reject_data(edit)
 def test_vm_stack_neighbor_corruption(self):self.reject_data(lambda m,o:o['points'][8].update(vm_stack_second_guard=0))
 def test_window_cleanup_missing(self):self.reject_data(lambda m,o:o['points'][8].update(window_flags=0x05001234))
 def test_manifest_tampering(self):
  edits=[lambda m:m.update(source_ranges=[]),lambda m:m.update(identity_ranges=[]),lambda m:m.update(adapters=[]),
   lambda m:m.update(bindings={}),lambda m:m.update(candidate_cost={'code_bytes':0})]
  for edit in edits:
   with self.subTest(edit=edits.index(edit)),tempfile.TemporaryDirectory(dir=HERE,prefix='.test-') as d:
    p=Path(d)
    for n in ['probe.exe','probe-cases.lua','observed.json','run.json']:shutil.copyfile(RUN/n,p/n)
    m=copy.deepcopy(self.m);edit(m);(p/'probe-manifest.json').write_text(json.dumps(m))
    with self.assertRaises(ValueError):verify(SOURCE,p)
 def test_source_instruction_corruption(self):
  with tempfile.TemporaryDirectory(dir=HERE,prefix='.test-') as d:
   p=Path(d)/'source.exe';b=bytearray(SOURCE.read_bytes());b[0x800a9b64-0x80010000+2048]^=1;p.write_bytes(b)
   with self.assertRaises(ValueError):build(p)
 def test_fixture_corruption_even_rehashed(self):
  with tempfile.TemporaryDirectory(dir=HERE,prefix='.test-') as d:
   p=Path(d)
   for n in ['probe-cases.lua','observed.json','run.json']:shutil.copyfile(RUN/n,p/n)
   b=bytearray((RUN/'probe.exe').read_bytes());b[0x800a9b64-0x80010000+2048]^=1;(p/'probe.exe').write_bytes(b)
   m=copy.deepcopy(self.m);m['fixture_sha256']=sha(b);(p/'probe-manifest.json').write_text(json.dumps(m))
   with self.assertRaises(ValueError):verify(SOURCE,p)
 def test_existing_output_rejected(self):
  with self.assertRaises(ValueError):build(SOURCE,RUN)
 def test_source_still_immutable(self):self.assertEqual(sha(SOURCE.read_bytes()),SOURCE_SHA)
if __name__=='__main__':unittest.main()
