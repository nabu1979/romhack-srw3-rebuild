# SPDX-License-Identifier: MIT
"""Numerical/hash-only independent static and frozen-record inspection."""
import collections
import hashlib
import json
from pathlib import Path
import struct
from audit_callback import EXE_SHA, ORIGINAL_SHA, START, END, ROOT, need, sha


def inspect():
    exe = (ROOT / 'private/inputs/ps1-extracted/boot.exe').read_bytes()
    need(sha(exe) == EXE_SHA, 'fixed EXE')
    base, size = struct.unpack_from('<II', exe, 0x18)
    need((base, size) == (0x80010000, 0x12c000), 'fixed payload mapping')
    callback = exe[START - base + 0x800:END - base + 0x800]
    need(len(callback) == 416 and sha(callback) == ORIGINAL_SHA, 'fixed callback range')
    word = lambda pc: struct.unpack_from('<I', exe, pc - base + 0x800)[0]
    need(word(END) == 0x27bdffb8, 'next function must remain outside allocation')
    external, pointers = [], []
    for offset in range(0x800, size + 0x800, 4):
        pc = base + offset - 0x800
        w = struct.unpack_from('<I', exe, offset)[0]
        op, target = w >> 26, None
        if op in (2, 3): target = ((pc + 4) & 0xf0000000) | ((w & 0x3ffffff) << 2)
        elif op in (1, 4, 5, 6, 7): target = pc + 4 + struct.unpack('<h', struct.pack('<H', w & 65535))[0] * 4
        if target is not None and START <= target < END and not START <= pc < END:
            external.append([pc, target])
        if START <= w < END: pointers.append([pc, w])
    need(not external and pointers == [[0x80123974, START]], 'literal/encoded incoming-reference inventory changed')
    # This is explicitly not a proof that arbitrary computed indirect branches
    # cannot enter the function interior.
    labels = ('baseline-r1-held', 'candidate-r1-held', 'candidate-natural', 'candidate-r1-toggle',
              'baseline-start-conflict', 'candidate-start-conflict', 'baseline-circle-conflict', 'candidate-circle-conflict')
    records = []
    for label in labels:
        folder = ROOT / 'opening-telop/fastforward-prototype/private' / label
        manifest = json.loads((folder / 'run.json').read_text())
        raw, events_raw = (folder / 'logical.bin').read_bytes(), (folder / 'events.jsonl').read_bytes()
        need(sha(raw) == manifest['output_sha256']['logical.bin'], 'frozen logical record integrity')
        need(sha(events_raw) == manifest['output_sha256']['events.jsonl'], 'frozen event integrity')
        events = [json.loads(x) for x in events_raw.splitlines()]
        hits = [e for e in events if e['kind'] == 'input_match']
        width, rows, first_skip, normal = 16 + 0xa2c, [], None, 0
        need(len(raw) % width == 0 and raw, 'logical record completeness')
        last_pc, changes = None, []
        for i in range(len(raw) // width):
            state = raw[i * width + 16:(i + 1) * width]
            need(struct.unpack_from('<h', state)[0] == 16, 'established thread count')
            pc, unused, count, opcode = struct.unpack_from('<4I', state, 0xf4)
            expected_skip = bool(hits and i >= hits[0]['logical'])
            need((pc != 0x8016b928) is expected_skip, 'thread15 PC corresponds to established skip latch')
            if not expected_skip:
                need((pc, unused, count, opcode) == (0x8016b928, 0, 0, 6), 'normal input wait record')
                normal += 1
            else:
                if first_skip is None: first_skip = i + 1
                need(pc in (0x8016b939, 0x8016b93c, 0x8016b93e), 'skip PC path')
            if pc != last_pc: changes.append({'logical': i + 1, 'pc': pc, 'opcode': opcode})
            last_pc = pc
        need(not hits or len(raw) // width - first_skip == 64, '64 updates after skip match')
        records.append({'label': label, 'logical_count': len(raw) // width, 'normal_wait_count': normal,
                        'first_skip_logical': first_skip, 'pc_changes': changes, 'logical_sha256': sha(raw)})
    # Freeze evidence for a fixed script buffer, rather than infer an absolute
    # script address from one snapshot's heap placement.
    init_gates = {0x800ea228: 0x3c078016, 0x800ea22c: 0x34e7a818,
                  0x800ea2c8: 0x3484a81c, 0x800ea2f4: 0x3c098016,
                  0x800ea2f8: 0x3529a818, 0x800ea310: 0x00491021,
                  0x800ea314: 0xacc20004, 0x800ea320: 0xacc20004}
    for pc, expected in init_gates.items(): need(word(pc) == expected, 'fixed script initializer gate')
    need(struct.unpack_from('<I', exe, 0x10)[0] == 0x80054274, 'startup entry')
    need(word(0x800542f4) == 0x3c1c8014 and word(0x800542f8) == 0x279cbcf0, 'startup GP initialization')
    return {'status': 'PASS_WITH_LIMITS', 'audit_source_sha256': sha(Path(__file__).read_bytes()), 'new_game_runs': 0, 'callback_bytes': len(callback),
            'callback_sha256': sha(callback), 'allocation_end_exclusive': END,
            'direct_external_control_references': external, 'aligned_absolute_pointer_references': pointers,
            'xref_limit': 'complete aligned literal/encoded-target scan only; no exhaustive computed-indirect-entry proof',
            'fixed_script_base': 0x8016a818, 'thread15_normal_pc': 0x8016b928,
            'thread15_record_offset': 0xf4, 'old_record_bridge': records,
            'gp_initialization': {'entry': 0x80054274, 'lui_pc': 0x800542f4, 'addiu_pc': 0x800542f8, 'result': 0x8013bcf0},
            'stale_slot_risk': 'shared initializer clears +0x104..0x143, while script initialization overwrites only active records; callback removal does not clear thread15',
            'required_stale_guard': 'exactly 16 completed thread visits and thread15 PC 0x8016b928; iteration token changes from 16 to -1 after one extra update',
            'gp_alias_requirement': 'runtime gp must equal 0x8013bcf0 for gp+0x370 == absolute0x8013c060; no arbitrary-GP equivalence claim'}


if __name__ == '__main__': print(json.dumps(inspect(), indent=2))
