# SPDX-License-Identifier: MIT
"""Read-only source/one-existing-run cache-lifetime audit; never runs the game.

Supply the original --exe, captured --payload, existing --trace, and a fresh
--output in this audit's public/private directory. Only aggregates are emitted.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
TRACE_SHA = 'f16bddacafa08c3746e3d59aa95d216bac4f459bca8b5af0cc13438e5fa1f891'
SPANS = {
    'startup_heap_and_stack': (0x80054274, 0x80054330),
    'async_index_wrapper': (0x80058d8c, 0x80058fe8),
    'sync_index_wrapper': (0x80058fe8, 0x80059164),
    'async_header_selection_and_parser': (0x8005a2f4, 0x8005a808),
    'sync_archive_reader': (0x80058724, 0x80058bc8),
    'large_stack_temporary': (0x800788d8, 0x80078b90),
    'long_lived_main_frame': (0x800688d0, 0x80068b94),
    'heap_init_abi_stub': (0x8010b130, 0x8010b140),
}
GATES = {
    0x80058dfc: 0x8c700000, 0x80058e04: 0x1602001d,
    0x80058f88: 0xac530010, 0x80058f90: 0xac500018,
    0x8005a314: 0x8c830018, 0x8005a31c: 0x14620034,
    0x8005a6b8: 0x90a30004, 0x8005a700: 0xac620010,
    0x8005a720: 0xac440018, 0x8005a7c4: 0x0c03f833,
    0x800542c4: 0x3c048016, 0x800542c8: 0x2484d970,
    0x80054300: 0x0c042c4c, 0x80054304: 0x20840004,
    0x800788d8: 0x340c8028, 0x800788dc: 0x03ace823,
    0x800788f8: 0x27b10010, 0x8007891c: 0x34068000,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def overlap(a, n, b, m):
    need(n >= 0 and m >= 0, 'Negative span')
    return n > 0 and m > 0 and a < b + m and b < a + n


def record_span(index):
    need(isinstance(index, int) and 0 <= index <= 0x1ffffffe, 'Index bound')
    return index * 8, 8


class Tests(unittest.TestCase):
    def test_exact_adjacent_spans_do_not_alias(self):
        self.assertFalse(overlap(0x100, 8, 0x108, 8))
        self.assertTrue(overlap(0x100, 9, 0x108, 8))
        self.assertFalse(overlap(0x100, 0, 0x100, 8))

    def test_three_pair_budget(self):
        spans = [record_span(i) for i in [179, 180, 181]]
        self.assertEqual(spans, [(1432, 8), (1440, 8), (1448, 8)])
        self.assertEqual(spans[-1][0] + spans[-1][1] - spans[0][0], 24)
        self.assertLessEqual(spans[-1][0] + spans[-1][1], 2048)

    def test_reject_invalid_bounds(self):
        with self.assertRaises(ValueError):
            record_span(-1)
        with self.assertRaises(ValueError):
            overlap(0, -1, 0, 1)


def inspect(exe_path, payload_path, trace_path):
    paths = [exe_path, payload_path, trace_path]
    before = [p.read_bytes() for p in paths]
    exe, payload, trace = before
    need(sha(exe) == EXE_SHA and sha(trace) == TRACE_SHA, 'Input identities')
    need(exe[:8] == b'PS-X EXE', 'EXE layout')
    need(struct.unpack_from('<I', exe, 0x18)[0] == 0x80010000, 'EXE load base')
    spans = []
    for name, (start, end) in SPANS.items():
        original = exe[start - 0x8000f800:end - 0x8000f800]
        observed = payload[start - 0x80010000:end - 0x80010000]
        need(original == observed and len(original) == end - start, name + ' differs')
        spans.append({'name': name, 'start': start, 'end_exclusive': end,
                      'bytes': len(original), 'sha256': sha(original)})
    for a, word in GATES.items():
        need(struct.unpack_from('<I', exe, a - 0x8000f800)[0] == word,
             'Instruction gate ' + hex(a))
    rows = [json.loads(line) for line in trace.splitlines()]
    entries = {r['id']: r for r in rows if r['kind'] == 'enter'}
    returns = {r['id']: r for r in rows if r['kind'] == 'return'}
    need(len(entries) == len(returns), 'Incomplete calls')
    verified = [r for r in rows if r['kind'] == 'native_exe_verified']
    complete = [r for r in rows if r['kind'] == 'complete']
    need(len(verified) == len(complete) == 1 and complete[0]['success'], 'Run complete')
    need(verified[0]['payload_bytes'] == len(payload), 'Native verification length')
    need(complete[0]['ram_writes'] == complete[0]['register_writes'] == 0,
         'Read-only capture')
    header_ids = [6, 508, 1428, 1731]
    payload_ids = [13, 627, 1547, 1850]
    indices = [189, 179, 180, 181]
    resources = []
    for index, hid, pid in zip(indices, header_ids, payload_ids):
        h, p = entries[hid], entries[pid]
        need(h['name'] == p['name'] == 'cd_read', 'Read identity')
        need(h['location']['lba'] == 212756 and h['sectors'] == 1, 'Header span')
        need(h['return_pc'] == (0x800589b0 if index == 189 else 0x8005a504),
             'Header consumer')
        done = [r for r in rows if r['kind'] == 'handshake_clear' and r['read_id'] == hid]
        need(len(done) == 1, 'Header handshake')
        w = [r for r in entries.values() if r['name'] == 'cd_wait'
             and r.get('read_id') == hid and returns[r['id']]['return_value'] == 0]
        need(len(w) == 1, 'Successful header wait')
        ret = returns[w[0]['id']]
        subsequent = [r for r in entries.values() if r['name'] == 'cd_control'
                      and r['command'] == 2 and r['cycles'] > ret['cycles']]
        loc = min(subsequent, key=lambda r: r['cycles'])
        need(loc['location']['lba'] == p['location']['lba'], 'Payload Setloc pairing')
        resources.append({'index': index, 'header_destination': h['destination'],
                          'header_complete_cycles': ret['cycles'],
                          'header_complete_frame': ret['frame'],
                          'parser_end_after_cycles': ret['cycles'],
                          'parser_end_by_cycles': loc['cycles'],
                          'parser_end_by_frame': loc['frame'],
                          'payload_destination': p['destination'],
                          'payload_bytes': p['sectors'] * 2048,
                          'payload_request_cycles': p['cycles']})
    capture_point = [r for r in rows if r['kind'] == 'header_read_complete'
                     and r['read_id'] == header_ids[0]]
    need(len(capture_point) == 1 and capture_point[0]['return_value'] == 0,
         'Successful first header fill')
    start = capture_point[0]
    end = resources[-1]['parser_end_by_cycles']
    live = [r for r in rows if start['cycles'] <= r['cycles'] <= end]
    main_sp = [r['sp'] for r in live if 0x801f0000 <= r['sp'] <= 0x80200000]
    irq_sp = [r['sp'] for r in live if 0x80000000 <= r['sp'] < 0x801f0000]
    decodes = []
    for r in live:
        if r['kind'] == 'enter' and r['name'] == 'decode':
            ret = returns[r['id']]
            decodes.append({'source': r['a0'], 'destination': r['a1'],
                            'input_bytes': ret['input_bytes'],
                            'output_bytes': ret['output_bytes'],
                            'start_cycles': r['cycles'], 'end_cycles': ret['cycles']})
    writes = [r for r in live if r['kind'] == 'enter' and r['name'] == 'cd_read']
    grouped = {}
    for r in writes:
        dst = r['destination']
        group = grouped.setdefault(dst, {'destination': dst, 'read_count': 0,
                                        'maximum_read_bytes': 0})
        group['read_count'] += 1
        group['maximum_read_bytes'] = max(group['maximum_read_bytes'], r['sectors'] * 2048)
    bios_stubs = []
    for o in range(0x80054274 - 0x8000f800, len(exe) - 11, 4):
        a, b, c = struct.unpack_from('<III', exe, o)
        if a == 0x240a00a0 and b == 0x01400008 and c >> 16 == 0x2409:
            bios_stubs.append(c & 0xffff)
    need(0x39 in bios_stubs and not set(bios_stubs) & {0x33, 0x34, 0x37, 0x38},
         'Expected ABI stub scan')
    stack_reserve = struct.unpack_from('<I', exe, 0x80124408 - 0x8000f800)[0]
    need(stack_reserve == 0x8000, 'Startup stack reserve')
    need(all(p.read_bytes() == b for p, b in zip(paths, before)), 'Inputs modified')
    return {
        'schema': 'srw3-index-cache-lifetime-v1',
        'verdict': 'No existing safe cache allocation owner is established; implementation blocked on ownership.',
        'inputs': {'original_exe_sha256': sha(exe), 'observed_payload_sha256': sha(payload),
                   'existing_trace_sha256': sha(trace)},
        'validation': {'original_native_code_spans_equal': spans,
                       'instruction_gates_passed': len(GATES), 'inputs_unchanged': True,
                       'new_game_runs': 0, 'game_ram_writes': 0, 'cache_implemented': False},
        'sync_and_async_share_index_table': True,
        'resource_identity_limit': 'Synchronous 189 is directly captured. Async 179/180/181 names are established by the companion source-index/payload-range audit, not an index-register trap in this trace.',
        'resource_lifetime_summary': {'checked_entries': len(resources),
                                      'indices': indices,
                                      'individual_call_rows_published': False},
        'lifetime': {'safe_fill_hook': 0x800589bc, 'start_cycles': start['cycles'],
                     'start_frame': start['frame'], 'last_parser_end_by_cycles': end,
                     'last_parser_end_by_frame': resources[-1]['parser_end_by_frame'],
                     'conservative_guest_cycle_span': end - start['cycles'],
                     'vsync_span': resources[-1]['parser_end_by_frame'] - start['frame'],
                     'last_parser_exact_instruction_clock_observed': False},
        'retention_payload_bytes': {'whole_header_sector': 2048,
                                    'three_original_offset_pairs': 24,
                                    'three_normalized_offset_size_pairs': 24,
                                    'includes_owner_flags_generation_alignment': False},
        'observed_conflicting_cd_destinations': list(grouped.values()),
        'observed_decoder_lifetime_summary': {
            'calls': len(decodes),
            'consumed_bytes': sum(r['input_bytes'] for r in decodes),
            'produced_bytes': sum(r['output_bytes'] for r in decodes),
            'destinations': sorted({r['destination'] for r in decodes}),
            'largest_output_bytes': max(r['output_bytes'] for r in decodes),
            'individual_call_rows_published': False},
        'stack': {'nominal_reserve_bytes': stack_reserve,
                  'nominal_lower_boundary': 0x80200000 - stack_reserve,
                  'minimum_observed_main_region_sp_during_retention': min(main_sp),
                  'minimum_observed_irq_region_sp_during_retention': min(irq_sp),
                  'known_single_large_frame_bytes': 0x8028,
                  'complete_stack_high_water_proved': False},
        'allocation': {'startup_heap_begin': 0x8015d974,
                       'startup_heap_size_argument': 0x200000 - 0x8000 - 0x15d970,
                       'registered_heap_includes_observed_fixed_cd_and_decoder_buffers': True,
                       'game_resource_allocator_safe_alloc_free_pair_identified': False,
                       'canonical_a0_allocator_stubs_33_34_37_38_found': False,
                       'noncanonical_or_indirect_allocator_absence_proved': False},
        'limits': ['Only source and a bounded pre-existing trace were inspected.',
                   'The trace does not cover all CPU writers, allocator actions, resets, or DMA completion.',
                   'No zero-filled or unobserved RAM is declared free.',
                   'Parser end is bounded by successful wait and following payload Setloc, not directly trapped.',
                   'Guest-cycle interval is not retail hardware time or predicted speedup.',
                   'A partial index cache must guard file, index, format, generation, validity and range, with original-path fallback.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['exe', 'payload', 'trace', 'output']:
        parser.add_argument('--' + name, type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    need(result.wasSuccessful() and result.testsRun == 3, 'Synthetic tests failed')
    if args.self_test and args.output is None:
        return
    need(all(getattr(args, n) for n in ['exe', 'payload', 'trace', 'output']), 'Required paths')
    inputs = [getattr(args, n).resolve() for n in ['exe', 'payload', 'trace']]
    out = args.output.resolve()
    root = Path(__file__).resolve().parent.parent
    need(out.is_relative_to(root / 'public') or out.is_relative_to(root / 'private'), 'Owned output only')
    need(not os.path.lexists(args.output) and out not in inputs, 'Fresh output only')
    evidence = inspect(*inputs)
    with out.open('x', encoding='utf-8') as f:
        json.dump(evidence, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('PASS: read-only source/trace aggregates; cache owner remains unproved')


if __name__ == '__main__':
    main()
