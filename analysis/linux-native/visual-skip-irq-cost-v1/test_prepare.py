from pathlib import Path
import importlib.util,tempfile,unittest
H=Path(__file__).resolve().parent;R=H.parent.parent
s=importlib.util.spec_from_file_location('cost_prepare',H/'prepare_cost.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
S=R/'private/psxrecomp-bullseye';B=R/'private/project/disc/SLPS_025.30';G=R/'private/project/generated'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(c):c.old=p.base.prepare(S,B,G);c.new=p.prepare(S,B,G)
 def test_only_expected_changes(self):
  self.assertEqual({n for n in self.old if self.new[n]!=self.old[n]},{'runtime/src/main.cpp','runtime/src/srw_visual_skip_runtime_host.inc','runtime/runtime.cmake'})
  self.assertEqual(set(self.new)-set(self.old),{'runtime/include/irq_cost_core.h','runtime/include/visual_irq_cost.h','runtime/src/visual_irq_cost.cpp'})
 def test_exact_restoration_and_boundaries(self):
  n='runtime/src/main.cpp';self.assertEqual(self.new[n].split(b'\n',1)[1],self.old[n])
  n='runtime/src/srw_visual_skip_runtime_host.inc';text=self.new[n].decode()
  self.assertLess(text.index('if (!value) srw_visual_irq_cost_boundary(0)'),text.index('srw_visual_wait_boundary(value ? 1 : 0)'))
  self.assertLess(text.index('s_srw_visual_audio_quiet.store'),text.index('if (value) srw_visual_irq_cost_boundary(1)'))
  for insert in ('    if (transition != SrwVisualTransition::begin)\n        srw_visual_irq_cost_finish(transition == SrwVisualTransition::normal_end ? 1 : 0);\n','        if (!value) srw_visual_irq_cost_boundary(0);\n','        if (value) srw_visual_irq_cost_boundary(1);\n'):self.assertEqual(text.count(insert),1);text=text.replace(insert,'')
  self.assertEqual(text.encode(),self.old[n])
 def test_no_new_guest_api_or_old_probe(self):
  text=(H/'visual_irq_cost.cpp').read_text()+(H/'irq_cost_core.h').read_text()
  for word in ('CPUState','psx_read','psx_write','debug_guest','psx_dispatch','post_load_probe','g_plp','memory_get_ram'):self.assertNotIn(word,text)
  self.assertEqual(text.count('clock_gettime('),1)
 def test_reject_bad_authored_pin(self):
  old=p.AUTHOR_PINS.copy()
  try:
   p.AUTHOR_PINS['irq_cost_core.h']='0'*64
   with self.assertRaises(Exception):p.prepare(S,B,G)
  finally:p.AUTHOR_PINS=old
 def test_refuse_existing_output(self):
  with tempfile.TemporaryDirectory(dir=R/'private') as d:
   with self.assertRaises(Exception):p.materialize(S,B,G,Path(d),R/'private',True)
if __name__=='__main__':unittest.main()
