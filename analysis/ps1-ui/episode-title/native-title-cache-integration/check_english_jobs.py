#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only, first-title proof for a two-byte native visibility substitution.

The candidate exists only in memory. No game/media output or emulator launch is
performed. Public output contains self-authored analysis, hashes and numerical
gates, never extracted script or executable byte arrays.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MAP_BASE = 0x801C0000
EXE_BASE = 0x8000F800
PATCH_OFFSETS = (0x1BCE, 0x1CA8)
SOURCE_HASH = 'c221549fe2bd45003858b33aa56a53c2ca1ac80d19134cc7991de0b1f63bc7a1'
SOURCES = {
    'job': ('episode-title/native-map-overlay/private/build-01/MAP_EFF.BIN', SOURCE_HASH),
    'exe': ('private/inputs/ps1-extracted/boot.exe', 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'),
    'ram': ('private/episode-title-render-assets/title-ram.bin', '0f038a2f2309d2a7ea2d1c5a41ac4e3eaa1d5891e21e7466252149646c32590b'),
    'trace': ('episode-title/index-cache-native/private/candidate-07/events.jsonl', 'eb642fb75f4a859dca7787b0c52c4042f70f213f7c52d93d61b1e28706dac86a'),
}
ENGLISH = {0x1BB2: 22, 0x1BEE: 13, 0x1BF8: 24,
           0x1C76: 22, 0x1CC8: 13, 0x1CD2: 24}
JAPANESE = {0x1C05: 23, 0x1C2F: 23, 0x1C5D: 23}
CHILDREN = ([0x1BB2] + [0x1C76] * 4 + [0x1BEE] + [0x1CC8] * 4
            + [0x1BF8] + [0x1CD2] * 4 + [0x1B0A, 0x1B4D, 0x1B6A, 0x1B8A]
            + [0x1C05, 0x1C2F] * 7 + [0x1C5D, 0x1ADD])

# Each entry is an independently checked numerical instruction gate.
WORD_GATES = {
    0x80060270: 0x8C820000, 0x80060274: 0x00000000,
    0x80060278: 0x34420002, 0x8006027C: 0xAC820000,
    0x80060280: 0x03E00008, 0x80060284: 0x24A20001,
    0x80060288: 0x8C820000, 0x8006028C: 0x2403FFFD,
    0x80060290: 0x00431024, 0x80060294: 0xAC820000,
    0x80060298: 0x03E00008, 0x8006029C: 0x24A20001,
    0x8005C3B8: 0xAD020010, 0x8005C3C0: 0x0C017C49,
    0x8005C3C4: 0x01002021, 0x8005C3C8: 0x8FBF0014,
    0x8005F168: 0x2403FFFD, 0x8005F16C: 0x00431024,
    0x8005F170: 0x00041902, 0x8005F174: 0x30630002,
    0x8005F178: 0x00431025, 0x8005C5B8: 0x30420001,
    0x8005C7F4: 0x8DC40000, 0x8005C7FC: 0x30830003,
    0x8005C800: 0x14620451, 0x8005C808: 0x30420001,
}
SPAN_GATES = {
    (0x800632FC, 0x800633C0): '97935c7c167020c5ce0fd27dea1154e30d820a5bc0ed1e88c63636d974b32ffe',
    (0x8005F124, 0x8005F2B4): '649f4733584068639d39dfa7daad35e6a9bab91587c3877d0b86e3e418e92cb2',
    (0x8005C288, 0x8005C3DC): 'f480648def733170ac06ca806898d40e357ac077a259f30eb9e3bcae3ae778ba',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def u16(data, offset):
    return struct.unpack_from('<H', data, offset)[0]


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def patch_job(source):
    """Return the two-byte candidate in memory, after exact source gates."""
    require(len(source) == 53889 and sha(source) == SOURCE_HASH, 'Pinned whole job')
    candidate = bytearray(source)
    for offset in PATCH_OFFSETS:
        require(source[offset] == 0xC3, 'Original draw-enable opcode')
        candidate[offset] = 0xC4
    result = bytes(candidate)
    require([i for i, (a, b) in enumerate(zip(source, result)) if a != b]
            == list(PATCH_OFFSETS), 'Exactly two changed bytes')
    require(len(result) == len(source), 'Same job length')
    return result


def make_plan(root=ROOT):
    root = Path(root)
    data = {}
    for name, (relative, expected) in SOURCES.items():
        path = root / relative
        require(path.is_file() and path.resolve() == path, 'Unaliased source: ' + name)
        data[name] = path.read_bytes()
        require(sha(data[name]) == expected, 'Source identity: ' + name)
    job, exe, ram = (data[k] for k in ('job', 'exe', 'ram'))
    result = patch_job(job)
    for address, word in WORD_GATES.items():
        require(u32(exe, address - EXE_BASE) == word, 'Instruction gate: ' + hex(address))
    for (start, end), expected in SPAN_GATES.items():
        require(sha(exe[start - EXE_BASE:end - EXE_BASE]) == expected,
                'Known handler span: ' + hex(start))
    for opcode, handler in ((0xC3, 0x80060270), (0xC4, 0x80060288)):
        require(u32(exe, 0x8011CF5C + opcode * 4 - EXE_BASE) == handler,
                'Exact opcode dispatch table entry')
    events = [json.loads(line) for line in data['trace'].splitlines()]
    enqueues = [e for e in events if e['kind'] == 'job_enqueue']
    require(len(enqueues) == 36 and [e['ordinal'] for e in enqueues] == list(range(1, 37)),
            'Complete finite enqueue sequence')
    require([e['gpr']['v0'] - MAP_BASE for e in enqueues[1:]] == CHILDREN,
            'All 35 immediate child destinations')
    rows = []
    for event in enqueues[1:]:
        offset = event['gpr']['s1'] - MAP_BASE
        target = event['gpr']['v0'] - MAP_BASE
        require(job[offset] == 0xF0 and job[offset + 1] == 0x80,
                'Known F0 enqueue node')
        descriptor = u16(job, offset + 7) | 0x10 | 0x40
        require(descriptor == 0xC051 and descriptor & 0x20 == 0,
                'All immediate children initially hidden')
        require(offset + 9 + struct.unpack_from('<h', job, offset + 9)[0] == target,
                'Exact relative child destination')
        kind = ('english' if target in ENGLISH else
                'japanese' if target in JAPANESE else 'other_preserved')
        rows.append({'ordinal': event['ordinal'], 'source_offset': hex(offset),
                     'target_offset': hex(target), 'kind': kind,
                     'first_title_sprite': (ENGLISH | JAPANESE).get(target),
                     'spawn_descriptor': hex(descriptor)})
    require([r['ordinal'] for r in rows if r['kind'] == 'english'] == list(range(2, 17)),
            'Exactly English enqueues 2 through 16')
    # First-title selectors are read only from the already captured RAM.
    scene = u32(ram, 0x13BD3C) & 0x1FFFFF
    number, selector = ram[scene + 0x11:scene + 0x13]
    base, table = u16(ram, 0x13BDC4), ram[0x1220B8 + selector]
    require((number, selector, base, table) == (1, 1, 0, 1), 'Pinned first-title selector')
    require(base + 12 + number % 10 == 13, 'English units sprite')
    require(base + 24 + 2 * ((table - 1) % 20) == 24, 'English title sprite')
    require(base + 23 + 2 * ((table - 1) % 20) == 23, 'Japanese title sprite')
    for increment, loop in ((0x1BB7, 0x1BB8), (0x1C7B, 0x1C7C)):
        require(job[increment] == 0xC1 and job[loop] == 0xF8 and job[loop + 1] == 22,
                'Hidden label-selection increment loop')
        require(loop + 2 + struct.unpack_from('<h', job, loop + 2)[0] == increment,
                'Finite label-selection loop returns to increment')
    for jump, destination in ((0x1BF5, 0x1BC5), (0x1C02, 0x1BC5),
                              (0x1CCF, 0x1C80), (0x1CDC, 0x1C80)):
        require(job[jump] == 0xF9 and jump + 1 + struct.unpack_from('<h', job, jump + 1)[0]
                == destination, 'English shared-tail branch')
    for offset in (0x1C15, 0x1C45, 0x1C72):
        require(job[offset] == result[offset] == 0xC3, 'Japanese visibility preserved')
    require(job[0x1832:0x1B0A] == result[0x1832:0x1B0A], 'Root and cleanup bytes preserved')
    require(job[0x1AC5] == result[0x1AC5] == 180, 'Hold operand preserved')
    # The two handlers differ only in whether bit 1 is set or cleared. Their
    # checked instructions contain no branches, other stores or differing length.
    for flags in (0, 1, 2, 3, 0xFFFFFFFF, *(1 << i for i in range(32))):
        require(((flags | 2) ^ (flags & 0xFFFFFFFD)) == 2,
                'Only drawing bit differs')
    for name, (relative, expected) in SOURCES.items():
        require(sha((root / relative).read_bytes()) == expected, 'Read-only source preservation')
    return {
        'scope': 'Static, bounded first-title two-byte visibility candidate; no runtime claim',
        'source_sha256': {k: v[1] for k, v in SOURCES.items()},
        'candidate_job_sha256': sha(result), 'candidate_job_size': len(result),
        'patches': [{'file_offset': hex(o), 'expected': 0xC3, 'replacement': 0xC4}
                    for o in PATCH_OFFSETS],
        'changed_bytes': 2, 'all_other_job_bytes_identical': True,
        'native_code_bytes_added': 0, 'media_written': False, 'emulator_launched': False,
        'instruction_gates': {hex(a): hex(w) for a, w in WORD_GATES.items()},
        'known_handler_span_sha256': {hex(s) + ':' + hex(e): h
                                     for (s, e), h in SPAN_GATES.items()},
        'enqueue_count': 36, 'root_enqueue_preserved': True,
        'immediate_children': rows,
        'english_instance_count': 15, 'english_resources': [13, 22, 24],
        'japanese_resource': 23, 'japanese_visibility_offsets': ['0x1c15', '0x1c45', '0x1c72'],
        'root_hold_cleanup_unchanged': True, 'hold_operand': 180,
        'initial_visibility': {
            'spawn_descriptor': '0xc051', 'draw_request_bit_0x20': False,
            'constructor_rule': 'header bit 1 := (spawn descriptor >> 4) & 2',
            'initial_header_low_bits': 1,
            'staging': 'Label jobs perform a 22-iteration hidden C1/F8 selection loop; other English jobs jump directly to the hidden shared tail. Delays and signal waits occur while draw bit remains clear. Replacing the first and only C3 in each English shared tail with C4 cannot introduce an earlier visible stage.',
            'runtime_verification_required': True,
        },
        'object_layout': {'base_pointer_u32': '0x80153360', 'count_u16': '0x80153352',
                          'stride': 40, 'flags_u32_offset': 0, 'active_mask': 1,
                          'draw_mask': 2, 'sprite_u16_offset': 8,
                          'sprite_group': 'high byte', 'sprite_index': 'low byte',
                          'scale_u16_offsets': [12, 14], 'script_u32_offset': 16},
        'observer_gates': [
            {'pc': '0x8005c3c8', 'name': 'creation_committed', 'object_register': 't0',
             'condition': 'Track a new incarnation when object script is one of the six English child entries. Assert flags & 3 == 1 and both scales == 256. The current sprite may still be 0 before its selector runs.'},
            {'pc': '0x8005c800', 'name': 'render_decision', 'object_register': 't6',
             'header_register': 'a0', 'masked_flags_register': 'v1',
             'condition': 'During the bounded title window, for every active group 2/index 13,22,24 and every tracked English incarnation, assert read_u32(object) == a0, v1 == (a0 & 3), v0 == 3, and (a0 & 2) == 0. Include samples before the first C4.'},
            {'pc': '0x8005c808', 'name': 'render_pass', 'object_register': 't6',
             'condition': 'This is reached only when flags & 3 == 3. Assert zero tracked English or active group 2/index 13,22,24 hits during the title window.'},
            {'pc': '0x80060288', 'name': 'C4_entry', 'object_register': 'a0',
             'script_register': 'a1',
             'condition': 'Gate a1 to 0x801c1bce or 0x801c1ca8. Assert flags & 3 == 1, group 2, index in 13,22,24; save object/header/script. Expect 3 main and 12 trail executions on the traced path.'},
            {'pc': '0x80060298', 'name': 'C4_committed', 'object_register': 'a0',
             'condition': 'Match the gated C4 entry. Assert header_after == header_before & 0xfffffffd; object and script are unchanged, and v0 equals the committed header. Return delay advances script by one byte.'},
        ],
        'limits': [
            'No game, disc or runtime memory was modified by this checker.',
            'Cold-boot runtime checks must confirm absence of every early or later English draw pass, Japanese appearance, all enqueue/signal/wait/cleanup progression, and resource release.',
            'No exact cycle or frame equivalence is claimed; rendering work is intentionally skipped.',
            'Shared English child bodies may be reused by later titles. Later-title preservation is not established.',
            'Creation tracking must distinguish object-slot reuse and remain inside the known first-title window.',
        ],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--write-plan', type=Path)
    args = parser.parse_args()
    plan = make_plan(args.root)
    text = json.dumps(plan, indent=2) + '\n'
    if args.write_plan:
        with args.write_plan.open('x') as stream:
            stream.write(text)
    print(text)
