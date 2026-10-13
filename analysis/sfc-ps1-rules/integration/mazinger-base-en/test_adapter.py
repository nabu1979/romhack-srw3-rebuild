"""Saved-files-only positive/negative tests for the finite basic-EN HOST branch."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, fields, replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import adapter as m


ROOT = m.repo_root()


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.before, self.action, self.projection = m.saved_fixture(root=ROOT)
        self.shadow = m._load_shadow(ROOT)
        self.ps1_before, self.ps1_results, self.ps1_provenance = self.shadow.saved_fixture(
            self.shadow.Profile.EN5, repo_root=ROOT)
        self.contract = self.make()

    def make(self, **changes):
        kw = dict(exchange_id='fixture:test-base-en', before=self.before, action=self.action,
                  projection=self.projection, conditions=m.declared_host_conditions(), root=ROOT)
        kw.update(changes)
        return m.BaseENHandoff(**kw)

    def rejects(self, fn):
        prior = self.contract.snapshot()
        with self.assertRaises((ValueError, TypeError, AttributeError)):
            fn()
        self.assertEqual(self.contract.snapshot(), prior)
        self.assertEqual(self.ps1_before.entities[0].en, 175)
        self.assertEqual(tuple(e.hp for e in self.ps1_before.entities), (3000, 800))

    def state_entity(self, side=0, **changes):
        entities = list(self.before.entities)
        entities[side] = replace(entities[side], **changes)
        return replace(self.before, entities=tuple(entities))

    def test_one_basic_en_commit_and_only_actor_en_changes(self):
        receipt = self.contract.commit(self.before, commit_ordinal=1)
        self.assertEqual((receipt.write.before, receipt.write.cost, receipt.write.after), (175, 5, 170))
        self.assertEqual(receipt.write.target, self.action.actor)
        self.assertEqual(receipt.write.modeled_en_bits, 8)
        self.assertEqual(tuple((e.hp, e.en) for e in receipt.state.entities), ((3000, 170), (800, 95)))
        self.assertEqual(receipt.state.entities[1], self.before.entities[1])
        self.assertEqual(receipt.state.entities[0], replace(self.before.entities[0], en=170, revision=1))
        self.assertEqual(receipt.state.revision, 1)
        self.assertEqual(receipt.state.applied_exchange_ids, ('fixture:test-base-en',))
        self.assertEqual(receipt.state.applied_result_ids, (self.action.result_id,))
        self.assertEqual(receipt.state.applied_observation_ids, (m.OBSERVATION,))
        self.assertEqual(self.before.entities, self.ps1_before.entities)
        self.assertIs(receipt.state.entities[0].ammo, self.shadow.Ammo.UNMANAGED_FF)
        self.assertFalse(receipt.natural_sfc_observation)
        self.assertIsNone(receipt.natural_total_cost)
        self.assertEqual(receipt.adopted_spec, 'not_confirmed')

    def test_default_unknown_conditions_rejected(self):
        self.rejects(lambda: m.BaseENHandoff('unknown', self.before, self.action, root=ROOT))
        self.rejects(lambda: self.make(conditions=m.Conditions()))

    def test_every_unresolved_condition_rejects_including_defense_eligibility_special(self):
        for field in fields(m.Conditions):
            for bad in (m.Declaration.UNKNOWN, None, False, True, 'none', 0, 1):
                with self.subTest(condition=field.name, value=bad):
                    self.rejects(lambda: self.make(conditions=replace(m.declared_host_conditions(), **{field.name: bad})))

    def test_conditions_are_explicit_artificial_declarations(self):
        for field in fields(m.Conditions):
            self.assertIs(getattr(self.contract.conditions, field.name), m.Declaration.HOST_FIXTURE_ONLY)
        self.assertIn('not_natural_observation', m.Declaration.HOST_FIXTURE_ONLY.value)

    def test_sfc_variant_is_common_projection_and_slots_are_distinct(self):
        self.assertEqual(self.projection.robot_candidates, (36, 37))
        self.assertEqual(self.projection.robot_slots, ((36, 4), (37, 3)))
        self.assertEqual(self.action.actor.weapon_slot, 0)
        self.assertEqual(self.action.actor.raw_robot_word, 30)
        self.assertEqual(self.projection.weapon_id, 34)
        self.assertEqual(self.ps1_results[0].primary_total_en, 5)
        self.assertNotEqual(self.projection.robot_slots[0][1], self.action.actor.weapon_slot)

    def test_exact_variant_or_slot_equality_claim_rejected(self):
        for projection in (replace(self.projection, robot_candidates=(36,)),
                           replace(self.projection, robot_candidates=(37,)),
                           replace(self.projection, robot_slots=((36, 0), (37, 0))),
                           replace(self.projection, mapping_kind='one_to_one'),
                           replace(self.projection, robot_candidates=(37, 36))):
            self.rejects(lambda: self.make(projection=projection))

    def test_arbitrary_sfc_cost_weapon_or_old_hand_beam_rejected(self):
        for field, values in (('base_en', (0, 4, 10, 20, 21, 25, 255, 256, -1, None, False, 5.0)),
                              ('weapon_id', (120, 323, 0, None, False, 34.0))):
            for value in values:
                self.rejects(lambda: self.make(projection=replace(self.projection, **{field: value})))

    def test_projection_container_types_rejected(self):
        for projection in (replace(self.projection, robot_candidates=[36, 37]),
                           replace(self.projection, robot_candidates=(36.0, 37)),
                           replace(self.projection, robot_slots=([36, 4], (37, 3))),
                           replace(self.projection, robot_slots=((36, 4.0), (37, 3)))):
            self.rejects(lambda: self.make(projection=projection))

    def test_original_ps1_state_cannot_be_committed_as_candidate(self):
        self.rejects(lambda: self.contract.commit(self.ps1_before, commit_ordinal=1))
        self.rejects(lambda: self.make(before=self.ps1_before))

    def test_ps1_consumed_state_cannot_create_candidate_or_be_debited_again(self):
        for changes in ({'en': 170}, {'hp': 2774}, {'en': 170, 'hp': 2774, 'revision': 1}):
            after = replace(self.ps1_before, entities=(replace(self.ps1_before.entities[0], **changes),
                                                       self.ps1_before.entities[1]))
            self.rejects(lambda: m.saved_fixture(root=ROOT, source_before=after))
            self.rejects(lambda: self.contract.commit(after, commit_ordinal=1))
        ledger_after = replace(self.ps1_before, applied_observation_ids=(m.OBSERVATION,))
        self.rejects(lambda: m.saved_fixture(root=ROOT, source_before=ledger_after))

    def test_exact_saved_before_can_be_projected_without_mutating_it(self):
        candidate, action, common = m.saved_fixture(root=ROOT, source_before=self.ps1_before)
        self.assertEqual(candidate, self.before)
        self.assertEqual((action, common), (self.action, self.projection))
        self.assertEqual(self.ps1_before.entities[0].en, 175)

    def test_candidate_cannot_enter_original_resource_contract(self):
        self.rejects(lambda: self.shadow.ResourceHandoff('wrong-branch', self.before,
                                                         self.ps1_results, self.ps1_provenance))

    def test_double_commit_same_instance_rejected_without_mutation(self):
        receipt = self.contract.commit(self.before, commit_ordinal=1)
        for current in (self.before, receipt.state):
            self.rejects(lambda: self.contract.commit(current, commit_ordinal=1))

    def test_fresh_instance_with_latest_ledger_rejects_same_or_renamed_exchange(self):
        receipt = self.contract.commit(self.before, commit_ordinal=1)
        for exchange_id in (self.contract.exchange_id, 'fixture:renamed'):
            self.rejects(lambda: self.make(before=receipt.state, exchange_id=exchange_id))

    def test_observation_ledger_survives_renamed_result_attempt(self):
        receipt = self.contract.commit(self.before, commit_ordinal=1)
        renamed = replace(self.action, result_id='fixture:renamed-result')
        self.rejects(lambda: self.make(before=receipt.state, action=renamed, exchange_id='fixture:renamed'))
        self.rejects(lambda: self.make(action=renamed))

    def test_single_primary_commit_ordinal_is_strict(self):
        for ordinal in (0, 2, -1, None, True, 1.0, '1'):
            self.rejects(lambda: self.contract.commit(self.before, commit_ordinal=ordinal))

    def test_stale_current_en_hp_ammo_revision_or_entity_identity_rejected(self):
        for side in (0, 1):
            for field, value in (('en', 170), ('hp', 0), ('ammo', None), ('revision', 1)):
                changed = self.state_entity(side, **{field: value})
                self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
            changed = self.state_entity(side, binding=replace(self.before.entities[side].binding,
                                                              entity_token='fixture:reused'))
            self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
        for revision in (1, m.MAX_REVISION, -1, True, 0.0, None):
            self.rejects(lambda: self.contract.commit(replace(self.before, revision=revision), commit_ordinal=1))

    def test_every_binding_field_and_alternate_target_rejected(self):
        for side in (0, 1):
            binding = self.before.entities[side].binding
            for field in ('side', 'unit_index', 'raw_row', 'weapon_slot', 'ammo_mapping',
                          'raw_robot_word', 'pilot_row_index'):
                for value in (getattr(binding, field) + 1, None, False, float(getattr(binding, field))):
                    changed = self.state_entity(side, binding=replace(binding, **{field: value}))
                    self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
        self.rejects(lambda: self.make(action=replace(self.action, target=self.action.actor)))
        self.rejects(lambda: self.make(action=replace(self.action, actor=self.action.target)))

    def test_wrong_unknown_or_unsuccessful_action_rejected(self):
        for kind in ('miss', 'cancel', 'defend', 'special', None, True):
            self.rejects(lambda: self.make(action=replace(self.action, action_kind=kind)))
        self.rejects(lambda: self.make(action=self.ps1_results[0]))
        self.rejects(lambda: self.make(action=replace(self.action, observation_id='unknown')))

    def test_uint8_en_and_numeric_types_enforced(self):
        for side in (0, 1):
            for value in (-1, 0, 180, 256, 65535, None, False, float(self.before.entities[side].en)):
                changed = self.state_entity(side, en=value)
                self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
            for value in (-1, None, False, 0.0):
                changed = self.state_entity(side, revision=value)
                self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
        self.assertEqual(self.before.entities[0].en, 175)

    def test_original_native_or_shared_writers_rejected(self):
        for owners in (('host-shadow',), ('original-ps1',), ('native',), (), None,
                       ('host-sfc-basic-en-only', 'original-ps1'), ['host-sfc-basic-en-only']):
            changed = replace(self.before, writer_owners=owners)
            self.rejects(lambda: self.make(before=changed))
            self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))

    def test_ledgers_cannot_be_missing_duplicated_or_stale(self):
        for field in ('applied_exchange_ids', 'applied_result_ids', 'applied_observation_ids'):
            for ledger in (None, [], ('a', 'a'), ('',), (None,), ('older',)):
                changed = replace(self.before, **{field: ledger})
                self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
                self.rejects(lambda: self.make(before=changed))
        for field, value in (('applied_exchange_ids', self.contract.exchange_id),
                             ('applied_result_ids', self.action.result_id),
                             ('applied_observation_ids', m.OBSERVATION)):
            self.rejects(lambda: self.make(before=replace(self.before, **{field: (value,)})))

    def test_profile_branch_and_selection_cannot_change_destination(self):
        for changed in (replace(self.before, branch='ps1'),
                        replace(self.before, latest_selection=self.shadow.LATE_SELECTION),
                        replace(self.before, entities=tuple(reversed(self.before.entities))),
                        replace(self.before, entities=list(self.before.entities))):
            self.rejects(lambda: self.contract.commit(changed, commit_ordinal=1))
        old_before, old_results, old_source = self.shadow.saved_fixture()
        self.rejects(lambda: m.saved_fixture(root=ROOT, source_before=old_before))

    def test_public_values_are_frozen_and_snapshot_is_not_state(self):
        for obj, field, value in ((self.before, 'revision', 99),
                                  (self.action, 'result_id', 'other'),
                                  (self.projection, 'base_en', 25),
                                  (self.contract.conditions, 'no_special_behavior', m.Declaration.UNKNOWN)):
            with self.assertRaises((FrozenInstanceError, AttributeError)):
                setattr(obj, field, value)
        for field in ('before', 'action', 'projection', 'conditions', 'exchange_id', 'receipt'):
            self.rejects(lambda: setattr(self.contract, field, None))
        snap = self.contract.snapshot()
        snap['state'] = None
        self.assertEqual(self.contract.snapshot()['state'], self.before)

    def test_unknown_input_types_rejected(self):
        for field in ('before', 'action', 'projection', 'conditions'):
            for value in (None, {}, 'unknown', True):
                self.rejects(lambda: self.make(**{field: value}))
        for value in (None, '', '   ', True, 1):
            self.rejects(lambda: self.make(exchange_id=value))

    def test_native_output_always_rejected(self):
        with self.assertRaises(self.shadow.MissingEvidence): self.contract.native_output()
        self.contract.commit(self.before, commit_ordinal=1)
        with self.assertRaises(self.shadow.MissingEvidence): self.contract.native_output()

    def test_report_uses_independent_before_branches_and_retains_unknowns(self):
        report = m.check(ROOT)
        self.assertEqual(report['comparison'], dict(shared_ps1_before_en=175,
            saved_ps1_receipt_after_en=170, conditional_sfc_candidate_after_en=170,
            independent_branches=True, equality_proves_natural_total=False))
        self.assertEqual(report['candidate']['hp_before'], report['candidate']['hp_after'])
        self.assertFalse(report['candidate']['enemy_sfc_rule_evaluated'])
        self.assertFalse(report['original_ps1_profile_modified'])
        self.assertFalse(report['native_output_available'])
        self.assertIsNone(report['natural_sfc_current_en'])
        self.assertIsNone(report['natural_sfc_total_en'])
        self.assertEqual(report['adopted_spec'], 'not_confirmed')


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.mapping = json.loads((m.HERE / 'mapping-evidence.json').read_text())

    def test_all_saved_pins_and_semantic_projections_verified(self):
        result = m.verify_sources(ROOT)
        self.assertEqual(result['adapter_pins'], 6)
        self.assertEqual(result['saved_ps1_source_files'], 7)
        self.assertIsNone(result['sfc_robot_variant'])

    def test_mapping_hash_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'mapping-evidence.json'
            path.write_text(json.dumps(self.mapping) + '\n')
            with self.assertRaisesRegex(ValueError, 'mapping source hash'):
                m.verify_sources(ROOT, evidence_dir=td)

    def test_each_repo_source_hash_tamper_rejected_before_loading(self):
        for path in m.SOURCE_PINS:
            pins = dict(m.SOURCE_PINS)
            pins[path] = '0' * 64
            with patch.object(m, 'SOURCE_PINS', pins):
                with self.assertRaises(ValueError): m.verify_sources(ROOT)

    def test_mapping_semantic_projection_is_independent_of_hash(self):
        for section, field, value in (
                ('ps1_saved_observation', 'current_en_before', 180),
                ('ps1_saved_observation', 'base_en', 5.0),
                ('ps1_saved_observation', 'robot_id', 36),
                ('sfc_weapon', 'base_en_cost', 25),
                ('sfc_weapon', 'base_en_field_offset', 9),
                ('sfc_weapon', 'record9_threshold', None),
                ('comparison', 'sfc_robot_id', 36),
                ('comparison', 'sfc_slot', 4),
                ('comparison', 'natural_sfc_total_en_cost', 5),
                ('comparison', 'robot_variant_correspondence_established', True)):
            changed = deepcopy(self.mapping)
            changed[section][field] = value
            with self.assertRaises(ValueError): m._verify_mapping(changed)
        for index in (0, 1):
            for field, value in (('weapon_id', 323), ('slot', 0), ('ammo_group', 0),
                                  ('conditional_tail_bit15', True), ('natural_runtime_selected', True)):
                changed = deepcopy(self.mapping)
                changed['sfc_mounted_candidates'][index][field] = value
                with self.assertRaises(ValueError): m._verify_mapping(changed)

    def test_sfc_base_route_defender_owner_and_natural_unknown_projections(self):
        common = json.loads((ROOT / m.SFC).read_text())
        flag = json.loads((ROOT / m.SURCHARGE / 'flag-evidence.json').read_text())
        order = json.loads((ROOT / m.SURCHARGE / 'order-evidence.json').read_text())
        m._verify_sfc_route(common, flag, order)
        wrong = deepcopy(common); wrong['chain']['record_cost_offset'] = 9
        with self.assertRaises(ValueError): m._verify_sfc_route(wrong, flag, order)
        wrong = deepcopy(flag); wrong['primary_attack']['cost_owner'] = 'attacker pays base5 plus20'
        with self.assertRaises(ValueError): m._verify_sfc_route(common, wrong, order)
        wrong = deepcopy(order); wrong['weapon323_total_natural_cost'] = 25
        with self.assertRaises(ValueError): m._verify_sfc_route(common, flag, wrong)

    def test_ps1_receipt_semantics_reject_other_target_double_cost_and_wrong_before(self):
        shadow = m._load_shadow(ROOT)
        ps1 = shadow.verify_sources(ROOT, shadow.Profile.EN5)
        receipt = json.loads((ROOT / m.SHADOW / 'results.json').read_text())
        for field, value in (('before', 170), ('after', 165), ('unit_index', 63),
                              ('raw_row', 21), ('writer', 'secondary_en'), ('width', 1),
                              ('same_value', True)):
            changed = deepcopy(receipt)
            changed['profiles'][1]['host_receipt_writes'][4][field] = value
            with self.assertRaises(ValueError): m._verify_ps1_receipt(changed, ps1, shadow)

    def test_shared_sfc_value_does_not_admit_another_weapon_or_native_claim(self):
        for field, value in (('native_adapter_ready', True), ('design_adoption', True),
                              ('new_cpu_execution', True), ('schema_version', True)):
            changed = deepcopy(self.mapping); changed[field] = value
            with self.assertRaises(ValueError): m._verify_mapping(changed)


if __name__ == '__main__':
    unittest.main()
