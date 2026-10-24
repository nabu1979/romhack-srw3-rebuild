#!/usr/bin/env python3
"""Recover existing display metadata from a bounded private PST VRAM section.

No game execution, TIM parsing, input mutation or game bytes in this source.
The two slices and hashes are the existing host MetadataLease contract.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import zlib

EXPECTED = (
    'c18461800529b782d06aababafc85430a915cafb8ed20bb663bdc1872cf91570',
    '5dcb6442c4b6c803a9476edd123fb495f4c13bd0969d9c8c00a1f44712a48a80',
)

def extract(data):
    if not 36 <= len(data) <= 64*1024*1024:
        raise ValueError('PST size')
    header = struct.unpack_from('<9I', data)
    if header[:2] != (1347639362, 9) or not 0 < header[7] <= 64:
        raise ValueError('PST version/count')
    pos, vram = 36, None
    for _ in range(header[7]):
        if pos+16 > len(data):
            raise ValueError('Section header')
        tag, flags, size = struct.unpack_from('<IIQ', data, pos)
        pos += 16
        if size > 64*1024*1024 or pos+size > len(data):
            raise ValueError('Section bounds')
        block = data[pos:pos+size]
        pos += size
        if tag != 8:
            continue
        if vram is not None or flags not in (0, 1):
            raise ValueError('VRAM section')
        if flags:
            if len(block)<4 or struct.unpack_from('<I', block)[0] != 0x100000:
                raise ValueError('VRAM expanded size')
            dec = zlib.decompressobj()
            vram = dec.decompress(block[4:], 0x100001)
            if not dec.eof or dec.unused_data or dec.unconsumed_tail:
                raise ValueError('VRAM compressed stream')
        else:
            vram = block
        if len(vram) != 0x100000:
            raise ValueError('VRAM length')
    if pos != len(data) or vram is None:
        raise ValueError('PST complete consumption')
    cache = b''.join(vram[(y*1024+832)*2:(y*1024+918)*2] for y in range(256))
    parts = (cache[0x7de6:0x7ed4], cache[0x64c0:0x66e0])
    if tuple(hashlib.sha256(x).hexdigest() for x in parts) != EXPECTED:
        raise ValueError('Known metadata mismatch')
    return b''.join(parts)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('state', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    if 'private' not in a.output.resolve().parts or a.state.resolve() == a.output.resolve():
        raise ValueError('Separate private output required')
    original = a.state.read_bytes()
    result = extract(original)
    if a.state.read_bytes() != original:
        raise ValueError('Input changed')
    with a.output.open('xb') as f:
        f.write(result)
    if a.output.read_bytes() != result:
        raise ValueError('Output readback')
    print('verified display metadata:', len(result), 'bytes')
