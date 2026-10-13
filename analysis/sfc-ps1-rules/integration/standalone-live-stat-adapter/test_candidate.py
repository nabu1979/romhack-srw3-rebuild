# SPDX-License-Identifier: MIT
import struct,unittest
import generate_candidate as gen
import host_validation as host

class StandaloneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.g=gen.generate();cls.result=host.validate()
    def test_exact_two_span_sizes(self):
        self.assertEqual([(s['active_bytes'],s['reserved_bytes'],s['code_bytes'],s['data_bytes']) for s in self.g['spans']],[(1540,1652,1540,0),(820,832,780,40)])
        self.assertEqual(self.g['table_address'],0x8015dc80)
    def test_no_contiguous_bridge_or_data_execution(self):
        self.assertEqual(sum(len(s['payload']) for s in self.g['spans']),2484)
        self.assertEqual(len(self.g['code']),580)
        self.assertTrue(self.result['static']['no_data_padding_or_gap_reachable'])
        self.assertNotIn(gen.TABLE_ADDRESS,self.g['code']);self.assertNotIn(gen.END,self.g['code'])
        self.assertNotIn('payload',self.g)
    def test_true_j_encoding_checks(self):
        for pc,target in [(0x8007b8ac,0x8015d974),(0x8015dc70,0x8007b8b4),(0x8015dc78,0x8007b930)]:
            w=gen.jump_word(pc,target);self.assertEqual(w>>26,2)
            self.assertEqual(((pc+4)&0xf0000000)|((w&0x3ffffff)<<2),target)
        for pc,target in [(0x80000001,0x80000000),(0x80000000,0x80000002),(0x80000000,0x90000000),(-4,0),(0,1<<32)]:
            with self.assertRaises(ValueError):gen.jump_word(pc,target)
        self.assertEqual(gen.jump_word(0x8ffffffc,0x90000000)>>26,2)
    def test_local_reject_and_original_helper(self):
        self.assertTrue(self.result['static']['external_conditional_branches_local'])
        self.assertTrue(self.result['static']['original_end_helper_target_preserved'])
        self.assertTrue(self.result['static']['fallback_312_bytes_identical'])
    def test_source_L4_L2_and_bounded_domains(self):
        self.assertEqual(self.result['finite']['arithmetic_cases'],224)
        self.assertEqual(self.result['finite']['negative_cases'],61)
        self.assertEqual([r['core'] for r in self.result['finite']['representative']],[325,357])
    def test_five_caller_whole_contract(self):
        r=self.result['whole'];self.assertEqual((r['cases'],r['sfc_cases'],r['fallback_cases'],r['five_caller_scalar_cases']),(797,229,568,500))
        for k in ['helper_order_arguments_equal','original_builder_reads_registers_equal','all_stores_equal','ra_sp_callee_saved_restored']:self.assertTrue(r[k])
    def test_changed_raw_level_now_rejects_after_builder(self):
        row=self.result['whole']['temporal_raw_level_change_rejected']
        self.assertEqual(row['post_builder_gm_level'],5);self.assertEqual(row['path'],'fallback')
        self.assertEqual(row['candidate_return'],row['original_return'])
    def test_far_j_preserves_ra_sp_on_pass_and_reject(self):
        for side in [0,1]:
            for change in [None,lambda r,m:m.put(0x8019a724+2,5,1)]:
                _,r,m,end=host.run(side=side,mutate=change,g=self.g)
                self.assertEqual((m.r[31],m.r[29]),(r[31],r[29]))
                self.assertEqual(end,self.g['labels']['fallback' if change else 'tail'])
    def test_unknown_caller_and_result_pointer_read_order(self):
        for caller in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x87654320]:
            _,r,m,end=host.run(mutate=lambda r,m:m.put(r[29]+0x404,caller,4),g=self.g)
            self.assertEqual(m.mem.reads,[(r[29]+0x404,4)]);self.assertEqual(end,self.g['labels']['fallback'])
        for pointer in [0,0xdeadbeef,0x8013c108]:
            _,r,m,end=host.run(mutate=lambda r,m:m.put(r[29]+0x3ec,pointer,4),g=self.g)
            self.assertNotIn((pointer,2),m.mem.reads)
    def test_only_approved_relocation_operands_change(self):
        audit=self.result['relocation_comparison']
        self.assertEqual(audit['external_shift_bytes'],-2448)
        self.assertEqual([r['changed_words'] for r in audit['changed_words']],[1,4])
        self.assertTrue(audit['unchanged_source_table'])
        public=host.public_summary(self.result)
        self.assertNotIn('rows',public['whole']);self.assertNotIn('all_finite_rows',public['finite'])
        self.assertNotIn('source_bundle',public)
    def test_original_startup_and_heap_operand_contract(self):
        r=self.result['startup']
        self.assertEqual((r['heap_base'],r['heap_size'],r['heap_end']),('0x8015dcb4','0x9a350','0x801f8004'))
        self.assertTrue(r['original_addi_plus4_retained'])
        self.assertTrue(r['flushcache_stub_identity_and_a0_44_dispatch_checked'])
        self.assertFalse(r['original_startup_or_bios_body_executed'])
    def test_bootstrap_actual_resident_copy(self):
        r=self.result['bootstrap']
        self.assertEqual((r['active_bytes'],r['reserved_bytes']),(76,128))
        self.assertEqual(r['host']['owner_stores'],208)
        self.assertFalse(r['original_cpu_or_bios_execution_checked'])
    def test_owner_and_loader_remain_blocked(self):
        s=self.result['layout'];self.assertFalse(s['ownership_safety_proved']);self.assertFalse(s['loader_media_lba_proved'])
        self.assertFalse(s['proposal_addresses_are_write_permission']);self.assertFalse(s['exe_or_patch_emitted'])
        self.assertEqual(s['known_fixed_copy_arithmetic']['gap_bytes'],2552);self.assertEqual(s['native_runs'],0)

if __name__=='__main__':unittest.main()
