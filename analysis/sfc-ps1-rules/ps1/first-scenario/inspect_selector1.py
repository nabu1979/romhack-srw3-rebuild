# SPDX-License-Identifier: MIT
"""Read-only selector-1 structure report; outputs numbers and hashes, not script.

This deliberately is not a complete VM decoder. Original inputs must be supplied
locally and match the established SLPS-02530 revision. No emulator or BIOS is used.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
EXE_SIZE, SCE_SIZE = 1230848, 684344
LOAD = 0x80010000
SELECTOR = 1

def sha(data):
    return hashlib.sha256(data).hexdigest()

def u32(data, offset):
    if not 0 <= offset <= len(data) - 4:
        raise ValueError('u32 outside input')
    return struct.unpack_from('<I', data, offset)[0]

def archive_block(data, index):
    slot = 8 * index
    start = slot + u32(data, slot)
    end = slot + 4 + u32(data, slot + 4)
    if not slot + 8 <= start <= end <= len(data):
        raise ValueError('Invalid block boundaries')
    return start, end

def entry_table(data, start, end):
    # Pointer order is not payload order. Grow the table only up to the lowest
    # target seen so far; a first-pointer count would be wrong for selector 1.
    entries, first_payload = [], end
    while start + 4 * len(entries) < first_payload:
        if len(entries) >= 64:
            raise ValueError('Entry-count inference exceeds bounded scope')
        slot = start + 4 * len(entries)
        target = slot + u32(data, slot)
        if not slot + 4 <= target < end:
            raise ValueError('Entry target outside inferred payload')
        entries.append(target)
        first_payload = min(first_payload, target)
    if start + 4 * len(entries) != first_payload:
        raise ValueError('Entry-table boundary is not word aligned')
    return entries

def inspect_bytes(exe, sce):
    if (len(exe), sha(exe)) != (EXE_SIZE, EXE_SHA):
        raise ValueError('Unestablished EXE revision')
    if (len(sce), sha(sce)) != (SCE_SIZE, SCE_SHA):
        raise ValueError('Unestablished scenario revision')
    if exe[:8] != b'PS-X EXE' or (u32(exe, 0x18), u32(exe, 0x1c)) != (LOAD, 1228800):
        raise ValueError('Unestablished EXE layout')
    def word(address):
        return u32(exe, address - LOAD + 0x800)
    gates = {
        0x8013bd40: 0x8019141c, 0x8013bd3c: 0x8019b9c0,
        0x8011df04: 0x800ba230, 0x80122b94: 0x800ba2b0,
        0x800ba2c0: 0x90440012, 0x800ba2c4: 0x0c02c866,
        0x800b21a0: 0x308600ff, 0x800b21a4: 0x2404000e,
        0x800b21a8: 0x3c078014, 0x800b21ac: 0x8ce7bd40,
        0x800c061c: 0x8c84bd40, 0x800c0620: 0x0c01a5ef,
        0x800c0624: 0x30a500ff, 0x800c062c: 0xae026488,
        0x80069d30: 0x90430000,
    }
    for address, expected in gates.items():
        if word(address) != expected:
            raise ValueError('Instruction/pointer gate failed')
    start, end = archive_block(sce, SELECTOR)
    entries = entry_table(sce, start, end)
    pointers = sorted(set(entries) | {end})
    rows = []
    for index, address in enumerate(entries):
        next_address = min(p for p in pointers if p > address)
        rows.append({'index': index, 'slot_file_offset': hex(start + 4 * index),
                     'file_offset': hex(address), 'block_offset': hex(address - start),
                     'loaded_address_if_initial_buffer': hex(word(0x8013bd40) + address - start),
                     'extent_to_next_entry': next_address - address,
                     'extent_sha256': sha(sce[address:next_address]),
                     'extent_status': 'Pointer-bound extent only; not established VM function length'})
    return {'schema_version': 1, 'input_sha256': {'exe': EXE_SHA, 'scenario': SCE_SHA},
            'input_sizes': {'exe': EXE_SIZE, 'scenario': SCE_SIZE},
            'selector': SELECTOR, 'selector_state_offset': hex(0x12), 'file_id': 14,
            'block': {'header_slot': hex(8 * SELECTOR), 'start': hex(start),
                      'end_exclusive': hex(end), 'length': end - start,
                      'sha256': sha(sce[start:end]),
                      'formula': 'slot=8*selector; start=slot+u32(slot); end=slot+4+u32(slot+4)'},
            'entries': rows, 'entry_count_inferred': len(entries),
            'entry_count_status': 'Inferred from lowest self-relative target; all entries bounds-checked; not an asserted format-wide count',
            'entry_resolver': {'address': hex(0x800697bc), 'formula': 'slot=block_base+4*index; target=slot+u32(slot)'},
            'instruction_pointer_gate_addresses': [hex(p) for p in gates],
            'limits': ['No new execution or VM reachability claim',
                       'No claim all pointer-bound extents contain only VM code',
                       'Placement and event ID semantics require their original consumers',
                       'Initial scenario buffer is not a full-lifetime capacity assertion']}

def safe_output(path, inputs, report):
    path = Path(path)
    for original in map(Path, inputs):
        if path.resolve() == original.resolve() or (path.exists() and os.path.samefile(path, original)):
            raise ValueError('Output aliases an input')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write('\n')
        os.replace(temp, path)
    finally:
        if temp and temp.exists():
            temp.unlink()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe'); p.add_argument('scenario'); p.add_argument('--output', required=True)
    args = p.parse_args()
    paths = [Path(args.exe), Path(args.scenario)]
    data = [v.read_bytes() for v in paths]
    report = inspect_bytes(*data)
    if any(sha(p.read_bytes()) != sha(b) for p, b in zip(paths, data)):
        raise RuntimeError('Input changed during inspection')
    safe_output(args.output, paths, report)
    print('PASS: selector-1 structure, original inputs unchanged')

if __name__ == '__main__':
    main()
