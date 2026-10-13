"""Self-authored host fixtures only. No original assets or emulator is opened."""
from dataclasses import FrozenInstanceError, fields, replace
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import resource_shadow as m


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.before, self.results, self.provenance = m.saved_fixture()
        self.contract = self.make()

    def make(self, **changes):
        args = dict(exchange_id='fixture:exchange', before=self.before,
                    results=self.results, provenance=self.provenance)
        args.update(changes)
        return m.ResourceHandoff(**args)

    def ready(self, contract=None):
        contract = contract or self.contract
        counts = []
        for result in contract.results:
            contract.queue(result)
            steps = 0
            while contract.snapshot()['hp']['active'] is not None:
                contract.tick_display()
                steps += 1
            counts.append(steps)
        return counts

    def commit(self, current=None, ordinal=1, contract=None):
        return (contract or self.contract).commit_shadow(
            self.before if current is None else current, commit_ordinal=ordinal)

    def rejects_without_mutation(self, call, contract=None):
        contract = contract or self.contract
        before = contract.snapshot()
        with self.assertRaises((ValueError, AttributeError, TypeError)):
            call()
        self.assertEqual(before, contract.snapshot())

    def replace_entity(self, index, **changes):
        entities = list(self.before.entities)
        entities[index] = replace(entities[index], **changes)
        return replace(self.before, entities=tuple(entities))

    def test_positive_pair_display_then_commit(self):
        self.assertEqual(self.ready(), [21, 21])
        self.assertEqual(self.contract.snapshot()['hp']['display_hp'], (474, 564))
        self.assertEqual(self.contract.snapshot()['resources'], self.before)
        receipt = self.commit()
        self.assertEqual(tuple((e.hp, e.en, e.ammo) for e in receipt.state.entities),
                         ((474, 91, m.Ammo.UNMANAGED_FF), (564, 80, 7)))
        self.assertEqual(receipt.state.revision, 1)
        self.assertEqual(tuple(e.revision for e in receipt.state.entities), (1, 1))
        self.assertEqual(self.contract.snapshot()['hp']['commit_amounts'], (336, 326))
        self.assertEqual(receipt.state.applied_exchange_ids, ('fixture:exchange',))
        self.assertEqual(receipt.state.applied_result_ids, tuple(r.result_id for r in self.results))
        self.assertEqual(receipt.state.applied_observation_ids, (self.provenance.observation_id,))

    def test_receipt_distinguishes_changed_same_value_and_absent_writers(self):
        self.ready()
        receipt = self.commit()
        self.assertEqual(receipt.counts, m.Counts(2, 1, 2, 2, 0, 3, 4, 1, 2))
        writes = [e for e in receipt.events if type(e) is m.Write]
        absent = [e for e in receipt.events if type(e) is m.AbsentWriter]
        self.assertEqual(len(writes), 7)
        self.assertEqual(len(absent), 3)
        self.assertEqual([e.writer for e in writes if e.same_value],
                         ['primary_en', 'secondary_en', 'primary_en', 'secondary_en'])
        self.assertTrue(all(e.before == e.after for e in writes if e.writer.endswith('_en')))
        self.assertEqual(receipt.state.entities[0].ammo, m.Ammo.UNMANAGED_FF)

    def test_opposing_hp_en_target_versus_acting_ammo_owner(self):
        self.ready()
        events = self.commit().events
        self.assertEqual([(e.loop_side, e.target.unit_index, e.writer) for e in events], [
            (0, 7, 'commit_hp'), (0, 62, 'ammo'), (0, 62, 'helper_en'),
            (0, 7, 'primary_en'), (0, 7, 'secondary_en'),
            (1, 62, 'commit_hp'), (1, 7, 'ammo'), (1, 7, 'helper_en'),
            (1, 62, 'primary_en'), (1, 62, 'secondary_en')])
        self.assertEqual([(e.writer, e.width) for e in events if type(e) is m.Write],
            [('commit_hp', 2), ('primary_en', 2), ('secondary_en', 2),
             ('commit_hp', 2), ('ammo', 1), ('primary_en', 2), ('secondary_en', 2)])

    def test_late_global_reuse_does_not_redirect_or_reject_bound_commit(self):
        self.ready()
        late = replace(self.before, latest_selection=m.LATE_SELECTION)
        receipt = self.commit(late)
        self.assertEqual(receipt.state.latest_selection, m.LATE_SELECTION)
        self.assertEqual(tuple(e.binding.unit_index for e in receipt.state.entities), (62, 7))
        self.assertEqual(tuple(e.hp for e in receipt.state.entities), (474, 564))
        self.assertEqual(tuple(b.unit_index for b in self.contract.bindings), (62, 7))
        self.assertTrue(all(e.target.unit_index in (62, 7) for e in receipt.events))

    def test_late_selection_at_constructor_keeps_fixed_binding(self):
        late = replace(self.before, latest_selection=m.LATE_SELECTION)
        contract = self.make(before=late)
        self.ready(contract)
        receipt = self.commit(late, contract=contract)
        self.assertEqual(tuple(e.binding.unit_index for e in receipt.state.entities), (62, 7))

    def test_late_selection_does_not_mask_stale_bound_entity(self):
        self.ready()
        stale = replace(self.replace_entity(1, revision=1), latest_selection=m.LATE_SELECTION)
        self.rejects_without_mutation(lambda: self.commit(stale))

    def test_bound_token_replacement_is_stale_even_with_same_numbers(self):
        self.ready()
        binding = replace(self.before.entities[1].binding, entity_token='fixture:new-gm')
        self.rejects_without_mutation(lambda: self.commit(self.replace_entity(1, binding=binding)))

    def test_changed_unit_row_slot_mapping_are_rejected(self):
        self.ready()
        for field, value in (('unit_index', 8), ('raw_row', 10), ('weapon_slot', 1), ('ammo_mapping', 255)):
            with self.subTest(field=field):
                changed = replace(self.before.entities[1].binding, **{field: value})
                self.rejects_without_mutation(lambda: self.commit(self.replace_entity(1, binding=changed)))

    def test_reused_unit_row_slot_with_different_robot_or_pilot_is_rejected(self):
        self.ready()
        for field, value in (('raw_robot_word', 212), ('pilot_row_index', 10)):
            with self.subTest(field=field):
                binding = replace(self.before.entities[1].binding, **{field: value})
                reused = self.replace_entity(1, binding=binding)
                # Tokens, revisions, unit, raw row, slot and resources stay identical.
                self.rejects_without_mutation(lambda: self.make(before=reused))
                self.rejects_without_mutation(lambda: self.commit(reused))

    def test_changed_current_hp_en_ammo_entity_revision_are_rejected(self):
        self.ready()
        for index, field, value in ((0, 'hp', 799), (1, 'hp', 564), (0, 'en', 90),
                                    (1, 'en', 79), (1, 'ammo', 7), (1, 'revision', 1)):
            with self.subTest(index=index, field=field):
                self.rejects_without_mutation(lambda: self.commit(self.replace_entity(index, **{field: value})))

    def test_changed_current_resource_revision_or_ledger_is_rejected(self):
        self.ready()
        for field, value in (('revision', 1), ('applied_exchange_ids', ('other',)),
                            ('applied_result_ids', ('other',)), ('applied_observation_ids', ('other',))):
            with self.subTest(field=field):
                self.rejects_without_mutation(lambda: self.commit(replace(self.before, **{field: value})))

    def test_commit_rejects_before_or_during_presentation(self):
        self.rejects_without_mutation(lambda: self.commit())
        self.contract.queue(self.results[0])
        self.rejects_without_mutation(lambda: self.commit())
        while self.contract.snapshot()['hp']['active'] is not None:
            self.contract.tick_display()
        self.rejects_without_mutation(lambda: self.commit())

    def test_second_commit_same_object_has_no_mutation(self):
        self.ready()
        receipt = self.commit()
        self.rejects_without_mutation(lambda: self.commit(receipt.state))
        self.rejects_without_mutation(lambda: self.commit(self.before))

    def test_new_instance_rejects_inherited_committed_ledger(self):
        self.ready()
        after = self.commit().state
        self.rejects_without_mutation(lambda: self.make(before=after))
        rolled_back = replace(self.before, applied_exchange_ids=after.applied_exchange_ids,
                              applied_result_ids=after.applied_result_ids,
                              applied_observation_ids=after.applied_observation_ids)
        self.rejects_without_mutation(lambda: self.make(before=rolled_back))

    def test_renaming_exchange_and_results_does_not_bypass_observation_ledger(self):
        self.ready()
        after = self.commit().state
        before = replace(self.before, applied_observation_ids=after.applied_observation_ids)
        results = tuple(replace(r, result_id='fresh:' + r.result_id) for r in self.results)
        self.rejects_without_mutation(lambda: self.make(before=before, results=results, exchange_id='fresh'))

    def test_existing_result_id_is_rejected_even_with_new_exchange(self):
        before = replace(self.before, applied_result_ids=(self.results[0].result_id,))
        self.rejects_without_mutation(lambda: self.make(before=before, exchange_id='fresh'))

    def test_duplicate_result_ids_sides_and_reversed_order_are_rejected(self):
        variants = ((self.results[0], replace(self.results[1], result_id=self.results[0].result_id)),
                    (self.results[0], self.results[0]), tuple(reversed(self.results)))
        for results in variants:
            with self.subTest(results=results):
                self.rejects_without_mutation(lambda: self.make(results=results))

    def test_duplicate_ledger_ids_are_rejected(self):
        for field in ('applied_exchange_ids', 'applied_result_ids', 'applied_observation_ids'):
            with self.subTest(field=field):
                self.rejects_without_mutation(lambda: self.make(before=replace(self.before, **{field: ('x', 'x')})))

    def test_duplicate_entity_tokens_are_rejected(self):
        binding = replace(self.before.entities[1].binding,
                          entity_token=self.before.entities[0].binding.entity_token)
        self.rejects_without_mutation(lambda: self.make(before=self.replace_entity(1, binding=binding)))

    def test_secondary_commit_and_wrong_ordinal_types_are_rejected(self):
        self.ready()
        for ordinal in (2, 0, -1, True, 1.0, None, '1'):
            with self.subTest(ordinal=ordinal):
                self.rejects_without_mutation(lambda: self.commit(ordinal=ordinal))

    def test_original_native_or_multiple_writer_ownership_is_rejected(self):
        self.ready()
        for owners in (('original',), ('native',), ('host-shadow', 'original'),
                       ('host-shadow', 'native'), ('host-shadow', 'host-shadow'), (), None, ['host-shadow']):
            with self.subTest(owners=owners):
                before = replace(self.before, writer_owners=owners)
                self.rejects_without_mutation(lambda: self.make(before=before))
                self.rejects_without_mutation(lambda: self.commit(before))

    def test_positive_and_unknown_en_costs_are_rejected(self):
        for field in ('primary_total_en', 'primary_extra_en', 'secondary_total_en', 'secondary_extra_en'):
            for value in (1, -1, None, False, 0.0, '0'):
                with self.subTest(field=field, value=value):
                    altered = replace(self.results[0], **{field: value})
                    self.rejects_without_mutation(lambda: self.make(results=(altered, self.results[1])))
                    self.rejects_without_mutation(lambda: self.contract.queue(altered))

    def test_unobserved_actions_are_rejected(self):
        for kind in ('special', 'miss', 'cancel', 'defend', 'evade', None, ''):
            with self.subTest(kind=kind):
                altered = replace(self.results[0], action_kind=kind)
                self.rejects_without_mutation(lambda: self.make(results=(altered, self.results[1])))

    def test_all_result_numeric_fields_reject_bool_float_null(self):
        for field in fields(m.Result):
            value = getattr(self.results[0], field.name)
            if type(value) is int:
                for bad in (bool(value), float(value), None):
                    with self.subTest(field=field.name, bad=bad):
                        result = replace(self.results[0], **{field.name: bad})
                        self.rejects_without_mutation(lambda: self.make(results=(result, self.results[1])))
                        self.rejects_without_mutation(lambda: self.contract.queue(result))

    def test_all_binding_numeric_fields_reject_bool_float_null(self):
        for field in fields(m.Binding):
            value = getattr(self.before.entities[0].binding, field.name)
            if type(value) is int:
                for bad in (bool(value), float(value), None):
                    with self.subTest(field=field.name, bad=bad):
                        binding = replace(self.before.entities[0].binding, **{field.name: bad})
                        self.rejects_without_mutation(lambda: self.make(before=self.replace_entity(0, binding=binding)))

    def test_all_current_resource_numeric_fields_reject_bool_float_null(self):
        self.ready()
        for field in ('revision', 'hp', 'en', 'ammo'):
            value = getattr(self.before.entities[1], field)
            for bad in (bool(value), float(value), None):
                with self.subTest(field=field, bad=bad):
                    changed = self.replace_entity(1, **{field: bad})
                    self.rejects_without_mutation(lambda: self.make(before=changed))
                    self.rejects_without_mutation(lambda: self.commit(changed))
        for bad in (False, 0.0, None):
            self.rejects_without_mutation(lambda: self.commit(replace(self.before, revision=bad)))

    def test_unknown_or_zero_enemy_ammo_is_not_known_absence(self):
        for value in (None, 0, False, 0.0, 'observed_unmanaged_ff'):
            with self.subTest(value=value):
                self.rejects_without_mutation(lambda: self.make(before=self.replace_entity(0, ammo=value)))

    def test_unknown_or_wrong_typed_structures_are_rejected(self):
        for kwargs in ({'before': None}, {'results': None}, {'results': list(self.results)},
                       {'results': (None, self.results[1])}, {'provenance': None},
                       {'exchange_id': None}, {'exchange_id': ''}, {'exchange_id': '   '}):
            with self.subTest(kwargs=kwargs):
                self.rejects_without_mutation(lambda: self.make(**kwargs))
        for field, value in (('entities', list(self.before.entities)), ('entities', (None, None)),
                             ('latest_selection', None), ('applied_exchange_ids', None)):
            with self.subTest(field=field):
                self.rejects_without_mutation(lambda: self.make(before=replace(self.before, **{field: value})))

    def test_selection_fields_are_strict_even_when_not_used_for_targeting(self):
        self.ready()
        for field in ('units', 'raw_rows', 'slots'):
            original = getattr(m.INITIAL_SELECTION, field)
            for bad in (None, list(original), (float(original[0]), original[1]),
                        (bool(original[0]), original[1]), (None, original[1])):
                with self.subTest(field=field, bad=bad):
                    selection = replace(m.INITIAL_SELECTION, **{field: bad})
                    self.rejects_without_mutation(lambda: self.commit(replace(self.before, latest_selection=selection)))

    def test_out_of_range_resources_are_rejected(self):
        for field, values in (('hp', (-1, 65536)), ('en', (-1, 65536)),
                              ('ammo', (-1, 256)), ('revision', (-1, 2**63))):
            for value in values:
                with self.subTest(field=field, value=value):
                    self.rejects_without_mutation(lambda: self.make(before=self.replace_entity(1, **{field: value})))

    def test_changed_initial_resources_are_not_another_accepted_fixture(self):
        for field, value in (('hp', 1500), ('en', 81), ('ammo', 9)):
            self.rejects_without_mutation(lambda: self.make(before=self.replace_entity(1, **{field: value})))

    def test_unobserved_result_damage_flags_and_helper_argument_are_rejected(self):
        for field, value in (('damage', 650), ('flags', 0), ('flags', 256),
                             ('helper_argument', 1), ('helper_argument', 130)):
            with self.subTest(field=field, value=value):
                altered = replace(self.results[0], **{field: value})
                self.rejects_without_mutation(lambda: self.make(results=(altered, self.results[1])))

    def test_sfc_or_unknown_provenance_is_rejected(self):
        for field, value in (('source_kind', 'named_synthetic_fixture'), ('source_kind', None),
                            ('source_path', 'unknown.json'), ('source_sha256', '0' * 64),
                            ('observation_id', 'another-commit')):
            with self.subTest(field=field):
                provenance = replace(self.provenance, **{field: value})
                self.rejects_without_mutation(lambda: self.make(provenance=provenance))

    def test_sfc_hp_payload_cannot_be_mixed_into_resource_exchange(self):
        synthetic = m.hp_contract.HPResult('sfc', 'right', 1500, 650, 'sfc_ordinary', 0, 'named_synthetic_fixture')
        self.rejects_without_mutation(lambda: self.make(results=(synthetic, self.results[1])))
        self.rejects_without_mutation(lambda: self.contract.queue(synthetic))

    def test_binding_result_and_state_exposure_is_immutable(self):
        for name, value in (('bindings', ()), ('before', None), ('results', ()),
                             ('provenance', None), ('exchange_id', 'changed'), ('receipt', None)):
            with self.subTest(name=name):
                self.rejects_without_mutation(lambda: setattr(self.contract, name, value))
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            self.contract.bindings[0].unit_index = 63
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            self.contract.before.entities[0].hp = 0
        with self.assertRaises((FrozenInstanceError, AttributeError)):
            self.contract.results[0].damage = 0
        snapshot = self.contract.snapshot()
        snapshot['resources'] = None
        snapshot['hp']['display_hp'] = (0, 0)
        self.assertEqual(self.contract.snapshot()['resources'], self.before)
        self.assertEqual(self.contract.snapshot()['hp']['display_hp'], (800, 900))

    def test_result_id_replacement_and_queue_order_have_no_mutation(self):
        for result in (self.results[1], replace(self.results[0], result_id='changed')):
            self.rejects_without_mutation(lambda: self.contract.queue(result))
        self.contract.queue(self.results[0])
        self.rejects_without_mutation(lambda: self.contract.queue(self.results[0]))

    def test_tick_before_queue_and_after_display_are_rejected(self):
        self.rejects_without_mutation(self.contract.tick_display)
        self.ready()
        self.rejects_without_mutation(self.contract.tick_display)

    def test_queue_and_tick_after_commit_are_rejected(self):
        self.ready()
        self.commit()
        self.rejects_without_mutation(lambda: self.contract.queue(self.results[0]))
        self.rejects_without_mutation(self.contract.tick_display)

    def test_revision_overflow_fails_before_any_hp_or_resource_mutation(self):
        for field in ('resource', 'entity'):
            with self.subTest(field=field):
                before = replace(self.before, revision=m.MAX_REVISION) if field == 'resource' else self.replace_entity(1, revision=m.MAX_REVISION)
                contract = self.make(before=before)
                self.ready(contract)
                self.rejects_without_mutation(lambda: self.commit(before, contract=contract), contract)

    def test_native_output_always_rejects(self):
        for stage in ('initial', 'displayed', 'committed'):
            with self.subTest(stage=stage):
                if stage == 'displayed': self.ready()
                if stage == 'committed': self.commit()
                before = self.contract.snapshot()
                with self.assertRaises(m.MissingEvidence): self.contract.native_output()
                self.assertEqual(before, self.contract.snapshot())


class SourceTests(unittest.TestCase):
    def setUp(self):
        root = os.environ.get('RESOURCE_SHADOW_REPO_ROOT')
        self.root = Path(root) if root else Path(__file__).resolve().parents[4]

    def test_saved_source_hashes_and_full_used_projection(self):
        report = m.verify_sources(self.root)
        self.assertEqual(report['verified_files'], 4)
        self.assertEqual(report['counts']['same_value_en_stores'], 4)
        self.assertEqual(report['final_fixed_resources'][1], {'unit_index': 7, 'hp': 564, 'en': 80, 'ammo': 7})

    def test_factory_transcription_error_is_detected_against_saved_evidence(self):
        fixture = m.saved_fixture()
        changed = replace(fixture[0], entities=(replace(fixture[0].entities[0], en=90), fixture[0].entities[1]))
        with patch.object(m, 'saved_fixture', return_value=(changed, fixture[1], fixture[2])):
            with self.assertRaisesRegex(ValueError, 'Saved starting resources mismatch'):
                m.verify_sources(self.root)


if __name__ == '__main__':
    unittest.main()
