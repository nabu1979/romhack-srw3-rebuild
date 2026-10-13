# SPDX-License-Identifier: MIT
import copy,importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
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
  self.assertEqual(sum('reference_pixels'in r for r in rows),49)
  self.assertEqual([r['index'] for r in rows if 'reference_state_dir'in r],list(range(1,50)))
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
   freeze={'media_manifest_sha256':'media','owner_module_sha256':'owner'}
   a={'schema':'phase82-parent-native-authorization-v1','freeze_sha256':m.sha(p/'freeze.json'),'media_manifest_sha256':'media','owner_module_sha256':'owner','getter_binary_sha256':m.PINS['app']}
   for k in ['authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase81_save_readback_pass']:a[k]=True
   for k in ['owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase81_save_readback_report']:a[k]={'path':str(p/'report'),'sha256':m.sha(p/'report')}
   m.dump(p/'auth.json',a);self.assertEqual(m.verify_authorization(p/'auth.json',freeze,p),a)
   a['owner_fixture_gate_pass']=False;(p/'auth.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'owner_fixture'):m.verify_authorization(p/'auth.json',freeze,p)
   a['owner_fixture_gate_pass']=True;(p/'auth.json').write_text(json.dumps(a));(p/'report').write_text('changed')
   with self.assertRaisesRegex(ValueError,'evidence changed'):m.verify_authorization(p/'auth.json',freeze,p)
 def test_wrong_freeze_gate(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   p=Path(t);m.dump(p/'freeze.json',{'sample':1})
   a={'schema':'phase82-parent-native-authorization-v1','freeze_sha256':'wrong'}
   for k in ['authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase81_save_readback_pass']:a[k]=True
   m.dump(p/'auth.json',a)
   with self.assertRaisesRegex(ValueError,'exact prepared freeze'):m.verify_authorization(p/'auth.json',{},p)
 def test_getter_binary_source_root_and_dependency_pins(self):
  self.assertEqual(m.APP,m.PRIVATE/'phase77-redux-fifo-build/getter-source/pcsx-redux')
  self.assertEqual(m.sha(m.APP),m.PINS['app'])
  closure=json.loads((m.BUILD/'elf-getter-closure.json').read_text())
  self.assertEqual(closure['binary'],str(m.APP));self.assertEqual(closure['ld_library_path'],str(m.LIBRARY_DIR))
  self.assertEqual(closure['status'],'pass');self.assertEqual(closure['missing'],[])
  for path,row in closure['libraries'].items():self.assertEqual(m.sha(path),row['sha256'])
 def test_same_media_and_observers(self):
  self.assertEqual(m.sha(m.MEDIA/'build-manifest-final.json'),m.MEDIA_SHA256)
  candidate=m.validate_media(json.loads((m.MEDIA/'build-manifest-final.json').read_text()))
  for k,want in m.CANDIDATE_SHA256.items():self.assertEqual(m.sha(candidate[k]),want)
  for name in ['native_observer.lua','resource_observer.lua']:
   self.assertEqual((HERE/name).read_bytes(),(m.PRIVATE/'phase76-continuous-battle'/name).read_bytes())
 def test_previous_phase76_evidence_preserved(self):
  for path,want in json.loads((HERE/'phase76-protected-before.json').read_text()).items():self.assertEqual(m.sha(m.ROOT/path),want)
  prior=json.loads((m.PRIVATE/'phase76-continuous-battle/prepared-02/result.json').read_text())
  self.assertEqual(prior['native_attempts'],1);self.assertEqual(prior['failure'],'observer_stop')
 def test_terminal_capture_readonly_and_order(self):
  s=(HERE/'continuous_glue.lua').read_text();p=s[s.index(' local function capture_stopped'):s.index(' local function safe')]
  for forbidden in ['resumeEmulator','createSaveState','writeU8','writeU16','writeU32','loadSaveState','getMemPtr','getReadFifoSize']:
   self.assertNotIn(forbidden,p)
  self.assertIn('readAtToSlice(2097152,0x80000000)',p)
  self.assertIn('regs.GPR.r[i]',p);self.assertIn('regs.CP0.r[i]',p)
  self.assertIn('0x1F8010A0',p);self.assertIn('0x1F8010A4',p);self.assertIn('0x1F8010A8',p)
  stop=p[p.index(' local function stop'):]
  self.assertLess(stop.index('pcall(real.pauseEmulator)'),stop.index('pcall(capture_stopped'))
  self.assertLess(stop.index('pcall(capture_stopped'),stop.index("write('stop.json.pending'"))
  self.assertLess(stop.index('os.rename('),stop.index('pcall(real.quit,71)'))
 def test_logger_preserves_access_direction(self):
  s=(HERE/'continuous_glue.lua').read_text()
  self.assertIn('local d=copy(data or {});if d.kind~=nil then d.access_kind=d.kind end;d.kind=kind;',s)
 def test_failed_attempt_marker_prevents_second_process(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   out=Path(t);auth=out/'auth.json';auth.write_text('{}')
   with patch.object(m,'verify_authorization',return_value={}),patch.object(m.subprocess,'Popen',side_effect=OSError('mock host-only spawn failure'))as spawn:
    with self.assertRaisesRegex(ValueError,'Native diagnostic not accepted'):
     m.execute(out,{'protected_sha256':{}},[str(m.APP)],auth)
    self.assertEqual(spawn.call_count,1)
    self.assertTrue((out/'launch-started.json').is_file())
    self.assertEqual(json.loads((out/'result.json').read_text())['native_attempts'],1)
    with self.assertRaisesRegex(ValueError,'already attempted'):
     m.execute(out,{'protected_sha256':{}},[str(m.APP)],auth)
    self.assertEqual(spawn.call_count,1)
 def test_changed_getter_and_owner_gate_rejected(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   out=Path(t);m.dump(out/'freeze.json',{});(out/'report').write_text('host mock')
   freeze={'media_manifest_sha256':'media','owner_module_sha256':'owner'}
   a={'schema':'phase82-parent-native-authorization-v1','freeze_sha256':m.sha(out/'freeze.json'),'media_manifest_sha256':'media','owner_module_sha256':'owner','getter_binary_sha256':'wrong'}
   for k in ['authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase81_save_readback_pass']:a[k]=True
   for k in ['owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase81_save_readback_report']:a[k]={'path':str(out/'report'),'sha256':m.sha(out/'report')}
   (out/'auth.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'exact getter'):m.verify_authorization(out/'auth.json',freeze,out)
   a['getter_binary_sha256']=m.PINS['app'];a['owner_module_sha256']='wrong';(out/'auth.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'exact owner'):m.verify_authorization(out/'auth.json',freeze,out)
 def test_no_new_replay_or_resume_path(self):
  s=(HERE/'run_continuous.py').read_text()
  self.assertIn("Fresh disposable memory cards required",s);self.assertIn('This prepared replay already attempted; no restart',s)
  self.assertIn("PHASE82_RUN=str(output)",s);self.assertIn('LD_LIBRARY_PATH=str(LIBRARY_DIR)',s)
  self.assertEqual(s.count('subprocess.Popen('),1)
 def test_prior_phase78_entire_inventory_preserved(self):
  inventory=json.loads((HERE/'phase78-preserved-inputs.json').read_text())
  old=json.loads((m.PRIVATE/'phase78-continuous-battle/prepared-02/freeze.json').read_text())['protected_sha256']
  self.assertTrue(set(old).issubset(inventory))
  for path,want in inventory.items():self.assertEqual(m.sha(path),want,path)
 def test_policy_is_fixed_and_existing_references_pinned(self):
  policy=json.loads((HERE/'state-route-policy.json').read_text());rows,_=m.flatten_plan(self.plan,m.PRIVATE/'phase66-gm-native-diagnostic/run-01')
  pins=m.validate_state_policy(rows,policy);self.assertEqual(len(pins),732)
  self.assertEqual(sum(len(r['selected_ranges']) for r in policy['rows']),441)
 def test_policy_mutations_rejected(self):
  source=json.loads((HERE/'state-route-policy.json').read_text());rows,_=m.flatten_plan(self.plan,m.PRIVATE/'phase66-gm-native-diagnostic/run-01')
  mutations=[lambda p:p.update(state_boundary_count=41),lambda p:p['rows'][41].update(state_required=True),lambda p:p['rows'][48].update(state_required=False),lambda p:p['selected_ranges'][0].update(address=0x8013BD29),lambda p:p['rows'][18]['selected_ranges'][0].update(source_offset=1),lambda p:p['rows'][0]['selected_ranges'][0].update(bytes=3),lambda p:p['rows'][0].update(label='bad'),lambda p:p['rows'][41]['geometry'].update(height=232)]
  for change in mutations:
   policy=copy.deepcopy(source);change(policy)
   with self.assertRaises(ValueError):m.validate_state_policy(rows,policy)
 def test_new_gate_is_observation_only(self):
  gate=(HERE/'state_route_gate.lua').read_text();glue=(HERE/'continuous_glue.lua').read_text()
  for token in ['PCSX','writeU8','writeU16','writeU32','loadSaveState','getReadFifoSize','getMemPtr','resumeEmulator']:
   self.assertNotIn(token,gate)
  self.assertNotIn('pixels==expected',glue)
  self.assertNotIn('reference_map_equal=true',glue)
  self.assertIn('reference_map_equal=last_boundary_result.reference_equal',glue)
  self.assertIn("write(row.label..'.state-route-gate.json'",glue)
  self.assertIn('d.reference_equal=result.reference_equal',glue)
 def test_prior_phase79_entire_inventory_preserved(self):
  inventory=json.loads((HERE/'prior-preserved-inputs.json').read_text())
  for path,want in inventory.items():self.assertEqual(m.sha(path),want,path)
 def test_saved_reference_resource_compatibility(self):
  rows=json.loads((HERE/'reference-resource-compatibility.json').read_text())['rows']
  self.assertEqual(rows[-1]['values'],dict(gm_hp=575,enemy_hp=443,gm_en=80,enemy_en=91,gm_ammo=7,result0_damage=325,result1_damage=357))
  for row in rows[23:30]:self.assertEqual(row['values'],dict(gm_hp=900,enemy_hp=800,gm_en=80,enemy_en=91,gm_ammo=8,result0_damage=325,result1_damage=357))
 def test_new_authorization_requires_save_readback_and_bounded_host_gates(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   p=Path(t);m.dump(p/'freeze.json',{'test':1});(p/'report').write_text('host fixture')
   freeze={'media_manifest_sha256':'media','owner_module_sha256':'owner'}
   a={'schema':'phase82-parent-native-authorization-v1','freeze_sha256':m.sha(p/'freeze.json'),'media_manifest_sha256':'media','owner_module_sha256':'owner','getter_binary_sha256':m.PINS['app']}
   keys=['authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase81_save_readback_pass']
   for k in keys:a[k]=True
   reports=['owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase81_save_readback_report']
   for k in reports:a[k]={'path':str(p/'report'),'sha256':m.sha(p/'report')}
   for key in ['authorized_by_root','semantic_route_host_gate_pass','phase81_save_readback_pass']:
    b=copy.deepcopy(a);b[key]=False;(p/'auth.json').write_text(json.dumps(b))
    with self.assertRaisesRegex(ValueError,key):m.verify_authorization(p/'auth.json',freeze,p)
   for key in ['semantic_route_host_report','phase81_save_readback_report']:
    b=copy.deepcopy(a);del b[key];(p/'auth.json').write_text(json.dumps(b))
    with self.assertRaisesRegex(ValueError,key):m.verify_authorization(p/'auth.json',freeze,p)
   a['schema']='phase78-parent-native-authorization-v1';(p/'auth.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'schema'):m.verify_authorization(p/'auth.json',freeze,p)
 def test_semantic_policy_roles_and_stage_evidence(self):
  p=json.loads((HERE/'state-route-policy.json').read_text());rows,_=m.flatten_plan(self.plan,m.PRIVATE/'phase66-gm-native-diagnostic/run-01')
  for k,v in [('hard_state_total_bytes',207096),('hard_ranges',[]),('all_row_range_observations',False)]:
   bad=copy.deepcopy(p);bad[k]=v
   with self.assertRaisesRegex(ValueError,'six narrow'):m.validate_state_policy(rows,bad)
  evidence=json.loads((HERE/'stage-field-evidence.json').read_text())
  self.assertTrue(evidence['passed']);self.assertFalse(evidence['native_executed']);self.assertEqual(evidence['current_table_bytes'],40)
  self.assertEqual([r['saved_established_fields']for r in evidence['rows']],[459,422])
  for r in evidence['rows']:
   self.assertEqual(m.sha(r['source_path']),r['source_sha256']);self.assertEqual(r['mismatches'],[]);self.assertFalse(r['old_table_matches_current'])
  self.assertEqual(m.sha(HERE/'state_route_gate.lua'),evidence['gate_sha256'])
  cfg,_=m.build_config();owner=json.loads((m.OWNER/'owner_manifest.json').read_text());offset=0x8015DC80-0x8015D974
  self.assertEqual(cfg['source_stat_bytes'],owner['owner_expected'][offset:offset+40])
 def test_only_stage_boundary_fields_and_truthful_terminal(self):
  s=(HERE/'state_route_gate.lua').read_text();g=(HERE/'continuous_glue.lua').read_text()
  self.assertIn('if row.index==41 or row.index==49 then',s)
  self.assertIn('last_boundary_result.hard_state_all_equal==true and last_boundary_result.stage_fields.accepted==true',g)
  self.assertNotIn('last_boundary_result.selected_state_all_equal==true',g)
  self.assertIn("'authorized_by_root'",(HERE/'run_continuous.py').read_text())
  for token in ['writeU8','writeU16','writeU32','resumeEmulator','getMemPtr','jumpToPC','loadSaveState']:
   self.assertNotIn(token,s)
 def test_phase82_runner_changes_are_only_approved_namespaces(self):
  prior=m.PRIVATE/'phase81-semantic-route-gate';expected=(prior/'run_continuous.py').read_text()
  for old,new in [('phase78-owner-observer','phase82-owner-observer'),('Fresh private phase81 output required','Fresh private phase82 output required'),('phase81-continuous-freeze-v1','phase82-continuous-freeze-v1'),('phase81-parent-native-authorization-v1','phase82-parent-native-authorization-v1'),('phase81-continuous-run-v1','phase82-continuous-run-v1'),('PHASE81_RUN','PHASE82_RUN'),('phase80_save_readback','phase81_save_readback')]:expected=expected.replace(old,new)
  expected=expected.replace("env.pop('PHASE80_RUN',None);env.update", "env.pop('PHASE80_RUN',None);env.pop('PHASE81_RUN',None);env.update")
  self.assertEqual((HERE/'run_continuous.py').read_text(),expected)
  self.assertEqual(m.OWNER,m.PRIVATE/'phase82-owner-observer')
 def test_phase81_semantic_contract_is_byte_identical(self):
  prior=m.PRIVATE/'phase81-semantic-route-gate'
  for name in ['native_observer.lua','resource_observer.lua','state_route_gate.lua','stage_evidence.py','offline_replay.py','run_lua_tests.py','source-freeze.json','phase76-protected-before.json','phase78-preserved-inputs.json','reference-resource-compatibility.json','test_state_route_gate.lua','test_native_observer.lua','test_resource_gate.lua','test_continuous_glue.lua']:
   self.assertEqual((HERE/name).read_bytes(),(prior/name).read_bytes(),name)
  self.assertEqual((HERE/'continuous_glue.lua').read_text(),(prior/'continuous_glue.lua').read_text().replace('PHASE81_RUN','PHASE82_RUN'))
  current=(HERE/'state-route-policy.json').read_text();old=(prior/'state-route-policy.json').read_text()
  self.assertEqual(current,old.replace(str(prior/'reference-ranges'),str(HERE/'reference-ranges')))
  self.assertEqual(json.loads(current)['schema'],'phase81-semantic-route-policy-v1')
  refs=list((prior/'reference-ranges').rglob('*.range'));self.assertEqual(len(refs),441)
  for p in refs:self.assertEqual((HERE/'reference-ranges'/p.relative_to(prior/'reference-ranges')).read_bytes(),p.read_bytes(),str(p))
 def test_phase81_all_source_and_evidence_are_preserved(self):
  prior=m.PRIVATE/'phase81-semantic-route-gate';inventory=json.loads((HERE/'prior-preserved-inputs.json').read_text())
  old=json.loads((prior/'prior-preserved-inputs.json').read_text())
  self.assertTrue(set(old).issubset(inventory))
  for name,want in old.items():self.assertEqual(inventory[name],want,name)
  for phase81 in m.PRIVATE.glob('phase81-*'):
   if phase81.is_file():self.assertEqual(inventory[str(phase81)],m.sha(phase81),str(phase81))
   if phase81.is_dir():
    for p in phase81.rglob('*'):
     if p.is_file():self.assertEqual(inventory[str(p)],m.sha(p),str(p))
 def test_phase80_gate_cannot_replace_phase81_readback(self):
  with tempfile.TemporaryDirectory(dir=HERE)as t:
   p=Path(t);m.dump(p/'freeze.json',{'test':1});(p/'report').write_text('host fixture')
   freeze={'media_manifest_sha256':'media','owner_module_sha256':'owner'}
   a={'schema':'phase82-parent-native-authorization-v1','freeze_sha256':m.sha(p/'freeze.json'),'media_manifest_sha256':'media','owner_module_sha256':'owner','getter_binary_sha256':m.PINS['app']}
   keys=['authorized_by_parent','authorized_by_root','media_integrity_pass','owner_host_gate_pass','owner_fixture_gate_pass','runner_host_gate_pass','single_fixed_exchange_only','getter_build_equivalence_pass','terminal_readonly_capture_gate_pass','semantic_route_host_gate_pass','phase81_save_readback_pass']
   for key in keys:a[key]=True
   reports=['owner_host_report','owner_fixture_report','runner_host_report','semantic_route_host_report','phase81_save_readback_report']
   for key in reports:a[key]={'path':str(p/'report'),'sha256':m.sha(p/'report')}
   old=copy.deepcopy(a);old['phase80_save_readback_pass']=old.pop('phase81_save_readback_pass');(p/'auth.json').write_text(json.dumps(old))
   with self.assertRaisesRegex(ValueError,'phase81_save_readback_pass'):m.verify_authorization(p/'auth.json',freeze,p)
   old=copy.deepcopy(a);old['phase80_save_readback_report']=old.pop('phase81_save_readback_report');(p/'auth.json').write_text(json.dumps(old))
   with self.assertRaisesRegex(ValueError,'phase81_save_readback_report'):m.verify_authorization(p/'auth.json',freeze,p)
   old=copy.deepcopy(a);old['schema']='phase81-parent-native-authorization-v1';(p/'auth.json').write_text(json.dumps(old))
   with self.assertRaisesRegex(ValueError,'schema'):m.verify_authorization(p/'auth.json',freeze,p)
if __name__=='__main__':unittest.main(verbosity=2)
