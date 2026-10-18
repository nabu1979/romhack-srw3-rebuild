#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Read-only static source assertions. Never executes guest instructions."""
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
BASE = 0x8000F800
BOOT = ROOT / 'private/project/disc/SLPS_025.30'


def verify(root=ROOT):
    pins = json.loads((Path(__file__).with_name('source-pins.json')).read_text())
    checks = 0

    def need(condition, label):
        nonlocal checks
        checks += 1
        if not condition:
            raise ValueError(label)

    for name, digest in pins['files'].items():
        need(hashlib.sha256((root / name).read_bytes()).hexdigest() == digest,
             'source identity: ' + name)
    boot = (root / 'private/project/disc/SLPS_025.30').read_bytes()

    def data(a, n):
        need(BASE <= a and n >= 0 and a - BASE + n <= len(boot), 'source bounds')
        return boot[a - BASE:a - BASE + n]

    def word(a):
        return struct.unpack('<I', data(a, 4))[0]

    def command(a, *parts):
        need(tuple(data(a, len(parts))) == parts, 'command identity')

    def relative(a, destination, width=2):
        offset = int.from_bytes(data(a, width), 'little', signed=True)
        need(a + offset == destination, 'relative target')

    def immediate(a, op, rs, rt, value):
        value &= 0xFFFF
        w = word(a)
        need((w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF)
             == (op, rs, rt, value), 'instruction immediate')

    def shift(a, source, dest, count, function=0):
        w = word(a)
        need((w >> 26, (w >> 21) & 31, (w >> 16) & 31,
              (w >> 11) & 31, (w >> 6) & 31, w & 63)
             == (0, 0, source, dest, count, function), 'instruction shift')

    for span in pins['boot_spans']:
        a, e = int(span['begin'], 16), int(span['end_exclusive'], 16)
        need(hashlib.sha256(data(a, e - a)).hexdigest() == span['sha256'],
             'source span: ' + span['name'])

    # Original primary and subcommand dispatch, not names from a prior trial.
    for op, target in [(0x82, 0x80088168), (0x85, 0x80089098),
                       (0x89, 0x800934F4), (0x90, 0x8008B718),
                       (0x91, 0x8008C3D0), (0x92, 0x8008C6CC),
                       (0xE8, 0x800C02A8), (0xEB, 0x800C06AC)]:
        need(word(0x8011DC08 + 4 * op) == target, 'primary dispatch')
    for table, sub, target in [(0x80122594, 3, 0x80088524),
                              (0x801225C8, 1, 0x80089260),
                              (0x801225C8, 2, 0x8008933C),
                              (0x801226BC, 3, 0x8008BC98),
                              (0x801226DC, 1, 0x8008C558),
                              (0x801226E8, 1, 0x8008D91C),
                              (0x801226E8, 8, 0x8008F770),
                              (0x80122760, 0, 0x80093538),
                              (0x80122760, 1, 0x80093A9C),
                              (0x80122760, 4, 0x8009426C),
                              (0x80122C64, 4, 0x800C08F4)]:
        need(word(table + sub * 4) == target, 'subcommand dispatch')

    # Handler result low bits are byte offsets, not a universal menu index.
    need(word(0x80010490 + 5 * 4) == 0x80069BFC, 'relative-result dispatch')
    need(word(0x80010490 + 6 * 4) == 0x80069C48, 'advance-result dispatch')
    immediate(0x80069C00, 12, 3, 2, 0xFFF)
    immediate(0x80069C10, 36, 4, 3, 1)
    immediate(0x80069C14, 36, 4, 2, 0)
    shift(0x80069C20, 2, 2, 16)
    shift(0x80069C24, 2, 2, 16, 3)
    immediate(0x80069C4C, 12, 3, 3, 0xFFF)

    command(0x80010D9E, 0x82, 3, 0)
    command(0x80010DA1, 0x90, 3)
    command(0x80010DA3, 0x85, 1)
    relative(0x80010DA7, 0x80011155)
    command(0x80011155, 0x92, 1, 1)
    command(0x80011158, 0x92, 8, 1)
    command(0x8001115B, 0x85, 2)
    relative(0x8001115D, 0x8001119C)
    command(0x8001119C, 0x61, 4, 0)
    command(0x8001119F, 0x61, 5, 1)
    command(0x800111A2, 0x80, 2, 0x3F)
    command(0x800111A5, 0x91, 1, 0)
    command(0x800111A8, 6)
    relative(0x800111A9, 0x80016F85, 4)
    command(0x800111AD, 5)
    relative(0x800111AE, 0x800117C3)
    command(0x800111B0, 0x12)
    relative(0x800111B5, 0x8001136A)
    command(0x8001136A, 0x50, 1, 0)
    command(0x8001136D, 0x82, 1, 1)
    command(0x80011370, 0x11, 0)
    command(0x80011372, 5)
    relative(0x80011373, 0x80011BA5)

    # Coordinate identity is metadata root + actor * 16. No shared origin pair.
    immediate(0x800900E0, 36, 3, 3, -16068)
    immediate(0x800900E8, 35, 2, 2, -17112)
    shift(0x800900EC, 3, 3, 4)
    immediate(0x800900F8, 36, 3, 9, 0)
    immediate(0x8009010C, 36, 3, 8, 1)

    # Initial narrow route: all four setup probes take the no-target skip.
    command(0x80016F85, 0xEB, 4, 2)
    for i, a in enumerate([0x80016F88, 0x80016F96, 0x80016FA4, 0x80016FB2]):
        command(a, 0xEB, 4, 0, i)
        command(a + 4, 0xE8, 9, 0xFF)
        command(a + 7, 0xE8, 0xFB, 0xFF)
        command(a + 10, 0xEB, 4, 1, i)
        need((a + 1) + 0xD == a + 14, 'no-target skip length')
    command(0x80016FC0, 8)
    need(word(0x80052D9C) == 0x800C0938, 'EB kind zero')
    need(word(0x80052DA4) == 0x800C0A48, 'EB kind two')
    immediate(0x800C09C0, 9, 0, 3, 0xFF)
    immediate(0x800C09C8, 9, 0, 2, 0x600D)
    immediate(0x800C09D8, 9, 0, 2, 0x6003)
    immediate(0x800C0A48, 9, 0, 2, 0x6002)
    # FFFB's callback comes from scratch + 0; FFF8 uses a different +8 branch.
    immediate(0x800C04D4, 35, 2, 2, 0x6488)
    immediate(0x800C04E8, 43, 1, 2, -16520)
    immediate(0x800C04F0, 13, 0, 2, 0xF000)
    immediate(0x800C0450, 35, 5, 2, 8)

    # Menu selection is translated to a logical result before command 12.
    command(0x800117C3, 0x92, 0, 1)
    command(0x800117C6, 0x89, 0, 0)
    command(0x800117C9, 0x89, 1, 0)
    command(0x800117CC, 0x92, 0, 7)
    command(0x800117CF, 0x82, 1, 0)
    command(0x800117D2, 0x53, 0, 2, 0)
    command(0x800117D6, 0x51, 4, 0, 0xFF)
    command(0x800117DA, 0x50, 1, 1)
    command(0x800117DD, 0xA, 1, 0)
    command(0x800117E0, 0x51, 1, 0)
    for field, target in [(0x800117E3, 0x800117E9),
                          (0x800117E5, 0x800117F2),
                          (0x800117E7, 0x800117FE),
                          (0x80011802, 0x800117DD),
                          (0x80011804, 0x800117DD),
                          (0x80011806, 0x8001180C),
                          (0x80011808, 0x8001180C),
                          (0x8001180A, 0x800117DD),
                          (0x80011813, 0x800117DD)]:
        relative(field, target)
    command(0x800117EF, 0x51, 3)
    command(0x800117F1, 8)
    command(0x800117F8, 0x11, 0)
    command(0x800117FD, 8)
    command(0x800117FE, 0x52, 0, 1, 0x60)
    for a, value in [(0x8006A7BC, 0x5002), (0x8006A7C8, 0x5004),
                     (0x8006A7D4, 0x5006)]:
        immediate(a, 9, 0, 2, value)
    immediate(0x8006AEF4, 9, 2, 2, 1)
    immediate(0x8006AEFC, 40, 1, 2, -16131)
    immediate(0x8006AF04, 9, 0, 2, 0x6001)
    immediate(0x8006A23C, 36, 28, 2, 1037)
    shift(0x8006A244, 2, 2, 1)
    immediate(0x8006A24C, 13, 2, 2, 0x5000)
    return {'schema': 'normal-firstmenu-static-validation-v1', 'checks': checks,
            'source_authenticated': True, 'no_callback_route': True,
            'native_enabled': False, 'guest_execution': False,
            'state_or_card_read': False}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
