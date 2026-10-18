#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import importlib.util,unittest
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('title_builder',HERE/'build_o2.py');b=importlib.util.module_from_spec(spec);exec(compile((HERE/'build_o2.py').read_bytes(),str(HERE/'build_o2.py'),'exec'),b.__dict__)
class RecipeTests(unittest.TestCase):
 def test_card_exact_reverse_and_negative(self):
  original=(b.BASE/'SLPS_025.30_full_122.c').read_bytes();stripped,report=b.transform_shard(original)
  self.assertTrue(report['exact_reverse']);self.assertNotIn(b'srw_sfc_card_',stripped)
  self.assertEqual(original.count(b'(void)srw_sfc_rifle_'),stripped.count(b'(void)srw_sfc_rifle_'))
  for bad in (stripped,original+b'\n',original.replace(b'srw_sfc_card_after(cpu);',b'srw_sfc_card_before(cpu);',1)):
   with self.assertRaises(ValueError):b.transform_shard(bad)
 def test_main_order_and_negative(self):
  proposal=b.module(b.PUBLIC/'sfc-production-host/propose_build.py','test_main');original=(b.BASE/'main.cpp').read_bytes();derived=proposal.transform_main(original)
  self.assertLess(derived.index(b'savestate_set_title_blocked(0);'),derived.index(b'    srw_sfc_production_prepare_and_start();'))
  self.assertLess(derived.index(b'    srw_sfc_production_prepare_and_start();'),derived.index(b'\nsession_reboot:\n'))
  self.assertLess(derived.index(b'    srw_sfc_production_before_guest_reset();'),derived.index(b'    psx_cycles_reset_for_boot();'))
  self.assertEqual(derived.count(b'    srw_sfc_production_prepare_and_start();'),1);self.assertEqual(derived.count(b'    srw_sfc_production_before_guest_reset();'),1)
  self.assertEqual(derived.count(b'srw_sfc_rifle_reset();'),1);self.assertNotIn(b'srw_sfc_profile_test_bootstrap',derived)
  for bad in (derived,original.replace(b'session_reboot:',b'session_other:',1),original+b'extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;\n'):
   with self.assertRaises(ValueError):proposal.transform_main(bad)
 def test_native_flags_exclude_synthetic_branch(self):
  self.assertEqual(b.clean(['c++','-O0','-c','old.cpp','-o','old.o','-I'+str(b.PUBLIC/'sfc-profile-session-v2'),'-DFOO=1']),['c++','-DFOO=1'])
  with self.assertRaises(ValueError):b.clean(['c++','-DSRW_SFC_TITLE_PROBE_TEST'])
 def test_bridge_has_no_guest_observation_or_old_owner(self):
  text=(HERE/'runtime_bridge.cpp').read_text()
  for prohibited in ('cpu->','memory_get_ram','profile_neutral','profile_rifle_neutral','profile_saber_neutral','initialize_test_once','sfc_rng_wire','srw_sfc_card_before','srw_sfc_card_after'):
   self.assertNotIn(prohibited,text)
  self.assertEqual(text.count('h::Host host;'),1);self.assertEqual(text.count('host.start(hooks)'),1)
  self.assertLess(text.index('std::atexit(normal_exit)'),text.index('host.start(hooks)'))
if __name__=='__main__':unittest.main()
