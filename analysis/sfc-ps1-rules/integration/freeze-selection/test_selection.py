import copy
import hashlib
import json
import os
from pathlib import Path
import unittest
import selection as s

KW = dict(source_word_1487=0x20, source_position_1506=0x0101, map_selector_0e9b=2)

def row(i=0, flags=0x0400, pos=0x0102, presence=1):
    return s.Candidate(i, presence, flags, pos)

class SelectionTests(unittest.TestCase):
    def test_distance_all_axis_bytes(self):
        for a in range(256):
            for b in range(256):
                self.assertEqual(s.distance_binary(a, b), abs(a-b))
                self.assertEqual(s.distance_binary(a << 8, b << 8), abs(a-b))
    def test_distance_binary_wrap_is_observation_not_repair(self):
        self.assertEqual(s.distance_binary(0, 0x0100), 1)
        self.assertEqual(s.distance_binary(0, 0xFF01), 0)
        self.assertEqual(s.distance_binary(0, 0xFFFF), 254)
    def test_selected_range_inclusive(self):
        self.assertTrue(s.candidate_gate(row(pos=0x0101), **KW)['passed'])
        self.assertTrue(s.candidate_gate(row(), **KW)['passed'])
        self.assertFalse(s.candidate_gate(row(pos=0x0103), **KW)['passed'])
    def test_presence_gate(self):
        self.assertEqual(s.candidate_gate(row(presence=0), **KW)['gate'], 'presence_zero')
    def test_exclusion_gate(self):
        self.assertEqual(s.candidate_gate(row(flags=0x4400), **KW)['gate'], 'excluded_bit4000')
    def test_relation_gate(self):
        self.assertEqual(s.candidate_gate(row(flags=0x0440), **KW)['gate'], 'relation_mask')
        self.assertFalse(s.candidate_gate(row(), **dict(KW, source_word_1487=0))['passed'])
    def test_each_bounded_mask(self):
        self.assertEqual([s.candidate_gate(row(flags=n << 8), **KW)['passed'] for n in range(0,10,2)], [False,False,True,False,True])
    def test_map3_override(self):
        for n in range(0,16,2):
            self.assertFalse(s.candidate_gate(row(flags=n << 8), **dict(KW,map_selector_0e9b=3))['passed'])
    def test_unknown_mask_is_not_false(self):
        for n in (10,12,14):
            self.assertIsNone(s.candidate_gate(row(flags=n << 8), **KW)['passed'])
    def test_earlier_rejection_does_not_read_unknown_mask(self):
        self.assertFalse(s.candidate_gate(row(flags=0x0A00,presence=0), **KW)['passed'])
        self.assertFalse(s.candidate_gate(row(flags=0x0A00,pos=0x1010), **KW)['passed'])
    def test_selector_low_bit0_ignored(self):
        # Change bit0 of byte1307; AND000E ignores this low selector bit.
        self.assertEqual(s.candidate_gate(row(flags=0x0500), **KW), s.candidate_gate(row(flags=0x0400), **KW))
    def test_no_candidates(self):
        r=s.enumerate_candidates(tuple(row(i,presence=0) for i in range(0,128,2)),**KW)
        self.assertTrue(r['carry_set']); self.assertEqual(r['accepted_indices'],())
    def test_all_rows_and_last_slot(self):
        rows=tuple(row(i,presence=int(i in (0,126))) for i in range(0,128,2))
        before=copy.deepcopy(rows); result=s.enumerate_candidates(rows,**KW)
        self.assertEqual(result['accepted_indices'],(0,126)); self.assertFalse(result['carry_set'])
        self.assertEqual(rows,before); self.assertIsNone(result['full_weapon_usable'])
        self.assertFalse(result['native_output_ready'])
    def test_known_candidate_does_not_hide_later_unknown(self):
        rows=tuple(row(i,flags=0x0A00 if i==126 else 0x0400) for i in range(0,128,2))
        result=s.enumerate_candidates(rows,**KW)
        self.assertEqual(result['unknown_indices'],(126,)); self.assertIsNone(result['carry_set'])
    def test_incomplete_duplicate_and_reordered_rejected(self):
        full=tuple(row(i) for i in range(0,128,2))
        for rows in (full[:-1],(full[0],)*64,tuple(reversed(full)),list(full)):
            with self.assertRaises(ValueError): s.enumerate_candidates(rows,**KW)
    def test_invalid_inputs_fail_closed(self):
        for bad in (None,True,-1,65536,'1'):
            with self.assertRaises(ValueError): s.distance_binary(bad,0)
            with self.assertRaises(ValueError): s.candidate_gate(row(),**dict(KW,source_word_1487=bad))
        for bad in (None,True,-1,1,128):
            with self.assertRaises(ValueError): row(bad)
        with self.assertRaises(ValueError): s.candidate_gate(None,**KW)
    def test_saved_evidence_boundaries(self):
        e=json.loads((s.HERE/'evidence.json').read_text())
        self.assertEqual(e['semantic_anchor_count'],len(s.ANCHORS))
        self.assertEqual(e['fields'],dict(record0=0,record4=1,record10_11_word=452))
        for key in ('natural_sfc_current_en','natural_runtime_list_membership','natural_candidate_inputs','full_weapon_usable'):
            self.assertIsNone(e[key])
        for key in ('observed_boundary_is_adopted_spec','new_game_execution','new_cpu_execution','native_adapter_ready'):
            self.assertFalse(e[key])
    def test_saved_source_pins(self):
        repo=os.environ.get('FREEZE_REPO',str(s.HERE.parents[3]))
        self.assertEqual(s.verify_sources(repo),7)
    @unittest.skipUnless(os.environ.get('SFC_ROM'),'owned exact SFC input not provided')
    def test_exact_source_extraction_and_original_unchanged(self):
        repo=os.environ.get('FREEZE_REPO',str(s.HERE.parents[3])); p=Path(os.environ['SFC_ROM'])
        before=hashlib.sha256(p.read_bytes()).hexdigest()
        self.assertEqual(s.extract(repo,p),json.loads((s.HERE/'evidence.json').read_text()))
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),before)

if __name__=='__main__': unittest.main()
