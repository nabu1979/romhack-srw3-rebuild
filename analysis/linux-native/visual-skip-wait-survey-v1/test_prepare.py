import importlib.util,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('survey',HERE/'prepare_survey.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
class Test(unittest.TestCase):
 def setUp(self):
  self.inputs={n:(ROOT/'private/psxrecomp-visual-wait-v3'/n).read_bytes() for n in p.PINS if not n.endswith('_174.c')}
  self.inputs['generated/SLPS_025.30_full_174.c']=(ROOT/'private/project/generated/SLPS_025.30_full_174.c').read_bytes()
 def test_original_restoration(self):
  out=p.prepare(self.inputs)
  for n,b in self.inputs.items():self.assertEqual(p.strip(out[n]),b)
 def test_only_constant_categories(self):
  out=p.prepare(self.inputs);s=b'\n'.join(out[n] for n in out if n.startswith('generated/')).decode()
  expected={'ENTRY':1,'NEGATIVE':1,'FLAG_CALL':3,'LCF_RETRY':1,'TIMER_RETRY':2}
  for k,v in expected.items():self.assertEqual(s.count('srw_visual_wait_survey_count(SRW_WAIT_SURVEY_'+k+');'),v)
  added='\n'.join(x for x in s.splitlines() if p.TAG in x)
  self.assertNotIn('cpu',added);self.assertNotIn('0x',added);self.assertNotIn('clock',added)
 def test_hash_fail_closed(self):
  for n in self.inputs:
   changed=dict(self.inputs);changed[n]+=b'\n'
   with self.assertRaises(ValueError):p.prepare(changed)
 def test_anchor_fail_closed(self):
  with self.assertRaises(ValueError):p.once('x x','x','y')
 def test_no_new_reads_or_clocks(self):
  s=(HERE/'visual_wait_survey.cpp').read_text()
  for forbidden in ('CPUState','read_word','psx_read','gpr','clock_gettime','chrono','phase_hot','debug_server'):
   self.assertNotIn(forbidden,s)
  self.assertEqual(s.count('std::fprintf'),1)
if __name__=='__main__':unittest.main()
