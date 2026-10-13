# SPDX-License-Identifier: MIT
import copy,unittest,tempfile,subprocess,sys
from pathlib import Path
import summarize as s
class SummaryTests(unittest.TestCase):
 def setUp(self):
  self.run={'returncode':0,'timed_out':False,'cold_boot':False,'snapshot_loaded':True,'card_sha256':s.CARDS.copy(),'protected_inputs_unchanged':True,'continuity_inputs_unchanged':True,'source_code_unchanged':True}
  self.p={'frames':300,'source':{'snapshot':{'sha256':s.SOURCE_SNAPSHOT},**{'card'+n:{'sha256':v}for n,v in s.CARDS.items()}},'actions':copy.deepcopy(s.ACTIONS),'cold_boot':False}
  self.i={'fixed':copy.deepcopy(s.FIXED),'code_mismatch_count':0};self.f={**copy.deepcopy(self.i),'counts':{'damage_entries':15,'prediction_entries':15,'actual_entries':0,'commit_entries':0}}
  self.e=[{'kind':'controller',**x}for x in s.ACTIONS]
  self.x={'initial_ram_fixed':copy.deepcopy(s.FIXED),'final_ram_fixed':copy.deepcopy(s.FIXED),'initial_function_sha256':s.FUNCTION_SHA,'final_function_sha256':s.FUNCTION_SHA,'input_snapshot_sha256':s.SOURCE_SNAPSHOT,'card_sha256':s.CARDS.copy(),'visual_review_confirmed':True}
 def result(self):return s.evaluate(self.run,self.p,self.i,self.f,self.e,self.x)
 def test_safe_blocked_not_save_success(self):
  r=self.result();self.assertTrue(r['finite_observation_valid'])
  for k in ['postbattle_game_save_completed','cold_gamecard_load_executed','postload_resource_check_executed','postload_map_cursor_check_executed']:self.assertFalse(r[k])
 def test_actual_fails(self):self.f['counts']['actual_entries']=1;self.assertFalse(self.result()['finite_observation_valid'])
 def test_commit_fails(self):self.f['counts']['commit_entries']=1;self.assertFalse(self.result()['finite_observation_valid'])
 def test_cards_changed_fails(self):self.x['card_sha256']['1']='x';self.assertFalse(self.result()['finite_observation_valid'])
 def test_wrong_original_fails(self):self.run['protected_inputs_unchanged']=False;self.assertFalse(self.result()['finite_observation_valid'])
 def test_wrong_rows_fails(self):self.f['fixed']['7']['raw_index']=10;self.assertFalse(self.result()['finite_observation_valid'])
 def test_code_mutation_fails(self):self.x['final_function_sha256']='x';self.assertFalse(self.result()['finite_observation_valid'])
 def test_injected_success_input_fails(self):self.e.append({'kind':'controller','frame':100,'button':'CIRCLE','down':True});self.assertFalse(self.result()['finite_observation_valid'])
 def test_actual_save_invalidates_this_blocked_summary(self):self.e.append({'kind':'save_pack'});self.assertFalse(self.result()['finite_observation_valid'])
 def test_fake_cold_load_fails(self):self.p['cold_boot']=True;self.assertFalse(self.result()['finite_observation_valid'])
 def test_missing_visual_review_fails(self):self.x['visual_review_confirmed']=False;self.assertFalse(self.result()['finite_observation_valid'])
 def test_existing_output_refused_before_read(self):
  with tempfile.TemporaryDirectory()as d:
   output=Path(d)/'existing';output.write_text('sentinel')
   r=subprocess.run([sys.executable,str(Path(s.__file__)),'--run',str(Path(d)/'missing'),'--output',str(output)],capture_output=True,text=True)
   self.assertNotEqual(r.returncode,0);self.assertIn('Fresh aggregate output required',r.stderr);self.assertEqual(output.read_text(),'sentinel')
 def test_runtime_output_refused(self):
  with tempfile.TemporaryDirectory()as d:
   r=subprocess.run([sys.executable,str(Path(s.__file__)),'--run',d,'--output',str(Path(d)/'new')],capture_output=True,text=True)
   self.assertNotEqual(r.returncode,0);self.assertIn('must not be inside runtime evidence',r.stderr)
if __name__=='__main__':unittest.main()
