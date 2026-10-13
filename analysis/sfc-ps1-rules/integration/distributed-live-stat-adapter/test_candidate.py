# SPDX-License-Identifier: MIT
import copy,struct,unittest
import generate_candidate as gen
import host_validation as host

class DistributedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.g=gen.generate();cls.result=host.validate()
    def test_capacity_is_explicit_failure(self):
        s=self.result['layout'];self.assertEqual((s['code_bytes'],s['data_bytes'],s['complete_candidate_bytes'],s['excess_bytes']),(2296,32,2328,676))
        self.assertEqual(sum(s[k] for k in ['unchanged_base_compacted_bytes','initial_guard_bytes','distributed_robot_pilot_guard_bytes','mode_guard_added_bytes','movement_accumulator_added_bytes','final_guard_lookup_bytes','sfc_core_bytes','data_bytes']),2328)
        self.assertFalse(s['installable_candidate_emitted'])
    def test_saved_L4_L2_results(self):
        rows=self.result['rows']
        self.assertEqual(next(r['candidate_core'] for r in rows if r['name']=='finite_0_2_4_100_100'),325)
        self.assertEqual(next(r['candidate_core'] for r in rows if r['name']=='finite_1_2_4_100_100'),357)
    def test_original_helper_stores_and_callee_contract(self):
        for key in ['helper_order_arguments_equal','all_original_stores_equal','callee_saved_stack_return_restored']:self.assertTrue(self.result[key])
        self.assertEqual(self.result['static']['load_branch_hilo_delays'],'pass')
    def test_five_callers_unchanged_when_unsupported(self):
        rows=[r for r in self.result['rows'] if r['name'].startswith('fallback_scalar_')]
        self.assertEqual(len(rows),500);self.assertEqual(len({r['caller'] for r in rows}),5)
        self.assertTrue(all(r['path']=='fallback' and r['candidate_return']==r['original_return'] for r in rows))
    def test_one_temporal_negative_control_requires_observation(self):
        control=self.result['temporal_negative_control']
        self.assertFalse(control['raw_stability_assumption_valid']);self.assertFalse(control['native_fallback_claim'])
        self.assertFalse(control['hypothetical_post_builder_observer_accepts'])
        self.assertEqual(control['case']['post_builder_gm_level'],5)
        self.assertEqual(control['case']['path'],'sfc')
    def test_s6_source_references_are_exactly_the_reviewed_four(self):
        audit=gen.load_module(gen.OLD/'entry-audit/audit.py','s6_test_audit');d,load=gen.original();refs=[]
        for pc in range(gen.START,gen.END,4):
            word=struct.unpack_from('<I',d,pc-load+2048)[0];row=audit.decode(word,pc)
            if 's6' in row['read']|row['write']:refs.append(pc)
        self.assertEqual(refs,[0x8007b5c8,0x8007b714,0x8007b93c,0x8007bbe4])
    def test_unknown_caller_initial_guard_does_not_read_actual_frame(self):
        for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x87654320]:
            r,mem=host.prior.legacy.fixture();r[2]=0x8019a218;mem.put(r[29]+0x404,caller,4)
            mem.reads=[];a=self.g['initial_asm']
            m=host.prior.Machine(a.rows,{'fallback':0xffffffff,'tail':a.pc},r,mem,a.start)
            self.assertEqual(m.run(),a.pc);self.assertEqual(m.r[22],gen.FAIL)
            self.assertEqual(m.r[2],r[2]);self.assertEqual(mem.reads,[(r[29]+0x404,4)])
    def test_prepared_numerator_rows_are_not_results(self):
        table=self.g['table_bytes'];self.assertEqual(len(table),32)
        for actor_index,actor in enumerate(self.g['source_bundle']['actors']):
            for row in actor['rows']:
                actual=struct.unpack_from('<HH',table,actor_index*16+(row['level']-1)*4)
                want=((10*row['attack_byte']+row['weapon_base_power'])*row['joint_percent'],row['defense_value']*row['joint_percent'])
                self.assertEqual(actual,want);self.assertLess(max(actual)*200,1<<32)
    def test_no_added_state_or_media(self):
        for k in ['new_stores','new_frame_bytes','new_persistent_state_bytes','native_runs']:self.assertEqual(self.result['layout'][k],0)
        self.assertFalse(self.result['layout']['media_emitted'])

if __name__=='__main__':unittest.main()
