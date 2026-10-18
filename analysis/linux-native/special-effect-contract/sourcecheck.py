#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read exact existing sources/state; emit only selected scalar/hash evidence.

No game execution, emulation, helper calls, state acquisition or source mutation.
This verifies source identities and an offline snapshot, not a runtime profile.
"""
import argparse
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

EXPECTED = {
    'stock': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
    'ui': '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
    'state': 'e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421',
}
RAM_SHA = '432e2b40b91c4e9fc27e9f3a395d037a02ebbbab5b4f103e20531c3d71cf0984'
ROOTS = {'robot': 0x80021458, 'pilot': 0x80027E6C, 'weapon': 0x8002BD58}
SPANS = {
    'array_find': (0x8007C100, 0x8007C154),
    'outer_caller': (0x8009426C, 0x80094C70),
    'final_producer': (0x8009510C, 0x80095794),
    'barrier': (0x80097CEC, 0x80097F44),
    # Whole semantic routine; do not truncate at an overlapping AOT entry.
    'earlier_trait_evasion': (0x80097F44, 0x80098034),
    'pilot_evasion': (0x80098034, 0x80098140),
    'shield': (0x80098140, 0x80098224),
    'pilot_insertion': (0x800B3D48, 0x800B3E08),
    'pilot_builder': (0x800B3E90, 0x800B46C0),
    'robot_builder': (0x800B627C, 0x800B6EE8),
    'weapon_builder': (0x800B84B8, 0x800B8888),
    'shield_coefficient_range': (0x80122748, 0x80122751),
    'evasion_coefficient_range': (0x80122750, 0x80122759),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def checked_source(blob, role):
    require(role in EXPECTED and sha(blob) == EXPECTED[role], 'source identity mismatch')
    if role != 'state':
        require(blob[:8] == b'PS-X EXE', 'bad executable magic')
        require(struct.unpack_from('<II', blob, 0x18) == (0x80010000, 0x12C000 if role == 'stock' else 0x12C800),
                'unsupported executable layout')


def ram_from_state(data):
    checked_source(data, 'state')
    require(36 <= len(data) <= 64 * 1024 * 1024, 'state size')
    header = struct.unpack_from('<9I', data)
    require(header[0] == 1347639362 and header[1] == 9 and 0 < header[7] <= 64,
            'unsupported state header')
    pos, ram = 36, None
    for _ in range(header[7]):
        require(pos + 16 <= len(data), 'truncated state block')
        tag, flags, size = struct.unpack_from('<IIQ', data, pos)
        pos += 16
        require(size <= 64 * 1024 * 1024 and pos + size <= len(data), 'state block size')
        block = data[pos:pos + size]
        pos += size
        if tag != 2:
            continue
        require(ram is None, 'duplicate RAM')
        if flags == 1:
            require(len(block) >= 4 and struct.unpack_from('<I', block)[0] == 0x200000,
                    'RAM declared length')
            dec = zlib.decompressobj()
            ram = dec.decompress(block[4:], 0x200001)
            require(dec.eof and not dec.unused_data and not dec.unconsumed_tail,
                    'RAM decompression boundary')
        else:
            require(flags == 0, 'RAM flags')
            ram = block
        require(len(ram) == 0x200000, 'RAM actual length')
    require(pos == len(data) and ram is not None and sha(ram) == RAM_SHA,
            'RAM identity or final boundary')
    return ram


class View:
    def __init__(self, data, base, offset=0):
        self.data, self.base, self.offset = data, base, offset

    def read(self, address, size):
        require(type(address) is int and type(size) is int and size >= 0,
                'invalid read type')
        offset = address - self.base + self.offset
        require(offset >= self.offset and offset + size <= len(self.data), 'read out of range')
        return self.data[offset:offset + size]

    def u(self, address, size=1):
        require(size in (1, 2, 4), 'unsupported integer width')
        return int.from_bytes(self.read(address, size), 'little')

    def record(self, kind, ident):
        root = self.u(ROOTS[kind], 4)
        require(0 <= ident < self.u(root, 4) // 4, 'record index')
        cell = root + 4 * ident
        address = cell + self.u(cell, 4)
        self.read(address, 1)
        return address


def active_skills(view, pilot_record, level):
    """Bounded source-list candidate set for these two pilots, not a general builder."""
    require(1 <= level <= 99, 'level outside bounded source model')
    active = []
    for index in range(32):
        sid = view.u(pilot_record + 23 + 2 * index)
        threshold = view.u(pilot_record + 24 + 2 * index)
        if sid == 0:
            return active, 25 + 2 * index
        require(threshold < 100, 'scenario-gated skill requires separate evidence')
        if 32 <= sid < 84 and level >= threshold:
            active.append(sid)
    raise ValueError('unterminated selected pilot list')


def inspect(stock_bytes, ui_bytes, state_bytes, association):
    checked_source(stock_bytes, 'stock')
    checked_source(ui_bytes, 'ui')
    ram_bytes = ram_from_state(state_bytes)
    stock = View(stock_bytes, 0x80010000, 2048)
    ui = View(ui_bytes, 0x80010000, 2048)
    ram = View(ram_bytes, 0x80000000)
    spans = []

    def add_span(name, start, end):
        values = [view.read(start, end - start) for view in (stock, ui, ram)]
        require(values[0] == values[1] == values[2], 'stock/UI/offline RAM span mismatch')
        spans.append({'name': name, 'start': hex(start), 'end_exclusive': hex(end),
                      'sha256': sha(values[0]), 'stock_ui_offline_ram_equal': True})

    for name, bounds in SPANS.items():
        add_span(name, *bounds)
    for name, address in ROOTS.items():
        add_span(name + '_root', address, address + 4)
    actors = []
    for side, slot, rid, pid, wid, ws, level in ((0, 62, 224, 322, 825, 1, 4),
                                               (1, 7, 211, 170, 784, 2, 2)):
        require(ram.u(0x8013BFFC + side) == slot and ram.u(0x8013C0AC + side) == ws,
                'offline selection changed')
        unit = ram.u(0x8013BD28, 4) + 16 * slot
        robot = ram.u(0x8013BD34, 4) + 30 * ram.u(unit + 2)
        pilot = ram.u(0x8013BD38, 4) + 12 * ram.u(robot + 16)
        require(ram.u(robot, 2) == rid and ram.u(pilot, 2) == pid and ram.u(pilot + 2) == level,
                'offline actor identity changed')
        records = {kind: ui.record(kind, ident) for kind, ident in
                   (('robot', rid), ('pilot', pid), ('weapon', wid))}
        skills, pilot_length = active_skills(ui, records['pilot'], level)
        require(skills == ([60] if side == 0 else []), 'selected active candidate set changed')
        for kind, size in (('robot', 0x30), ('pilot', pilot_length), ('weapon', 0x12)):
            address = records[kind]
            add_span(f'actor{side}_{kind}_selected_prefix', address, address + size)
        robot_flags = ui.u(records['robot'] + 9)
        weapon_flags = ui.u(records['weapon'] + 1)
        traits = [ui.u(records['robot'] + 0x26 + 2 * k) for k in range(4)]
        parts = [ram.u(robot + 18 + k) for k in range(4)]
        require(traits == [0] * 4 and parts == [0] * 4, 'selected trait/parts context changed')
        require(ram.u(unit + 8, 4) == 0xffff, 'offline status changed')
        require(((ram.u(robot + 2, 2) >> 9) & 15) == 0, 'offline variant changed')
        pattern = (rf'SRW_ASSOC side={side} slot={slot} .* robot_id={rid} .* '
                   rf'pilot_id={pid} level={level} morale=100 weapon_slot={ws}')
        require(re.search(pattern, association), 'association actor evidence mismatch')
        require(f'effective_actor={side} side={side} weapon_id={wid} ' in association,
                'association weapon evidence mismatch')
        actors.append({
            'side': side, 'map_slot': slot, 'robot_id': rid, 'pilot_id': pid,
            'weapon_id': wid, 'weapon_slot': ws,
            'associated_level': level, 'associated_morale': 100,
            'source_robot_record': hex(records['robot']),
            'source_robot_plus9': robot_flags,
            'source_shield_qualification_bit27': bool(robot_flags & 0x10),
            'source_pilot_evasion_qualification_bit26': bool(robot_flags & 0x20),
            'source_active_special_candidates_at_associated_level': skills,
            'source_robot_trait_ids': traits,
            'source_part_slot_count': ((ui.u(records['robot'] + 0x19) & 0x30) >> 4) + 1,
            'offline_parts': parts,
            'offline_status_word': ram.u(unit + 8, 4),
            'offline_hp': ram.u(robot + 22, 2), 'offline_en': ram.u(robot + 24, 2),
            'source_weapon_barrier_gate_bit9': bool(weapon_flags & 0x80),
            'source_weapon_pilot_evasion_gate_bit11': bool(weapon_flags & 0x20),
            'source_first_shield_coefficient': ui.u(0x8012270C + skills[0]) if skills else None,
        })
    require(actors[0]['source_first_shield_coefficient'] == 1, 'coefficient changed')
    return {
        'schema': 'srw3-special-effect-static-contract-v1',
        'scope': 'Static source and existing pre-confirmation snapshot, not helper execution or live final admission',
        'source_hashes': {**EXPECTED, 'offline_ram': RAM_SHA,
                          'association_log': sha(association.encode())},
        'new_runtime_observation': False, 'game_or_state_mutation': False,
        'spans': spans, 'actors': actors,
        'conditional_direction_decisions': [
            {'attacker_side': 0, 'defender_side': 1,
             'barrier': 'return0 if source/offline projected effective inputs are revalidated',
             'shield': 'return0 because no effective skill60..68, conditional on revalidation',
             'pilot_evasion': 'return0 because no effective skill69..77, conditional on revalidation'},
            {'attacker_side': 1, 'defender_side': 0,
             'barrier': 'return0 if source/offline projected effective inputs are revalidated',
             'shield': 'ordinary-hit branch remains RNG-capable; decline ordinary-neutral profile',
             'pilot_evasion': 'return0 because weapon bit11 clear and no effective skill69..77, conditional on revalidation'},
        ],
        'ordinary_fixed_exchange_runtime_admitted': False,
        'later_rng_results_or_writer_counts_proven': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('stock', 'ui', 'state', 'association', 'output'):
        parser.add_argument('--' + name, required=True, type=Path)
    args = parser.parse_args()
    paths = {name: getattr(args, name) for name in ('stock', 'ui', 'state', 'association')}
    data = {name: path.read_bytes() for name, path in paths.items()}
    before = {name: sha(blob) for name, blob in data.items()}
    result = inspect(data['stock'], data['ui'], data['state'], data['association'].decode('utf-8'))
    require(before == {name: sha(path.read_bytes()) for name, path in paths.items()}, 'input changed')
    result['inputs_unchanged_after_check'] = True
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'sourcecheck_passed': True, 'spans_equal': len(result['spans']),
                      'runtime_admitted': False}))


if __name__ == '__main__':
    main()
