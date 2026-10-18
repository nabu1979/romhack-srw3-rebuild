#!/usr/bin/env python3
"""Offline source-derived OpenBIOS SDK transform verification; never runs guests.

verify(root) returns three (address, private expected bytes) pairs for a private
header generator. The command-line report contains counts, hashes and booleans
only. No saved-state byte is used to construct an expected instruction.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct
import zlib

PINS = {
    'private/project/disc/SLPS_025.30': '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
    'private/run014/saves/openbios/state_8013C000_slot07.pst': 'e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421',
    'psxrecomp/bios/openbios.bin': 'fabe498fbf224e4721f12f31b6f5fe0659205e341dc4e5c5f91b9bd1a1011c57',
    'psxrecomp/generated/OpenBIOS_full.c': '13c2538e06cdc78303089736e247c12095651a289cedb7386e5217cc6c6069e6',
    'psxrecomp/recompiler/seeds/openbios_elf_seeds.json': '5fa5216e2660e7928e365de24c3f85718f8b0be1bc5321d4a3c421d1d024ad31',
    'psxrecomp/bios/OpenBIOS.toml': 'acce94afe32e34b95be1469d92b536570af23cc9f59dfb73951c7fadbeb2b1e6',
    'private/project/generated/SLPS_025.30_full_177.c': 'e5b7d3e05ad1fb7ba77e29415acded57458b771905914ef4ce455a6ec7a7b79b',
    'private/project/generated/SLPS_025.30_full_178.c': 'b7131e919dc18f3663520a9b32941cd64d6c7145e9ef97e45bacaa768902bcf7',
}
BOOT, STATE, ROM, GENERATED, SEEDS, PROFILE, SHARD177, SHARD178 = PINS
SDK_START, SDK_END = 0x800F0000, 0x8010C304
# (routine, byte length, caller return site, named ROM handler,
#  handler's contiguous LUI/ADDIU/SW branch-construction sequence)
CASES = (
    (0x8010A5FC, 112, 0x8010A61C, 'patch_card2_2_execute', 0xBFC080D0),
    (0x8010BE08, 112, 0x8010BE28, 'patch_pad_1_execute', 0xBFC0815C),
    (0x8010BE80, 104, 0x8010BEA0, 'remove_ChgclrPAD_1_execute', 0xBFC08234),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def _saved_ram(data):
    require(len(data) >= 36, 'state header bound')
    header = struct.unpack_from('<9I', data)
    require(header[0] == 1347639362 and header[1] == 9 and 0 < header[7] <= 64,
            'state format')
    pos, ram = 36, None
    for _ in range(header[7]):
        require(pos + 16 <= len(data), 'state chunk header bound')
        tag, flags, size = struct.unpack_from('<IIQ', data, pos)
        pos += 16
        require(size <= len(data) - pos, 'state chunk bound')
        chunk = data[pos:pos + size]
        pos += size
        if tag != 2:
            continue
        require(ram is None, 'unique RAM chunk')
        if flags == 1:
            require(len(chunk) >= 4 and struct.unpack_from('<I', chunk)[0] == 0x200000,
                    'RAM decompression bound')
            dec = zlib.decompressobj()
            ram = dec.decompress(chunk[4:], 0x200001)
            require(dec.eof and not dec.unused_data and not dec.unconsumed_tail,
                    'RAM compressed envelope')
        else:
            require(flags == 0, 'RAM chunk flags')
            ram = chunk
        require(len(ram) == 0x200000, 'RAM length')
    require(pos == len(data) and ram is not None, 'state envelope')
    return ram


def _patch_hash(words, mask):
    # OpenBIOS_func_1FC07DBC, instructions BFC07DBC..BFC07E80.
    value = 0x5810D659
    require(len(words) == 16 and len(mask) == 4, 'patch hash input shape')
    for index, word in enumerate(words):
        mode = (mask[index // 4] >> (2 * (index % 4))) & 3
        word &= (0xFFFFFFFF, 0xFFFF0000, 0xFC000000, 0)[mode]
        mixed = (word >> 16) ^ word ^ 0x3D
        mixed = (mixed * 9) & 0xFFFFFFFF
        mixed = ((mixed ^ (mixed >> 4)) * 0x27D4EB2F) & 0xFFFFFFFF
        mixed ^= mixed >> 15
        value = ((mixed + value) * 0xB503198F) & 0xFFFFFFFF
    return value


def _analyze(root):
    root = Path(root)
    inputs = {path: (root / path).read_bytes() for path in PINS}
    for path, data in inputs.items():
        require(sha(data) == PINS[path], 'source pin mismatch: ' + path)
    boot, rom = inputs[BOOT], inputs[ROM]
    source = inputs[GENERATED].decode('utf-8')
    labels = {entry['label']: int(entry['address'], 16)
              for entry in json.loads(inputs[SEEDS])['seeds']}
    instructions = {int(a, 16): int(w, 16) for a, w in
                    re.findall(r'/\* 0x([0-9A-F]{8}): ([0-9A-F]{8})  ', source)}

    def rom_word(address):
        offset = address - 0xBFC00000
        require(0 <= offset <= len(rom) - 4 and offset % 4 == 0, 'ROM word bound')
        return struct.unpack_from('<I', rom, offset)[0]

    def instruction(address):
        word = rom_word(address)
        require(instructions.get(address) == word, 'generated BIOS/ROM instruction identity')
        return word

    def boot_bytes(address, size):
        offset = 0x800 + address - 0x80010000
        require(size > 0 and 0x800 <= offset <= len(boot) - size, 'BOOT span bound')
        return boot[offset:offset + size]

    # Source profile: kernel data LMA BFC1E4D4 -> VMA500. B0 table is49CC.
    table_rom = 0xBFC1E4D4 + 0x49CC - 0x500
    require(rom_word(table_rom + 4 * 0x57) == labels['getB0table'] == 0xBFC05BB0,
            'B0/57 route')
    # getB0table passes the original caller RA and B0-table-kind zero to hook.
    require(instruction(0xBFC05BB8) == 0x03E02025 and
            instruction(0xBFC05BBC) == (0x0C000000 | ((labels['patch_hook'] >> 2) & 0x3FFFFFF)) and
            instruction(0xBFC05BC0) == 0x00002825, 'getB0table hook arguments')
    # Generic patch_hook success==1 zeros words0/1; success==2 would not.
    require(instruction(0xBFC07FCC) == 0x1040000F and
            instruction(0xBFC07FD0) == 0x24030002 and
            instruction(0xBFC07FD4) == 0x10430018 and
            instruction(0xBFC07FDC) == 0xAE000000 and
            instruction(0xBFC07FE0) == 0xAE000004, 'shared successful transform')
    # B0 mask/table selection from BFC07F5C..BFC07F74, pinned and reviewed.
    mask = rom[0xA4FC:0xA500]
    table = [struct.unpack_from('<III', rom, 0xA480 + 12 * i) for i in range(10)]
    patches, routine_reports = [], []
    for start, length, ra, label, construction in CASES:
        # Source call before RA: t1=57, t2=B0, jalr ra,t2, nop.
        call = struct.unpack('<4I', boot_bytes(ra - 16, 16))
        require(call[0] >> 26 == 9 and (call[0] >> 21) & 31 == 0 and
                (call[0] >> 16) & 31 == 9 and call[0] & 0xFFFF == 0x57,
                'SDK B0 selector')
        require(call[1] >> 26 == 9 and (call[1] >> 21) & 31 == 0 and
                (call[1] >> 16) & 31 == 10 and call[1] & 0xFFFF == 0xB0,
                'SDK B0 vector')
        require(call[2] >> 26 == 0 and (call[2] >> 21) & 31 == 10 and
                (call[2] >> 16) & 31 == 0 and (call[2] >> 11) & 31 == 31 and
                (call[2] & 0x7FF) == 9 and call[3] == 0, 'SDK indirect call and delay slot')
        digest = _patch_hash(struct.unpack('<16I', boot_bytes(ra, 64)), mask)
        matches = [entry for entry in table if entry[0] == digest]
        require(len(matches) == 1 and matches[0][1] == labels[label],
                'original SDK source selects known patch handler')
        # Decode the handler's own LUI v0; ADDIU v0,v0; SW v0,8(a0).
        hi, lo, store = (instruction(construction + i * 4) for i in range(3))
        require(hi >> 16 == 0x3C02 and lo >> 16 == 0x2442 and store == 0xAC820008,
                'known handler branch construction')
        immediate = lo & 0xFFFF
        if immediate & 0x8000:
            immediate -= 0x10000
        branch = (((hi & 0xFFFF) << 16) + immediate) & 0xFFFFFFFF
        require(branch >> 16 == 0x1000, 'unconditional branch shape')
        tail = {'patch_card2_2_execute': (0xBFC080E8, 0xBFC080F0),
                'patch_pad_1_execute': (0xBFC08168, 0xBFC08170),
                'remove_ChgclrPAD_1_execute': (0xBFC08240, 0xBFC08248)}[label]
        require(instruction(tail[0]) == 0xAC80000C and instruction(tail[1]) == 0x24020001,
                'known handler NOP and successful return')
        # Only producer-derived instruction values enter the expected slice.
        transformed = struct.pack('<4I', 0, 0, branch, 0)
        original = boot_bytes(start, length)
        whole = bytearray(original)
        whole[ra - start:ra - start + 16] = transformed
        patches.append((ra, transformed))
        routine_reports.append((start, length, original, bytes(whole)))
    ram = _saved_ram(inputs[STATE])
    original_sdk = boot_bytes(SDK_START, SDK_END - SDK_START)
    expected_sdk = bytearray(original_sdk)
    for address, expected in patches:
        expected_sdk[address - SDK_START:address - SDK_START + len(expected)] = expected
    actual_sdk = ram[SDK_START - 0x80000000:SDK_END - 0x80000000]
    require(actual_sdk == expected_sdk, 'entire SDK differs from exact source transform')
    for start, length, original, whole in routine_reports:
        require(ram[start - 0x80000000:start - 0x80000000 + length] == whole,
                'whole routine source identity')
    changed = sum(original_sdk[i:i + 4] != expected_sdk[i:i + 4]
                  for i in range(0, len(original_sdk), 4))
    require(changed == 11, 'exact changed-word count')
    # Re-read inputs to fail closed on modification during this static read.
    require(all(sha((root / path).read_bytes()) == digest for path, digest in PINS.items()),
            'input changed during static verification')
    report = {'verified': True, 'sdk_bytes': len(original_sdk), 'transformed_slices': len(patches),
              'slice_bytes': 16, 'changed_words': changed, 'whole_routines': len(routine_reports),
              'entire_sdk_matches_source_transform': True,
              'original_sdk_sha256': sha(original_sdk),
              'transformed_sdk_sha256': sha(expected_sdk),
              'expected_slice_sha256': [sha(data) for _, data in patches],
              'original_routine_sha256': [sha(x[2]) for x in routine_reports],
              'transformed_routine_sha256': [sha(x[3]) for x in routine_reports]}
    return patches, report


def verify(root):
    """Return exact source-derived slices only after full-SDK static verification."""
    return _analyze(root)[0]


def report(root):
    """Return aggregate evidence suitable for a public review report."""
    return _analyze(root)[1]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    print(json.dumps(report(args.root), indent=2, sort_keys=True))
