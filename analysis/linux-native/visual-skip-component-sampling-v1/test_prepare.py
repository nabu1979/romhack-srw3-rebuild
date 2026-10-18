#!/usr/bin/env python3
from pathlib import Path
import importlib.util,re,unittest
p=Path(__file__).with_name('prepare.py');spec=importlib.util.spec_from_file_location('prepare',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class PatchTests(unittest.TestCase):
 def raw(self):
  d={p:(m.ROOT/p).read_bytes() for p,_ in m.SOURCES.values()};d[m.HOST]=(m.ROOT/m.HOST).read_bytes();return d
 def test_real_pins_and_counts(self):
  outputs,stats=m.patch_sources(self.raw());self.assertEqual(len(outputs),6)
  for name,(path,pin) in m.SOURCES.items():
   old=(m.ROOT/path).read_text();new=outputs['runtime/src/'+name].decode();self.assertEqual(new.count('#include "srw_component_sampling.h"'),1)
   self.assertEqual(new.count('srw_component_sample_enter('),{'main.cpp':0,'memory.c':1,'gpu_sw_renderer.c':9,'dirty_ram_interp.c':1,'psx_cycles.c':1}[name])
   # New APIs receive fixed labels/local tickets only, never original operands.
   for x in re.findall(r'srw_component_sample_enter\(([^)]*)\)',new):self.assertRegex(x,r'^SRW_COMPONENT_(SW_DRAW|FALLBACK_ROUTE|MMIO_SYNC|STATIC_VALIDATION)$')
   self.assertNotIn('clock_gettime',new)
 def test_pin_failure(self):
  data=self.raw();first=next(iter(data));data[first]+=b'\n'
  with self.assertRaises(ValueError):m.patch_sources(data)
 def test_lexical_comments_early_returns(self):
  text='void x(void) { /* return; } */ const char* s="return; }"; if (1) return; }'
  result=m.instrument(text,'x','SRW_COMPONENT_SW_DRAW',True,1)
  self.assertIn('/* return; } */',result);self.assertIn('if (1) { if (srw_component_ticket)',result)
 def test_wrong_return_count_refuses(self):
  with self.assertRaises(ValueError):m.instrument('int x(void) { return 1; }','x','SRW_COMPONENT_SW_DRAW',False,2)
if __name__=='__main__':unittest.main()
