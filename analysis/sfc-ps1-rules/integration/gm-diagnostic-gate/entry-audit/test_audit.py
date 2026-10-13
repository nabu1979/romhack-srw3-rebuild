# SPDX-License-Identifier: MIT
"""Host-only tests for target recognition and bounded static analysis."""
import hashlib
import importlib.util
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('bounded_entry_audit', HERE/'audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class DecoderTests(unittest.TestCase):
    def test_jump_region_comes_from_pc_plus_four(self):
        self.assertEqual(audit.direct(2 << 26, 0x8FFFFFFC), ('j', 0x90000000))
        self.assertEqual(audit.direct((3 << 26) | 0x1234, 0x80001000), ('jal', 0x800048D0))

    def test_signed_branch_displacement_and_wrap(self):
        self.assertEqual(audit.direct((4 << 26) | 0xFFFF, 0x80001000), ('beq', 0x80001000))
        self.assertEqual(audit.direct((5 << 26) | 1, 0xFFFFFFFC), ('bne', 4))

    def test_canonical_mips_one_conditions_only(self):
        self.assertIsNone(audit.direct((6 << 26) | (1 << 16), 0))
        self.assertIsNone(audit.direct((1 << 26) | (2 << 16), 0))
        self.assertIsNone(audit.direct((20 << 26), 0))  # MIPS-II BEQL
        self.assertEqual(audit.direct((1 << 26) | (17 << 16), 0), ('bgezal', 4))
        self.assertEqual(audit.direct((18 << 26) | (8 << 21) | (1 << 16), 0), ('bc2t', 4))
        self.assertIsNone(audit.direct((18 << 26) | (8 << 21) | (2 << 16), 0))

    def test_delay_slot_runs_on_both_branch_successors(self):
        # BEQ t0, zero, 0x1010; ADDIU s0,zero,7; fallthrough; target.
        words = {0x1000:(4<<26)|(8<<21)|3, 0x1004:(9<<26)|(16<<16)|7,
                 0x1008:0, 0x100C:0, 0x1010:0}
        decoded = {p:audit.decode(w,p) for p,w in words.items()}
        graph = audit.cfg(decoded,0x1000,0x1014)
        self.assertEqual(graph[(0x1000,None)],[(0x1004,0x1000)])
        self.assertEqual(graph[(0x1004,0x1000)],[(0x1010,None),(0x1008,None)])
        self.assertNotIn((0x1004,None),graph)

    def test_indirect_exit_after_delay_slot(self):
        decoded = {0x1000:audit.decode((31<<21)|8,0x1000),0x1004:audit.decode(0,0x1004)}
        graph=audit.cfg(decoded,0x1000,0x1008)
        self.assertEqual(graph[(0x1000,None)],[(0x1004,0x1000)])
        self.assertEqual(graph[(0x1004,0x1000)],[])

    def test_explicit_checks_survive_optimization(self):
        with self.assertRaisesRegex(ValueError,'test check'):
            audit.require(False,'test check')


class OriginalSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if audit.SOURCE is None or audit.EVIDENCE is None:raise unittest.SkipTest('Supply PHASE65_PRIVATE and PHASE65_REPO; source-backed tests not run')
        cls.before = hashlib.sha256(audit.SOURCE.read_bytes()).hexdigest()
        cls.result = audit.audit()

    def test_pinned_source_and_listing_unchanged(self):
        self.assertEqual(self.before,audit.EXPECTED_SHA)
        self.assertEqual(hashlib.sha256(audit.SOURCE.read_bytes()).hexdigest(),self.before)
        self.assertEqual(self.result['source']['source_words_decoded_directly'],413)
        self.assertFalse(self.result['source']['external_listing_required'])

    def test_whole_exe_entries_and_interior(self):
        scan=self.result['direct_encoding_scan']
        self.assertEqual(scan['total_file_aligned_words'],307712)
        self.assertEqual(scan['mapped_payload_words'],307200)
        self.assertEqual(scan['nonloaded_header_words'],512)
        self.assertEqual(scan['all_match_count'],38)
        external=[r for r in scan['references'] if r['source_class']=='outside_function']
        self.assertEqual([r['source'] for r in external],['8007C694','8008D5A0','80093F04','8009402C','8009527C'])
        self.assertTrue(all(r['kind']=='jal' and r['target_class']=='entry' for r in external))

    def test_delay_cfg_and_helper_order(self):
        cfg=self.result['cfg']
        self.assertEqual(cfg['instruction_count'],413)
        self.assertEqual(cfg['reachable_instruction_count'],413)
        self.assertEqual(cfg['direct_external_call_count'],9)
        self.assertEqual(cfg['immediate_load_consumers'],[])
        self.assertEqual([r['pc'] for r in cfg['indirect_transfers']],['8007BC04'])
        paths=self.result['helpers']['path_variants']
        self.assertEqual(sorted(len(p['calls']) for p in paths),[8,9])
        common=['800B627C','800B627C','800B3E90','800B3E90','8007BC0C','8007BC0C','800B3E88','800B3E88']
        for p in paths:
            self.assertEqual([c['target'] for c in p['calls'] if c['target']!='800697BC'],common)

    def test_core_and_tail_boundary_contract(self):
        live=self.result['liveness']
        self.assertEqual(live['old_core_reads_before_write'],['s0','s3','s7','sp'])
        self.assertEqual(live['old_core_clobbers'],['HI','LO','a0','a1','s1','s2','t1','v0','v1'])
        self.assertEqual(live['tail_entry_reads_before_write'],['fp','s1','s2','s3','s4','s5','sp'])
        self.assertEqual(live['old_core_memory_writes'],0)
        self.assertFalse(live['complete_candidate_liveness_verified'])

    def test_saved_frame_and_caller_local_contract(self):
        frame=self.result['frame']
        self.assertEqual(frame['bytes'],0x408)
        self.assertEqual(len(frame['saved_register_slots']),10)
        self.assertEqual(len(frame['direct_memory_writes']),13)
        caller=self.result['caller_provenance']
        self.assertEqual(caller['result_pointer']['s3_assignment_count_in_prefix'],1)
        self.assertEqual(caller['linked']['callee_relative_offset'],'0x5D0')
        self.assertEqual(caller['call']['return_address'],'80095284')
        self.assertTrue(caller['prefix_only'])

    def test_saved_json_reproducible(self):
        self.assertEqual(json.loads((HERE/'audit.json').read_text()),self.result)


if __name__=='__main__':
    unittest.main(verbosity=2)
