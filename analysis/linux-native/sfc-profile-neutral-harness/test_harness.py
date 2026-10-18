#!/usr/bin/env python3
import importlib.util,unittest
from pathlib import Path
p=Path(__file__).with_name('run_trial.py');s=importlib.util.spec_from_file_location('harness',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_modes_environment(self):
  for profile in m.PROFILES:
   env=m.environment(profile,{'SRW_SFC_GUNDAM_RIFLE_TRIAL':'old','SRW_SFC_GM_SABER_TRIAL':'old','SRW_SFC_OWNED_TRIAL':'old','SRW_SFC_OWNED_LETHAL_TRIAL':'old','PSX_SRW_VISUAL_X':'old','KEEP':'yes'})
   self.assertEqual(env['SRW_SFC_PROFILE'],profile);self.assertEqual(env['KEEP'],'yes');self.assertEqual(env['SRW_SFC_CARD_BRIDGE'],'ordinary_sys_v1')
   for name in ('SRW_SFC_GUNDAM_RIFLE_TRIAL','SRW_SFC_GM_SABER_TRIAL','SRW_SFC_OWNED_TRIAL','SRW_SFC_OWNED_LETHAL_TRIAL','PSX_SRW_VISUAL_X'):self.assertNotIn(name,env)
  with self.assertRaises(ValueError):m.environment('unknown',{})
 def test_control_allowlist(self):
  for value in ({'cmd':'press','buttons':57343,'frames':1},{'cmd':'wait','seconds':.5},{'cmd':'shot','name':'selected.png'},{'cmd':'await_cleanup'},{'cmd':'finish'}):self.assertEqual(m.action(value),value)
  for value in ({'cmd':'savestate','op':'load'},{'cmd':'read','address':0},{'cmd':'reboot'},{'cmd':'press','buttons':True,'frames':1},{'cmd':'press','buttons':1,'frames':11},{'cmd':'wait','seconds':float('nan')},{'cmd':'shot','name':'../old.png'},{'cmd':'shot','name':'old.json'},{'cmd':'finish','extra':1}):
   with self.assertRaises(ValueError):m.action(value)
 def test_lifecycle_exact(self):
  text='\n'.join(['SRW_SFC_SESSION outcome=boot boot=1 publication=0 completed=0','SRW_SFC_PROFILE outcome=admitted admitted=1 cleanup_completed=0','SRW_SFC_SESSION outcome=publication boot=1 publication=1 completed=0','SRW_SFC_PROFILE outcome=cleanup-completed admitted=1 cleanup_completed=1','SRW_SFC_SESSION outcome=completed boot=1 publication=1 completed=1'])
  self.assertTrue(m.lifecycle(text)['one_complete']);self.assertFalse(m.lifecycle('')['one_complete'])
  self.assertFalse(m.lifecycle(text+'\n'+text.splitlines()[0])['one_complete'])
  self.assertFalse(m.lifecycle(text+'\nSRW_SFC_CARD rejected reason=test')['one_complete'])
  self.assertFalse(m.lifecycle(text.replace('publication=1 completed=1','publication=2 completed=1'))['one_complete'])
  legacy=text.replace('SRW_SFC_PROFILE','SRW_SFC_RIFLE');self.assertFalse(m.lifecycle(legacy)['one_complete'])
  self.assertEqual(m.lifecycle(text+'\nSRW_SFC_CARD outcome=load_completed boot=1 publication=1 completed=1 save=1 load=1 cancel=0 ring_unchanged=1')['card_counts']['load_completed'],1)
 def test_card_assertions(self):
  line='SRW_SFC_CARD outcome=save_completed boot=1 publication=1 completed=1 save=1 load=0 cancel=0 ring_unchanged=1'
  self.assertTrue(m.lifecycle(line)['card_assertions_valid'])
  for broken in (line.replace('ring_unchanged=1','ring_unchanged=0'),line.replace('boot=1','boot=2'),line.replace('publication=1','publication=2'),line.replace('save_completed','unknown'),line+' extra=1'):
   self.assertFalse(m.lifecycle(broken)['card_assertions_valid'])
 def test_fixed_initial_inputs(self):
  self.assertEqual(m.PROFILES['rifle_fixture_v3']['slot'],10);self.assertEqual(m.PROFILES['gm_saber_initial_nonlethal_v1']['slot'],7)
  self.assertTrue(m.PROFILES['rifle_fixture_v3']['automatic_circle']);self.assertFalse(m.PROFILES['gm_saber_initial_nonlethal_v1']['automatic_circle'])
  for item in m.PROFILES.values():self.assertNotEqual(item['state_sha'],item['wire_sha']);self.assertEqual(len(item['state_sha']),64)
if __name__=='__main__':unittest.main()
