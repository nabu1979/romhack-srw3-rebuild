import copy
import json
import unittest
from pathlib import Path
import resource_chain as r

class ResourceTests(unittest.TestCase):
    def test_saved_pins(self): self.assertEqual(r.verify_pins(), 5)
    def test_selected_groups(self):
        self.assertEqual([r.ammo_group(x) for x in (0x2034,0x38,0x56A)], [8,0,1])
        self.assertEqual([r.ammo_offset(x) for x in (0x2034,0x38,0x56A)], [None,0,1])
    def test_all_group_offsets(self):
        self.assertEqual([r.ammo_offset(g<<10) for g in range(16)], list(r.OFFSETS)+[None]*8)
    def test_no_ammo_saber(self):
        self.assertEqual(r.consume_ammo(0x2034,0,0), {'ammo_word':0,'written':False})
        self.assertTrue(r.selection_resource_gate(0x2034,0,0,0,0,0,0)['resource_slice_passed'])
    def test_rifle_initial_decrement(self):
        self.assertEqual(r.consume_ammo(0x38,0xABFF,10), {'ammo_word':0xAB09,'written':True})
    def test_vulcan_initial_decrement(self):
        self.assertEqual(r.consume_ammo(0x56A,0xABFF,5), {'ammo_word':0xAB04,'written':True})
    def test_zero_does_not_wrap(self):
        self.assertEqual(r.consume_ammo(0x38,0xAB00,10), {'ammo_word':0xAB00,'written':False})
    def test_one_becomes_zero(self):
        self.assertEqual(r.consume_ammo(0x38,0xAB01,10)['ammo_word'],0xAB00)
    def test_sentinel_zero_consumption_retains_sentinel(self):
        self.assertEqual(r.consume_ammo(0x34,0xABFF,0), {'ammo_word':0xABFF,'written':False})
    def test_sentinel_selection_preserves_adjacent(self):
        result=r.selection_resource_gate(0x38,0xABFF,10,100,0,100,0)
        self.assertEqual(result['ammo_word'],0xAB0A); self.assertTrue(result['ammo_written'])
    def test_sentinel_zero_selection_is_not_rechecked(self):
        result=r.selection_resource_gate(0x34,0xABFF,0,0,0,0,0)
        self.assertTrue(result['resource_slice_passed']); self.assertEqual(result['ammo_word'],0xAB00)
        self.assertFalse(r.selection_resource_gate(0x34,result['ammo_word'],0,0,0,0,0)['resource_slice_passed'])
    def test_existing_zero_rejects_before_en(self):
        result=r.selection_resource_gate(0x38,0,10,0,10,0,10)
        self.assertEqual(result['failed_gate'],'ammo_zero'); self.assertFalse(result['ammo_written'])
    def test_en_gate_boundaries(self):
        for current,passed in ((9,False),(10,True),(11,True)):
            self.assertEqual(r.selection_resource_gate(0x2034,0,0,current,10,100,0)['resource_slice_passed'],passed)
    def test_threshold_boundaries(self):
        for current,passed in ((99,False),(100,True),(101,True)):
            self.assertEqual(r.selection_resource_gate(0x2034,0,0,0,0,current,100)['resource_slice_passed'],passed)
    def test_initialization_survives_later_rejection(self):
        result=r.selection_resource_gate(0x38,0xFFFF,10,0,10,0,0)
        self.assertEqual(result['ammo_word'],0xFF0A); self.assertFalse(result['resource_slice_passed'])
    def test_partial_gate_not_full_qualification(self):
        self.assertIsNone(r.selection_resource_gate(0x2034,0,0,0,0,0,0)['full_weapon_usable'])
    def test_en_floor_zero(self): self.assertEqual(r.consume_en(0xAB02,5),0xAB00)
    def test_en_adjacent_preservation(self): self.assertEqual(r.consume_en(0xAB64,20),0xAB50)
    def test_en_exhaustive_low_byte(self):
        for value in range(256):
            for cost in (0,1,20,254,255):
                self.assertEqual(r.consume_en(0xA500|value,cost),0xA500|max(0,value-cost))
    def test_tsb_is_or_not_addition(self):
        self.assertEqual(r.contribute_weapon_cost(0xA505,3),0xA507)
        self.assertNotEqual(r.contribute_weapon_cost(0xA505,3),0xA508)
    def test_extra_cost_saturates(self):
        self.assertEqual([r.add_flag_cost(n,32) for n in (0,235,236,255)],[20,255,255,255])
        self.assertEqual(r.add_flag_cost(3,0),3)
    def test_extra_pair_order_and_gate(self):
        self.assertEqual(r.flag_cost_pair(1,2,0x21,0x20), {'primary_cost':1,'counter_cost':22,'returned_early':True})
        self.assertEqual(r.flag_cost_pair(1,2,0x20,0x20), {'primary_cost':21,'counter_cost':22,'returned_early':False})
    def test_counter_count_gate(self):
        self.assertTrue(r.counter_ammo_commit_enabled(0,0x38))
        self.assertFalse(r.counter_ammo_commit_enabled(0,0))
        for mask in (0x100,0x200,0x400,0x800,0x8000): self.assertFalse(r.counter_ammo_commit_enabled(mask,0x38))
        self.assertTrue(r.counter_ammo_commit_enabled(0x2000,0x38))
    def test_repeat_is_not_idempotent(self):
        first=r.consume_ammo(0x38,0xFF,10)['ammo_word']
        self.assertEqual(r.consume_ammo(0x38,first,10)['ammo_word'],8)
        self.assertEqual(r.consume_en(r.consume_en(100,20),20),60)
    def test_invalid_values_fail(self):
        for bad in (None,True,-1,65536,'0'):
            with self.assertRaises(ValueError): r.ammo_group(bad)
        for bad in (None,False,-1,256,'10'):
            with self.assertRaises(ValueError): r.consume_ammo(0x38,255,bad)
            with self.assertRaises(ValueError): r.consume_en(100,bad)
            with self.assertRaises(ValueError): r.add_flag_cost(0,bad)
    def test_saved_evidence(self):
        e=json.loads((r.HERE/'evidence.json').read_text())
        self.assertEqual(e['instruction_gate_count'],len(r.ANCHORS))
        self.assertEqual([x['base_ammo'] for x in e['selected_weapons']],[0,10,5])
        self.assertEqual([x['base_en_cost'] for x in e['selected_weapons']],[0,0,0])
        self.assertEqual([x['name'] for x in e['selected_weapons']],['ビームサーベル','ビームライフル','バルカン'])
        self.assertTrue(e['source_unchanged']); self.assertFalse(e['new_game_execution'])
        self.assertFalse(e['resource_adapter_ready'])
    def test_saved_synthetic_cases(self):
        data=json.loads((r.HERE/'model-cases.json').read_text())
        self.assertEqual(data['kind'],'synthetic host inputs, not natural game observations')
        before=copy.deepcopy(data)
        for case in data['ammo']:
            self.assertEqual(r.consume_ammo(**case['input']),case['expected'])
        for case in data['en']:
            self.assertEqual(r.consume_en(**case['input']),case['expected'])
        self.assertEqual(data,before)

if __name__ == '__main__': unittest.main()
