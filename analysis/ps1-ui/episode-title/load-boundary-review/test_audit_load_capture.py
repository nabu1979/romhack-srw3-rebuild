# SPDX-License-Identifier: MIT
"""Read-only negative tests; mutations exist only in local Python objects."""
import copy
import json
import unittest
from audit_load_capture import WORK, audit_reads, collect_calls, partition, require


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = [json.loads(line) for line in (WORK / 'events.jsonl').read_text().splitlines()]

    def changed(self, predicate, key, value):
        ev = copy.deepcopy(self.events)
        e = next(e for e in ev if predicate(e))
        e[key] = value(e[key]) if callable(value) else value
        return ev

    def test_full_trace_and_reads(self):
        calls = collect_calls(self.events)
        rows = audit_reads(self.events, calls)
        self.assertEqual((len(calls), len(rows), sum(r['sectors'] for r in rows)), (3536, 16, 213))

    def test_focus_partition(self):
        calls = collect_calls(self.events)
        start = next(e for e in self.events if e['kind'] == 'window_start')
        stop = next(e for e in self.events if e['kind'] == 'black_tail_boundary')
        chosen, totals, _ = partition(calls, start, stop)
        self.assertEqual((len(chosen), sum(totals.values())), (2094, 212690496))

    def test_negative_cycle_rejected(self):
        ev = self.changed(lambda e: e['kind'] == 'enter', 'cycles', 0)
        with self.assertRaisesRegex(ValueError, 'Clock decreased'):
            collect_calls(ev)

    def test_wrong_return_sp_rejected(self):
        ev = self.changed(lambda e: e['kind'] == 'return', 'sp', lambda v: v + 4)
        with self.assertRaisesRegex(ValueError, 'Return PC/SP'):
            collect_calls(ev)

    def test_bad_nesting_rejected(self):
        ev = self.changed(lambda e: e['kind'] == 'return', 'id', 99999)
        with self.assertRaisesRegex(ValueError, 'Non-LIFO'):
            collect_calls(ev)

    def test_duplicate_id_rejected(self):
        ev = self.changed(lambda e: e['kind'] == 'enter' and e['id'] == 2, 'id', 1)
        with self.assertRaisesRegex(ValueError, 'Duplicate call'):
            collect_calls(ev)

    def test_trace_stack_rejected(self):
        ev = self.changed(lambda e: e['kind'] == 'enter', 'stack', {})
        with self.assertRaisesRegex(ValueError, 'Recorded stack'):
            collect_calls(ev)

    def test_bad_read_id_rejected(self):
        ev = self.changed(lambda e: e['kind'] == 'sector_callback', 'read_id', 99999)
        with self.assertRaisesRegex(ValueError, 'Read counts'):
            audit_reads(ev, collect_calls(ev))

    def test_bad_sector_cursor_rejected(self):
        ev = copy.deepcopy(self.events)
        next(e for e in ev if e['kind'] == 'sector_committed')['state']['sync_sector_cursor'] += 1
        with self.assertRaisesRegex(ValueError, 'Sector LBA'):
            audit_reads(ev, collect_calls(ev))

    def test_bad_sector_destination_rejected(self):
        ev = copy.deepcopy(self.events)
        next(e for e in ev if e['kind'] == 'sector_committed')['state']['sync_destination'] += 4
        with self.assertRaisesRegex(ValueError, 'Sector destination'):
            audit_reads(ev, collect_calls(ev))

    def test_bad_terminal_handshake_rejected(self):
        ev = copy.deepcopy(self.events)
        next(e for e in ev if e['kind'] == 'handshake_clear')['state']['sync_handshake'] = 1
        with self.assertRaisesRegex(ValueError, 'Handshake terminal'):
            audit_reads(ev, collect_calls(ev))

    def test_guard_survives_optimization(self):
        with self.assertRaises(ValueError):
            require(False, 'Intentional negative')


if __name__ == '__main__':
    unittest.main()
