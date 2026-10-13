# SPDX-License-Identifier: MIT
import copy,importlib.util,json,os,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('continuous',HERE/'run_continuous.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
class RunnerTests(unittest.TestCase):
 def setUp(self):self.plan=json.loads((m.PRIVATE/'resource-replay-plan.json').read_text())
 def test_gate_survives_optimized(self):
  with self.assertRaises(ValueError):m.need(False,'closed')
 def test_lua_types(self):
  self.assertEqual(m.lua({1:True,'a':[2,'x']}),'{[1]=true,["a"]={2,"x"}}')
  with self.assertRaises(ValueError):m.lua(1.5)
 def test_fixed_plan(self):
  rows,actions=m.flatten_plan(self.plan,Path('/reference'));self.assertEqual((len(rows),len(actions),rows[-1]['end_frame']),(49,224,36900));self.assertEqual(rows[40]['end_frame'],34500)
  self.assertEqual(actions[0]['frame'],3900);self.assertEqual(actions[-1]['frame'],34532)
  self.assertEqual(sum('reference_pixels'in r for r in rows),42)
 def test_action_order_exact(self):
  rows,actions=m.flatten_plan(self.plan,Path('/reference'));offset=0;got=[]
  for row in self.plan['phase']+self.plan['battle']:
   got += [(offset+a['frame'],a['button'],a['down'])for a in row['actions']];offset+=row['frames']
  self.assertEqual([(a['frame'],a['button'],a['down'])for a in actions],got)
 def test_held_boundary_rejected(self):
  self.plan['phase'][0]['actions'].pop()
  with self.assertRaisesRegex(ValueError,'boundary'):m.flatten_plan(self.plan,Path('/reference'))
 def test_illegal_release_rejected(self):
  self.plan['phase'][0]['actions'][0]['down']=False
  with self.assertRaisesRegex(ValueError,'not held'):m.flatten_plan(self.plan,Path('/reference'))
 def test_changed_frames_rejected(self):
  self.plan['battle'][-1]['frames']+=1
  with self.assertRaisesRegex(ValueError,'totals'):m.flatten_plan(self.plan,Path('/reference'))
 def test_changed_action_order_rejected(self):
  self.plan['phase'][0]['actions'][1]['frame']=1
  with self.assertRaisesRegex(ValueError,'ordering'):m.flatten_plan(self.plan,Path('/reference'))
 def test_changed_button_rejected(self):
  self.plan['phase'][0]['actions'][0]['button']='TRIANGLE'
  with self.assertRaisesRegex(ValueError,'button'):m.flatten_plan(self.plan,Path('/reference'))
 def test_changed_down_type_rejected(self):
  self.plan['phase'][0]['actions'][0]['down']=1
  with self.assertRaisesRegex(ValueError,'type'):m.flatten_plan(self.plan,Path('/reference'))
 def test_source_config(self):
  cfg,g=m.build_config();self.assertEqual(cfg['labels'],m.LABELS);self.assertEqual(g['layout_digest'],m.LAYOUT);self.assertEqual(len(cfg['selected_table_spans']),38)
  self.assertEqual(len(cfg['source_stat_bytes']),40)
  for pc in (0x8007B598,0x8007BC08,0x8015D974,0x8015DCB0,0x80064578,0x800957A8):self.assertIn(pc,cfg['code_words'])
 def test_default_no_execute(self):
  s=(HERE/'run_continuous.py').read_text();self.assertIn('if not a.execute:',s);self.assertIn('verify_authorization(authorization,freeze,output)',s)
  self.assertNotIn("'-run'",s);self.assertEqual(s.count('subprocess.Popen('),1)
 def test_no_guest_mutation_or_state_load(self):
  for name in ['native_observer.lua','resource_observer.lua']:
   s=(HERE/name).read_text()
   for forbidden in ('writeU8','writeU16','writeU32','loadSaveState(','GPR.n.v0=','getMemPtr','PCSX.quit('):self.assertNotIn(forbidden,s)
  s=(HERE/'continuous_glue.lua').read_text();self.assertNotIn('loadSaveState(',s);self.assertEqual(s.count('real.resumeEmulator()'),1);self.assertEqual(s.count('createSaveState()'),1)
 def test_pause_after_owner_map(self):
  s=(HERE/'continuous_glue.lua').read_text();part=s[s.index(' local function finish()'):s.index(' local ok,why=pcall(function()',s.index(' local function finish()'))]
  self.assertLess(part.index("checkpoint('map'"),part.index('real.pauseEmulator()'))
 def test_frozen_launch(self):
  self.assertIn("freeze['protected_sha256'][str(output/'launch.json')]=sha(output/'launch.json')",(HERE/'run_continuous.py').read_text())
 def test_original_source_freeze(self):
  for p,sha in json.loads((HERE/'source-freeze.json').read_text()).items():self.assertEqual(m.sha(m.ROOT/p),sha)
 def test_missing_parent_gate(self):
  with self.assertRaisesRegex(ValueError,'Parent gate'):m.verify_authorization(None,{},HERE)
 def test_gate_evidence_and_freeze(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   p=Path(t);m.dump(p/'freeze.json',{'sample':1});(p/'report').write_text('host only')
   freeze={'media_manifest_sha256':'media'}
   a={'schema':'phase76-parent-native-authorization-v1','freeze_sha256':m.sha(p/'freeze.json'),'media_manifest_sha256':'media'}
   for k in ['authorized_by_parent','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only']:a[k]=True
   for k in ['owner_host_report','owner_fixture_report','runner_host_report']:a[k]={'path':str(p/'report'),'sha256':m.sha(p/'report')}
   m.dump(p/'auth.json',a);self.assertEqual(m.verify_authorization(p/'auth.json',freeze,p),a)
   a['owner_fixture_gate_pass']=False;(p/'auth.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'owner_fixture'):m.verify_authorization(p/'auth.json',freeze,p)
   a['owner_fixture_gate_pass']=True;(p/'auth.json').write_text(json.dumps(a));(p/'report').write_text('changed')
   with self.assertRaisesRegex(ValueError,'evidence changed'):m.verify_authorization(p/'auth.json',freeze,p)
 def test_wrong_freeze_gate(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   p=Path(t);m.dump(p/'freeze.json',{'sample':1})
   a={'schema':'phase76-parent-native-authorization-v1','freeze_sha256':'wrong'}
   for k in ['authorized_by_parent','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only']:a[k]=True
   m.dump(p/'auth.json',a)
   with self.assertRaisesRegex(ValueError,'exact prepared freeze'):m.verify_authorization(p/'auth.json',{},p)
if __name__=='__main__':unittest.main(verbosity=2)
