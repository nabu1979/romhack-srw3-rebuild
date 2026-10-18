#!/usr/bin/env python3
"""Read-only source assertions for callback bindings; never opens a saved state.

This verifies the reviewed source premises, not a current guest certificate.
It emits no game bytes and performs no runtime/capture/logger operation.
"""
from pathlib import Path
import hashlib
import json
import struct

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'private/project/disc/SLPS_025.30':
        '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
    'psxrecomp/bios/openbios.bin':
        'fabe498fbf224e4721f12f31b6f5fe0659205e341dc4e5c5f91b9bd1a1011c57',
    'psxrecomp/generated/OpenBIOS_full.c':
        '13c2538e06cdc78303089736e247c12095651a289cedb7386e5217cc6c6069e6',
}

def verify(root=ROOT):
    data = {}
    for name, digest in PINS.items():
        data[name] = (root / name).read_bytes()
        assert hashlib.sha256(data[name]).hexdigest() == digest, name
    boot = data['private/project/disc/SLPS_025.30']
    rom = data['psxrecomp/bios/openbios.bin']

    def span(address, size):
        if 0xBFC00000 <= address < 0xBFC80000:
            result = rom[address - 0xBFC00000:address - 0xBFC00000 + size]
        else:
            offset = address - 0x80010000 + 0x800
            assert offset >= 0x800
            result = boot[offset:offset + size]
        assert len(result) == size
        return result

    def word(address):
        return struct.unpack('<I', span(address, 4))[0]

    def imm(address, op, rs, rt, value):
        w = word(address)
        assert (w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF) == (
            op, rs, rt, value & 0xFFFF), hex(address)

    # The fixed outer VM call enters the normal setup directly, rather than
    # entering the distinct 7F/02 setup script at 1829A.
    assert span(0x80011E5C, 1)[0] == 6
    assert 0x80011E5D + struct.unpack('<i', span(0x80011E5D, 4))[0] == 0x800183EC
    assert hashlib.sha256(span(0x800183EC, 0x74)).hexdigest() == (
        '3956b9cd228a7af3a627c9255569575aa0230a5f869b71523f7e21162a706243')
    sizes70 = {8: 3, 4: 2, 0x19: 2, 9: 2, 0: 2, 0xA: 3, 0x1A: 2,
               0x11: 2, 0x1B: 2, 6: 2, 2: 2, 3: 2, 1: 3, 0xC: 3,
               0xB: 7, 7: 3, 5: 2}
    sizes = {0x50: 3, 0x60: 2, 0x7A: 2, 0x69: 2, 0x68: 1}
    p, scene_modes = 0x800183EC, []
    while p < 0x80018460:
        op, sub = span(p, 2)
        assert op not in (0x7F, 0x80)
        if op == 0x70:
            size = sizes70[sub]
            if sub == 8:
                scene_modes.append(span(p + 2, 1)[0])
        elif op == 0x76:
            assert sub in (5, 6)
            size = 12
        else:
            size = sizes[op]
        p += size
    assert p == 0x80018460 and scene_modes == [0, 1]
    assert span(0x8001845E, 2) == bytes((0x70, 5))
    assert word(0x80123180 + 8 * 4) == 0x800D65EC

    # Slot 4's separate install/retire owner and the leaf's bounded stores.
    assert word(0x8011DC08 + 0x7F * 4) == 0x800DEDBC
    assert word(0x801236C8 + 2 * 4) == 0x800DF9B8
    assert word(0x801236C8 + 13 * 4) == 0x800E2C78
    imm(0x800DFAB0, 9, 2, 2, 0x45C4)
    imm(0x800DFAB4, 43, 4, 2, -17088)
    imm(0x800E2C94, 43, 4, 0, 16)
    assert hashlib.sha256(span(0x800D45C4, 0x110)).hexdigest() == (
        '23b58a47aba21c791e58cf34b6ba3c357c2f8e8c6c7e210ed03e87c683c3f4a8')
    stores = []
    for pc in range(0x800D45C4, 0x800D46D4, 4):
        w = word(pc)
        op, rs, rt, low = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        assert op != 3 and not (op == 0 and (w & 63) == 9), 'leaf call'
        if op in (40, 41, 42, 43, 46):
            assert op == 40 and rs in (2, 3) and low in (4, 5, 6)
            stores.append((pc, rs, low))
    assert len(stores) == 11
    imm(0x800D45DC, 15, 0, 2, 0x8015)
    imm(0x800D45E0, 9, 2, 3, 0x24D8)
    imm(0x800D46B8, 9, 2, 2, 0x24D8)
    # The normal scene activation installs 3/5 and clears 14.
    imm(0x8005B144, 43, 5, 2, -17092)
    imm(0x800CC530, 43, 2, 0, 56)
    imm(0x800CC534, 43, 2, 3, 20)

    fixed = {
        0x8012A848: 0x8012A808, 0x8012A84C: 0x8010A810,
        0x80125510: 0x801254F0, 0x80125514: 0x1F801070,
        0x80125518: 0x1F801074, 0x8012551C: 0x1F8010F0,
        0x80125554: 0x1F801114, 0x80125560: 0x1F8010F4,
        0x80125584: 0x1F801080, 0x80124418: 0x1F801814,
        0x8012441C: 0x1F801110,
    }
    gpu_mmio = [0x1F801810, 0x1F801814, 0x1F8010A0, 0x1F8010A4,
                0x1F8010A8, 0x1F8010E0, 0x1F8010E4, 0x1F8010E8, 0x1F8010F0]
    fixed.update({0x8012A954 + 4 * i: v for i, v in enumerate(gpu_mmio)})
    for address, value in fixed.items():
        assert word(address) == value
    sdk = [0, 0x800FD4BC, 0x800FD214, 0x800FD604, 0, 0x800FD6A4, 0x80124488]
    assert [word(0x801254F4 + 4 * i) for i in range(7)] == sdk
    # The two zero initializers become these exact initialized function roots.
    imm(0x800FD784, 9, 2, 2, -10236)  # FD804 returned by FD740.
    imm(0x800FD898, 9, 2, 2, -9684)   # FDA2C returned by FD860.
    imm(0x800FD2BC, 43, 3, 2, 20)
    imm(0x800FD2CC, 43, 4, 2, 4)
    imm(0x80106BA0, 12, 2, 2, 63)
    imm(0x800F1470, 9, 4, 4, 0x0C5C)
    imm(0x800F14CC, 9, 0, 4, 4)  # DMA channel 4, unchanged alias.

    # Source event layout, mode and tagged handle. No table contents are read.
    imm(0x800F1478, 13, 4, 4, 9)
    imm(0x800F147C, 9, 0, 5, 32)
    imm(0x800F1480, 9, 0, 6, 8192)
    imm(0xBFC05688, 43, 3, 2, 4)
    imm(0xBFC0568C, 43, 3, 11, 0)
    imm(0xBFC05690, 43, 3, 10, 8)
    imm(0xBFC05694, 43, 3, 6, 12)
    imm(0xBFC05698, 43, 3, 7, 16)
    imm(0xBFC0569C, 15, 0, 3, 0xF100)
    imm(0xBFC055CC, 43, 4, 2, 36)  # Length at 124.
    imm(0xBFC055D0, 43, 4, 3, 32)  # Pointer at 120.
    for name, digest in PINS.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
    return {'source_assertions': 'passed', 'slot4_source_set': 'zero-or-original-leaf',
            'current_entry_certified': False, 'saved_state_read': False,
            'guest_execution': False, 'guest_writes': False}

if __name__ == '__main__':
    print(json.dumps(verify(), sort_keys=True))
