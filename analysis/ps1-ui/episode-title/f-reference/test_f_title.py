# SPDX-License-Identifier: MIT
"""Synthetic negative controls; no copyrighted input is required."""
import copy
import unittest
import inspect_f_title as f


def row(seq, frame, kind='vm_dispatch', pc=1, op=1):
    return {'seq':seq,'frame':frame,'kind':kind,'vm_argument_pc':pc,
            'vm_opcode':op,'selector':1,'map':27}


class EvidenceTests(unittest.TestCase):
    def test_matching_executed_source(self):
        source = b'-- synthetic observer\n'
        digest = f.sha(source)
        f.validate_source({'observer_sha256':digest},source,digest)

    def test_changed_source_rejected(self):
        source = b'-- synthetic observer\n'
        digest = f.sha(source)
        with self.assertRaises(ValueError):
            f.validate_source({'observer_sha256':digest},source+b' ',digest)

    def test_wrong_claimed_source_rejected(self):
        source = b'-- synthetic observer\n'
        with self.assertRaises(ValueError):
            f.validate_source({'observer_sha256':'0'*64},source,f.sha(source))

    def test_empty_events_rejected(self):
        with self.assertRaises(ValueError):
            f.validate_events([],0,False)

    def test_missing_terminal_rejected(self):
        with self.assertRaises(ValueError):
            f.validate_events([row(1,0,'snapshot_restored'),row(2,1)],1,True)

    def test_terminal_and_restore_checks(self):
        valid = [row(1,0,'snapshot_restored'),row(2,1),row(3,2,'complete')]
        f.validate_events(valid,2,True)
        for altered in [valid[1:],valid+[row(4,2,'complete')],
                        [row(1,0,'vm_dispatch'),*valid[1:]]]:
            with self.assertRaises(ValueError):
                f.validate_events(altered,2,True)

    def test_frame_order_rejected(self):
        with self.assertRaises(ValueError):
            f.validate_events([row(1,0,'snapshot_restored'),row(2,2),row(3,1),row(4,3,'complete')],3,True)

    def test_same_frame_milestone_order_rejected(self):
        original = [row(1,2,pc=10),row(2,2,pc=20)]
        specs = [('first',2,'vm_dispatch',10,1),('second',2,'vm_dispatch',20,1)]
        f.ordered_milestones(original,specs)
        changed = copy.deepcopy(original[::-1])
        for index,event in enumerate(changed,1):
            event['seq'] = index
        with self.assertRaises(ValueError):
            f.ordered_milestones(changed,specs)

    def test_duplicate_or_missing_milestone_rejected(self):
        specs = [('only',2,'vm_dispatch',10,1)]
        for events in [[],[row(1,2,pc=10),row(2,2,pc=10)]]:
            with self.assertRaises(ValueError):
                f.ordered_milestones(events,specs)

    def test_memory_container_missing_or_wrong_size(self):
        for data in (b'',b'\x1a\x02\x0a\x00',b'\x1a\x00\x1a\x00'):
            with self.assertRaises(ValueError):
                f.snapshot_ram(data)

    def test_truncated_wire_data(self):
        for data in (b'\x80',b'\x1a\x7f',b'\x00',b'\x0b'):
            with self.assertRaises(ValueError):
                list(f.fields(data))

    def test_explicit_gate_survives_optimization(self):
        with self.assertRaises(ValueError):
            f.require(False,'Synthetic failed gate')


if __name__=='__main__':
    unittest.main()
