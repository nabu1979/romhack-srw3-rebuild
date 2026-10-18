"""Read-only checks over the actual isolated build plan and old fixed snapshot."""
from pathlib import Path
import hashlib,importlib.util,json,unittest,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('builder',HERE/'build_arm64.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class BuildContract(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.out=ROOT/'private/owned-visual-arm64-o2-v1';cls.p=json.loads((cls.out/'build-plan.json').read_text());cls.rows=json.loads((cls.out/'object-map.json').read_text())
 def test_exact_delta(self):
  self.assertEqual(len(self.p['changed']),13);self.assertEqual(len(self.p['added']),8);self.assertEqual(len(self.p['removed']),5)
  self.assertEqual(len(self.rows),460);self.assertEqual(sum(r['action']=='reuse' for r in self.rows),439)
  self.assertNotIn('runtime/src/psx_sdl_audio.cpp',self.p['changed'])
 def test_old_kernel_and_header(self):
  p=ROOT/'private/owned-visual-reproduction-v1';pins=json.loads((p/'public/owned-visual-integration-v1/dependency-pins.json').read_text())
  for n in ('sfc_resolution_kernel.cpp','sfc_resolution_kernel.hpp'):
   q=self.out/'source-snapshot/public/sfc-resolution-kernel'/n
   self.assertEqual(m.sha(q),pins['public/sfc-resolution-kernel/'+n])
 def test_safe_macro_and_library_reuse(self):
  base=json.loads((ROOT/'private/lethal-native-arm64-v3-o2/build-plan.json').read_text());tail=lambda c:c[c.index('-o')+2:]
  self.assertEqual(tail(self.p['link_command']),tail(base['link_command']))
  main=next(c for c in self.p['compile_commands'] if c[c.index('-c')+1].endswith('/main.cpp'))
  self.assertIn('-DPSX_ENABLE_OPENGL=0',main);self.assertIn('-O2',main)
  for c in self.p['compile_commands']:self.assertTrue(c[1].startswith('-I'+str(self.out/'source-snapshot')))
 def test_joint_wait_and_hook_inputs(self):
  keys={r['key'] for r in self.rows}
  for n in ['runtime/src/interrupts.c','runtime/src/wait_runtime.cpp','SLPS_025.30_full_172.c','public/sfc-owned-trial/runtime_bridge.cpp','srw_visual_runtime_bridge.cpp']:self.assertIn(n,keys)
  self.assertFalse(any('owned-lethal' in n or 'lethal-contract' in n for n in keys))
 def test_actual_object_and_input_preservation(self):
  for r in self.rows:self.assertEqual(m.sha(r['object']),r['object_sha256'])
  for g in ['original_object_hashes','original_dependency_hashes','copied_input_hashes','protected_hashes']:
   for n,h in self.p[g].items():self.assertEqual(m.sha(n),h,n)
 def test_strip_preserves_ABI_arguments(self):
  args=['cc','--sysroot=target','-DFIXED=1','-Iold','-ffp-contract=off','-O0','-g','-MD','-MF','old.d','-c','old.c','-o','old.o']
  self.assertEqual(m.clean(args),['cc','--sysroot=target','-DFIXED=1','-Iold','-ffp-contract=off'])
if __name__=='__main__':unittest.main()
