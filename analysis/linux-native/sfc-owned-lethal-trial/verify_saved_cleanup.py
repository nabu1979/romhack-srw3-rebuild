#!/usr/bin/env python3
"""Read one pinned existing Linux state without loading or executing it.

Outputs hashes and structural facts only. No RAM/ROM/code bytes are exported.
The state is the already-created normal Linux slot used by fixture-v1. This
does not create a fixture, prove a future cleanup, or test runtime compatibility.
"""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path

STATE_SHA = 'e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421'
BOOT_SHA = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
COPY_SHA = '9a964ed5d91c2c0caabd509897135b154c899f1b7b9846a96f004549ce3b9039'
SCOPE_SHA = '442b82374b5956e778449c48f2d6b8e4c8ecfdaa34cc447c62ccd2508b847cad'
SPANS = (
    ('subdispatcher', 0x800934f4, 0x44),
    ('post_commit_hp_branch', 0x80089860, 0x54),
    ('enemy_removal_scan', 0x8008c2d8, 0xf8),
    ('vm_return_pop', 0x80069f18, 0x38),
    ('battle_cleanup_script', 0x80011eee, 0x63),
    ('common_death_script', 0x800121f4, 0x44),
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def parse_state(data):
    require(sha(data) == STATE_SHA, 'Not the approved existing normal Linux state')
    require(len(data) >= 36, 'Truncated state header')
    header = struct.unpack_from('<9I', data)
    require(header == (0x50535842, 9, 0xc4daeb88, 0x8013c000,
                       0x1b6950cb, 0x1e, 0x12, 19, 0xa4579985),
            'Pinned v9 header mismatch')
    sections, framing = {}, []
    pos = 36
    for _ in range(header[7]):
        require(pos + 16 <= len(data), 'Truncated section header')
        tag, flags, length = struct.unpack_from('<IIQ', data, pos)
        pos += 16
        require(flags in (0, 1) and tag not in sections, 'Section flags/duplicate')
        require(length <= len(data) - pos, 'Truncated section payload')
        payload = data[pos:pos + length]
        pos += length
        if flags:
            require(len(payload) >= 4, 'Compressed section lacks raw length')
            raw_length, = struct.unpack_from('<I', payload)
            require(raw_length <= 8 * 1024 * 1024, 'Unexpected inflated size')
            inflater = zlib.decompressobj()
            raw = inflater.decompress(payload[4:], raw_length + 1)
            require(inflater.eof and not inflater.unused_data and
                    not inflater.unconsumed_tail and len(raw) == raw_length,
                    'Compressed section framing mismatch')
        else:
            raw = payload
        sections[tag] = raw
        framing.append({'tag': hex(tag), 'zlib': bool(flags),
                        'stored_bytes': length, 'raw_bytes': len(raw)})
    require(pos == len(data), 'Trailing bytes')
    require(len(sections[1]) == 524 and len(sections[2]) == 0x200000,
            'CPU/RAM wire geometry mismatch')
    return header, sections, framing

def inspect(state_path, boot_path, generated_path, runtime_path):
    state, boot = state_path.read_bytes(), boot_path.read_bytes()
    require(sha(boot) == BOOT_SHA, 'BOOT identity mismatch')
    require(boot[:8] == b'PS-X EXE' and
            struct.unpack_from('<I', boot, 24)[0] == 0x80010000,
            'BOOT text mapping mismatch')
    header, sections, framing = parse_state(state)
    ram, cpu = sections[2], sections[1]
    copied = ram[0x15d9b4:0x15d9b4 + 1920]
    carrier = boot[0x12c880:0x12c880 + 1920]
    scope = ram[0x15dd00:0x15ddf4]
    require(copied == carrier and sha(copied) == COPY_SHA, 'Copied helper mismatch')
    require(scope == boot[0x12cbcc:0x12ccc0] and sha(scope) == SCOPE_SHA,
            'Copied scope hook mismatch')
    require(copied[1832:] == bytes(88), 'Copied helper padding mismatch')
    require(struct.unpack_from('<I', ram, 0x69d30)[0] == 0x08057740,
            'VM dispatch hook differs')
    spans = []
    for name, start, length in SPANS:
        raw = ram[start & 0x1fffff:(start & 0x1fffff) + length]
        offset = start - 0x80010000 + 0x800
        require(raw == boot[offset:offset + length], 'Saved code differs: ' + name)
        spans.append({'name': name, 'cpu_start': hex(start), 'length': hex(length),
                      'saved_ram_equals_boot': True, 'sha256': sha(raw)})
    depth, = struct.unpack_from('<I', ram, 0x13bf98)
    require(depth == 6, 'Saved VM depth differs')
    stack = struct.unpack_from('<6I', ram, 0x150d08)
    require(stack[-1] == 0x800173b1, 'Saved outer return differs')
    identities = {}
    for name in ('SLPS_025.30_full_122.c', 'SLPS_025.30_full_137.c'):
        identities['generated/' + name] = sha((generated_path / name).read_bytes())
    for name in ('include/boot_state.h', 'src/boot_state.c',
                 'src/dirty_ram_interp.c', 'src/main.cpp',
                 'include/overlay_loader.h', 'src/overlay_loader.c'):
        identities['runtime/' + name] = sha((runtime_path / name).read_bytes())
    require(sha(state_path.read_bytes()) == STATE_SHA and
            sha(boot_path.read_bytes()) == BOOT_SHA, 'Input changed during read')
    return {
        'date': '2026-10-18', 'method': 'read-only existing v9 Linux state section decode',
        'state_sha256': STATE_SHA, 'boot_sha256': BOOT_SHA,
        'header_words': [hex(x) for x in header], 'sections': framing,
        'copied_helper': {'ram_start': '0x8015d9b4', 'boot_file_offset': '0x12c880',
                          'length': 1920, 'equal': True, 'sha256': COPY_SHA,
                          'helper_bytes': 1832, 'zero_padding_bytes': 88},
        'scope_hook': {'ram_start': '0x8015dd00', 'boot_file_offset': '0x12cbcc',
                       'length': 244, 'equal': True, 'sha256': SCOPE_SHA},
        'saved_code_spans': spans,
        'saved_vm': {'cpu_pc': hex(struct.unpack_from('<I', cpu, 128)[0]),
                     'operand_pointer': hex(struct.unpack_from('<I', ram, 0x13bf78)[0]),
                     'depth': depth, 'return_stack': [hex(x) for x in stack],
                     'outer_return_candidate': '0x800173b1'},
        'read_source_sha256': identities,
        'establishes': ['saved copied helper equals pinned BOOT carrier',
                        'saved cleanup code equals pinned BOOT code',
                        'saved VM stack contains proposed outer return'],
        'does_not_establish': ['a later killed battle reaches that return',
                               'normal UI reaches a second fixed-pair battle',
                               'future runtime source/native safety or source-state acceptance'],
        'inputs_unchanged': True, 'runtime_executions': 0, 'new_state_captures': 0,
        'state_writes': 0, 'game_source_writes': 0, 'runtime_observers_added': 0,
    }

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('state', 'boot', 'generated', 'runtime', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    require(args.output.resolve() not in
            {args.state.resolve(), args.boot.resolve()}, 'Output cannot overwrite input')
    result = inspect(args.state, args.boot, args.generated, args.runtime)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
