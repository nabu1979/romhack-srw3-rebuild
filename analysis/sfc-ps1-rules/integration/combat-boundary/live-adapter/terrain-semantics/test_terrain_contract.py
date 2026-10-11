import unittest
from terrain_contract import natural_space_slot, sfc_space_factors
class TerrainContractTests(unittest.TestCase):
    def test_space_mapping_and_consensus(self):
        c=natural_space_slot(global_mode_byte=0x29,movement_state=1,tile_id=24)
        self.assertEqual((c['ps1_slot'],c['sfc_slot']),(3,1))
        self.assertEqual((c['tile_damage_percent'],c['tile_hit_percent']),(100,100))
        self.assertIsNone(c['sfc_exact_tile_class'])
    def test_unestablished_branches_fail_closed(self):
        for mode,state,tile in [(8,1,24),(9,0,24),(9,1,25),(9,2,24)]:
            with self.assertRaises(ValueError):
                natural_space_slot(global_mode_byte=mode,movement_state=state,tile_id=tile)
    def test_sfc_sum_not_ps1_average(self):
        c=sfc_space_factors(robot_ranks=[0,6,0,0,0],pilot_ranks=[0,7,0,0,0],weapon_ranks=[0,7,0,0,0])
        self.assertEqual(c,{'joint_percent':95,'weapon_percent':100,'slot':1})
    def test_invalid_rank_domain_rejected(self):
        for ranks in [[0]*4,[0,8,0,0,0],[0,True,0,0,0]]:
            with self.assertRaises(ValueError):
                sfc_space_factors(robot_ranks=ranks,pilot_ranks=[0]*5,weapon_ranks=[0]*5)
if __name__=='__main__': unittest.main()
