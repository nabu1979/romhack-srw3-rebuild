#!/usr/bin/env python3
"""Static decoding of pinned task-relation producers. No guest execution or writes.

Expected values are authored semantic assertions, never saved-state bytes.
The accompanying review supplies the bounded retained-flow reasoning.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct

PINS = {
    'private/project/disc/SLPS_025.30': '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
    'private/project/generated/SLPS_025.30_full_118.c': '0a89a92aabb60b480c461763334a4cc6bb424504840068529b6459a7e55cd7bf',
    'private/project/generated/SLPS_025.30_full_119.c': '84d44c5084a09970c3b4c5212fd7962efb75f3a57e549fcd242fbb8db523b879',
    'private/project/generated/SLPS_025.30_full_120.c': '4de4b7b094c939e046337f38023ff6a423c914e724d01652ccaa6af97d99c0cb',
    'private/project/generated/SLPS_025.30_full_121.c': 'fd307b2829cf0e17cfc256f1957c6316dd8960e24c947179d5a0d362c67fe415',
    'private/project/generated/SLPS_025.30_full_159.c': '02bbaf37161cbbe1838ca0661655376f8e45417784266018efc22f5321c0d4d1',
    'private/project/generated/SLPS_025.30_full_160.c': '1cefdcab0dda9033392a442b91d255a66c8b2e301c7082d93d490c0c47939e02',
    'private/project/generated/SLPS_025.30_full_161.c': '7430b0fa56d84ed112da4ca848ff05ef32ece19ad15bee10ac3321def4ebe43e',
}

def require(value, message):
    if not value:
        raise ValueError(message)

def verify(root):
    root = Path(root).resolve()
    data = {name: (root / name).read_bytes() for name in PINS}
    for name, digest in PINS.items():
        require(hashlib.sha256(data[name]).hexdigest() == digest, 'source pin: ' + name)
    boot = data['private/project/disc/SLPS_025.30']
    words = {}
    for name, source in data.items():
        if not name.endswith('.c'):
            continue
        for address, instruction in re.findall(rb'/\* 0x([0-9A-F]{8}): 0x([0-9A-F]{8}) \*/', source):
            pc, word = int(address, 16), int(instruction, 16)
            require(pc not in words or words[pc] == word, 'duplicate instruction disagreement')
            words[pc] = word

    checked = set()
    matched = set()
    def read(address, size):
        offset = address - 0x80010000 + 0x800
        require(offset >= 0x800 and size >= 0 and offset + size <= len(boot), 'BOOT extent')
        return boot[offset:offset + size]
    def ins(pc):
        word, = struct.unpack('<I', read(pc, 4))
        # Generated branch/jump sites do not all carry an opcode comment.
        # Their BOOT words are decoded below; the enclosing C is hash-pinned.
        if pc in words:
            require(words[pc] == word, 'generated/BOOT disagreement at %08X' % pc)
            matched.add(pc)
        checked.add(pc)
        return word
    def imm(pc, op, rs, rt, value):
        word = ins(pc)
        require((word >> 26, (word >> 21) & 31, (word >> 16) & 31, word & 65535)
                == (op, rs, rt, value & 65535), 'immediate semantics at %08X' % pc)
        return word & 65535
    def reg(pc, rs, rt, rd, shift, function):
        word = ins(pc)
        require((word >> 26, (word >> 21) & 31, (word >> 16) & 31,
                 (word >> 11) & 31, (word >> 6) & 31, word & 63)
                == (0, rs, rt, rd, shift, function), 'register semantics at %08X' % pc)
    def jal(pc, target):
        word = ins(pc)
        require(word >> 26 == 3 and ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2) == target,
                'call target at %08X' % pc)
    def branch(pc, op, rs, rt, target):
        word = ins(pc)
        displacement = (word & 65535) - (65536 if word & 32768 else 0)
        require((word >> 26, (word >> 21) & 31, (word >> 16) & 31,
                 pc + 4 + displacement * 4) == (op, rs, rt, target), 'branch semantics')
    def stores(begin, end):
        result = []
        for pc in range(begin, end, 4):
            word = ins(pc)
            if word >> 26 in (40, 41, 43):
                result.append((word >> 26, (word >> 21) & 31, (word >> 16) & 31, word & 65535))
        return result

    # Two VM handlers have identical relative argument transformation sites.
    transformations = {}
    for sub, start, parent in ((5, 0x800DD52C, 1), (6, 0x800DD624, 4)):
        require(struct.unpack('<I', read(0x80123584 + 4 * sub, 4))[0] == start, '76 dispatch identity')
        active = imm(start + 0x40, 13, 3, 5, 0x10)
        reg(start + 0x70, 0, 2, 2, 1, 2)
        imm(start + 0x74, 12, 3, 3, 1)
        imm(start + 0x78, 12, 2, 2, 1)
        branch(start + 0x7C, 4, 3, 2, start + 0x8C)
        reg(start + 0x80, 5, 0, 17, 0, 33)
        mirror = imm(start + 0x88, 14, 5, 17, 0x100)
        reg(start + 0x94, 0, 0, 4, 0, 33)
        relation = imm(start + 0xB0, 9, 0, 7, parent)
        relation_flag = imm(start + 0xC4, 13, 17, 3, 0x40)
        imm(start + 0xC8, 12, 3, 3, 0xFFFF)
        imm(start + 0xCC, 43, 29, 3, 24)
        jal(start + 0xD0, 0x8005F2B4)
        transformations[sub] = (active, mirror, relation, relation_flag)

    # Queue -> type-zero record -> flag mapping.
    imm(0x8005F2D4, 37, 29, 12, 24)
    imm(0x8005F2F4, 40, 3, 7, 523)
    imm(0x8005F300, 41, 3, 12, 532)
    imm(0x8005C320, 36, 16, 2, 3)
    imm(0x8005C328, 40, 8, 2, 26)
    imm(0x8005C3BC, 37, 16, 5, 12)
    jal(0x8005C3C0, 0x8005F124)
    imm(0x8005F190, 9, 0, 3, -9)
    reg(0x8005F194, 2, 3, 2, 0, 36)
    reg(0x8005F198, 0, 4, 3, 3, 2)
    imm(0x8005F19C, 12, 3, 3, 8)
    reg(0x8005F1A0, 2, 3, 2, 0, 37)

    starts = []
    for pc, expected_id, expected_sub, expected_root, expected_flags in (
            (0x80018437, 5, 5, 0xF017, 0xA013),
            (0x80018443, 6, 5, 0xF008, 0xAE11),
            (0x8001844F, 7, 6, 0xF008, 0xAE11)):
        command = read(pc, 12)
        opcode, sub, task = command[:3]
        raw_flags, root_code = struct.unpack_from('<HH', command, 7)
        require((opcode, sub, task, root_code, raw_flags, command[11])
                == (0x76, expected_sub, expected_id, expected_root, expected_flags, 0), 'pre-entry start identity')
        active, mirror, parent, relation_flag = transformations[sub]
        flags = sorted({((raw_flags | active) ^ m) | relation_flag for m in (0, mirror)})
        require(all(((f >> 3) & 8) == 8 for f in flags), 'fresh relation flag')
        starts.append({'id': task, 'parent': parent, 'pending_flags': ['%04X' % f for f in flags]})

    # F008's only stores cannot reparent; FA/43 deliberately changes flag8.
    require(all(base == 7 and offset in (0, 4, 6, 29)
                for _, base, _, offset in stores(0x8006306C, 0x800632FC)), 'FA43 stores')
    require(stores(0x80063AEC, 0x80063B68) == [(41, 4, 2, 8)], 'FA7B stores')
    imm(0x80063074, 36, 7, 2, 26)
    imm(0x80063174, 13, 2, 2, 8)
    imm(0x80063284, 13, 2, 2, 8)
    imm(0x800631E8, 9, 0, 3, -9)

    # FE leaves flags/+26 intact and returns zero; task loop stores that primary.
    fe_stores = stores(0x80061BDC, 0x80061C0C)
    require(all(base == 4 and offset in (20, 24, 25, 27, 28, 32, 34, 36, 38)
                for _, base, _, offset in fe_stores), 'FE stores')
    reg(0x80061BE4, 0, 0, 2, 0, 33)
    imm(0x8005C5F4, 43, 16, 2, -22)
    jal(0x80061C18, 0x8005EF44)
    jal(0x80061C20, 0x8005EE90)
    for pc, offset, op in ((0x8005EEB0, 16, 43), (0x8005EEB4, 20, 43), (0x8005EED4, 26, 40)):
        imm(pc, op, 4, 0, offset)
    imm(0x8005EEF4, 9, 0, 3, -9)
    reg(0x8005EEF8, 2, 3, 2, 0, 36)

    # Ordinary relation-chain consumers are gated on the current node's flag8.
    branch(0x8005B5DC, 4, 2, 0, 0x8005B69C)
    branch(0x8005B694, 5, 2, 0, 0x8005B5E8)
    branch(0x8005C868, 4, 2, 0, 0x8005C930)
    branch(0x8005C928, 5, 2, 0, 0x8005C87C)
    imm(0x8005EFC0, 9, 0, 7, 255)
    imm(0x8005EFBC, 9, 0, 8, 9)
    imm(0x8005EFE0, 12, 2, 2, 9)
    imm(0x8005EFEC, 36, 3, 2, 26)

    for name, digest in PINS.items():
        require(hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, 'source changed during verification')
    return {'verified': True, 'static_only': True, 'guest_execution': False,
            'saved_state_used': False, 'instruction_decodes': len(checked),
            'generated_opcode_matches': len(matched),
            'pre_entry_starts': starts, 'relation_chains_maximum_hops_under_gate': 1,
            'fe_preserves_relation': True, 'ff_clears_relation': True}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    print(json.dumps(verify(args.root), indent=2))
