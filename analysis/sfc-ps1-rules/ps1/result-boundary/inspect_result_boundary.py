# SPDX-License-Identifier: MIT
"""Read-only SLPS-02530 representative result-boundary audit.

Requires the privately supplied, exact PS-X EXE. Outputs facts and verification
status, never executable/data payloads, assets, or decompiler output. No patching,
emulation, installation, or repository/network writes are performed.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

EXPECTED_SHA256 = "c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7"
BASE = 0x80010000
LENGTH = 1228800
ANCHORS = {'producer_and_call_site': {'0x8009429c': '2442c110',
                            '0x800942a8': '2442c108',
                            '0x800949f8': '0c025443',
                            '0x800951bc': '0c01ec5f',
                            '0x800951e4': '0c01f1e6',
                            '0x800951fc': '11220156',
                            '0x80095214': '34420002',
                            '0x80095218': 'a6620000',
                            '0x80095224': '0c026089',
                            '0x80095234': '00021080',
                            '0x80095244': 'a6630000',
                            '0x8009527c': '0c01ed66',
                            '0x80095284': '00409021',
                            '0x80095304': '30830030',
                            '0x8009530c': '14620002',
                            '0x80095314': '00129042',
                            '0x800956bc': '34420400',
                            '0x800956c4': 'a6620000',
                            '0x800956c8': '97c30016',
                            '0x800956d0': '0072102b',
                            '0x800956dc': '00609021',
                            '0x8009573c': '0242102b',
                            '0x80095750': '34420008',
                            '0x80095754': 'a6620000',
                            '0x80095758': 'a6720004',
                            '0x8009575c': 'a6720002'},
 'field_builder': {'0x80094e0c': '96620016',
                   '0x80094e14': 'a642000e',
                   '0x80094e18': '9662001a',
                   '0x80094e20': 'a6420010',
                   '0x80094e24': '96620018',
                   '0x80094e2c': 'a6420012',
                   '0x80094e30': '9662001c',
                   '0x80094e38': 'a6420014'},
 'hp_commit': {'0x800957d8': '2442c110',
               '0x800957e4': '2442c108',
               '0x80095960': '30420008',
               '0x80095964': '10400006',
               '0x80095970': '0c02576b',
               '0x8009598c': '94720002',
               '0x800959a8': '00128023',
               '0x80095a14': '02408021',
               '0x80095a30': '00648023',
               '0x80095a40': '00021900',
               '0x80095a44': '00621823',
               '0x80095a4c': '8c42bd34',
               '0x80095a50': '00031840',
               '0x80095a58': '94620016',
               '0x80095a60': '00501021',
               '0x80095a64': 'a4620016',
               '0x80095e04': 'a4400016'},
 'other_commit_effects': {'0x80095a94': '0c01e7f1',
                          '0x80095c0c': 'a4820018',
                          '0x80095c4c': 'a4620018',
                          '0x80095cf8': 'a0820009',
                          '0x80095d64': 'ac620004',
                          '0x80095d74': 'ac830004'},
 'conditional_result_copy': {'0x800c0894': '9442c110',
                             '0x800c089c': '30420002',
                             '0x800c08a0': '10400005',
                             '0x800c08a4': 'ac600014',
                             '0x800c08ac': '9442c112',
                             '0x800c08b4': 'ac620014'},
 'result_script_selector': {'0x800d2c38': '94a5c110',
                            '0x800d2c40': '30a20002',
                            '0x800d2c44': '10400049',
                            '0x800d2c48': '30a20008',
                            '0x800d2cac': '94c3000e',
                            '0x800d2cb4': '9442c114',
                            '0x800d2cbc': '00621823',
                            '0x800d2cd0': '94c30010',
                            '0x800d2cd8': '0043001a',
                            '0x800d2d0c': '2c62005a',
                            '0x800d2d30': '2c62001e',
                            '0x800d2dd0': '0c034c42',
                            '0x800d2dd4': '24060001',
                            '0x800d7598': '0c034b00'},
 'result_consumption_and_hp_presentation': {'0x800dbc88': '30420400',
                                            '0x800dbc8c': '10400017',
                                            '0x800dbcbc': '9463c10c',
                                            '0x800dbcc4': 'a420c10c',
                                            '0x800dbcd8': '9463c114',
                                            '0x800dbce0': 'a420c114',
                                            '0x800dbce8': 'a4820770',
                                            '0x800d0c58': '94820770',
                                            '0x800d0c64': '00021082',
                                            '0x800d0c80': '00431023',
                                            '0x800d0c84': 'a4820770',
                                            '0x800d0c90': '30420400',
                                            '0x800d0cbc': 'a4a2000e',
                                            '0x800d0cc4': 'a4a6000e',
                                            '0x800d0cc8': '94a4000e',
                                            '0x800d0cd8': '00831023',
                                            '0x800d0ce0': 'a4a2000e',
                                            '0x800d0ce4': 'a4a0000e'},
 'prng_and_scheduler_state': {'0x8007c7fc': '24a5d730',
                              '0x8007c870': 'a0600000',
                              '0x8007c874': 'a0620001',
                              '0x8007c8a4': '0c0429fc',
                              '0x8007cac4': '0c0429fc',
                              '0x8007cb5c': 'a0660001',
                              '0x800982ec': '0c0429fc',
                              '0x800d3418': '2402000d',
                              '0x800d341c': '106201cc',
                              '0x800d3b50': '0c0429fc',
                              '0x800d3b58': '2442ffff',
                              '0x8010a7f0': '240a00a0',
                              '0x8010a7f4': '01400008',
                              '0x8010a7f8': '2409002f'}}
SPANS = [{'name': 'producer',
  'start': '0x8009510c',
  'end_exclusive': '0x80095794',
  'sha256': 'bf300a87fbb21298da2a6b8cd3d3c3a60743836b7021f6cba460ab8a2352889a'},
 {'name': 'caller_setup',
  'start': '0x8009426c',
  'end_exclusive': '0x800942ec',
  'sha256': '1bb6f942c05b4b76ea553edc6974488be9933bc60b5901f10354e9c9d9009cb8'},
 {'name': 'builder_hp_en',
  'start': '0x80094dcc',
  'end_exclusive': '0x80094e3c',
  'sha256': 'a7fcb957fb81ec0f56c00fee5a731cdc8106868ab804fb1a2ca7a4cdd19c4771'},
 {'name': 'commit',
  'start': '0x800957a8',
  'end_exclusive': '0x80095dac',
  'sha256': 'b248219f1c6c86a77487dbf863acdb151ebb26fd76826b6bfc47ebaed6002dd1'},
 {'name': 'kill_hp_zero',
  'start': '0x80095dac',
  'end_exclusive': '0x80095e14',
  'sha256': '9530b73f62be634a23aea2c6e1a0c5ab450a4079b46a49976b616e11a902898d'},
 {'name': 'script_selector',
  'start': '0x800d2c00',
  'end_exclusive': '0x800d2de8',
  'sha256': '1e039eefb3e084574251f823af81d88a05237923ef10327004b486c6092b1ff7'},
 {'name': 'script_random_dispatch',
  'start': '0x800d33f8',
  'end_exclusive': '0x800d3438',
  'sha256': '9673e619a08423548d2159e6f93a70f53239ed1e55e76bfe410301fefe95d196'},
 {'name': 'script_random_choice',
  'start': '0x800d3b50',
  'end_exclusive': '0x800d3bcc',
  'sha256': '5d0cf6c7fc6411ef50fe10905aedc4169a70c92a377bd56c3275fd5b261c99d0'},
 {'name': 'hp_presentation_step',
  'start': '0x800d0b98',
  'end_exclusive': '0x800d0ce8',
  'sha256': '5a913565af90af34cde4ba5252a197e2cd5a47ab23edb3922445b234355db43f'},
 {'name': 'absorbed_result_consumer',
  'start': '0x800dbc5c',
  'end_exclusive': '0x800dbcf4',
  'sha256': 'dcf23f1962c74cbf00fbba2d299bb68986d4debc2aa91330cd910161c4564f42'},
 {'name': 'conditional_result_copy',
  'start': '0x800c088c',
  'end_exclusive': '0x800c08f4',
  'sha256': '095fc0e3ad8c2b1994451a8e7e488b423419d151a296138b0ee43c3c66248517'}]
POINTERS = {'0x80052818': '0x8015a428',
 '0x8005281c': '0x801557c0',
 '0x80052820': '0x8015d948',
 '0x80052824': '0x80156278'}


def payload(b, address, length):
    offset = address - BASE + 0x800
    if offset < 0x800 or offset + length > 0x800 + LENGTH:
        raise ValueError("Read outside declared payload")
    return b[offset:offset+length]


def check_layout(b):
    if len(b) < 0x800 or b[:8] != b"PS-X EXE":
        raise ValueError("Invalid PS-X EXE header")
    if struct.unpack_from("<II", b, 0x18) != (BASE, LENGTH):
        raise ValueError("Unexpected load layout")
    if len(b) < 0x800 + LENGTH:
        raise ValueError("Truncated payload")


def check_gates(b):
    check_layout(b)
    for group, anchors in ANCHORS.items():
        for address, expected in anchors.items():
            actual = struct.unpack("<I", payload(b, int(address, 16), 4))[0]
            if actual != int(expected, 16):
                raise ValueError(f"Instruction gate failed: {group} at {address}")
    for span in SPANS:
        start, end = int(span["start"], 16), int(span["end_exclusive"], 16)
        if hashlib.sha256(payload(b, start, end-start)).hexdigest() != span["sha256"]:
            raise ValueError("Region gate failed: " + span["name"])
    for address, expected in POINTERS.items():
        if struct.unpack("<I", payload(b, int(address, 16), 4))[0] != int(expected, 16):
            raise ValueError("Pointer gate failed: " + address)


def inspect_bytes(b):
    digest = hashlib.sha256(b).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError("Input hash differs; findings do not apply to this build")
    check_gates(b)
    return {
        "schema_version": 1,
        "input_sha256": digest,
        "scope": "read-only static representative result-boundary audit",
        "instruction_gates": {k: len(v) for k, v in ANCHORS.items()},
        "instruction_gate_count": sum(map(len, ANCHORS.values())),
        "region_hash_gates": SPANS,
        "pointer_gates": POINTERS,
        "all_gates_passed": True,
        "result_records": {
            "side_0": "0x8013c110", "side_1": "0x8013c108",
            "flags_offset": 0, "primary_damage_offset": 2,
            "secondary_mutable_damage_offset": 4,
            "writer": "0x8009510c", "paired_stores": ["0x80095758", "0x8009575c"],
            "note": "Both values initially match. Offset +4 has a proven consuming/clearing path; do not merge fields."
        },
        "paths": [
            {"name": "ordinary HP commit", "consumer": "0x800957a8",
             "read_damage": "0x8009598c", "negate": "0x800959a8", "store": "0x80095a64",
             "destination": "(*0x8013bd34) + target_raw_unit_index*0x1e + 0x16",
             "conditions": "No kill flag, no absorption condition; actor/support resolution occurs before commit",
             "exceptions": "Kill flag invokes 0x80095dac (HP zero at 0x80095e04); absorption can add HP up to max"},
            {"name": "result-dependent script input", "consumer": "0x800d2c00",
             "inputs": ["result.flags", "result+4", "side descriptor+0x0e current HP", "side descriptor+0x10 max HP"],
             "normal_formula": "((current_hp - result_plus_4) * 100) / max_hp, integer division then uint16",
             "normal_thresholds": [30, 90], "callee": "0x800d3108", "call": "0x800d2dd0",
             "flags_precede_formula": ["0x0002", "0x0008", "0x0040", "0x0400"],
             "render_limit": "Confirms result-driven script preparation; final GPU output and complete battle traversal not traced"},
            {"name": "absorbed result moves to presentation accumulator", "consumer": "0x800dbc5c",
             "condition": "result.flags & 0x0400, plus byte state != 0xff",
             "read_and_clear": ["0x800dbcd8", "0x800dbce0"],
             "destination": "0x80156cb8+0x0770", "store": "0x800dbce8",
             "later_consumer": "0x800d0b98",
             "later_effect": "Drains accumulator by max(remaining>>2,1) and changes selected descriptor+0x0e HP; absorb bit selects capped addition, otherwise subtract with zero floor",
             "render_limit": "HP presentation-state update proved; pixel output not exercised"}
        ],
        "side_effect_boundaries": {
            "hit_scheduler": "0x8007c798 reads/writes history matrix at 0x8015d730 and conditionally calls 0x8010a7f0",
            "critical": "0x80098224 conditionally calls the same PRNG at 0x800982ec",
            "result_script": "0x800d3108 opcode 0x0d reaches PRNG call at 0x800d3b50 via branch at 0x800d341c",
            "shared_prng_entry": "0x8010a7f0 tail-jumps to BIOS vector 0xa0, selector 0x2f; same call target is statically proved, internal BIOS state not inspected",
            "commit_other_state": ["raw unit+0x18 decrements", "pilot-related byte+9 capped increment", "unit record+4 OR 0x20000000", "kill path has further counters/morale-like fields"],
            "limit": "No complete transitive side-effect inventory or real-battle PRNG count; opcode reachability depends on loaded script"
        },
        "not_established": ["drop-in adapter ABI", "all battle variants", "all special flags", "full animation/UI preservation", "PS1 runtime fit or timing", "real-hardware execution", "SFC-compatible end-to-end RNG sequence"]
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exe", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    report = inspect_bytes(a.exe.read_bytes())
    result = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if a.output:
        if a.output.resolve() == a.exe.resolve():
            raise ValueError("Refusing to overwrite input")
        a.output.write_text(result)
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
