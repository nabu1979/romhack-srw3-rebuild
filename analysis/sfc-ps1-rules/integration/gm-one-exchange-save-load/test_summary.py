# SPDX-License-Identifier: MIT
import copy,unittest
import summarize_exchange as s
class ExchangeTests(unittest.TestCase):
 def setUp(self):
  inputs0={'armor':100,'attack_morale':100,'attack_percent':120,'defense_morale':101,'defense_percent':120,'pilot_attack':76,'tile_percent':100,'weapon_percent':100,'weapon_power':500}
  inputs1={'armor':80,'attack_morale':101,'attack_percent':120,'defense_morale':100,'defense_percent':120,'pilot_attack':84,'tile_percent':100,'weapon_percent':100,'weapon_power':420}
  self.n={'actual_count':2,'completed_count':2,'fallback_count':2,'sfc_count':0,'commit_count':1,'stopped':False,'results':{'0':{'attacker':63,'defender':7,'core':335,'amount':335,'flags':3,'inputs':inputs0},'1':{'attacker':7,'defender':63,'core':330,'amount':330,'flags':2,'inputs':inputs1}}}
  self.e=[]
  for i,(label,address,before,after)in enumerate(s.STORES):
   v={'id':i,'label':label,'address':address,'before':before,'after':after,'expected':after,'expected_matches':True,'width':1 if label=='ammo'else 2,'context':'one'}
   if label=='ammo':v['owner']={'mapping_valid':True,'helper':{'unit_index':7,'weapon_slot':2,'mapped_index':1,'ammo_address':0x8019BB49}}
   self.e.extend([{'kind':'pre_store','store':copy.deepcopy(v),'point_tick':2*i+1,'frame':100},{'kind':'post_store','store':copy.deepcopy(v),'point_tick':2*i+2,'frame':100}])
 def valid(self):return s.audit_exchange(self.n,self.e)
 def post(self,label):return next(e['store']for e in self.e if e['kind']=='post_store'and e['store']['label']==label)
 def test_positive_exchange(self):self.assertTrue(self.valid())
 def test_original_core_inputs(self):self.assertEqual(s.original_core(self.n['results']['0']['inputs']),335);self.assertEqual(s.original_core(self.n['results']['1']['inputs']),330)
 def test_wrong_ammo_address(self):self.post('ammo')['address']+=1;self.assertFalse(self.valid())
 def test_wrong_ammo_before(self):self.post('ammo')['before']=8;self.assertFalse(self.valid())
 def test_wrong_ammo_after(self):self.post('ammo')['after']=7;self.assertFalse(self.valid())
 def test_wrong_ammo_unit(self):self.post('ammo')['owner']['helper']['unit_index']=8;self.assertFalse(self.valid())
 def test_no_mapping_proof(self):self.post('ammo')['owner']['mapping_valid']=False;self.assertFalse(self.valid())
 def test_duplicate_hp(self):self.e.append(copy.deepcopy(next(e for e in self.e if e['kind']=='post_store'and e['store']['label']=='commit_hp')));self.assertFalse(self.valid())
 def test_missing_pre(self):del self.e[0];self.assertFalse(self.valid())
 def test_wrong_post_tick(self):self.e[1]['point_tick']+=1;self.assertFalse(self.valid())
 def test_second_commit(self):self.n['commit_count']=2;self.assertFalse(self.valid())
 def test_sfc_reentry(self):self.n['sfc_count']=1;self.assertFalse(self.valid())
 def test_core_mismatch(self):self.n['results']['0']['inputs']['pilot_attack']=77;self.assertFalse(self.valid())
 def test_wrong_target(self):self.n['results']['0']['attacker']=62;self.assertFalse(self.valid())
 def test_unknown_result_flags(self):self.n['results']['0']['flags']=7;self.assertFalse(self.valid())
 def test_outcome_injection(self):self.n['results']['1']['amount']=335;self.assertFalse(self.valid())
 def test_forward_cold_chain(self):
  r=[{'label':'12','cold_boot':True,'source':{'card1':{'label':'run-01'},'card2':{'label':'run-01'}}},{'label':'13','cold_boot':False,'source':{'snapshot':{'label':'12'},'card1':{'label':'12'},'card2':{'label':'12'}}}]
  self.assertTrue(s.audit_chain(r))
 def test_battle_snapshot_cannot_fake_cold_load(self):
  r=[{'label':'12','cold_boot':True,'source':{'card1':{'label':'run-01'}}},{'label':'13','cold_boot':False,'source':{'snapshot':{'label':'run-01'},'card1':{'label':'12'}}}]
  self.assertFalse(s.audit_chain(r))
 def test_cold_snapshot_forbidden(self):self.assertFalse(s.audit_chain([{'label':'12','cold_boot':True,'source':{'snapshot':{'label':'run-01'}}}]))
if __name__=='__main__':unittest.main()
