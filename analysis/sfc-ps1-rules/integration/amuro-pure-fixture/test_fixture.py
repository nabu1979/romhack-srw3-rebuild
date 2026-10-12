"""Finite host-only contracts and negative controls; historical cases stay historical."""
import ast
import copy
import json
import unittest
from unittest.mock import patch
from check_saved import HERE, load_sources, run_checks
from fixture import prepare_named_fixture, run_named_fixture
from pure_model import combat_core, critical_outcome, ordinary_final

class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources=load_sources()
        sheet=json.loads(cls.sources['input_sheet'])
        cls.facts={x['id']:x['value'] for x in sheet['facts']}
        cls.sample=cls.facts['L8_sfc_data_for_both_sides']
        cls.controls=cls.facts['L8_synthetic_controls']
        cls.core_cases={x['name']:x for x in json.loads(cls.sources['core_results'])['cases'] if x['kind']=='combat_core'}
    def test_saved_vectors(self):
        result=run_checks()
        self.assertEqual((result['saved_core_cases_rechecked'],result['saved_final_cases_rechecked']),(18,77))
        self.assertEqual(result['critical_selection_cases_within_final_77'],10)
        self.assertEqual(result['named_connections_within_final_77'],4)
        self.assertEqual(result['new_game_runs'],0)
    def test_preparation(self):
        self.assertEqual(prepare_named_fixture(self.sample,self.controls),self.facts['L8_sfc_prepared_core_input'])
    def test_four_resolved_hit_connections(self):
        for defend,heat,damage in [(False,False,650),(True,False,325),(False,True,1300),(True,True,650)]:
            with self.subTest(defend=defend,heat=heat):
                r=run_named_fixture(self.sample,self.controls,hit=True,defend=defend,heat=heat,natural_critical=False)
                self.assertEqual(r['final']['damage_result'],damage)
    def test_model_and_fixture_do_not_mutate_inputs(self):
        s,c=copy.deepcopy(self.sample),copy.deepcopy(self.controls)
        with patch('builtins.open',side_effect=AssertionError('Unexpected file access')):
            run_named_fixture(s,c,hit=True,defend=False,heat=False,natural_critical=False)
        self.assertEqual(s,self.sample);self.assertEqual(c,self.controls)
    def test_frozen_model_has_no_imports(self):
        tree=ast.parse((HERE/'pure_model.py').read_text())
        self.assertFalse(any(isinstance(x,(ast.Import,ast.ImportFrom)) for x in ast.walk(tree)))
    def test_changed_level_rejected(self):
        s=copy.deepcopy(self.sample);s['level_input']=9
        with self.assertRaises(ValueError):prepare_named_fixture(s,self.controls)
    def test_unknown_value_rejected(self):
        s=copy.deepcopy(self.sample);s['intuition_raw']=None
        with self.assertRaises(ValueError):prepare_named_fixture(s,self.controls)
    def test_other_weapon_not_faked_by_power(self):
        s=copy.deepcopy(self.sample);s['weapon_id']=52;s['weapon_power']=400
        with self.assertRaises(ValueError):prepare_named_fixture(s,self.controls)
    def test_non_neutral_controls_rejected(self):
        for key,value in [('upgrade_stages',3),('weapon_terrain_percent',95),('size_percent',None),('parts_bonus',True)]:
            c=copy.deepcopy(self.controls);c[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):prepare_named_fixture(self.sample,c)
    def test_resolution_booleans_required(self):
        with self.assertRaises(ValueError):run_named_fixture(self.sample,self.controls,hit=1,defend=False,heat=False,natural_critical=False)
    def test_heat_and_critical_share_one_branch(self):
        r=run_named_fixture(self.sample,self.controls,hit=True,defend=False,heat=True,natural_critical=True)
        self.assertEqual(r['final']['damage_result'],1300)
        self.assertNotEqual(r['final']['damage_result'],650*4)
    def test_defend_floor_precedes_double(self):
        self.assertEqual(ordinary_final(core_damage=3,current_hp=65535,hit=True,defend=True,critical=True)['damage_result'],2)
        self.assertEqual(ordinary_final(core_damage=1,current_hp=65535,hit=True,defend=True,critical=True)['damage_result'],1)
        self.assertNotEqual((3//2)*2,(3*2)//2)
    def test_critical_cap_not_global_cap(self):
        for core,critical,expected in [(4999,True,9998),(5000,True,9999),(10200,False,10200),(10200,True,9999)]:
            with self.subTest(core=core,critical=critical):self.assertEqual(ordinary_final(core_damage=core,current_hp=65535,hit=True,critical=critical)['damage_result'],expected)
    def test_hit_zero_is_one_but_miss_stays_zero(self):
        self.assertEqual(ordinary_final(core_damage=0,current_hp=1500,hit=True)['damage_result'],1)
        self.assertEqual(ordinary_final(core_damage=0,current_hp=1500,hit=False)['damage_result'],0)
    def test_hp_same_value_and_zero(self):
        for hp,damage,lethal in [(649,649,True),(650,650,True),(651,650,False),(0,0,True)]:
            with self.subTest(hp=hp):
                r=ordinary_final(core_damage=650,current_hp=hp,hit=True)
                self.assertEqual((r['damage_result'],r['lethal_flag']),(damage,lethal))
        for defend in [False,True]:
            r=ordinary_final(core_damage=0,current_hp=0,hit=False,defend=defend)
            self.assertEqual((r['damage_result'],r['lethal_flag']),(0,False))
    def test_core_hit_not_capped_at_100(self):
        c=self.core_cases['hit_below_cap'];r=combat_core(**c['input'])
        self.assertEqual(r['hit_core'],252)
        self.assertNotEqual(r['hit_core'],min(100,r['hit_core']))
    def test_saved_rounding_boundaries(self):
        for name in ['weapon_component_round_down','damage_floor_below_one','tile_damage_round_down','hit_size_round_down','hit_two_roundings','hit_one_after_roundings','mixed_terrain_morale']:
            c=self.core_cases[name]
            with self.subTest(name=name):
                r=combat_core(**c['input']);self.assertEqual([r['damage_core'],r['hit_core']],c['actual_bsnes'][:2])
    def test_critical_uses_low_byte_not_mod100(self):
        base=dict(attacker_reaction=73,attacker_limit=145,defender_reaction=73,defender_limit=145)
        self.assertTrue(critical_outcome(**base,rng_word=256)['critical'])
        self.assertFalse(critical_outcome(**base,rng_word=1)['critical'])
        self.assertFalse((256%100)<1)
    def test_heat_skips_critical_draw(self):
        r=critical_outcome(attacker_reaction=73,attacker_limit=145,defender_reaction=73,defender_limit=145,heat=True,rng_word=None)
        self.assertEqual((r['critical'],r['rng_draws']),(True,0))
    def test_threshold_wrap_skips_draw(self):
        r=critical_outcome(attacker_reaction=255,attacker_limit=255,defender_reaction=0,defender_limit=255,rng_word=None)
        self.assertEqual((r['critical'],r['threshold'],r['rng_draws']),(True,256,0))
    def test_final_domain_is_explicit(self):
        with self.assertRaises(ValueError):ordinary_final(core_damage=32768,current_hp=65535,hit=True,critical=True)
        self.assertEqual(ordinary_final(core_damage=32768,current_hp=65535,hit=True,critical=True,raw_u16_boundary=True)['damage_result'],9999)
    def test_zero_weapon_terrain_does_not_zero_pilot_term(self):
        c=self.core_cases['zero_weapon_terrain'];r=combat_core(**c['input'])
        self.assertEqual(r['damage_core'],180)
    def test_core_input_domain_rejects_outside(self):
        p=dict(self.facts['L8_sfc_prepared_core_input']);p['weapon_terrain_percent']=101
        with self.assertRaises(ValueError):combat_core(**p)

if __name__=='__main__':unittest.main()
