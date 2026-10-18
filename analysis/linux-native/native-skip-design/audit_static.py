#!/usr/bin/env python3
"""Read current private generated inputs; emit only hashes/addresses/counts.

No game execution, old observer import, runtime mutation, or game-source output.
"""
import hashlib
import json
import re
import struct
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
EXPECTED_UI = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
EXPECTED_STOCK = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
TARGETS = {
    '8005499C': 115,
    '8006A72C': 123, '800D5638': 158, '800D46D4': 158,
    '800D700C': 159, '800D716C': 159, '800D7B60': 159,
    '800D7038': 159, '800D0B98': 156,
    '80064694': 121, '8006450C': 121, '80064578': 121,
    '8006464C': 121, '80064654': 121, '8006468C': 121,
    '80064704': 121, '80064734': 121, '80064764': 121,
    '8009510C': 137, '800957A8': 137,
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def function_body(source, address):
    start = source.index('void func_' + address + '(CPUState* cpu)')
    # Alias bodies have their own ownership; do not silently count them twice.
    tail = source[start:]
    next_function = re.search(r'\n(?:static\s+)?void\s+(?:func_|psx_alias_body_)', tail)
    return tail[:next_function.start()] if next_function else tail

def audit():
    generated = BASE / 'private/project/generated'
    dispatch = (generated / 'SLPS_025.30_dispatch.c').read_text()
    images = [(BASE / f'private/{p}/disc/SLPS_025.30').read_bytes()
              for p in ('project', 'project-stock')]
    for blob, expected in zip(images, (EXPECTED_UI, EXPECTED_STOCK)):
        if digest(blob) != expected or blob[:8] != b'PS-X EXE':
            raise ValueError('unexpected input identity')
        if struct.unpack_from('<I', blob, 0x18)[0] != 0x80010000:
            raise ValueError('unexpected executable load address')
    ranges = {int(a, 16): int(n, 16) for a, n in re.findall(
        r'\{0x([0-9A-F]+)u, 0x([0-9A-F]+)u\},', dispatch)}
    cache = {}
    rows = []
    for address, shard in TARGETS.items():
        if shard not in cache:
            cache[shard] = (generated / f'SLPS_025.30_full_{shard}.c').read_text()
        body = function_body(cache[shard], address)
        entry = body.split('debug_server_log_call_entry', 1)[0]
        size = ranges[int(address, 16)]
        offset = int(address, 16) - 0x80010000 + 2048
        spans = [blob[offset:offset + size] for blob in images]
        if any(len(s) != size for s in spans):
            raise ValueError('incomplete source span')
        rows.append({
            'address': address, 'shard': shard,
            'continuation_count': len(re.findall(r'case 0x', entry)),
            'cps_jal_targets': sorted(set(re.findall(r'CPS jal -> 0x([0-9A-F]+)', body))),
            'cps_split_targets': sorted(set(re.findall(
                r'cpu->pc = 0x([0-9A-F]+)u; return;\s*/\* CPS (?:taken|j): split', body))),
            'c_fallthrough_targets': sorted(set(re.findall(
                r'func_([0-9A-F]+)\(cpu\);(?: return;)?\s*/\* fallthrough', body))),
            'declared_span_bytes': size,
            'stock_ui_declared_span_identical': spans[0] == spans[1],
            'ui_declared_span_sha256': digest(spans[0]),
        })
    lookup = {}
    for a in ['8006A7A4', '8006A7AC', '800D5660', '800D4708',
              '8006464C', '80064654', '8006468C', '80064704', '800D7DA8']:
        m = re.search(r'\{0x' + a + r'u, 0x([0-9A-F]+)u, \d+u, \d+u, (func_[0-9A-F]+)\}', dispatch)
        lookup[a] = {'dispatch_present': bool(m),
                     'continuation_pc': m.group(1) if m else None,
                     'body': m.group(2) if m else None}
    presentation = function_body(cache[158], '800D5638')
    boundary = presentation.split('block_800D5660:', 1)[1]
    checks = {
        'presentation_boundary_after_slice_before_original_push':
            boundary.index('psx_slice_block') < boundary.index('0x800D568Cu'),
        'presentation_boundary_single_body_label':
            cache[158].count('block_800D5660:') == 1,
        'presentation_boundary_is_resume_case': 'case 0x800D5660u:' in presentation,
        'subdispatcher_call_returns_800D4708':
            'cpu->gpr[31] = 0x800D4708u' in function_body(cache[158], '800D46D4'),
        'all_selected_declared_spans_equal': all(r['stock_ui_declared_span_identical'] for r in rows),
    }
    pad = function_body(cache[115], '8005499C')
    checks['packet_decode_addresses_in_order'] = (
        pad.index('0x80054A1Cu') < pad.index('0x80054A24u') <
        pad.index('0x80054A2Cu') < pad.index('0x80054A34u'))
    if not all(checks.values()):
        raise ValueError('static shape changed; revise design before use')
    return {
        'schema': 'srw3-native-skip-static-design-v1',
        'ui_boot_sha256': EXPECTED_UI, 'stock_boot_sha256': EXPECTED_STOCK,
        'psxrecomp_revision': '53a057f548cd1f93f1b4d8300caaeded72f4160d',
        'runtime_modified': False, 'game_execution': False, 'old_tools_executed': False,
        'private_generated_source_sha256': {
            f'SLPS_025.30_full_{k}.c': digest(v.encode()) for k, v in sorted(cache.items())},
        'runtime_source_sha256': {
            name: digest((BASE / 'psxrecomp' / name).read_bytes()) for name in (
                'runtime/src/sio.c', 'runtime/src/main.cpp',
                'runtime/src/mod_guest_services.c', 'runtime/include/mod_plugins.h',
                'runtime/src/interrupts.c', 'generated/OpenBIOS_dispatch.c')},
        'checks': checks, 'dispatch_boundaries': lookup, 'functions': rows,
        'limits': ['Declared spans are not full dependency or overlay identity proof.',
                   'Shape and identity checks do not establish runtime completion or result parity.'],
    }

if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
