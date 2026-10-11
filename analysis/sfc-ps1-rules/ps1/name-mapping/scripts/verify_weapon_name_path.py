# SPDX-License-Identifier: MIT
"""Hash-bound read-only, three-sample check of an original weapon-name consumer.

Own analysis code only. Takes a user-supplied PS-X EXE and the existing inspector
script directory. Does not extract or write proprietary tables or game payloads.
The small katakana mapping used here is inherited from the parent font analysis.
"""
import argparse
import json
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('exe')
parser.add_argument('inspector_directory')
args = parser.parse_args()
sys.path.insert(0, args.inspector_directory)
from inspect_srw3_rules import Image
from mips_scan import decode
im = Image(args.exe)
checks = {
    0x800B8254: 'addiu t0, t0, 2',
    0x800B8288: 'andi v0, s1, 0xf800',
    0x800B828C: 'srl s5, v0, 11',
    0x800B83A0: 'andi v0, fp, 0x7ff',
    0x800B83A4: 'sh v0, 44(s0)',
    0x800B83AC: 'jal 0x800b84b8',
    0x800B8500: 'lhu a1, 44(s0)',
    0x800B8504: 'jal 0x800697bc',
    0x800B8514: 'lbu v0, 6(s3)',
    0x800B8518: 'lbu v1, 5(s3)',
    0x800B852C: 'sh v1, 48(s0)',
    0x8009A6CC: 'lhu a0, 44(v0)',
    0x8009A6D4: 'addiu a0, a0, -2816',
    0x8009A6D8: 'jal 0x800718fc',
    0x800AEB64: 'lhu a0, 44(v1)',
    0x800AEB6C: 'addiu a0, a0, -2816',
    0x800AEF70: 'lhu a0, 44(s1)',
    0x800AEF78: 'addiu a0, a0, -2816',
    0x80071A14: 'sb s0, 0(v0)',
    0x80071A3C: 'srl v0, a0, 8',
    0x80071A4C: 'sb v0, 0(v1)',
    0x80070E94: 'lw a0, -15836(a0)',
    0x80070E9C: 'andi a1, a3, 0xffff',
    0x80070F50: 'jal 0x800697bc',
}
for address, expected in checks.items():
    assert decode(im.u32(address), address) == expected, hex(address)
assert im.u32(0x800105C4 + (0xF5 - 0xEC) * 4) == 0x80070E90
assert im.u32(0x8001C224) == 0x8001C228
katakana = [chr(c) for c in range(0x30A1, 0x30F4)
            if c not in (0x30EE, 0x30F0, 0x30F1)]
mapping = dict(enumerate(katakana, 0x90))
mapping[0x11] = 'ー'
def name_sample(index):
    address = im.rel(im.u32(0x8001C224), index)
    out = []
    for offset in range(32):
        value = im.u8(address + offset)
        if value == 0xFF:
            return address, ''.join(out)
        if value not in mapping:
            raise ValueError('Sample contains a glyph outside the bounded decoder')
        out.append(mapping[value])
    raise ValueError('Sample lacks a bounded terminator')
robot = im.rel(im.u32(0x80021458), 1)
samples = []
for position, expected_name, expected_power in (
        (0, 'ビームサーベル', 400),
        (1, 'ビームライフル', 550),
        (2, 'バルカン', 300)):
    entry = robot + 0x30 + 4 * position
    packed = im.u16(entry)
    weapon_id = packed & 0x7FF
    slot = packed >> 11
    flags = im.u8(entry + 2) & 0xC0
    assert flags == 0
    assert weapon_id == position + 1
    assert slot == position
    stat = im.rel(im.u32(0x8002BD58), weapon_id)
    name_address, name = name_sample(weapon_id)
    power = im.u16(stat + 5)
    assert name == expected_name
    assert power == expected_power
    samples.append(dict(slot=slot, weapon_id=weapon_id, name=name,
        base_power=power, list_entry=hex(entry), stat_address=hex(stat),
        name_address=hex(name_address), token=hex(0xF500 + weapon_id)))
print(json.dumps(dict(exe_sha256=im.sha256,
    robot_stat_id=1, robot_stat_address=hex(robot),
    samples=samples, instruction_checks=len(checks),
    relation='Same weapon ID indexes stat table and display-name dictionary',
    caveat='Static original-byte consumer proof, not a runtime battle trace; power is the base field, not damage'),
    ensure_ascii=False, indent=2))
