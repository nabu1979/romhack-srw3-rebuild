# SPDX-License-Identifier: MIT
"""Self-authored, inert MIPS-I damage-core design. No emulator or EXE write.

Emits code into memory for inspection only. The read-only CLI verifies the exact
owned EXE and reports facts. Applying the returned bytes is deliberately absent.
This is SFC-shaped damage arithmetic on PS1-native prepared inputs, not a stats
port, hit-rule port, complete battle engine or hardware-tested implementation.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
def require(condition, message):
    if not condition:
        raise ValueError(message)

SOURCE_SHA256 = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
LOAD = 2147549184
START = 2147989908
END = 2147990220
REGS = 'zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
R = {n: i for i, n in enumerate(REGS)}

def generate():
    """Return 312 self-authored bytes, plus annotated instructions and labels."""
    rows, labels, fixups = ([], {}, [])

    def emit(word, asm, reads=(), writes=(), kind='other'):
        rows.append(dict(pc=START + 4 * len(rows), word=word, asm=asm, reads=list(reads), writes=list(writes), kind=kind))

    def imm(op, rt, rs, n, asm, kind='other'):
        emit(op << 26 | R[rs] << 21 | R[rt] << 16 | n & 65535, asm, (rs,), (rt,), kind)

    def rr(fn, rd, rs, rt, name):
        emit(R[rs] << 21 | R[rt] << 16 | R[rd] << 11 | fn, f'{name} {rd}, {rs}, {rt}', (rs, rt), (rd,))

    def shift(fn, rd, rt, n, name):
        emit(R[rt] << 16 | R[rd] << 11 | n << 6 | fn, f'{name} {rd}, {rt}, {n}', (rt,), (rd,))

    def load(op, rt, rs, n, name):
        imm(op, rt, rs, n, f'{name} {rt}, 0x{n:x}({rs})', 'load')

    def md(fn, rs, rt, name):
        emit(R[rs] << 21 | R[rt] << 16 | fn, f'{name} {rs}, {rt}', (rs, rt), (), 'hilo_write')

    def mflo(rd):
        emit(R[rd] << 11 | 18, f'mflo {rd}', (), (rd,), 'hilo_read')

    def branch(op, rs, rt, target, name):
        fixups.append((len(rows), target))
        emit(op << 26 | R[rs] << 21 | R[rt] << 16, f'{name} {rs}, {rt}, {target}', (rs, rt), (), 'branch')

    def nop():
        emit(0, 'nop')
    load(37, 's1', 's3', 48, 'lhu')
    imm(9, 'a0', 'zero', 100, 'addiu a0, zero, 100')
    md(25, 's0', 's1', 'multu')
    mflo('v0')
    load(37, 'v1', 's3', 50, 'lhu')
    imm(9, 's2', 'zero', 10000, 'addiu s2, zero, 10000')
    md(27, 'v0', 'a0', 'divu')
    mflo('v0')
    shift(2, 'v1', 'v1', 8, 'srl')
    imm(12, 'v1', 'v1', 1, 'andi v1, v1, 1')
    imm(9, 't0', 'sp', 894, 'addiu t0, sp, 0x37e')
    rr(33, 't0', 't0', 'v1', 'addu')
    load(36, 't0', 't0', 0, 'lbu')
    load(36, 't1', 'sp', 889, 'lbu')
    shift(0, 'v1', 't0', 3, 'sll')
    shift(0, 't0', 't0', 1, 'sll')
    rr(33, 't0', 'v1', 't0', 'addu')
    rr(33, 'v0', 'v0', 't0', 'addu')
    md(25, 'v0', 't1', 'multu')
    mflo('v0')
    load(36, 't0', 'sp', 976, 'lbu')
    load(37, 'v1', 'sp', 478, 'lhu')
    md(25, 'v0', 't0', 'multu')
    mflo('s1')
    load(36, 't0', 'sp', 937, 'lbu')
    load(36, 't1', 'sp', 977, 'lbu')
    md(25, 'v1', 't0', 'multu')
    mflo('v1')
    nop()
    nop()
    md(25, 'v1', 't1', 'multu')
    mflo('v1')
    rr(43, 'v0', 's1', 'v1', 'sltu')
    branch(5, 'v0', 'zero', 'zero_damage', 'bne')
    rr(35, 's1', 's1', 'v1', 'subu')
    md(27, 's1', 's2', 'divu')
    mflo('s1')
    nop()
    nop()
    md(25, 's1', 's7', 'multu')
    mflo('s1')
    nop()
    nop()
    md(27, 's1', 'a0', 'divu')
    mflo('s1')
    branch(4, 'zero', 'zero', 'finish', 'beq')
    nop()
    labels['zero_damage'] = START + 4 * len(rows)
    rr(33, 's1', 'zero', 'zero', 'addu')
    labels['finish'] = START + 4 * len(rows)
    imm(15, 's2', 'zero', 20971, 'lui s2, 0x51eb')
    imm(13, 's2', 's2', 34079, 'ori s2, s2, 0x851f')
    emit(2 << 26 | END >> 2 & 67108863, f'j 0x{END:08x}', (), (), 'jump')
    nop()
    used_bytes = len(rows) * 4
    for i, target in fixups:
        displacement = (labels[target] - rows[i]['pc'] - 4) // 4
        require(-32768 <= displacement <= 32767, 'Static gate failed')
        rows[i]['word'] |= displacement & 65535
        rows[i]['target'] = labels[target]
    rows[-2]['target'] = END
    require(used_bytes <= END - START, 'Static gate failed')
    while len(rows) * 4 < END - START:
        nop()
    payload = b''.join((struct.pack('<I', row['word']) for row in rows))
    return (payload, rows, labels, used_bytes)

def native_input_model(*, weapon, weapon_factor, pilot_byte, attack_morale, attack_factor, armor, defense_morale, defense_factor, map_factor):
    bounds = {'weapon': (weapon, 65535), 'weapon_factor': (weapon_factor, 100), 'pilot_byte': (pilot_byte, 255), 'attack_morale': (attack_morale, 255), 'attack_factor': (attack_factor, 120), 'armor': (armor, 65535), 'defense_morale': (defense_morale, 255), 'defense_factor': (defense_factor, 120), 'map_factor': (map_factor, 255)}
    for name, (value, limit) in bounds.items():
        if not isinstance(value, int) or not 0 <= value <= limit:
            raise ValueError(f'{name} outside the stated native representation bounds')
    attack = (weapon * weapon_factor // 100 + pilot_byte * 10) * attack_morale * attack_factor
    defense = armor * defense_morale * defense_factor
    return max(0, attack - defense) // 10000 * map_factor // 100

def audit():
    payload, rows, labels, used = generate()
    live = {row['pc']: row for row in rows[:used // 4]}
    paths = []

    def visit(pc, history):
        if pc == END:
            paths.append(history)
            return
        require(pc in live, 'Static gate failed')
        row = live[pc]
        if row['kind'] in ('branch', 'jump'):
            slot = live[pc + 4]
            require(slot['kind'] not in ('branch', 'jump'), 'Static gate failed')
            next_history = history + [row, slot]
            if row['kind'] == 'jump':
                visit(row['target'], next_history)
            elif row['reads'] == ['zero', 'zero']:
                visit(row['target'], next_history)
            else:
                visit(row['target'], next_history)
                visit(pc + 8, next_history)
        else:
            visit(pc + 4, history + [row])
    visit(START, [])
    for path in paths:
        for i, row in enumerate(path):
            if row['kind'] == 'load' and i + 1 < len(path):
                require(not set(row['writes']) & set(path[i + 1]['reads']), (row, path[i + 1]))
            if row['kind'] == 'hilo_read':
                require(all((x['kind'] != 'hilo_write' for x in path[i + 1:i + 3])), row)
    written = sorted({r for row in live.values() for r in row['writes'] if r != 'zero'})
    require(set(written) <= {'v0', 'v1', 'a0', 't0', 't1', 's1', 's2'}, 'Static gate failed')
    require(not any((row['word'] >> 26 in (40, 41, 42, 43, 46) for row in rows)), 'Static gate failed')
    return dict(start=hex(START), resume=hex(END), span_bytes=END - START, active_bytes=used, padding_bytes=len(payload) - used, code_sha256=hashlib.sha256(payload).hexdigest(), labels={k: hex(v) for k, v in labels.items()}, clobbered_gprs=written, also_clobbers=['HI', 'LO'], memory_writes=0, control_flow_paths=len(paths), path_instruction_counts=[len(p) for p in paths], load_delay_audit='pass', mfhilo_two_instruction_audit='pass', max_attack_product=(65535 + 2550) * 255 * 120, max_defense_product=65535 * 255 * 120, max_map_product=(65535 + 2550) * 255 * 120 // 10000 * 255)

def inspect_source(path):
    data = Path(path).read_bytes()
    require(hashlib.sha256(data).hexdigest() == SOURCE_SHA256, 'Wrong EXE revision')
    load, length = struct.unpack_from('<II', data, 24)
    require(data[:8] == b'PS-X EXE' and load == LOAD and (len(data) == 2048 + length), 'Static gate failed')
    spans = {}
    for name, low, high in [('whole_routine', 2147988888, 2147990540), ('replace', START, END), ('builder_prefix', 2147988888, START), ('preserve_tail', END, 2147990540)]:
        spans[name] = dict(start=hex(low), end_exclusive=hex(high), bytes=high - low, sha256=hashlib.sha256(data[low - LOAD + 2048:high - LOAD + 2048]).hexdigest())
    entering = []
    for offset in range(2048, len(data) - 3, 4):
        pc = LOAD + offset - 2048
        word = struct.unpack_from('<I', data, offset)[0]
        op = word >> 26
        if op in (2, 3):
            target = pc + 4 & 4026531840 | (word & 67108863) << 2
        elif op in (1, 4, 5, 6, 7):
            displacement = word & 65535
            if displacement & 32768:
                displacement -= 65536
            target = pc + 4 + displacement * 4
        else:
            continue
        if START <= target < END and (not START <= pc < END):
            entering.append(dict(pc=hex(pc), target=hex(target), opcode=op))
    return dict(source_sha256=SOURCE_SHA256, file_offset_start=hex(START - LOAD + 2048), file_offset_end_exclusive=hex(END - LOAD + 2048), spans=spans, outside_direct_encoding_candidates_entering_patch=entering, original_unchanged=Path(path).read_bytes() == data)
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--listing', action='store_true')
    args = parser.parse_args()
    result = {'design': audit(), 'source': inspect_source(args.source), 'execution': 'not run; design, read-only identity/branch scan and static hazard checks only'}
    if args.listing:
        for row in generate()[1]:
            print(f"{row['pc']:08x} {row['word']:08x} {row['asm']}")
    else:
        print(json.dumps(result, indent=2))
