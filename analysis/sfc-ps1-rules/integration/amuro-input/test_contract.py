"""Negative controls for documentation schema; never opens original game inputs."""
import copy
import json
import unittest
from validate_contract import HERE, source_bytes, validate

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = json.loads((HERE/'input-contract.json').read_text())
        cls.contents = source_bytes(cls.base)
    def setUp(self):
        self.doc = copy.deepcopy(self.base)
    def fact(self, key):
        return next(x for x in self.doc['facts'] if x['id'] == key)
    def reject(self):
        with self.assertRaises((ValueError, KeyError)):
            validate(self.doc, self.contents)
    def test_saved_transcription(self):
        result = validate(self.doc, self.contents)
        self.assertEqual(result['gaps'],10)
        self.assertFalse(result['new_original_execution'])
    def test_changed_value(self):
        self.fact('beam_rifle_sfc_base_power')['value']=551
        self.reject()
    def test_changed_source(self):
        bad = dict(self.contents); bad['named'] += b'\n'
        with self.assertRaises(ValueError): validate(self.doc,bad)
    def test_wrong_source_hash(self):
        self.doc['sources']['named']['git_blob_sha']='0'*40
        self.reject()
    def test_source_path_escape(self):
        self.doc['sources']['named']['path']='../../outside.json'
        self.reject()
    def test_known_without_locator(self):
        del self.fact('beam_rifle_sfc_base_power')['json_pointer']
        self.reject()
    def test_unknown_filled(self):
        self.doc['gaps'][0]['value']=181
        self.reject()
    def test_missing_gap(self):
        self.doc['gaps'].pop()
        self.reject()
    def test_duplicate_fact(self):
        self.doc['facts'].append(copy.deepcopy(self.doc['facts'][0]))
        self.reject()
    def test_missing_weapon(self):
        self.doc['facts']=[x for x in self.doc['facts'] if x['id'] != 'vulcan_sfc_stat_id']
        self.reject()
    def test_natural_claim(self):
        self.doc['scope']['natural_integration_proven']=True
        self.reject()
    def test_fixture_reclassified(self):
        self.fact('L8_expected_sfc_core')['evidence_class']='saved_cpu_result'
        self.reject()
    def test_variant_merged(self):
        self.fact('global_variant_mapping_selected')['value']=True
        self.reject()
    def test_raw_hit_copied(self):
        self.fact('beam_saber_ps1_signed_correction')['value']=130
        self.reject()
    def test_weapon_decision_downgraded(self):
        self.fact('weapon_upgrade_exclusion')['evidence_class']='saved_static_result'
        self.reject()
    def test_text_changed(self):
        self.fact('L8_original_sfc_execution')['value']='natural battle complete'
        self.reject()
    def test_input_revision_changed(self):
        self.doc['evidence_commit']='0'*40
        self.reject()

if __name__ == '__main__':
    unittest.main()
