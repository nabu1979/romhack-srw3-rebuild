"""Synthetic arithmetic and saved static-evidence checks, no game inputs needed."""
from pathlib import Path
import json
import unittest
import en_chain as e

HERE = Path(__file__).resolve().parent

class ENChain(unittest.TestCase):
    def test_source_pins(self):
        self.assertEqual(e.verify_pins(), 5)

    def test_little_endian_width(self):
        for low, high, result in [(0, 0, 0), (1, 0, 1), (0, 1, 256), (0x34, 0x12, 0x1234), (255, 255, 65535)]:
            self.assertEqual(e.weapon_en_field(low, high), result)

    def test_field_refuses_nonbyte(self):
        for value in (True, 1.0, None, -1, 256):
            with self.assertRaises(ValueError): e.weapon_en_field(value, 0)

    def test_additive_not_replacement(self):
        self.assertEqual(e.descriptor_contribution(3, 99, 7, special_mode=255, action=0),
                         {'total': 10, 'mirror': 10, 'weapon_contribution_applied': True})

    def test_descriptor_wrap_not_saturation(self):
        self.assertEqual(e.descriptor_contribution(65530, 0, 10, special_mode=255, action=1)['total'], 4)

    def test_special_mode_skip_preserves_both_fields(self):
        self.assertEqual(e.descriptor_contribution(3, 99, 7, special_mode=0, action=0),
                         {'total': 3, 'mirror': 99, 'weapon_contribution_applied': False})

    def test_three_action_sentinels_skip(self):
        for action in (251, 252, 253):
            self.assertFalse(e.descriptor_contribution(3, 99, 7, special_mode=255, action=action)['weapon_contribution_applied'])

    def test_action_domain_is_not_usability(self):
        for action in (18, 254, 255, True, 1.0):
            with self.assertRaises(ValueError): e.descriptor_contribution(0, 0, 0, special_mode=255, action=action)

    def test_total_width_is_u16(self):
        for value in (-1, 65536, False, 0.0):
            with self.assertRaises(ValueError): e.descriptor_contribution(value, 0, 0, special_mode=255, action=0)

    def test_selected_zero_cost_preserves_existing_total(self):
        for slot in (0, 1, 2):
            result = e.descriptor_contribution(5, 0, 0, special_mode=255, action=slot)
            self.assertEqual((result['total'], result['mirror']), (5, 5))

    def test_distinct_rows(self):
        source = {4: 100, 7: 200}
        result = e.en_store_pair(source, 4, 7, 7, 3)
        self.assertEqual(result['state'], {4: 93, 7: 197})
        self.assertEqual(source, {4: 100, 7: 200})

    def test_aliased_roles_charge_sequentially(self):
        result = e.en_store_pair({4: 100}, 4, 4, 7, 3)
        self.assertEqual(result['state'], {4: 90})
        self.assertEqual(result['stores'][1]['before'], 93)

    def test_no_local_clamp(self):
        self.assertEqual(e.en_store_pair({4: 2}, 4, 4, 5, 1)['state'], {4: 65532})

    def test_zero_still_two_store_operations(self):
        result = e.en_store_pair({4: 100}, 4, 4, 0, 0)
        self.assertEqual(result['state'], {4: 100})
        self.assertEqual(len(result['stores']), 2)

    def test_not_idempotent_or_once_guarantee(self):
        first = e.en_store_pair({4: 100}, 4, 4, 7, 3)['state']
        self.assertEqual(e.en_store_pair(first, 4, 4, 7, 3)['state'], {4: 80})

    def test_missing_row_refused(self):
        with self.assertRaises(ValueError): e.en_store_pair({4: 100}, 4, 7, 0, 0)

    def test_secondary_is_byte(self):
        for value in (-1, 256, True, 1.0):
            with self.assertRaises(ValueError): e.en_store_pair({4: 100}, 4, 4, 0, value)

    def test_current_en_and_row_types(self):
        for data in ({True: 100}, {4: -1}, {4: 65536}, {4: 100.0}, {}):
            with self.assertRaises(ValueError): e.en_store_pair(data, 4, 4, 0, 0)

    def test_modular_subtraction_property(self):
        for current in (0, 1, 100, 65535):
            for total in (0, 1, 99, 65535):
                for secondary in (0, 1, 255):
                    self.assertEqual(e.en_store_pair({4: current}, 4, 4, total, secondary)['state'][4],
                                     (current - total - secondary) % 65536)

    def test_saved_static_chain(self):
        saved = json.loads((HERE / 'evidence.json').read_text())
        self.assertEqual(saved['instruction_gate_count'], sum(map(len, e.ANCHORS.values())))
        self.assertEqual([x['base_weapon_en_cost'] for x in saved['selected_weapons']], [0, 0, 0])
        self.assertEqual(saved['chain']['source_offset'], '0x0d')
        self.assertEqual(saved['chain']['effective_weapon_offset'], '0x0a')
        self.assertTrue(all(x['total_battle_en_cost'] is None and x['ammo_cost'] is None and x['usable_now'] is None for x in saved['selected_weapons']))
        self.assertFalse(saved['resource_adapter_ready'])
        self.assertFalse(saved['new_cpu_execution'])

    def test_saved_model_examples(self):
        saved = json.loads((HERE / 'model-cases.json').read_text())
        for case in saved['store_pairs']:
            states = {int(k): v for k, v in case['input']['current_en'].items()}
            result = e.en_store_pair(states, **{k: v for k, v in case['input'].items() if k != 'current_en'})
            self.assertEqual(json.loads(json.dumps(result)), case['output'])

if __name__ == '__main__':
    unittest.main()
