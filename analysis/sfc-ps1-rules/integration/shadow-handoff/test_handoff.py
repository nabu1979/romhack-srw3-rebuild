"""Finite sequence and rejection tests. No native memory, save, or emulator."""
import copy
from dataclasses import replace
import unittest
from handoff import Handoff,HPResult,ShadowState,MissingEvidence,UNRESOLVED_NATIVE
from check_contract import synthetic_pair,complete_display,run_checks

class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.before=ShadowState(0,(1500,1500))
        self.pair=synthetic_pair()
        self.h=Handoff('test-pair',self.before,self.pair)
    def reject_unchanged(self,call):
        before=copy.deepcopy(self.h.snapshot())
        with self.assertRaises((ValueError,MissingEvidence)):call()
        self.assertEqual(self.h.snapshot(),before)
    def test_four_pairs_and_saved_observation(self):
        r=run_checks()
        self.assertEqual(len(r['synthetic_exchanges']),4)
        self.assertEqual([x['shadow_hp_after'] for x in r['synthetic_exchanges']],[[850,850],[1175,1175],[200,200],[850,850]])
        self.assertEqual(r['historical_ps1_hp_projection']['shadow_hp_after'],[474,564])
    def test_calculation_enqueue_and_display_do_not_write_shadow(self):
        self.assertEqual(self.h.snapshot()['shadow'],self.before)
        self.h.queue(self.pair[0])
        self.assertEqual(self.h.snapshot()['untransferred'],(0,650))
        self.assertEqual(self.h.snapshot()['commit_amounts'],(650,650))
        self.assertEqual(self.h.snapshot()['shadow'],self.before)
        self.h.tick_display()
        self.assertNotEqual(self.h.snapshot()['display_hp'],self.before.hp)
        self.assertEqual(self.h.snapshot()['shadow'],self.before)
    def test_single_commit_and_unchanged_before(self):
        complete_display(self.h);after=self.h.commit_shadow(self.before)
        self.assertEqual(after,ShadowState(1,(850,850),('test-pair',)))
        self.assertEqual(self.before,ShadowState(0,(1500,1500)))
        self.assertEqual(self.h.snapshot()['commit_amounts'],(650,650))
    def test_commit_before_enqueue_rejected(self):self.reject_unchanged(lambda:self.h.commit_shadow(self.before))
    def test_commit_after_enqueue_before_drain_rejected(self):
        self.h.queue(self.pair[0]);self.reject_unchanged(lambda:self.h.commit_shadow(self.before))
    def test_commit_after_first_side_rejected(self):
        self.h.queue(self.pair[0])
        while self.h.snapshot()['active'] is not None:self.h.tick_display()
        self.reject_unchanged(lambda:self.h.commit_shadow(self.before))
    def test_duplicate_commit_rejected(self):
        complete_display(self.h);after=self.h.commit_shadow(self.before)
        self.reject_unchanged(lambda:self.h.commit_shadow(after))
    def test_duplicate_enqueue_rejected(self):
        self.h.queue(self.pair[0]);self.reject_unchanged(lambda:self.h.queue(self.pair[0]))
    def test_order_reversal_rejected(self):self.reject_unchanged(lambda:self.h.queue(self.pair[1]))
    def test_payload_amount_replacement_rejected(self):self.reject_unchanged(lambda:self.h.queue(replace(self.pair[0],final_damage=325)))
    def test_payload_target_replacement_rejected(self):self.reject_unchanged(lambda:self.h.queue(replace(self.pair[0],target='left')))
    def test_payload_flags_replacement_rejected(self):self.reject_unchanged(lambda:self.h.queue(replace(self.pair[0],flags=256)))
    def test_payload_id_replacement_rejected(self):self.reject_unchanged(lambda:self.h.queue(replace(self.pair[0],result_id='other-battle')))
    def test_drain_before_queue_rejected(self):self.reject_unchanged(lambda:self.h.tick_display())
    def test_drain_after_completion_rejected(self):
        complete_display(self.h);self.reject_unchanged(lambda:self.h.tick_display())
    def test_extra_enqueue_rejected(self):
        complete_display(self.h);self.reject_unchanged(lambda:self.h.queue(self.pair[1]))
    def test_stale_revision_rejected_without_partial_commit(self):
        complete_display(self.h);self.reject_unchanged(lambda:self.h.commit_shadow(replace(self.before,revision=1)))
    def test_preapplied_hp_rejected(self):
        complete_display(self.h);self.reject_unchanged(lambda:self.h.commit_shadow(replace(self.before,hp=(850,850))))
    def test_changed_ledger_rejected(self):
        complete_display(self.h);self.reject_unchanged(lambda:self.h.commit_shadow(replace(self.before,applied_exchange_ids=('another',))))
    def test_reconstruction_with_already_used_exchange_rejected(self):
        complete_display(self.h);after=self.h.commit_shadow(self.before)
        with self.assertRaises(ValueError):Handoff('test-pair',after,self.pair)
    def test_null_final_or_flags_rejected(self):
        for change in [{'final_damage':None},{'flags':None},{'initial_hp':None}]:
            with self.subTest(change=change),self.assertRaises(ValueError):Handoff('bad',self.before,(replace(self.pair[0],**change),self.pair[1]))
    def test_bool_numerics_rejected(self):
        for change in [{'final_damage':True},{'flags':False},{'initial_hp':True}]:
            with self.subTest(change=change),self.assertRaises(ValueError):Handoff('bad',self.before,(replace(self.pair[0],**change),self.pair[1]))
    def test_incomplete_core_is_not_a_final_result(self):
        for core in [325,357]:
            with self.subTest(core=core),self.assertRaises(ValueError):Handoff('bad',self.before,(replace(self.pair[0],final_damage=core,flags=None),self.pair[1]))
    def test_arbitrary_same_domain_values_rejected(self):
        for change in [{'final_damage':651},{'flags':2},{'final_damage':1500},{'final_damage':0},{'final_damage':-1}]:
            with self.subTest(change=change),self.assertRaises(ValueError):Handoff('bad',self.before,(replace(self.pair[0],**change),self.pair[1]))
    def test_duplicate_target_or_result_rejected(self):
        for second in [replace(self.pair[1],target='right'),replace(self.pair[1],result_id='attack')]:
            with self.assertRaises(ValueError):Handoff('bad',self.before,(self.pair[0],second))
    def test_unknown_target_and_hp_mismatch_rejected(self):
        with self.assertRaises(ValueError):Handoff('bad',self.before,(replace(self.pair[0],target='map-slot-7'),self.pair[1]))
        with self.assertRaises(ValueError):Handoff('bad',replace(self.before,hp=(1500,1400)),self.pair)
    def test_wrong_flags_namespace_rejected(self):
        with self.assertRaises(ValueError):Handoff('bad',self.before,(replace(self.pair[0],flags_domain='ps1_observed'),self.pair[1]))
    def test_native_output_always_rejects_unknown_domains(self):
        before=self.h.snapshot()
        with self.assertRaises(MissingEvidence) as cm:self.h.native_output()
        for domain in UNRESOLVED_NATIVE:self.assertIn(domain,str(cm.exception))
        self.assertEqual(self.h.snapshot(),before)
    def test_queue_float_or_bool_payload_rejected(self):
        for change in [{'final_damage':650.0},{'flags':False},{'initial_hp':1500.0}]:
            with self.subTest(change=change):self.reject_unchanged(lambda:self.h.queue(replace(self.pair[0],**change)))
    def test_queue_wrong_type_rejected(self):
        self.reject_unchanged(lambda:self.h.queue(None))
    def test_constructor_reverse_order_rejected(self):
        with self.assertRaises(ValueError):Handoff('reverse',self.before,tuple(reversed(self.pair)))
    def test_readonly_bindings(self):
        before=self.h.snapshot()
        for key,value in [('exchange_id',''),('results',tuple(reversed(self.pair))),('before',ShadowState(1,(1,1))),('commit_amounts',(1,1))]:
            with self.subTest(key=key),self.assertRaises(AttributeError):setattr(self.h,key,value)
        self.assertEqual(self.h.snapshot(),before)
    def test_revision_overflow_atomic(self):
        self.before=ShadowState(2**63-1,(1500,1500));self.h=Handoff('overflow',self.before,self.pair)
        complete_display(self.h);self.reject_unchanged(lambda:self.h.commit_shadow(self.before))

if __name__=='__main__':unittest.main()
