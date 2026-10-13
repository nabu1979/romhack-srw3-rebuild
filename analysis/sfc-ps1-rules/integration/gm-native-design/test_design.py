# SPDX-License-Identifier: MIT
import os
import unittest
from unittest.mock import patch
import verify_design as d

class DesignTests(unittest.TestCase):
    def readers(self, caller=d.ACTUAL_RETURN, pointer=0x8013C110, flags=3, linked=255, half=0):
        seen=[]
        def r32(offset):seen.append(('u32',offset));return {0x404:caller,0x3EC:pointer}[offset]
        def r8(offset):seen.append(('u8',offset));return {0x5D0:linked,0x3D8:half}[offset]
        def r16(address):seen.append(('u16',address));self.assertEqual(address,pointer);return flags
        return r32,r8,r16,seen
    def route(self, **changes):
        reads=self.readers(**changes)
        return d.routing_contract(*reads[:3],direction=(62,7,1),prepared_verified=True),reads[3]
    def test_normal_repository_default_discovery(self):
        root=d.resolve_repo()
        with patch.object(d,'HERE',root/'analysis/sfc-ps1-rules/integration/gm-native-design'):
            with patch.dict(os.environ,{},clear=True):
                self.assertEqual(d.resolve_repo(),root)
                self.assertEqual(d.resolve_repo(root),root)
    def test_pin_and_conditional_scalar_projection(self):
        r=d.verify()
        self.assertEqual([x['core'] for x in r['outcomes']],[325,357])
        self.assertEqual([x['conditional_target_hp_after'] for x in r['outcomes']],[575,443])
        self.assertFalse(r['native_guard_implemented'])
        self.assertIsNone(r['completed_candidate_bytes'])
    def test_specialization_retains_runtime_morale_and_rounding(self):
        d.source_gate()
        old=d.owned_module('comparison_core','analysis/sfc-ps1-rules/integration/combat-port/connection-design/design_core.py')
        for P,W,Ta,A,Td in ((17,350,95,187,90),(16,420,90,173,95)):
            for Ma in (0,99,100,101,200):
                for Md in (0,99,100,101,200):
                    want=old.native_input_model(weapon=W,weapon_factor=100,pilot_byte=P,attack_morale=Ma,attack_factor=Ta,armor=A,defense_morale=Md,defense_factor=Td,map_factor=100)
                    self.assertEqual(d.specialized_core((10*P+W)*Ta,A*Td,Ma,Md),want)
        self.assertNotEqual(d.specialized_core(49400,16830,100,100),d.specialized_core(49400,16830,101,100))
    def test_other_four_callers_short_circuit_before_caller_data(self):
        for caller in (0x8007C69C,0x8008D5A8,0x80093F0C,0x80094034,0):
            route,seen=self.route(caller=caller)
            self.assertEqual(route,'native');self.assertEqual(seen,[('u32',0x404)])
    def test_both_actual_directions(self):
        for direction,pointer in d.DIRECTIONS.items():
            reads=self.readers(pointer=pointer,flags=2)
            self.assertEqual(d.routing_contract(*reads[:3],direction=direction,prepared_verified=True),'sfc_prepared_core')
    def test_wrong_result_side_not_dereferenced(self):
        route,seen=self.route(pointer=0x8013C108)
        self.assertEqual(route,'native');self.assertEqual(seen,[('u32',0x404),('u32',0x3EC)])
    def test_unknown_profile_and_pair_keep_original_route(self):
        for profile,direction in ((False,(62,7,1)),(True,(62,7,2)),(True,(7,63,2))):
            reads=self.readers()
            self.assertEqual(d.routing_contract(*reads[:3],direction=direction,prepared_verified=profile),'native')
            self.assertEqual(reads[3],[('u32',0x404)])
    def test_known_nonordinary_conditions_fallback(self):
        for change in ({'flags':7},{'flags':0x22},{'flags':0},{'linked':0},{'half':128}):
            self.assertEqual(self.route(**change)[0],'native')
    def test_tail_not_general_sfc_final(self):
        d.source_gate()
        tail=d.owned_module('counterexample_tail','analysis/sfc-ps1-rules/integration/combat-boundary/ps1-final/model.py')
        self.assertEqual(tail.tail(0),10)
        self.assertEqual(tail.ordinary_postcore(tail.tail(325),result_flags=6,hp=900)['stored_primary'],487)
        self.assertNotEqual(487,325*2)
        self.assertEqual(tail.tail(325,prediction_half=128),162)
        self.assertEqual(tail.ordinary_postcore(325,result_flags=0x22,hp=900)['stored_primary'],162)

if __name__=='__main__':unittest.main()
