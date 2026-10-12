#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent read-only audit of existing records. Never launches an emulator.

Only aggregate counts, addresses, and hashes are emitted. No producer modules
are imported and no payload, trace, screen, or per-frame dump is exported.
"""
import argparse
import collections
import hashlib
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CAPTURE = ROOT / 'episode-title/load-boundary-capture'
WORK = CAPTURE / 'private/load-01'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def stack_ids(event):
    value = event['stack']
    require(isinstance(value, dict), 'Stack JSON representation changed')
    require(set(value) == {str(i) for i in range(1, len(value) + 1)}, 'Stack keys')
    return [value[str(i)] for i in range(1, len(value) + 1)]


def collect_calls(events):
    active, calls = [], {}
    for i, e in enumerate(events):
        require(e['seq'] == i + 1, 'Event sequence')
        if i:
            p = events[i - 1]
            require(all(e[k] >= p[k] for k in ('cycles', 'frame', 'host_monotonic_ns')), 'Clock decreased')
        if e['kind'] == 'enter':
            require(e['id'] not in calls, 'Duplicate call ID')
            require(e['parent'] == (active[-1] if active else 0), 'Call parent')
            require(e['sp'] == e['entry_sp'] and e['cpu_pc'] == e['address'], 'Entry register identity')
            calls[e['id']] = {'enter': e, 'children': []}
            if active:
                calls[active[-1]]['children'].append(e['id'])
            active.append(e['id'])
        require(stack_ids(e) == active, 'Recorded stack identity')
        if e['kind'] == 'return':
            require(active and active[-1] == e['id'], 'Non-LIFO return')
            c = calls[active.pop()]
            a = c['enter']
            require(all(e[k] == a[k] for k in ('id', 'name', 'parent', 'return_pc')), 'Return identity')
            require(e['sp'] == a['entry_sp'] and e['cpu_pc'] == a['return_pc'], 'Return PC/SP')
            c['return'] = e
    require(not active and all('return' in c for c in calls.values()), 'Unclosed calls')
    return calls


def category(name):
    if name == 'decode':
        return 'decoder_inclusive_unobserved_interrupts'
    if name in ('sector_copy', 'sector_copy_alt'):
        return 'cd_sector_driver_call'
    if name.startswith('cd_'):
        return 'cd_command_read_or_completion_call'
    if name in ('gpu_draw_sync', 'gpu_low_sync'):
        return 'gpu_sync_call'
    if name.startswith('gpu_'):
        return 'gpu_upload_queue_or_other_api_call'
    return 'loader_or_initializer_remainder'


def partition(calls, start, stop):
    """Call interval minus immediate-child intervals, not event integration."""
    chosen = {i: c for i, c in calls.items() if start['seq'] < c['enter']['seq'] < stop['seq']}
    totals = collections.Counter()
    inclusive = collections.defaultdict(lambda: {'calls': 0, 'guest_cycles': 0, 'vsync_delta_sum': 0})
    top = 0
    for i, c in chosen.items():
        a, z = c['enter'], c['return']
        require(z['seq'] < stop['seq'], 'Call crosses focus boundary')
        span = z['cycles'] - a['cycles']
        child_sum = 0
        previous_end = a['cycles']
        for j in c['children']:
            child = chosen[j]
            ca, cz = child['enter'], child['return']
            require(previous_end <= ca['cycles'] <= cz['cycles'] <= z['cycles'], 'Child intervals overlap')
            previous_end = cz['cycles']
            child_sum += cz['cycles'] - ca['cycles']
        require(span >= child_sum, 'Children exceed parent')
        totals[category(a['name'])] += span - child_sum
        f = inclusive[a['name']]
        f['calls'] += 1
        f['guest_cycles'] += span
        f['vsync_delta_sum'] += z['frame'] - a['frame']
        if a['parent'] == 0:
            top += span
    duration = stop['cycles'] - start['cycles']
    require(top <= duration, 'Top-level interval overflow')
    totals['vm_scheduler_or_uninstrumented_remainder'] = duration - top
    require(sum(totals.values()) == duration, 'Partition conservation')
    return chosen, dict(totals), dict(inclusive)


def audit_reads(events, calls):
    reads = [c for c in calls.values() if c['enter']['name'] == 'cd_read']
    rows, last_handshake = [], None
    for index, c in enumerate(reads):
        a, z = c['enter'], c['return']
        n, lba, dest = a['sectors'], a['location']['lba'], a['destination']
        msf = a['location']
        def bcd(value):
            require(0 <= value <= 255 and value % 16 < 10 and value // 16 < 10, 'BCD digit')
            return (value // 16) * 10 + value % 16
        minute, second, sector = [bcd(msf[k]) for k in ('minute', 'second', 'sector')]
        require(second < 60 and sector < 75 and (minute * 60 + second) * 75 + sector - 150 == lba, 'MSF/LBA identity')
        next_seq = reads[index + 1]['enter']['seq'] if index + 1 < len(reads) else events[-1]['seq']
        require(last_handshake is None or last_handshake < a['seq'], 'Overlapping read lifetime')
        require(z['return_value'] == 1 and z['state']['sync_remaining'] == n, 'Read acceptance/count')
        require(z['state']['sync_destination'] == dest and z['state']['sync_sector_cursor'] == lba, 'Read initialized location')
        linked = [e for e in events if e.get('read_id') == a['id']]
        callbacks = [e for e in linked if e['kind'] == 'sector_callback']
        commits = [e for e in linked if e['kind'] in ('sector_committed', 'sector_committed_alt')]
        handshake = [e for e in linked if e['kind'] == 'handshake_clear']
        require(len(callbacks) == len(commits) == n and len(handshake) == 1, 'Read counts/handshake')
        previous_seq = z['seq']
        for j, (cb, cm) in enumerate(zip(callbacks, commits)):
            require(previous_seq < cb['seq'] < cm['seq'] < next_seq, 'Sector event ordering')
            previous_seq = cm['seq']
            for event, remaining, offset in ((cb, n - j, j), (cm, n - j - 1, j + 1)):
                st = event['state']
                require(st['sync_remaining'] == remaining, 'Remaining-sector decrement')
                require(st['sync_destination'] == dest + offset * 2048, 'Sector destination advance')
                require(st['sync_sector_cursor'] == lba + j, 'Sector LBA advance')
                require(st['sync_words_per_sector'] == 512, 'Sector word size')
        h = handshake[0]
        require(previous_seq < h['seq'] < next_seq, 'Handshake event ordering')
        require(h['state']['sync_remaining'] == h['state']['sync_handshake'] == 0, 'Handshake terminal flags')
        require(h['state']['sync_sector_cursor'] == lba + n, 'Terminal sector cursor')
        require(h['state']['sync_destination'] == dest + n * 2048, 'Terminal destination')
        last_handshake = h['seq']
        waits = [x for x in calls.values() if x['enter']['name'] == 'cd_wait' and x['enter'].get('read_id') == a['id']]
        for w in waits:
            if w['enter']['a0'] == 0:
                require(w['return']['seq'] > h['seq'] and w['return']['return_value'] == 0, 'Blocking wait completion')
        prior_seq = reads[index - 1]['enter']['seq'] if index else 0
        controls = [x for x in calls.values() if x['enter']['name'] == 'cd_control' and prior_seq < x['enter']['seq'] < a['seq'] and x['enter']['parent'] == a['parent']]
        setloc = [x for x in controls if x['enter']['command'] == 2 and x['enter'].get('location', {}).get('lba') == lba]
        s = setloc[-1]['enter'] if setloc else None
        rows.append({'id': a['id'], 'phase': a['phase'], 'lba': lba, 'sectors': n,
                     'file_id': a.get('file_id'), 'index': a.get('index'), 'return_pc': a['return_pc'],
                     'entry_seq': a['seq'], 'handshake_seq': h['seq'],
                     'request_to_first_committed': commits[0]['cycles'] - a['cycles'],
                     'first_to_last_committed': commits[-1]['cycles'] - commits[0]['cycles'],
                     'last_to_handshake': h['cycles'] - commits[-1]['cycles'],
                     'request_to_handshake': h['cycles'] - a['cycles'],
                     'setloc_to_handshake': h['cycles'] - s['cycles'] if s else None})
    return rows


def audit_source(manifest, run, calls):
    expected = manifest['input_sha256']
    require(expected == run['input_sha256'] == run['after_sha256'], 'Before/after protected digests')
    current = {name: sha(path) for name, path in manifest['paths'].items()}
    require(current == expected, 'Protected input changed since run')
    for i in (1, 2):
        require(sha(WORK / f'card{i}.mcd') == expected[f'card{i}'], 'Private save copy changed')
    require(sha(WORK / 'config.lua') == manifest['config_sha256'], 'Configuration digest')
    require(sha(WORK / 'expected-exe.payload') == manifest['expected_sha256'], 'Expected RAM digest')
    original = Path(manifest['paths']['original_exe']).read_bytes()
    native = Path(manifest['paths']['native_exe']).read_bytes()
    payload = (WORK / 'expected-exe.payload').read_bytes()
    require(native[2048:] == payload, 'Native EXE/payload identity')
    plan = manifest['plan']
    require(expected['original_exe'] == plan['original_sha256'], 'Original EXE plan binding')
    for span in plan['spans']:
        a, z = span['start'], span['end_exclusive']
        b = original[a - 0x8000f800:z - 0x8000f800]
        require(b == native[a - 0x8000f800:z - 0x8000f800] == payload[a - 0x80010000:z - 0x80010000], 'Protected original-code span')
        require(hashlib.sha256(b).hexdigest() == span['sha256'] and len(b) == span['bytes'], 'Span digest')
    for address, word in plan['gates'].items():
        require(struct.unpack_from('<I', original, int(address) - 0x8000f800)[0] == word, 'Original instruction gate')
    sites = {c['enter']['return_pc'] - 8 for c in calls.values()}
    for c in calls.values():
        require(plan['functions'].get(str(c['enter']['address'])) == c['enter']['name'], 'Function symbol/address binding')
    for a in sites:
        require(original[a - 0x8000f800:a - 0x8000f800 + 8] == native[a - 0x8000f800:a - 0x8000f800 + 8], 'Observed caller changed')
    source = Path(manifest['paths']['observer']).read_text()
    allowed = {'getMemoryAsFile', 'getRegisters', 'getMemPtr', 'getCPUCycles', 'quit', 'addBreakpoint', 'GPU.takeScreenShot', 'Events.createEventListener'}
    actual = set(re.findall(r'PCSX\.([A-Za-z0-9_.]+)\s*\(', source))
    require(actual <= allowed, 'Unexpected PCSX API')
    forbidden = [r'\bmem\s*:\s*write', r'\bregs(?:\.[\w]+|\[[^]]+\])+\s*=(?!=)', r'\bram\s*\[[^]]+\]\s*=', r'loadSaveState', r'saveSaveState', r'loadExe', r'ffi\.cast\(["\']uint8_t']
    require(not any(re.search(pattern, source) for pattern in forbidden), 'Observer mutation source')
    require("ffi.cast('const uint8_t*'" in source, 'Const RAM view')
    return {'protected_input_count': len(current), 'protected_code_spans': len(plan['spans']), 'instruction_gates': len(plan['gates']), 'observed_call_sites_checked': len(sites), 'source_sha256': {k: current[k] for k in ('observer', 'contract', 'preparer', 'runner')}, 'original_exe_sha256': current['original_exe'], 'saves_unchanged': True}


def audit_public_aggregate(events, calls, chosen, totals, focused):
    path = CAPTURE / 'public/evidence.json'
    digest = sha(path)
    data = json.loads(path.read_text())
    require(data['disjoint_instrumented_stack_partition_guest_cycles'] == totals, 'Public partition mismatch')
    core = data['core_totals']
    require(core['read_calls'] == len(focused) and core['read_sectors'] == sum(r['sectors'] for r in focused) and core['read_bytes'] == core['read_sectors'] * 2048, 'Public read totals')
    decodes = [c for c in chosen.values() if c['enter']['name'] == 'decode']
    require(core['decoder_calls'] == len(decodes), 'Public decoder count')
    for field, key in (('decoder_input_bytes', 'input_bytes'), ('decoder_output_bytes', 'output_bytes')):
        require(core[field] == sum(c['return'][key] for c in decodes), 'Public decoder bytes')
    for c in decodes:
        a, z = c['enter'], c['return']
        require(z['output_bytes'] == z['return_value'], 'Decoder output return identity')
        require(0x80000000 <= a['a0'] <= a['a0'] + z['input_bytes'] <= 0x80200000 and 0x80000000 <= a['a1'] <= a['a1'] + z['output_bytes'] <= 0x80200000, 'Decoder RAM bounds')
    markers = [next(e for e in events if e['kind'] == 'window_start'), next(e for e in events if e['kind'] == 'return' and e['name'] == 'map_init'), next(e for e in events if e['kind'] == 'black_tail_boundary'), next(e for e in events if e['kind'] == 'load_window_complete')]
    for stage, left, right in zip(data['stages'], markers, markers[1:]):
        sc = [c for c in calls.values() if left['seq'] <= c['enter']['seq'] < right['seq'] and c['return']['seq'] <= right['seq']]
        reads = [c for c in sc if c['enter']['name'] == 'cd_read']
        decs = [c for c in sc if c['enter']['name'] == 'decode']
        require(stage['guest_cycles'] == right['cycles'] - left['cycles'] and stage['vsync_delta'] == right['frame'] - left['frame'], 'Public stage clocks')
        require(stage['read_calls'] == len(reads) and stage['read_sectors'] == sum(c['enter']['sectors'] for c in reads), 'Public stage reads')
        require(stage['decoder_calls'] == len(decs) and stage['decoder_output_bytes'] == sum(c['return']['output_bytes'] for c in decs), 'Public stage decoding')
    for name, g in core['gpu_api'].items():
        cs = [c for c in chosen.values() if c['enter']['name'] == name]
        require(g['calls'] == len(cs) and g['guest_cycles_inclusive'] == sum(c['return']['cycles'] - c['enter']['cycles'] for c in cs), 'Public GPU call totals')
        require(g['requested_transfer_bytes_sum'] == sum(c['enter'].get('requested_transfer_bytes', 0) for c in cs), 'Public GPU requested bytes')
    require(sha(path) == digest, 'Public aggregate changed during audit')
    serialized = json.dumps(data)
    require(not re.search(r'/(?:workspace|home|root|tmp)/', serialized), 'Public private absolute path')
    require(not any(key in serialized for key in ('host_monotonic_ns', 'interrupted_pc', 'cpu_pc', 'entry_sp')), 'Public raw event fields')
    return {'sha256': digest, 'stages': [{'name': s['name'], 'vsync_delta': s['vsync_delta'], 'guest_cycles': s['guest_cycles']} for s in data['stages']], 'no_private_absolute_paths_or_raw_event_rows': True}


def audit():
    paths = {n: WORK / n for n in ('events.jsonl', 'prepared.json', 'run.json', 'analysis-core.json')}
    before = {n: sha(p) for n, p in paths.items()}
    events = [json.loads(line) for line in paths['events.jsonl'].read_text().splitlines()]
    manifest, run, producer = [json.loads(paths[n].read_text()) for n in ('prepared.json', 'run.json', 'analysis-core.json')]
    final = events[-1]
    require(final['kind'] == 'complete' and final['success'] and final['open_calls'] == 0, 'Successful bounded terminal')
    require(run['returncode'] == 0 and not run['timed_out'] and run['emulator_launch_count'] == 1, 'Single successful run')
    require(all(final[k] == run[k] == 0 for k in ('ram_writes', 'register_writes')), 'Mutation counters')
    require(not final['snapshot_restore'] and not run['snapshot_restore'], 'Snapshot flag')
    calls = collect_calls(events)
    boundaries = {}
    for kind in ('window_start', 'black_tail_boundary', 'load_window_complete'):
        matches = [e for e in events if e['kind'] == kind]
        require(len(matches) == 1 and not stack_ids(matches[0]), 'Unique empty-stack scope boundary')
        boundaries[kind] = matches[0]
    start, stop, finish = [boundaries[k] for k in ('window_start', 'black_tail_boundary', 'load_window_complete')]
    require([start['fetch'], stop['fetch'], finish['fetch']] == [0x80010be9, 0x80010c46, 0x80010c77], 'VM boundary identity')
    require(finish['state']['async_pending'] == 0 and finish['state']['async_state'] == 2 and finish['state']['sync_remaining'] == finish['state']['sync_handshake'] == 0, 'Terminal async/sync quiescence')
    chosen, totals, inclusive = partition(calls, start, stop)
    _, all_totals, _ = partition(calls, start, finish)
    rows = audit_reads(events, calls)
    focused = [r for r in rows if r['entry_seq'] < stop['seq']]
    require(all(r['handshake_seq'] < stop['seq'] for r in focused), 'CD request crosses focus stop')
    require(totals == producer['exclusive_instrumented_stack_partition_guest_cycles'], 'Producer exclusive totals disagree')
    require(inclusive == producer['inclusive_function_timings_do_not_sum'], 'Producer inclusive totals disagree')
    require(len(chosen) == producer['instrumented_calls'] and len(focused) == producer['read_count'], 'Producer counts disagree')
    prows = {r['id']: r for r in producer['reads']}
    for r in focused:
        p = prows[r['id']]
        require(r['sectors'] == p['sectors'] and r['lba'] == p['location']['lba'], 'Producer read extent disagrees')
        for k in ('request_to_first_committed', 'first_to_last_committed', 'last_to_handshake', 'request_to_handshake', 'setloc_to_handshake'):
            require(r[k] == (p[k]['guest_cycles'] if p[k] is not None else None), 'Producer read timing disagrees')
        require(r['request_to_first_committed'] + r['first_to_last_committed'] + r['last_to_handshake'] == r['request_to_handshake'], 'Read phase timing conservation')
    expected_resources = {(17, 189): [(212756, 1), (213948, 5)], (1, 0): [(156448, 1), (156448, 2)], (0, 9): [(156055, 1), (156192, 15)]}
    for resource, expected in expected_resources.items():
        rs = [r for r in focused if (r['file_id'], r['index']) == resource]
        require([(r['lba'], r['sectors']) for r in rs] == expected and [r['phase'] for r in rs] == ['index_header', 'payload'], 'Target two-stage extent')
    source = audit_source(manifest, run, calls)
    public = audit_public_aggregate(events, calls, chosen, totals, focused)
    require(before == {n: sha(p) for n, p in paths.items()}, 'Records changed during audit')
    return {'schema': 'srw3-load-boundary-independent-audit-v1', 'status': 'PASS_WITH_MEASUREMENT_LIMITS',
            'input_record_sha256': before, 'source_integrity': source, 'producer_public_aggregate': public,
            'whole_trace': {'events': len(events), 'calls': len(calls), 'reads': len(rows), 'sectors': sum(r['sectors'] for r in rows), 'stop_frame': finish['frame'], 'guest_cycles': finish['cycles'] - start['cycles'], 'partition_sum': sum(all_totals.values())},
            'focus': {'start_frame': start['frame'], 'stop_frame': stop['frame'], 'vsync_delta': stop['frame'] - start['frame'], 'guest_cycles': stop['cycles'] - start['cycles'], 'calls': len(chosen), 'reads': len(focused), 'sectors': sum(r['sectors'] for r in focused), 'bytes': sum(r['sectors'] for r in focused) * 2048, 'exclusive_partition_guest_cycles': totals},
            'checks': ['source binding and no observed mutation API', 'input and original/save digest identity', 'full-trace LIFO/PC/SP/stack identity', 'monotonic guest/frame/host clocks', 'read ID and nonoverlapping completed request lifetimes', 'every sector count/destination/LBA cursor and completion flags', 'independent immediate-child subtraction timing partition', 'corrected producer phase timings and target two-stage extents'],
            'limits': ['No emulator launch by this audit.', 'Source review and digests establish this recorded observer, not arbitrary future observer safety.', 'VM boundary window is not an independent pixel measurement of the complete black-screen duration.', 'Redux guest cycles and VSync deltas are not real-PS1 seconds.', 'Disjoint instrumented-call partition does not identify exclusive CPU/CD/GPU activity.', 'GPU call return is not proof of DMA/GPU transfer completion; unmeasured activity remains unmeasured.', 'Measured observer callback time is whole-boot accumulated time, excludes the currently finishing callback and setup/shutdown, and is not focus-window overhead.', 'Old private analysis.json used stale Setloc matches and full-run scope; it is superseded and must not be published.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    target = args.output.resolve()
    require(target.is_relative_to(HERE.parent) and target.parent.name in ('public', 'private'), 'Audit-owned output only')
    result = audit()
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'focus': result['focus']}, ensure_ascii=False))
