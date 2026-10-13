"""Hash-bound, read-only extraction of twelve selected space-terrain scalars.

Uses previously established table layouts only. No instruction decoding, game
execution, live state, image parser, or native patch generation.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

SFC_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
PS1_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SFC_TABLES = {'pilot': 0x20000, 'robot': 0x20FC2, 'weapon': 0x22F21}
PS1_ROOTS = {'pilot': 0x80027E6C, 'robot': 0x80021458, 'weapon': 0x8002BD58}
SELECTION = {'sfc': {'pilot': (3,), 'robot': (39,), 'weapon': (52, 56, 362)},
             'ps1': {'pilot': (151, 181, 10), 'robot': (1,), 'weapon': (1, 2, 3)}}
MATCHES = ((52, 1, 'ビームサーベル'), (56, 2, 'ビームライフル'), (362, 3, 'バルカン'))

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def integer(value, maximum):
    require(type(value) is int and 0 <= value <= maximum, 'Out-of-domain integer')
    return value

def read(data, offset, width):
    require(type(offset) is int and type(width) is int and width > 0 and
            0 <= offset <= len(data) - width, 'Read outside file')
    return int.from_bytes(data[offset:offset + width], 'little')

def sfc_joint(pilot, robot):
    return 30 + 5 * (integer(pilot, 7) + integer(robot, 7))

def ps1_joint(pilot, robot):
    integer(pilot, 7); integer(robot, 7)
    average = (pilot + robot) // 2 if pilot and robot else 0
    return {1: 60, 2: 80, 3: 100, 4: 120}.get(average, 0)

def weapon_factor(version, rank):
    require(version in ('sfc', 'ps1'), 'Unknown version')
    table = (0, 40, 50, 60, 70, 80, 90, 100) if version == 'sfc' else (0, 40, 70, 100)
    return table[integer(rank, len(table) - 1)]

class Source:
    def __init__(self, data, version):
        require(version in SELECTION, 'Unknown source')
        expected = SFC_SHA if version == 'sfc' else PS1_SHA
        require(sha(data) == expected, 'Unsupported original input hash')
        self.data, self.version = data, version
        if version == 'ps1':
            require(len(data) == 1230848 and data[:8] == b'PS-X EXE' and
                    struct.unpack_from('<II', data, 0x18) == (0x80010000, 1228800),
                    'Unexpected PS-X EXE layout')

    def address(self, address):
        offset = address - 0x80010000 + 0x800
        require(offset >= 0x800, 'Outside declared payload')
        return offset

    def record(self, kind, ident):
        require(kind in SELECTION[self.version] and type(ident) is int and
                ident in SELECTION[self.version][kind], 'Outside selected IDs')
        if self.version == 'sfc':
            slot = SFC_TABLES[kind] + 2 * ident
            pointer = read(self.data, slot, 2)
            require(pointer >= 0x8000, 'Not a high-half LoROM record')
            return 0x20000 + (pointer & 0x7FFF), slot
        base = read(self.data, self.address(PS1_ROOTS[kind]), 4)
        first = read(self.data, self.address(base), 4)
        require(first % 4 == 0 and ident < first // 4 <= 4096, 'Table count gate')
        slot = self.address(base + 4 * ident)
        target = base + 4 * ident + read(self.data, slot, 4)
        offset = self.address(target)
        read(self.data, offset, 1)
        return offset, slot

    def rank(self, kind, ident):
        offset, pointer = self.record(kind, ident)
        field = {'pilot': 7, 'robot': 8, 'weapon': 10}[kind] if self.version == 'sfc' else {'pilot': 9, 'robot': 26, 'weapon': 11}[kind]
        width, shift, mask = (2, 3, 7) if self.version == 'sfc' else (1, 0, 3 if kind == 'weapon' else 7)
        value = (read(self.data, offset + field, width) >> shift) & mask
        return {'id': ident, 'record_file': hex(offset), 'pointer_file': hex(pointer),
                'field_offset': hex(field), 'width_bytes': width, 'shift_bits': shift,
                'mask': mask, 'space_slot': 1 if self.version == 'sfc' else 3, 'rank': value}

    def selected_mounts(self):
        offset, _ = self.record('robot', 39 if self.version == 'sfc' else 1)
        out = []
        start, stride, bound = (0x16, 2, 6) if self.version == 'sfc' else (0x30, 4, 32)
        for index in range(bound):
            at = offset + start + stride * index
            word = read(self.data, at, 2)
            if word == 0:
                wanted = SELECTION[self.version]['weapon']
                require(all(sum(x['weapon_id'] == i for x in out) == 1 for i in wanted),
                        'Selected weapon absent or ambiguous')
                selected = [x for x in out if x['weapon_id'] in wanted]
                require(all(sum(x['slot'] == row['slot'] for x in out) == 1 for row in selected),
                        'Selected weapon slot is ambiguous')
                return selected
            if self.version == 'sfc':
                require(word & 0x8000 == 0, 'Conditional list outside selected format')
                wid, slot = word & 0x3FF, index
            else:
                require(read(self.data, at + 2, 1) & 0xC0 == 0, 'Conditional list unsupported')
                wid, slot = word & 0x7FF, word >> 11
            out.append({'weapon_id': wid, 'slot': slot})
        raise ValueError('Selected mounted list did not terminate')

def extract(rom_path, exe_path):
    paths = {'sfc': Path(rom_path), 'ps1': Path(exe_path)}
    data = {k: p.read_bytes() for k, p in paths.items()}
    sources = {k: Source(v, k) for k, v in data.items()}
    tables = {}
    for version, source in sources.items():
        groups = {kind: [source.rank(kind, i) for i in ids]
                  for kind, ids in SELECTION[version].items()}
        for p in groups['pilot']:
            p['joint_percent_with_gundam'] = (sfc_joint if version == 'sfc' else ps1_joint)(p['rank'], groups['robot'][0]['rank'])
        for w in groups['weapon']:
            w['weapon_percent'] = weapon_factor(version, w['rank'])
        groups['selected_mounted_weapons'] = source.selected_mounts()
        tables[version] = groups
    require([read(data['sfc'], 0x1B98 + i, 1) for i in range(15)] == list(range(30, 101, 5)), 'SFC joint coefficient data changed')
    require([read(data['sfc'], 0x1CC9 + i, 1) for i in range(8)] == [0, 40, 50, 60, 70, 80, 90, 100], 'SFC weapon coefficient data changed')
    before = {k: sha(v) for k, v in data.items()}
    require(before == {k: sha(p.read_bytes()) for k, p in paths.items()}, 'Original input changed')
    return {'schema_version': 1, 'scope': 'Selected fixed-table space ranks, not a live environment or natural battle',
            'source_sha256': before, 'sources_unchanged': True, 'tables': tables,
            'weapon_id_correspondence': [{'sfc': s, 'ps1': p, 'name': n} for s, p, n in MATCHES],
            'space_mapping_basis': 'Previously established SFC slot1 / PS1 slot3 labels',
            'ps1_pilot_variant_selected': None, 'natural_input_proven': False,
            'new_game_execution': False, 'native_connection': False}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', required=True); parser.add_argument('--exe', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = extract(args.rom, args.exe)
    with Path(args.output).open('x', encoding='utf-8') as out:
        out.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
