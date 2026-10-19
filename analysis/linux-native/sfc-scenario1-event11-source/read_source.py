#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Static source verification. No guest execution, saved state, or runtime capture."""
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = 0x8000F800


def read_scenario(path):
    """Read one authenticated ISO9660 resource in memory; never extract it to disk."""
    with path.open('rb') as stream:
        size = path.stat().st_size
        def extent(lba, count):
            if lba < 0 or count < 0 or count > 1024 * 1024 or (lba + (count + 2047)//2048) * 2352 > size:
                raise ValueError('disc extent bounds')
            chunks = []
            for sector in range(lba, lba + (count + 2047)//2048):
                stream.seek(sector * 2352)
                raw = stream.read(2352)
                if len(raw) != 2352 or raw[15] != 2 or raw[16:20] != raw[20:24] or raw[18] & 0x20:
                    raise ValueError('unsupported raw sector')
                chunks.append(raw[24:2072])
            return b''.join(chunks)[:count]
        def dual32(raw, start):
            little = int.from_bytes(raw[start:start+4], 'little')
            if little != int.from_bytes(raw[start+4:start+8], 'big'):
                raise ValueError('ISO both-endian disagreement')
            return little
        def record(raw):
            if len(raw) < 34 or raw[0] != len(raw) or 33 + raw[32] > len(raw) or raw[1] or raw[25] & 0x80:
                raise ValueError('unsupported ISO directory record')
            return dual32(raw, 2), dual32(raw, 10), raw[25], raw[33:33+raw[32]]
        pvd = extent(16, 2048)
        if pvd[:7] != b'\x01CD001\x01' or pvd[128:132] != b'\x00\x08\x08\x00':
            raise ValueError('ISO primary volume')
        directory = record(pvd[156:156+pvd[156]])
        for name in (b'THIRD', b'3_SCE.BIN;1'):
            if not directory[2] & 2:
                raise ValueError('ISO parent is not a directory')
            raw = extent(directory[0], directory[1])
            matches = []
            offset = 0
            while offset < len(raw):
                length = raw[offset]
                if not length:
                    offset = ((offset // 2048) + 1) * 2048
                    continue
                if offset + length > len(raw) or offset % 2048 + length > 2048:
                    raise ValueError('ISO record crosses sector')
                entry = record(raw[offset:offset+length])
                if entry[3] == name:
                    matches.append(entry)
                offset += length
            if len(matches) != 1:
                raise ValueError('missing or duplicate resource')
            directory = matches[0]
        if directory[2] & 2:
            raise ValueError('resource is a directory')
        return directory[:2], extent(directory[0], directory[1])

