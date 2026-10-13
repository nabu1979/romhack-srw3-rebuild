"""Second exact HOST profile; original test_resource_shadow remains unchanged."""
from dataclasses import FrozenInstanceError, replace
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import resource_shadow as m
import test_resource_shadow as old


class PositiveENTests(unittest.TestCase):
    def setUp(self):
        self.before, self.results, self.provenance = m.saved_fixture(m.Profile.EN5)
        self.contract = self.make()

    make = old.ContractTests.make
    ready = old.ContractTests.ready
    commit = old.ContractTests.commit
    rejects_without_mutation = old.ContractTests.rejects_without_mutation
    replace_entity = old.ContractTests.replace_entity

    # Run the existing shared invariants on the new profile without rewriting them.
    test_all_binding_numeric_fields_reject_bool_float_null = old.ContractTests.test_all_binding_numeric_fields_reject_bool_float_null
    test_all_result_numeric_fields_reject_bool_float_null = old.ContractTests.test_all_result_numeric_fields_reject_bool_float_null
    test_bound_token_replacement_is_stale_even_with_same_numbers = old.ContractTests.test_bound_token_replacement_is_stale_even_with_same_numbers
    test_changed_current_resource_revision_or_ledger_is_rejected = old.ContractTests.test_changed_current_resource_revision_or_ledger_is_rejected
    test_commit_rejects_before_or_during_presentation = old.ContractTests.test_commit_rejects_before_or_during_presentation
    test_duplicate_entity_tokens_are_rejected = old.ContractTests.test_duplicate_entity_tokens_are_rejected
    test_duplicate_ledger_ids_are_rejected = old.ContractTests.test_duplicate_ledger_ids_are_rejected
    test_duplicate_result_ids_sides_and_reversed_order_are_rejected = old.ContractTests.test_duplicate_result_ids_sides_and_reversed_order_are_rejected
    test_existing_result_id_is_rejected_even_with_new_exchange = old.ContractTests.test_existing_result_id_is_rejected_even_with_new_exchange
    test_native_output_always_rejects = old.ContractTests.test_native_output_always_rejects
    test_new_instance_rejects_inherited_committed_ledger = old.ContractTests.test_new_instance_rejects_inherited_committed_ledger
    test_original_native_or_multiple_writer_ownership_is_rejected = old.ContractTests.test_original_native_or_multiple_writer_ownership_is_rejected
    test_out_of_range_resources_are_rejected = old.ContractTests.test_out_of_range_resources_are_rejected
    test_queue_and_tick_after_commit_are_rejected = old.ContractTests.test_queue_and_tick_after_commit_are_rejected
    test_renaming_exchange_and_results_does_not_bypass_observation_ledger = old.ContractTests.test_renaming_exchange_and_results_does_not_bypass_observation_ledger
    test_result_id_replacement_and_queue_order_have_no_mutation = old.ContractTests.test_result_id_replacement_and_queue_order_have_no_mutation
    test_reused_unit_row_slot_with_different_robot_or_pilot_is_rejected = old.ContractTests.test_reused_unit_row_slot_with_different_robot_or_pilot_is_rejected
    test_revision_overflow_fails_before_any_hp_or_resource_mutation = old.ContractTests.test_revision_overflow_fails_before_any_hp_or_resource_mutation
    test_second_commit_same_object_has_no_mutation = old.ContractTests.test_second_commit_same_object_has_no_mutation
    test_secondary_commit_and_wrong_ordinal_types_are_rejected = old.ContractTests.test_secondary_commit_and_wrong_ordinal_types_are_rejected
    test_sfc_hp_payload_cannot_be_mixed_into_resource_exchange = old.ContractTests.test_sfc_hp_payload_cannot_be_mixed_into_resource_exchange
    test_sfc_or_unknown_provenance_is_rejected = old.ContractTests.test_sfc_or_unknown_provenance_is_rejected
    test_tick_before_queue_and_after_display_are_rejected = old.ContractTests.test_tick_before_queue_and_after_display_are_rejected
    test_unknown_or_wrong_typed_structures_are_rejected = old.ContractTests.test_unknown_or_wrong_typed_structures_are_rejected
    test_unobserved_actions_are_rejected = old.ContractTests.test_unobserved_actions_are_rejected

    def test_exact_success_resources_wait_for_both_displays(self):
        self.assertEqual(self.ready(), [20, 20])
        self.assertEqual(self.contract.snapshot()['resources'], self.before)
        self.assertEqual(self.contract.snapshot()['hp']['display_hp'], (2774, 583))
        receipt = self.commit()
        self.assertEqual(tuple((e.hp, e.en, e.ammo) for e in receipt.state.entities),
            ((2774, 170, m.Ammo.UNMANAGED_FF), (583, 95, m.Ammo.UNMANAGED_FF)))
        self.assertEqual(receipt.state.revision, 1)
        self.assertEqual(tuple(e.revision for e in receipt.state.entities), (1, 1))
        self.assertEqual(receipt.state.applied_exchange_ids, ('fixture:exchange',))
        self.assertEqual(receipt.state.applied_result_ids, tuple(r.result_id for r in self.results))
        self.assertEqual(receipt.state.applied_observation_ids, (self.provenance.observation_id,))
        self.assertEqual(self.contract.snapshot()['hp']['commit_amounts'], (217, 226))

    def test_exact_en_writer_order_owner_and_same_value_stores(self):
        self.ready()
        receipt = self.commit()
        self.assertEqual(receipt.counts, m.Counts(2, 0, 2, 2, 0, 3, 3, 2, 2))
        writes = [e for e in receipt.events if type(e) is m.Write]
        self.assertEqual([(e.loop_side, e.target.side, e.target.unit_index, e.target.raw_row,
                           e.writer, e.width, e.before, e.after, e.same_value) for e in writes], [
            (0, 1, 63, 21, 'commit_hp', 2, 800, 583, False),
            (0, 1, 63, 21, 'primary_en', 2, 95, 95, True),
            (0, 1, 63, 21, 'secondary_en', 2, 95, 95, True),
            (1, 0, 4, 2, 'commit_hp', 2, 3000, 2774, False),
            (1, 0, 4, 2, 'primary_en', 2, 175, 170, False),
            (1, 0, 4, 2, 'secondary_en', 2, 170, 170, True)])
        absent = [e for e in receipt.events if type(e) is m.AbsentWriter]
        self.assertEqual([(e.loop_side, e.target.unit_index, e.writer, e.reason) for e in absent], [
            (0, 4, 'ammo', 'unmanaged_ff'), (0, 4, 'helper_en', 'flag80_suppressed'),
            (1, 63, 'ammo', 'unmanaged_ff'), (1, 63, 'helper_en', 'flag80_suppressed')])

    def test_cost_side_swaps_and_double_charge_are_rejected(self):
        variants = [
            (replace(self.results[0], primary_total_en=0), replace(self.results[1], primary_total_en=5)),
            (self.results[0], replace(self.results[1], primary_total_en=5)),
            (replace(self.results[0], primary_extra_en=5), self.results[1]),
            (replace(self.results[0], secondary_total_en=5), self.results[1]),
            (replace(self.results[0], secondary_extra_en=5), self.results[1])]
        for results in variants:
            self.rejects_without_mutation(lambda: self.make(results=results))
            altered = next(r for r, saved in zip(results, self.results) if r != saved)
            self.rejects_without_mutation(lambda: self.contract.queue(altered))

    def test_only_actor0_total5_and_other_cost_fields_zero_are_admitted(self):
        for side in (0, 1):
            for field in ('primary_total_en', 'primary_extra_en', 'secondary_total_en', 'secondary_extra_en'):
                expected = getattr(self.results[side], field)
                for value in (0, 1, 5, 10, 65535, -1, None, False, 5.0, '5'):
                    if type(value) is int and value == expected:
                        continue
                    with self.subTest(side=side, field=field, value=value):
                        results = list(self.results)
                        results[side] = replace(results[side], **{field: value})
                        self.rejects_without_mutation(lambda: self.make(results=tuple(results)))

    def test_actor_damage_flags_helper_and_target_swaps_rejected(self):
        for side in (0, 1):
            for field in ('acting_side', 'target_side', 'damage', 'flags', 'helper_argument'):
                changed = replace(self.results[side], **{field: getattr(self.results[1 - side], field)})
                results = list(self.results)
                results[side] = changed
                self.rejects_without_mutation(lambda: self.make(results=tuple(results)))

    def test_old_and_new_profiles_cannot_be_mixed(self):
        before0, results0, provenance0 = m.saved_fixture()
        for kwargs in (dict(before=before0), dict(results=results0), dict(provenance=provenance0),
                       dict(results=(self.results[0], results0[1])),
                       dict(results=(results0[0], self.results[1]))):
            self.rejects_without_mutation(lambda: self.make(**kwargs))
        for side in (0, 1):
            mixed = self.replace_entity(side, binding=before0.entities[side].binding)
            self.rejects_without_mutation(lambda: self.make(before=mixed))
        self.rejects_without_mutation(lambda: m.ResourceHandoff('old-mixed', before0, self.results, provenance0))

    def test_partial_getter_provenance_is_never_a_profile(self):
        for provenance in (
            replace(self.provenance, source_path=self.provenance.source_path.replace('clean-mazinger', 'partial-getter')),
            replace(self.provenance, observation_id='fixture:partial-getter:commit1')):
            self.rejects_without_mutation(lambda: self.make(provenance=provenance))

    def test_unobserved_late_global_tuple_rejected_not_used_as_destination(self):
        self.ready()
        for selection in (m.INITIAL_SELECTION, m.LATE_SELECTION, m.Selection((63, 4), (21, 2), (1, 0))):
            current = replace(self.before, latest_selection=selection)
            self.rejects_without_mutation(lambda: self.commit(current))
        self.assertEqual(tuple(b.unit_index for b in self.contract.bindings), (4, 63))
        self.assertEqual(tuple(e.binding.unit_index for e in self.commit().state.entities), (4, 63))

    def test_current_en_not_max_en_and_no_managed_ammo(self):
        self.ready()
        for side in (0, 1):
            for field, value in (('en', 180), ('en', 170), ('en', 0), ('hp', 3000 if side else 2774),
                                 ('ammo', 0), ('ammo', 8), ('ammo', None), ('revision', 1)):
                current = self.replace_entity(side, **{field: value})
                if field != 'revision':
                    self.rejects_without_mutation(lambda: self.make(before=current))
                self.rejects_without_mutation(lambda: self.commit(current))

    def test_different_resolved_row_robot_pilot_slot_and_unit_rejected(self):
        self.ready()
        for side in (0, 1):
            for field in ('side', 'unit_index', 'raw_row', 'weapon_slot', 'ammo_mapping',
                          'raw_robot_word', 'pilot_row_index'):
                binding = self.before.entities[side].binding
                changed = replace(binding, **{field: getattr(binding, field) + 1})
                current = self.replace_entity(side, binding=changed)
                self.rejects_without_mutation(lambda: self.make(before=current))
                self.rejects_without_mutation(lambda: self.commit(current))

    def test_current_numeric_and_selection_types_are_strict(self):
        self.ready()
        for side in (0, 1):
            for field in ('hp', 'en', 'revision'):
                value = getattr(self.before.entities[side], field)
                for bad in (bool(value), float(value), None):
                    self.rejects_without_mutation(lambda: self.commit(self.replace_entity(side, **{field: bad})))
        for field in ('units', 'raw_rows', 'slots'):
            values = getattr(m.POSITIVE_SELECTION, field)
            for bad in (list(values), (float(values[0]), values[1]), (bool(values[0]), values[1]), None):
                current = replace(self.before, latest_selection=replace(m.POSITIVE_SELECTION, **{field: bad}))
                self.rejects_without_mutation(lambda: self.commit(current))

    def test_profile_and_public_exposure_are_immutable(self):
        self.assertIs(self.contract.profile, m.Profile.EN5)
        for field, value in (('profile', m.Profile.EN0), ('provenance', m.SAVED_PROVENANCE),
                             ('before', None), ('results', ()), ('bindings', ()), ('receipt', None)):
            self.rejects_without_mutation(lambda: setattr(self.contract, field, value))
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            self.contract.provenance.source_path = 'partial-getter.json'
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            self.contract.before.entities[0].en = 180
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            self.contract.results[0].primary_total_en = 10
        snapshot = self.contract.snapshot()
        snapshot['hp']['display_hp'] = (0, 0)
        self.assertEqual(self.contract.snapshot()['hp']['display_hp'], (3000, 800))

    def test_old_hp_contract_itself_still_rejects_the_new_pair(self):
        result = m.hp_contract.HPResult('en5', 'right', 800, 217, 'ps1_observed', 2, 'saved_ps1_observation')
        with self.assertRaisesRegex(ValueError, 'Only the recorded PS1 pair'):
            result.validate()


