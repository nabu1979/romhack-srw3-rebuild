# SPDX-License-Identifier: MIT
"""Independent host controls. No emulator and no output copies of private inputs."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
RUNTIME=HERE.parent/'runtime-contracts'
sys.path.insert(0,str(RUNTIME))
import build_fixture as B
import verify_fixture as V
import run_fixture as R
import audit_runtime as A
SOURCE=Path(os.environ.get('PS1_EXE',HERE.parents[1]/'private/inputs/ps1-extracted/boot.exe'))
RUN=Path(os.environ.get('PS1_RUNTIME',RUNTIME/'private-runtime-05'))

class SelfAuthoredContracts(unittest.TestCase):
 def test_candidate_delay_slot_and_abi_256_register_patterns(self):
  # The entire candidate is self-authored. This only models its two supported
  # instructions, with an explicit delayed return, not the original CPU program.
  code=struct.pack('<II',0x03e00008,0x24026001)
  for seed in range(256):
   regs=[(seed*0x01010101+n*0x1020304)&0xffffffff for n in range(32)];regs[0]=0
   regs[31]=0x80000000+seed*4
   before=list(regs);pending=None;pc=0x80161000
   for word in struct.unpack('<II',code):
    op=word>>26
    if op==0 and word&63==8:pending=regs[word>>21&31]
    elif op==9:
     rt,rs,imm=word>>16&31,word>>21&31,word&65535
     regs[rt]=(regs[rs]+A.signed16(imm))&0xffffffff
    else:self.fail('candidate would require unsupported instruction')
    pc+=4
   pc=pending
   self.assertEqual(pc,before[31]);self.assertEqual(regs[2],0x6001)
   self.assertEqual(regs[:2]+regs[3:],before[:2]+before[3:])

 def test_24_bit_subtraction_boundary_grid(self):
  for money in [0,1,50,7999,8000,20000,65535,65536,100000,16777215]:
   for cost in [0,1,8000,90000,65536,16777215]:
    result=(money-cost)&0xffffff
    lo=(money-cost)&65535
    hi=((money-cost)>>16)&255
    self.assertEqual(result,lo+hi*65536)
  self.assertEqual((50-8000)%16777216,16769266)

 def test_stage_replacement_keeps_other_nibble(self):
  for packed in range(256):
   for slot in (0,1):
    for new in range(16):
     low,high=packed%16,packed//16
     independent=16*high+new if slot else 16*new+low
     shift=0 if slot else 4
     self.assertEqual(independent,(packed&~(15<<shift))|(new<<shift))

 def test_reject_aliases_same_hardlink_and_symlink(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);source=root/'self-authored.txt';source.write_text('immutable synthetic sentinel')
   hard=root/'hard';os.link(source,hard)
   soft=root/'soft';soft.symlink_to(source)
   for output in [source,hard,soft]:
    with self.assertRaises(ValueError):B.reject_aliases([source],[output])
   self.assertEqual(source.read_text(),'immutable synthetic sentinel')

 def test_builder_rejects_occupied_or_symlink_directory_without_reading_source(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);source=root/'self-authored.txt';source.write_text('sentinel')
   occupied=root/'occupied';occupied.mkdir()
   link=root/'directory-link';link.symlink_to(occupied,target_is_directory=True)
   dangling=root/'dangling';dangling.symlink_to(root/'missing',target_is_directory=True)
   for output in (source,occupied,link,dangling):
    with patch.object(Path,'read_bytes',side_effect=RuntimeError('unexpected read')):
     with self.assertRaises(ValueError):B.build(source,output)
   self.assertEqual(source.read_text(),'sentinel')

 def test_runner_rejects_occupied_output_before_launch(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);sentinel=root/'observed.json';sentinel.write_text('keep')
   with patch.object(R.subprocess,'Popen') as launch:
    with self.assertRaises(ValueError):R.run(root,root/'not-a-tool')
    launch.assert_not_called()
   self.assertEqual(sentinel.read_text(),'keep')

 def test_wrong_synthetic_source_rejected_without_output(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);source=root/'self-authored.txt';source.write_text('not the required source')
   out=root/'new'
   with self.assertRaises(ValueError):B.build(source,out)
   self.assertFalse(out.exists());self.assertEqual(source.read_text(),'not the required source')

class SnapshotMutationControls(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=json.loads((RUN/'probe-manifest.json').read_text());cls.o=json.loads((RUN/'observed.json').read_text())
  cls.before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
 @classmethod
 def tearDownClass(cls):
  if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=cls.before:raise ValueError('source changed')
 def test_full_independent_audit(self):self.assertTrue(A.audit(SOURCE,RUN)['passed'])
 def test_worker_verifier_baseline(self):self.assertTrue(V.verify(SOURCE,RUN)['passed'])
 def test_each_of_3480_excluded_raw_bytes_rejects_single_bit_change(self):
  m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);before=bytearray.fromhex(o['points'][1]['rows_hex'])
  for i in range(len(before)):
   data=bytearray(before);data[i]^=1;o['points'][1]['rows_hex']=data.hex()
   with self.assertRaises(ValueError,msg='row offset '+str(i)):V.verify_data(m,o)
 def test_each_of_64_currency_state_bytes_rejects_single_bit_change(self):
  m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);before=bytearray.fromhex(o['points'][1]['state_hex'])
  for i in range(len(before)):
   data=bytearray(before);data[i]^=1;o['points'][1]['state_hex']=data.hex()
   with self.assertRaises(ValueError,msg='state offset '+str(i)):V.verify_data(m,o)
 def test_each_of_64_boundary_guard_bytes_rejects_single_bit_change(self):
  for field in ('raw_before_guard','raw_after_guard','state_before_guard','state_after_guard'):
   for i in range(16):
    m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);data=bytearray.fromhex(o['points'][1][field]);data[i]^=1;o['points'][1][field]=data.hex()
    with self.assertRaises(ValueError):V.verify_data(m,o)
 def test_all_108_saved_cpu_fields_reject_single_bit_change(self):
  for point in range(9):
   for field in ('s0','s1','s2','s3','s4','s5','s6','s7','s8','gp','sp','ra'):
    m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);o['points'][point]['registers'][field]^=1
    with self.assertRaises(ValueError):V.verify_data(m,o)
 def test_all_five_guard_words_at_all_checkpoints_reject_changes(self):
  for point in range(9):
   for field in ('stack_lower_guard','stack_upper_guard','vm_stack_previous_guard','vm_stack_guard','vm_stack_second_guard'):
    m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);o['points'][point][field]^=1
    with self.assertRaises(ValueError):V.verify_data(m,o)
 def test_missing_duplicate_reordered_checkpoints_rejected(self):
  alternatives=[[],self.m['checkpoints'][:-1],self.m['checkpoints'][::-1],self.m['checkpoints'][:8]+self.m['checkpoints'][:1]]
  for value in alternatives:
   m,o=copy.deepcopy(self.m),copy.deepcopy(self.o);m['checkpoints']=value
   with self.assertRaises(ValueError):V.verify_data(m,o)
 def test_manifest_range_adapter_binding_mutations_rejected_in_memory(self):
  # Mock file reads only. No source, binary or RAM dump is written by this test.
  original_read=Path.read_text
  for field in ['source_ranges','identity_ranges','adapters','bindings','candidate_cost','checkpoints']:
   m=copy.deepcopy(self.m);m[field]={} if field in ('bindings','candidate_cost') else []
   def altered(path,*args,**kwargs):
    return json.dumps(m) if path==RUN/'probe-manifest.json' else original_read(path,*args,**kwargs)
   with patch.object(Path,'read_text',altered):
    with self.assertRaises(ValueError):V.verify(SOURCE,RUN)

if __name__=='__main__':unittest.main()
