"""Tests of selected scalar contracts and explicit unknown boundaries, no game."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
import weapon_fields as w

HERE = Path(__file__).resolve().parent

class WeaponFields(unittest.TestCase):
    def setUp(self):
        self.e = json.loads((HERE / 'evidence.json').read_text())

    def test_saved_values(self):
        self.assertEqual(w.validate(self.e), {'selected_weapons': 3, 'read_scalar_count': 15, 'resource_adapter_ready': False})

    def test_source_pins(self):
        self.assertEqual(w.verify_pins(), 7)

    def test_original_hash_claim_refused(self):
        e = deepcopy(self.e); e['source_sha256']['ps1'] = '0' * 64
        with self.assertRaises(ValueError): w.validate(e)

    def test_zero_ammo_is_not_unlimited(self):
        row = self.e['weapons'][0]
        self.assertEqual(row['sfc']['ammo_labeled_raw'], 0)
        self.assertIsNone(row['unresolved']['sfc_ammo_zero_rule'])
        self.assertIsNone(row['resource_delta'])

    def test_zero_qualification_is_not_unrestricted(self):
        for row in self.e['weapons']:
            self.assertEqual(row['ps1']['qualification_candidate_raw'], 0)
            self.assertIsNone(row['unresolved']['ps1_use_qualification'])
            self.assertIsNone(row['use_allowed'])

    def test_role_not_type_name(self):
        self.assertEqual([r['ps1']['pilot_attack_selector'] for r in self.e['weapons']], [0, 1, 1])
        self.assertTrue(all(r['unresolved']['ps1_weapon_type_label'] is None for r in self.e['weapons']))

    def test_environment_roles(self):
        self.assertEqual(w.environment_owner(1), 'defender')
        self.assertEqual(w.environment_owner(0), 'attacker')
        self.assertEqual([r['ps1']['environment_owner_role'] for r in self.e['weapons']], ['defender', 'attacker', 'attacker'])

    def test_only_selected_role_domain(self):
        for v in (True, False, 0.0, '1', None, -1, 2, 3):
            with self.assertRaises(ValueError): w.environment_owner(v)
            with self.assertRaises(ValueError): w.attack_operand(v)

    def test_missing_or_extra_weapon_refused(self):
        for rows in (self.e['weapons'][:2], self.e['weapons'] + [self.e['weapons'][0]]):
            e = deepcopy(self.e); e['weapons'] = rows
            with self.assertRaises(ValueError): w.validate(e)

    def test_cross_version_id_copy_refused(self):
        e = deepcopy(self.e); e['weapons'][0]['sfc_id'] = 1
        with self.assertRaises(ValueError): w.validate(e)

    def test_float_and_boolean_not_scalar(self):
        for value in (0.0, False):
            e = deepcopy(self.e); e['weapons'][0]['sfc']['ammo_labeled_raw'] = value
            with self.assertRaises(ValueError): w.validate(e)

    def test_selector_change_refused(self):
        e = deepcopy(self.e); e['weapons'][0]['ps1']['pilot_attack_selector'] = 1
        with self.assertRaises(ValueError): w.validate(e)

    def test_role_swap_refused(self):
        e = deepcopy(self.e); e['weapons'][0]['ps1']['environment_owner_role'] = 'attacker'
        with self.assertRaises(ValueError): w.validate(e)

    def test_invented_semantics_refused(self):
        for key, value in [('sfc_ammo_zero_rule', 'unlimited'), ('sfc_ammo_per_use', 1), ('ps1_en_cost', 0), ('ps1_use_qualification', 'none')]:
            e = deepcopy(self.e); e['weapons'][0]['unresolved'][key] = value
            with self.assertRaises(ValueError): w.validate(e)

    def test_unproven_gameplay_refused(self):
        for key, value in [('use_allowed', True), ('resource_delta', 0)]:
            e = deepcopy(self.e); e['weapons'][0][key] = value
            with self.assertRaises(ValueError): w.validate(e)

    def test_unknown_schema_not_silently_completed(self):
        e = deepcopy(self.e); del e['weapons'][0]['unresolved']['sfc_en_cost']
        with self.assertRaises(ValueError): w.validate(e)

    def test_readiness_not_promoted(self):
        for key in ('natural_input_proven', 'resource_adapter_ready', 'new_game_execution'):
            e = deepcopy(self.e); e[key] = True
            with self.assertRaises(ValueError): w.validate(e)

    def test_added_semantic_field_refused(self):
        e = deepcopy(self.e); e['weapons'][0]['ps1']['use_qualification'] = 'unrestricted'
        with self.assertRaises(ValueError): w.validate(e)

    def test_changed_schema_refused(self):
        for v in (2, True, 1.0):
            e = deepcopy(self.e); e['schema_version'] = v
            with self.assertRaises(ValueError): w.validate(e)
        e = deepcopy(self.e); e['all_weapons_ready'] = True
        with self.assertRaises(ValueError): w.validate(e)

    def test_changed_identity_refused(self):
        for key, value in [('name', 'unknown'), ('sfc_record_file', '0x0'), ('ps1_record_file', '0x0')]:
            e = deepcopy(self.e); e['weapons'][0][key] = value
            with self.assertRaises(ValueError): w.validate(e)

    def test_changed_mount_refused(self):
        for key, value in [('slot', 1), ('slot', False), ('weapon_id', 52)]:
            e = deepcopy(self.e); e['selected_mounts']['ps1'][0][key] = value
            with self.assertRaises(ValueError): w.validate(e)

    def test_changed_layout_refused(self):
        for key, value in [('offset', '0x08'), ('width', 2), ('width', True), ('width', 1.0)]:
            e = deepcopy(self.e); e['layout']['sfc']['ammo_labeled_raw'][key] = value
            with self.assertRaises(ValueError): w.validate(e)

if __name__ == '__main__':
    unittest.main()
