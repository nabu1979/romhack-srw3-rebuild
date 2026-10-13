import json
import unittest
import ammo_chain as a

class AmmoTests(unittest.TestCase):
    def test_pins(self): self.assertEqual(a.verify_pins(),7)
    def test_selected_mapping(self): self.assertEqual([a.mapped_index(x) for x in (0,1,2)],[255,0,1])
    def test_bounded_mapping(self): self.assertEqual([a.mapped_index(x) for x in range(1,19)],list(range(18)))
    def test_condition_flags_not_guessed(self):
        for x in (19,63,64,128,255):
            with self.assertRaises(ValueError): a.mapped_index(x)
    def test_capacity_mask(self):
        self.assertEqual(a.capacity_word(65535,10),0x815F)
        self.assertEqual(a.capacity_read(a.capacity_word(65535,10)),10)
    def test_capacity_all_bytes(self):
        for n in range(256):
            for prior in (0,0x801F,0x7FE0,65535):
                w=a.capacity_word(prior,n)
                self.assertEqual(a.capacity_read(w),n)
                self.assertEqual(w&0x801F,prior&0x801F)
    def test_initialization_gate(self):
        self.assertEqual(a.initialize_count(0,a.capacity_word(0,10),True),{'written':True,'value':10})
        self.assertEqual(a.initialize_count(0,a.capacity_word(0,10),False),{'written':False,'value':None})
        self.assertEqual(a.initialize_count(255,0,True),{'written':False,'value':None})
    def test_initializer_store_is_byte(self): self.assertEqual(a.initialize_count(0,0x7FE0,True)['value'],255)
    def test_storage_offsets(self):
        self.assertEqual(a.ammo_relative_offset(0,0),266)
        self.assertEqual(a.ammo_relative_offset(5,1),357)
        self.assertIsNone(a.ammo_relative_offset(5,255))
    def test_zero_gate(self): self.assertEqual(a.resource_gate(0,0,0,0,100,0),{'flags':4096,'reasons':1,'full_weapon_usable':None})
    def test_en_gate(self): self.assertEqual(a.resource_gate(0,0,255,None,5,6)['reasons'],2)
    def test_combined_gate_preserves_bits(self): self.assertEqual(a.resource_gate(4,128,0,0,5,6),{'flags':4100,'reasons':131,'full_weapon_usable':None})
    def test_equality_en_pass(self): self.assertEqual(a.resource_gate(0,0,0,1,5,5)['flags'],0)
    def test_no_clear_prior_denial(self): self.assertEqual(a.resource_gate(4096,3,0,1,5,0)['flags'],4096)
    def test_unmanaged_skips_only_ammo(self): self.assertEqual(a.resource_gate(0,0,255,None,0,1)['reasons'],2)
    def test_commit_bit80_suppresses_en(self): self.assertEqual(a.consume(0,10,100,20,0x81),{'count':9,'en':100,'count_written':True,'en_written':False})
    def test_without_bit80_writes_en(self): self.assertEqual(a.consume(0,10,100,20,1)['en'],80)
    def test_zero_count_wrap(self): self.assertEqual(a.consume(0,0,100,0,0x81)['count'],255)
    def test_en_wrap_without_bit80(self): self.assertEqual(a.consume(255,None,2,5,0)['en'],65533)
    def test_unmanaged_count_no_store(self): self.assertFalse(a.consume(255,None,2,0,0x80)['count_written'])
    def test_not_idempotent(self):
        one=a.consume(0,10,100,0,0x81)
        self.assertEqual(a.consume(0,one['count'],one['en'],0,0x81)['count'],8)
    def test_invalid_values(self):
        for bad in (None,True,'0',-1,256):
            with self.assertRaises(ValueError): a.mapped_index(bad)
            with self.assertRaises(ValueError): a.consume(0,bad,100,0,0x81)
        for bad in (18,254):
            with self.assertRaises(ValueError): a.consume(bad,1,100,0,0x81)
        for bad in (None,False,-1,65536):
            with self.assertRaises(ValueError): a.consume(0,1,bad,0,0x81)
        with self.assertRaises(ValueError): a.consume(0,1,100,0,0x92)
        with self.assertRaises(ValueError): a.consume(255,0,100,0,0x80)
    def test_saved_evidence(self):
        e=json.loads((a.HERE/'evidence.json').read_text())
        self.assertEqual(e['instruction_gate_count'],len(a.ANCHORS))
        self.assertEqual([w['base_capacity'] for w in e['selected_weapons']],[0,10,5])
        self.assertEqual([w['mapped_ammo_index'] for w in e['selected_weapons']],[255,0,1])
        self.assertTrue(e['source_unchanged']); self.assertFalse(e['resource_adapter_ready'])
    def test_sfc_boundary_difference(self):
        s=a.module('sfc_resource',a.HERE.parent/'sfc-resource-chain/resource_chain.py')
        self.assertEqual(s.consume_ammo(0x38,0,10)['ammo_word'],0)
        self.assertEqual(a.consume(0,0,100,0,0x81)['count'],255)
        self.assertEqual(s.consume_en(2,5),0)
        self.assertEqual(a.consume(255,None,2,5,0)['en'],65533)
    def test_sfc_selected_base_matches_only(self):
        s=json.loads((a.HERE.parent/'sfc-resource-chain/evidence.json').read_text())
        p=json.loads((a.HERE/'evidence.json').read_text())
        self.assertEqual([x['base_ammo'] for x in s['selected_weapons']],[x['base_capacity'] for x in p['selected_weapons']])
    def test_hp_contract_remains_blocked(self):
        assessment=a.assess_hp_contract()
        self.assertTrue(assessment['can_add_independent_synthetic_resource_projection'])
        self.assertFalse(assessment['can_enable_native_or_integrated_resource_commit'])
        self.assertFalse(assessment['existing_hp_contract_modified'])
        self.assertEqual(assessment,json.loads((a.HERE/'contract-assessment.json').read_text()))

if __name__=='__main__': unittest.main()
