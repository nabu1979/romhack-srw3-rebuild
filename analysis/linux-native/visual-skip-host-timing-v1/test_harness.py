import importlib.util,pathlib,unittest
P=pathlib.Path(__file__).with_name('run_trial.py')
s=importlib.util.spec_from_file_location('harness',P);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_parser(self):
  fields=['S']+['0']*10+['123','456']+['0']*20
  self.assertEqual(m.parse_cpu_ticks('99 (name (with) spaces) '+' '.join(fields)),579)
  for bad in ('','99 xyz','99 (x) S 0','99 (x) '+' '.join(fields[:11]+['-1','2'])):
   with self.assertRaises(ValueError):m.parse_cpu_ticks(bad)
 def test_endpoints(self):
  a=dict(monotonic_before_ns=10**9,monotonic_after_ns=10**9+100,process_cpu_ticks=100,clock_ticks_per_second=100)
  b=dict(a,monotonic_before_ns=3*10**9,monotonic_after_ns=3*10**9+100,process_cpu_ticks=300)
  self.assertEqual(m.measure(a,b)['cpu_seconds'],2)
  for bad in [dict(b,process_cpu_ticks=99),dict(b,clock_ticks_per_second=50),dict(b,monotonic_before_ns=0)]:
   with self.assertRaises(ValueError):m.measure(a,bad)
 def test_original_restore(self):
  text,edits=m.prepared_source()
  for old,new in reversed(edits):
   self.assertEqual(text.count(new),1);text=text.replace(new,old)
  self.assertEqual(text,m.OLD.read_text())
  self.assertEqual(len(edits),2)
if __name__=='__main__':unittest.main()