class PositiveSourceTests(unittest.TestCase):
    def setUp(self):
        self.root = m._repo_root()

    def test_verified_positive_factory_and_projection(self):
        fixture = m.saved_fixture(m.Profile.EN5, repo_root=self.root)
        report = m.verify_sources(self.root, m.Profile.EN5)
        self.assertEqual(report['verified_files'], 7)
        self.assertEqual(report['counts']['same_value_en_stores'], 3)
        self.assertFalse(report['late_global_selection_observed'])
        self.assertFalse(report['map_return_proved_by_extractor'])
        self.assertEqual(report['final_fixed_resources'], [
            dict(unit_index=4, hp=2774, en=170, ammo='observed_unmanaged_ff'),
            dict(unit_index=63, hp=583, en=95, ammo='observed_unmanaged_ff')])
        self.assertIs(fixture[2].profile, m.Profile.EN5)

    def test_unknown_and_string_profile_not_accepted(self):
        for profile in ('saved_mazinger_en5', 'partial-getter', None, 5, True, object()):
            with self.subTest(profile=profile):
                with self.assertRaises(ValueError): m.saved_fixture(profile, repo_root=self.root)
                with self.assertRaises(ValueError): m.verify_sources(self.root, profile)

    def _copy_sources(self, root):
        for rel in dict(m.SOURCE_PINS, **m.POSITIVE_SOURCE_PINS):
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root / rel, target)

    def test_each_new_source_hash_mutation_blocks_factory_and_verifier(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            self._copy_sources(root)
            for rel in m.POSITIVE_SOURCE_PINS:
                with self.subTest(path=rel):
                    path = root / rel
                    original = path.read_bytes()
                    path.write_bytes(original + b'\n')
                    with self.assertRaisesRegex(ValueError, 'Saved source hash mismatch'):
                        m.saved_fixture(m.Profile.EN5, repo_root=root)
                    with self.assertRaisesRegex(ValueError, 'Saved source hash mismatch'):
                        m.verify_sources(root, m.Profile.EN5)
                    path.write_bytes(original)

    def test_factory_bad_hp_en_binding_or_result_transcription_is_detected(self):
        fixture = m._positive_fixture_data()
        for field, value in (('hp', 2999), ('en', 180)):
            before = replace(fixture[0], entities=(replace(fixture[0].entities[0], **{field: value}), fixture[0].entities[1]))
            with patch.object(m, '_positive_fixture_data', return_value=(before, fixture[1], fixture[2])):
                with self.assertRaises(ValueError): m.saved_fixture(m.Profile.EN5, repo_root=self.root)
                with self.assertRaises(ValueError): m.verify_sources(self.root, m.Profile.EN5)
        result = replace(fixture[1][0], primary_total_en=10)
        with patch.object(m, '_positive_fixture_data', return_value=(fixture[0], (result, fixture[1][1]), fixture[2])):
            with self.assertRaises(ValueError): m.saved_fixture(m.Profile.EN5, repo_root=self.root)
        binding = replace(fixture[0].entities[0].binding, pilot_row_index=3)
        before = replace(fixture[0], entities=(replace(fixture[0].entities[0], binding=binding), fixture[0].entities[1]))
        with patch.object(m, '_positive_fixture_data', return_value=(before, fixture[1], fixture[2])):
            with self.assertRaises(ValueError): m.saved_fixture(m.Profile.EN5, repo_root=self.root)

    def test_structured_source_semantics_independently_reject_mutations(self):
        # Re-pin only in this negative test to reach semantic checks beyond hash checks.
        variants = [
            ('whole_observer_status', 'partial'), ('whole_observer_valid', False),
            ('commit_count', 2), ('commit_count', True), ('returncode', 6),
            ('reviewed_ui_current_en', 180), ('reviewed_base_weapon_en_cost', 10),
            ('normal_enqueue_count', 1), ('paired_hp_store_count', 1),
            ('map_return_proved_by_extractor', True)]
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            self._copy_sources(root)
            rel = m.POSITIVE_PROVENANCE.source_path
            path = root / rel
            original = json.loads(path.read_text())
            changes = []
            for key, value in variants:
                changed = json.loads(json.dumps(original)); changed[key] = value; changes.append(changed)
            for section, index, key, value in (
                ('actors', 0, 'current_en', 180), ('actors', 0, 'pilot_index', 3),
                ('prepared_descriptors', 0, 'total_en', 0), ('prepared_descriptors', 1, 'total_en', 5),
                ('writers', 2, 'descriptor_side', 1), ('writers', 3, 'before', 175),
                ('writers', 3, 'cost_source', 'secondary_descriptor_total_u16'),
                ('writers', 3, 'raw_index', 22), ('writers', 3, 'cost', 5),
                ('writers', 3, 'post_seq', 35), ('writers', 3, 'same_value_write', False),
                ('helpers', 0, 'ammo_store_executed', True), ('helpers', 0, 'helper_en_store_executed', True),
                ('final_fixed_rows', 0, 'final_en', 165)):
                changed = json.loads(json.dumps(original)); changed[section][index][key] = value; changes.append(changed)
            for index, changed in enumerate(changes):
                with self.subTest(index=index):
                    path.write_text(json.dumps(changed))
                    pins = dict(m.POSITIVE_SOURCE_PINS); pins[rel] = sha256(path.read_bytes()).hexdigest()
                    with patch.object(m, 'POSITIVE_SOURCE_PINS', pins):
                        with self.assertRaises(ValueError): m.saved_fixture(m.Profile.EN5, repo_root=root)

    def test_readme_and_weapon_semantics_independently_reject_mutations(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            self._copy_sources(root)
            prefix = 'analysis/sfc-ps1-rules/ps1/positive-en-handoff/'
            for filename, before, after in (
                ('README.md', '敵HP800→583', '敵HP800→582'),
                ('README.md', 'flags2/3', 'flags3/2'),
                ('README.md', 'helper引数は128/129', 'helper引数は129/128'),
                ('selected-weapon-fields.json', '"base_en": 5', '"base_en": 10')):
                path = root / (prefix + filename)
                original = path.read_bytes()
                path.write_text(original.decode().replace(before, after))
                pins = dict(m.POSITIVE_SOURCE_PINS); pins[prefix + filename] = sha256(path.read_bytes()).hexdigest()
                with patch.object(m, 'POSITIVE_SOURCE_PINS', pins):
                    with self.assertRaises(ValueError): m.saved_fixture(m.Profile.EN5, repo_root=root)
                path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
