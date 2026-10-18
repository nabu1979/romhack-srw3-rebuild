#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""New bounded, read-only comparison. Never executes/imports legacy analyses.

Only five documented mounted-weapon associations are decoded. Inputs are exact
private SFC and current UI PS-X EXE images. Output contains selected scalars,
source metadata and hashes, never original payloads or full tables.
"""
from pathlib import Path
import argparse
import hashlib
import json

HERE = Path(__file__).resolve().parent
PINS = {
    'sfc': '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34',
    'ps1': '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
}
SABER = '111bdc315d410cb8da9f9e770fb0e34d69c5fdd485f4e360b06a330fd1c5c232'
# PS1 unit/weapon, SFC unit/weapon; correspondence inherited from name + mount evidence.
CASES = (
    (1, 1, 39, 52, 'ガンダム / ビームサーベル', SABER),
    (1, 2, 39, 56, 'ガンダム / ビームライフル', '0f12e989825b0a6413486feb86f0033a9ce3b4a676143d659d3a86bff0a3d323'),
    (1, 3, 39, 362, 'ガンダム / バルカン', 'eca694cc7f4722e101e05e89966257f475f810cbb7b68560f402c4514f3573fd'),
    (211, 784, 115, 178, 'GM / ビームスプレーガン', 'ef57545bdd055758f5ef7005f50e59ec3d28cf7d05b656662e230a5472990472'),
    (224, 825, 135, 51, 'ドラッツェ / ビームサーベル', SABER),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(data, offset, width):
    require(type(offset) is int and type(width) is int and width > 0 and
            0 <= offset <= len(data) - width, 'Out-of-bounds read')
    return int.from_bytes(data[offset:offset + width], 'little')


def cpu(address):
    require(type(address) is int and 0x80010000 <= address < 0x80200000,
            'Outside PS1 payload address domain')
    return address - 0x80010000 + 0x800


def terminated(data, start):
    require(type(start) is int and 0 <= start < len(data), 'Bad name start')
    for size in range(1, 33):
        if read(data, start + size - 1, 1) == 255:
            return data[start:start + size]
    raise ValueError('Name has no bounded terminator')


def relative(data, root, ident):
    base = read(data, cpu(root), 4)
    first = read(data, cpu(base), 4)
    require(first % 4 == 0 and 0 <= ident < first // 4 <= 4096,
            'Relative pointer table gate')
    entry = cpu(base + 4 * ident)
    target = entry + read(data, entry, 4)
    read(data, target, 1)
    return target


def record(data, version, kind, ident):
    require(version in PINS and kind in ('unit', 'weapon'), 'Unsupported kind')
    allowed = {c[0 if kind == 'unit' else 1] for c in CASES} if version == 'ps1' else {
        c[2 if kind == 'unit' else 3] for c in CASES}
    require(type(ident) is int and ident in allowed, 'Outside selected IDs')
    if version == 'ps1':
        return relative(data, {'unit': 0x80021458, 'weapon': 0x8002BD58}[kind], ident)
    slot = {'unit': 0x20FC2, 'weapon': 0x22F21}[kind] + 2 * ident
    pointer = read(data, slot, 2)
    require(pointer >= 0x8000, 'Not a bank04 high-half pointer')
    target = 0x20000 + (pointer & 0x7FFF)
    read(data, target, 1)
    return target


def mount(data, version, unit, weapon):
    p = record(data, version, 'unit', unit)
    start, stride, bound = (0x16, 2, 24) if version == 'sfc' else (0x30, 4, 32)
    matches = []
    for index in range(bound):
        at = p + start + stride * index
        word = read(data, at, 2)
        if word == 0:
            require(len(matches) == 1, 'Selected mount missing or ambiguous')
            row = matches[0]
            row['list_bytes_through_terminator'] = stride * index + 2
            row['list_sha256'] = digest(data[p + start:at + 2])
            return row
        if version == 'sfc':
            require(word & 0x8000 == 0, 'Conditional SFC mount is outside scope')
            wid, slot, group = word & 0x3FF, index, (word >> 10) & 15
        else:
            flags = read(data, at + 2, 1)
            require(flags & 0xC0 == 0, 'Conditional PS1 mount is outside scope')
            wid, slot, group = word & 0x7FF, word >> 11, flags & 0x3F
        if wid == weapon:
            matches.append({'slot': slot, 'group': group, 'file_offset': hex(at)})
    raise ValueError('Mount list has no bounded terminator')


def name_hash(data, version, ident):
    if version == 'ps1':
        at = relative(data, 0x8001C224, ident)
    else:
        table = 0x36570 if ident < 256 else 0x36EFC
        p = read(data, table + 2 * (ident & 255), 2)
        require(p >= 0x8000, 'Name pointer below bank high half')
        at = 0x30000 + (p & 0x7FFF)
    return digest(terminated(data, at))


def ps1_range_gates(data):
    def i(op, rs, rt, imm):
        return (op << 26) | (rs << 21) | (rt << 16) | (imm & 65535)
    def r(rs, rt, rd, function):
        return (rs << 21) | (rt << 16) | (rd << 11) | function
    gates = {
        0x800B8750: i(36, 19, 2, 9), 0x800B8754: 0,
        0x800B8758: i(40, 16, 2, 61),
        0x800B875C: i(36, 19, 2, 10), 0x800B8760: 0,
        0x800B8764: i(40, 16, 2, 62),
        0x8007C4E8: i(36, 3, 2, 61), 0x8007C4EC: 0,
        0x8007C4F0: r(14, 2, 2, 43),
        0x8007C4F4: i(5, 2, 0, (0x8007C610 - 0x8007C4F8) // 4), 0x8007C4F8: 0,
        0x8007C4FC: i(36, 3, 2, 62), 0x8007C500: 0,
        0x8007C504: r(2, 14, 2, 43),
        0x8007C508: i(5, 2, 0, (0x8007C610 - 0x8007C50C) // 4), 0x8007C50C: 0,
    }
    for address, word in gates.items():
        require(read(data, cpu(address), 4) == word, 'PS1 range semantic gate differs')
    return {'instruction_gate_count': len(gates),
            'builder_span_sha256': digest(data[cpu(0x800B8750):cpu(0x800B8768)]),
            'selector_span_sha256': digest(data[cpu(0x8007C4E8):cpu(0x8007C510)]),
            'meaning': 'record+9/+0A become inclusive lower/upper bounds against selector r14 distance-map byte',
            'distance_map_producer_reverified': False,
            'full_use_qualification_proven': False}


def extract(sfc_path, ps1_path):
    paths = {'sfc': Path(sfc_path), 'ps1': Path(ps1_path)}
    images = {k: p.read_bytes() for k, p in paths.items()}
    require({k: digest(d) for k, d in images.items()} == PINS, 'Wrong input revision')
    require(len(images['sfc']) == 1572864, 'Wrong SFC size')
    p = images['ps1']
    require(p[:8] == b'PS-X EXE' and read(p, 0x18, 4) == 0x80010000 and
            len(p) >= 0x800 + read(p, 0x1C, 4), 'Wrong PS-X EXE layout')
    provenance = json.loads((HERE / 'source_provenance.json').read_text())
    spans = []
    for pin in provenance['span_pins']:
        start, length = int(pin['file_start'], 0), pin['length']
        d = images[pin['version']]
        read(d, start, length)
        require(digest(d[start:start + length]) == pin['sha256'], 'Published consumer span differs')
        spans.append({'version': pin['version'], 'name': pin['name'], 'matches_saved_sha256': True})
    gates = ps1_range_gates(p)
    rows = []
    for pu, pw, su, sw, label, expected_name_hash in CASES:
        row = {'label': label, 'ps1_unit_weapon': [pu, pw], 'sfc_unit_weapon': [su, sw]}
        for version, unit, weapon in [('sfc', su, sw), ('ps1', pu, pw)]:
            data = images[version]
            at = record(data, version, 'weapon', weapon)
            require(name_hash(data, version, weapon) == expected_name_hash, 'Selected name hash differs')
            m = mount(data, version, unit, weapon)
            if version == 'sfc':
                values = {'base_power': read(data, at + 5, 1) * 10,
                          'range_upper_field': read(data, at + 4, 1),
                          'base_ammo': read(data, at + 7, 1), 'base_en': read(data, at + 8, 1),
                          'separate_threshold_raw': read(data, at + 9, 1),
                          'normal_target_branch_bit80_clear': read(data, at, 1) & 128 == 0,
                          'ammo_managed': m['group'] < 8,
                          'range_lower_bound': None}
            else:
                values = {'base_power': read(data, at + 5, 2),
                          'range_lower_field': read(data, at + 9, 1),
                          'range_upper_field': read(data, at + 10, 1),
                          'base_ammo': read(data, at + 12, 1), 'base_en': read(data, at + 13, 2),
                          'qualification_raw': read(data, at + 16, 1),
                          'ammo_managed': m['group'] != 0}
            values.update(record_file_offset=hex(at), name_hash_matches_saved=True, mount=m)
            row[version] = values
        row['equal_static_fields'] = [key for key in ('base_power', 'range_upper_field', 'base_ammo', 'base_en', 'ammo_managed')
                                     if row['sfc'][key] == row['ps1'][key]]
        row['full_range_and_use_equivalence_proven'] = False
        rows.append(row)
    require({k: digest(p.read_bytes()) for k, p in paths.items()} == PINS, 'Input changed during comparison')
    return {'schema_version': 1, 'source_sha256': PINS, 'sources_unchanged': True,
            'scope': 'Five documented mounted-weapon associations, static inputs only',
            'policy': 'SFC conformance decided by user message 1792319171; individual integration incomplete',
            'rows': rows, 'ps1_range_consumer': gates, 'saved_consumer_span_checks': spans,
            'new_game_or_cpu_executions': 0, 'legacy_programs_executed_or_imported': 0,
            'runtime_or_source_writes': 0, 'github_writes': 0, 'adapter_ready': False,
            'limits': ['No SFC minimum-distance claim from the upper-only local branch',
                       'PS1 distance-map producer and full eligibility are not closed here',
                       'Same base EN/ammo does not mean same total cost, state representation or use constraints',
                       'No full-roster mapping or game integration is proved']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sfc', required=True)
    parser.add_argument('--ps1-ui', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    require(output.parent == HERE and output.suffix == '.json', 'Output must be a new JSON in this directory')
    result = extract(args.sfc, args.ps1_ui)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({'weapons': len(result['rows']), 'saved_span_checks': len(result['saved_consumer_span_checks']),
                      'range_instruction_gates': result['ps1_range_consumer']['instruction_gate_count'],
                      'sources_unchanged': result['sources_unchanged']}))
