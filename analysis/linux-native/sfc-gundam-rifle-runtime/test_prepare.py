#!/usr/bin/env python3
"""Read-only original-source splice tests, not game execution."""
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('rifle_prepare',HERE/'prepare_runtime.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
ROOT=HERE.parent.parent
class SourceTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.args=(ROOT/'private/project/disc/SLPS_025.30',ROOT/'private/project/generated',ROOT/'psxrecomp/runtime/src')
  cls.report,cls.proposed=p.verify(*cls.args)
 def test_profile(self):
  self.assertEqual(self.report['profile'],p.PROFILE);self.assertFalse(self.report['game_execution']);self.assertFalse(self.report['runtime_connection_ready']);self.assertEqual(len(self.report['game_hooks']),13)
 def test_restore_order(self):
  b=self.proposed['boot_state'];s=self.proposed['savestate']
  a=b.index('int boot_state_load_buffer(');self.assertLess(b.index('srw_sfc_rifle_restore_buffer_begin();',a),b.index('if (!boot_state_check_buffer(',a));self.assertGreater(b.index('srw_sfc_rifle_restore_buffer_applied(file, file_len, cpu);'),b.index('overlay_watch_invalidate_after_ram_restore();',a))
  self.assertLess(s.index('srw_sfc_rifle_restore_request();'),s.index('loaded = boot_state_load_buffer('));self.assertLess(s.index('srw_sfc_rifle_restore_abort();'),s.index('if (loaded) {\n            t_after_boot'))
  self.assertGreater(s.index('srw_sfc_rifle_restore_commit(cpu);'),s.index('psx_frontend_on_savestate_notify(1, slot, 1);'));self.assertLess(s.index('srw_sfc_rifle_restore_commit(cpu);'),s.index('psx_scheduler_resume_at(cpu->pc);'))
 def test_return_materialization(self):
  for shard,ret,hook in (('shard123','8006B7D0','original_decision'),('shard136','80094C68','producer_finish')):
   s=self.proposed[shard];call=s.index('    (void)srw_sfc_rifle_'+hook+'(cpu, _jt_'+ret+');');delay=s.rindex('/* delay slot (always executes) */',0,call);flush=s.rindex('psx_cyc_bb_defer_flush();',0,call)
   self.assertLess(delay,flush);self.assertLess(flush,call);self.assertEqual(s[call:].splitlines()[1],'    psx_check_interrupts_at(cpu, _jt_'+ret+');')
 def test_authored_additions_only(self):
  for name,text in self.proposed.items():
   path=(self.args[1]/('SLPS_025.30_full_'+name[5:]+'.c')) if name.startswith('shard') else self.args[2]/(name+'.c');original=path.read_text();self.assertEqual(p.v1.stores(original),p.v1.stores(text))
   self.assertNotIn('srw_sfc_lethal_',text);self.assertNotIn('srw_sfc_owned_',text)
 def test_unknown_and_duplicate_seams_reject(self):
  with self.assertRaises(ValueError):p.add_checked('anchor\nanchor\n',(('anchor\n','added\n',True),))
  with self.assertRaises(ValueError):p.add_checked('text\n',(('absent\n','added\n',True),))
  with self.assertRaises(ValueError):p.rename('srw_sfc_unknown_x','',())
  b=(self.args[2]/'boot_state.c').read_text();s=(self.args[2]/'savestate.c').read_text()
  with self.assertRaises(ValueError):p.patch_restores(b.replace('CPUState* cpu) {\n','CPUState* cpu) {/*different*/\n'),s)
 def test_component_pins(self):self.assertEqual(len(p.verify_components()),64)
if __name__=='__main__':unittest.main()
