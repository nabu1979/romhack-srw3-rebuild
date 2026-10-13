# SPDX-License-Identifier: MIT
"""Read only the 23 pinned PCs from an owned PS-X EXE into a NEW PRIVATE gate file."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def make_gates(data, anchors):
    if hashlib.sha256(data).hexdigest() != anchors['source_exe_sha256']:
        raise ValueError('Wrong original EXE')
    if data[:8] != b'PS-X EXE':
        raise ValueError('PS-X EXE header required')
    base = struct.unpack_from('<I', data, 0x18)[0]
    rows = []
    for anchor in anchors['anchors']:
        address = anchor['address']
        offset = 0x800 + address - base
        if offset < 0x800 or offset + 4 > len(data) or offset % 4:
            raise ValueError('Instruction outside supplied EXE')
        word = data[offset:offset+4]
        if hashlib.sha256(word).hexdigest() != anchor['sha256_le_u32']:
            raise ValueError('Instruction hash mismatch')
        rows.append({'address': address, 'word': int.from_bytes(word, 'little')})
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe', type=Path)
    p.add_argument('output', type=Path)
    args=p.parse_args()
    anchors=json.loads(Path(__file__).with_name('source-anchors.json').read_text())
    rows=make_gates(args.exe.read_bytes(), anchors)
    # x mode rejects every existing output, symlink or input alias.
    with args.output.open('x') as f:
        json.dump(rows,f,indent=2);f.write('\n')

if __name__=='__main__': main()
