# SPDX-License-Identifier: MIT
import importlib.util,os,tempfile,unittest,json,copy
from pathlib import Path
p=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('runner',p/'run_diagnostic.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class RunnerTests(unittest.TestCase):
 def test_lua_types(self):
  self.assertEqual(m.lua({1:True,'a':[2,'x']}),'{[1]=true,["a"]={2,"x"}}')
  with self.assertRaises(ValueError):m.lua(1.5)
 def test_gate_stays_on_optimized(self):
  with self.assertRaises(ValueError):m.require(False,'blocked')
 def test_no_unapproved_launch_default(self):
  text=(p/'run_diagnostic.py').read_text();self.assertIn("if not a.execute:",text);self.assertIn("--phase65-readback-commit",text)
 def test_private_output_only(self):
  text=(p/'run_diagnostic.py').read_text();self.assertIn("output.is_relative_to(private)",text);self.assertIn("not os.path.lexists(a.output)",text)
 def test_fixed_route_no_adjustment(self):
  text=(p/'run_diagnostic.py').read_text();self.assertIn("len(rows)==49",text);self.assertIn("==36900",text);self.assertIn("'actions':row['actions']",text)
 @unittest.skipUnless(os.environ.get('PHASE65_PRIVATE') and os.environ.get('PHASE65_REPO'),'authorized private input roots required')
 def test_source_config(self):
  private=Path(os.environ['PHASE65_PRIVATE']);repo=Path(os.environ['PHASE65_REPO']);cfg,g=m.build_config(private,repo)
  self.assertEqual(len(g['payload']),1652);self.assertEqual(len(cfg['selected_table_spans']),38)
  for pc in (0x8007B598,0x8007BC08,0x8009510C,0x80095758,0x800957A8):self.assertIn(pc,cfg['code_words'])
 def test_manifest_path_portability(self):
  manifest=json.loads((p/'media-validation.json').read_text());manifest['output_directory']='/different/authorized/private/root';m.validate_media_manifest(manifest)
 def test_manifest_failed_gate_rejected(self):
  manifest=json.loads((p/'media-validation.json').read_text());manifest['whole_bin_verification']['independent_edc_ecc_passed']=False
  with self.assertRaises(ValueError):m.validate_media_manifest(manifest)
 def test_glue_observation_only(self):
  text=(p/'glue.lua').read_text()
  for forbidden in ('writeU8','writeU16','writeU32','loadSaveState','GPR.n.v0=','getMemPtr'):
   self.assertNotIn(forbidden,text)
  self.assertLess(text.index('PCSX.pauseEmulator()'),text.index('PCSX.quit(71)'))
if __name__=='__main__':unittest.main()
