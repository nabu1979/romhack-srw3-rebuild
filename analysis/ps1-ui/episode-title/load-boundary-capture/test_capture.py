# SPDX-License-Identifier: MIT
import unittest
from capture_contract import inspect,word,lua,need
from analyze_capture import category,analyze_events
class ContractTests(unittest.TestCase):
 def test_original_native_recorded_spans(self):
  p=inspect();self.assertEqual(len(p['spans']),15);self.assertEqual(len(p['gates']),53);self.assertFalse(p['runtime_executed'])
 def test_states_are_distinct(self):
  p=inspect();self.assertTrue(set(p['sync_states']).isdisjoint(p['async_states']))
 def test_header_payload_calls_are_distinct(self):
  p=inspect();self.assertNotEqual(p['header_read_ra'],p['payload_read_ra'])
 def test_lua_numeric_keys(self):self.assertEqual(lua({4:'x'}),'{[4]="x"}')
 def test_need_survives_optimization(self):
  with self.assertRaises(ValueError):need(False,'negative')
 def test_incomplete_trace_rejected(self):
  with self.assertRaises(ValueError):analyze_events([{'kind':'observer_error'}])
 def synthetic(self):
  e=[]
  def row(kind,cycle,**kw):
   e.append(dict(seq=len(e)+1,kind=kind,cycles=cycle,frame=cycle//10,host_monotonic_ns=cycle*100,sp=0x801ffff0,**kw))
  row('window_start',0,fetch=1)
  row('enter',2,id=1,name='effect_init',parent=0,entry_sp=0x801ffff0)
  row('enter',10,id=2,name='decode',parent=1,entry_sp=0x801ffff0,a0=100,a1=200,return_pc=44)
  row('return',30,id=2,input_bytes=8,output_bytes=16)
  row('return',40,id=1)
  row('load_window_complete',50,fetch=2)
  row('complete',50,success=True,open_calls=0,ram_writes=0,observer_callback_ns=100,observer_callback_count=4)
  return e
 def test_nested_partition_conserves_duration(self):
  d=analyze_events(self.synthetic());self.assertEqual(sum(d['exclusive_instrumented_stack_partition_guest_cycles'].values()),50)
  self.assertEqual(d['decoded_output_bytes'],16)
  self.assertEqual(d['exclusive_instrumented_stack_partition_guest_cycles']['decoder_inclusive_unobserved_interrupts'],20)
 def test_bad_nesting_rejected(self):
  e=self.synthetic();e[3]['id']=1
  with self.assertRaises(ValueError):analyze_events(e)
 def test_negative_clock_rejected(self):
  e=self.synthetic();e[3]['cycles']=1
  with self.assertRaises(ValueError):analyze_events(e)
 def test_category_distinctions(self):
  self.assertNotEqual(category('decode'),category('cd_wait'));self.assertNotEqual(category('gpu_draw_sync'),category('gpu_load_image'))
if __name__=='__main__':unittest.main()
