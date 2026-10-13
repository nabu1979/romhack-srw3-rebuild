# SPDX-License-Identifier: MIT
import copy
import json
import unittest
from summarize_resources import summarize

class SummaryTests(unittest.TestCase):
    def fixture(self):
        actor={'side':0,'actor_byte':3,'action_byte':1,'weapon_slot':1,'unit_index_low7':3,'action_kind':'weapon_slot','row':{'unit_index':3,'raw_index':9,'robot_id':1,'pilot_index':2,'hp':900,'en':100,'raw_bytes':'DO_NOT_PUBLISH','unit_bytes':'DO_NOT_PUBLISH'}}
        state={'actors':{'0':actor},'results':{'0':{'side':0,'flags':3,'damage':336,'remaining':0,'private':'DO_NOT_PUBLISH'}},'descriptors':{}}
        return [{'kind':'snapshot_restored','state':state}, {'kind':'exec_point','label':'commit_entry','frame':185,'seq':1,'commit_id':1,'iteration':0,'state':state,'gpr':{}}, {'kind':'window_complete','state':state,'point_counts':{'commit_entry':1},'store_counts':{},'open_commit':False}]
    def test_private_fields_omitted(self):
        result=summarize(self.fixture())
        self.assertNotIn('DO_NOT_PUBLISH',json.dumps(result))
        self.assertEqual(result['initial_actors'][0]['row']['raw_index'],9)
        self.assertEqual(result['points'][0]['results'][0]['damage'],336)
    def test_reject_incomplete(self):
        for data in [[],self.fixture()[:-1]]:
            with self.assertRaises(ValueError):summarize(data)
    def test_reject_flagged(self):
        data=self.fixture();data.insert(1,{'kind':'contract_reject'})
        with self.assertRaises(ValueError):summarize(data)
    def test_reject_open_commit(self):
        data=self.fixture();data[-1]['open_commit']=True
        with self.assertRaises(ValueError):summarize(data)
    def test_reject_bad_post(self):
        data=self.fixture();data.insert(1,{'kind':'post_store','store':{'expected_matches':False},'state':data[0]['state']})
        with self.assertRaises(ValueError):summarize(data)
    def test_store_owner_projection(self):
        data=self.fixture();state=data[0]['state'];state['actors']['0']['row']['raw_address']=0x80101000
        data.insert(1,{'kind':'post_store','frame':185,'seq':2,'commit_id':1,'iteration':2,'helper_id':2,'state':state,'store':{'label':'primary_en','width':2,'address':0x80101018,'before':91,'expected':91,'after':91,'expected_matches':True,'owner':{'s1_loop':1,'s3_other_side':0,'target_raw_bytes':'DO_NOT_PUBLISH','helper':{'unit_index':7,'weapon_slot':2,'raw_bytes':'DO_NOT_PUBLISH'}}}})
        result=summarize(data);store=result['stores'][0]
        self.assertEqual(store['target_actor_sides'],[0]);self.assertEqual(store['current_s1_s3'],{'s1_loop':1,'s3_other_side':0})
        self.assertEqual(store['helper'],{'unit_index':7,'weapon_slot':2});self.assertNotIn('DO_NOT_PUBLISH',json.dumps(result))
    def test_absent_helper_is_not_actor_zero(self):
        from summarize_resources import helper
        self.assertIsNone(helper(None))
if __name__=='__main__':unittest.main()

