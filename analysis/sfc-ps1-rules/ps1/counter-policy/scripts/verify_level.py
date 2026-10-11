# SPDX-License-Identifier: MIT
"""Read-only proof of the effective pilot level field in one supplied PS-X EXE.

Uses the existing hash-bound Image loader and original MIPS-I decoder. No game
payload, font, table or image is extracted. Output is a small evidence summary.
"""
import argparse
import json
import hashlib
from pathlib import Path
import sys

sys.dont_write_bytecode = True


CHECKS = {
    "raw_pilot_debug": {
        0x80077C04: "addiu a1, a1, 8196",
        0x80077C3C: "lui a1, 0x8005",
        0x80077C40: "lbu v1, 828(gp)",
        0x80077C4C: "sll v0, v1, 1",
        0x80077C50: "addu v0, v0, v1",
        0x80077C54: "lui v1, 0x8014",
        0x80077C58: "lw v1, -17096(v1)",
        0x80077C5C: "sll v0, v0, 2",
        0x80077C60: "addu v0, v0, v1",
        0x80077C64: "lbu a2, 2(v0)",
        0x80077C68: "jal 0x80103484",
        0x80077C6C: "addiu a1, a1, 8224",
    },
    "builder_copy": {
        0x800B3E98: "addu s3, a0, zero",
        0x800B3EA4: "andi v1, s7, 0xff",
        0x800B3EA8: "sll v0, v1, 1",
        0x800B3EAC: "addu v0, v0, v1",
        0x800B3EC4: "sll s0, v0, 2",
        0x800B3F20: "lui v0, 0x8014",
        0x800B3F24: "lw v0, -17096(v0)",
        0x800B3F2C: "addu v0, s0, v0",
        0x800B3F30: "lbu v0, 2(v0)",
        0x800B3F38: "sb v0, 2(s3)",
    },
    "effective_pilot_debug": {
        0x800777DC: "beq v1, v0, 0x8007818c",
        0x800777E0: "addiu a0, sp, 456",
        0x80078194: "lbu a1, 828(gp)",
        0x80078198: "jal 0x800b3e90",
        0x8007819C: "addiu s0, sp, 486",
        0x800781A0: "lui a1, 0x8005",
        0x800781AC: "jal 0x80103484",
        0x800781B0: "addiu a1, a1, 8808",
        0x800781CC: "lui a1, 0x8005",
        0x800781D8: "lbu a2, 458(sp)",
        0x800781DC: "jal 0x80103484",
        0x800781E0: "addiu a1, a1, 8224",
    },
    "global_effective_builder": {
        0x80096CBC: "lui v0, 0x8014",
        0x80096CC0: "lw v0, -17108(v0)",
        0x80096CC4: "lui a0, 0x8014",
        0x80096CC8: "lw a0, -17104(a0)",
        0x80096CCC: "lbu a1, 15(v0)",
        0x80096CD0: "jal 0x800b3e90",
        0x80096CD4: "nop",
    },
    "local_effective_builder": {
        0x80093CFC: "lbu a1, 31(sp)",
        0x80093D00: "jal 0x800b3e90",
        0x80093D04: "addiu a0, sp, 448",
    },
    "policy_compare": {
        0x8009405C: "lui v0, 0x8014",
        0x80094060: "lw v0, -17104(v0)",
        0x80094064: "nop",
        0x80094068: "lbu v1, 2(v0)",
        0x8009406C: "lbu v0, 450(sp)",
        0x80094070: "nop",
        0x80094074: "sltu v0, v0, v1",
        0x80094078: "beq v0, zero, 0x800940a8",
        0x8009407C: "nop",
    },
    "growth_support": {
        0x800B46D8: "andi s2, a0, 0xff",
        0x800B46DC: "sltiu v0, s2, 2",
        0x800B46E4: "bne v0, zero, 0x800b4758",
        0x800B4734: "addiu v1, zero, 2",
        0x800B4740: "lbu v0, -2(v0)",
        0x800B4744: "addiu v1, v1, 1",
        0x800B4748: "addu s1, s1, v0",
        0x800B474C: "slt v0, a0, v1",
        0x800B4750: "beq v0, zero, 0x800b4740",
    },
}


def verify(path, inspector_directory):
    sys.path.insert(0, str(Path(inspector_directory).resolve()))
    from inspect_srw3_rules import Image
    from mips_scan import decode
    im = Image(path)
    for group, checks in CHECKS.items():
        for address, expected in checks.items():
            actual = decode(im.u32(address), address)
            if actual != expected:
                raise ValueError(f"{group}: {address:#x}: {actual!r} != {expected!r}")
    producer_checks = {
        0x80088534: "lbu v0, 1(v0)",
        0x8008853C: "addiu v1, v0, -1",
        0x80088550: "addiu v0, v0, 9724",
        0x80088584: "lbu v0, -16387(v0)",
        0x8008858C: "sb v0, -16068(at)",
        0x8008BCA0: "lbu v1, -16068(v1)",
        0x8008BCB0: "addu a2, v1, zero",
        0x8008BCB4: "sll v0, a2, 4",
        0x8008BCBC: "lw v1, -17112(v1)",
        0x8008BCC4: "lw a0, -17108(a0)",
        0x8008BCCC: "lbu a1, 2(v0)",
        0x8008BCD0: "jal 0x800b627c",
        0x8008BCDC: "lw v0, -17108(v0)",
        0x8008BCE4: "lw a0, -17104(a0)",
        0x8008BCE8: "lbu a1, 15(v0)",
        0x8008BCEC: "jal 0x800b3e90",
        0x8007B2C4: "addiu a0, sp, 880",
        0x8007B300: "addiu a0, sp, 928",
        0x8007B67C: "addiu a0, sp, 880",
        0x8007B6B8: "addiu a0, sp, 928",
        0x800B87B0: "addiu a0, sp, 16",
        0x800B8470: "lw a0, -17104(a0)",
        0x800B8478: "jal 0x800b8be4",
        0x800B8C08: "sh a1, 16(a0)",
        0x800B8C0C: "sh v0, 16(a0)",
    }
    for address, expected in producer_checks.items():
        if decode(im.u32(address), address) != expected:
            raise ValueError(f"Producer signature mismatch at {address:#x}")
    table_checks = {
        0x8011DE10: 0x80088168, 0x801225A0: 0x80088524,
        0x80052600: 0x80088580, 0x8011DE48: 0x8008B718,
        0x801226C8: 0x8008BC98, 0x8011DE2C: 0x800934F4,
        0x8012276C: 0x80093C88,
    }
    for address, expected in table_checks.items():
        if im.u32(address) != expected:
            raise ValueError(f"Dispatch table mismatch at {address:#x}")
    script = [
        (0x80011D00, [0x82, 3, 2], "select BFFD defender as current unit"),
        (0x80011D03, [0x90, 3], "build global effective robot and pilot"),
        (0x80011D05, [0x82, 0, 1], "cursor/camera placement for current unit"),
        (0x80011D08, [0x0A, 2, 0], "two-tick VM wait"),
        (0x80011D0B, [0x92, 0, 1], "prepare weapon list"),
        (0x80011D0E, [0x89, 0, 0], "prepare range map"),
        (0x80011D11, [0x92, 0, 5], "filter weapon list"),
        (0x80011D14, [0x89, 3], "counter policy"),
    ]
    for address, expected, meaning in script:
        if im.read(address, len(expected)) != bytes(expected):
            raise ValueError(f"Script command mismatch at {address:#x}")
    labels = {
        0x80052004: b"\n\n <PILOT_WORK>   idx=%2x\n\0",
        0x80052020: b" level=%2d\n\0",
        0x80052268: b"\n\n <MELT_PILOT_WORK>\n\0",
    }
    for address, expected in labels.items():
        if im.read(address, len(expected)) != expected:
            raise ValueError(f"Debug label mismatch at {address:#x}")
    comparisons = []
    for local, current in [(10, 11), (10, 10), (11, 10)]:
        result = int(local < current)
        comparisons.append({"local_level": local, "global_level": current,
                            "sltu_result": result,
                            "branch_800940A8_taken": result == 0})
    return {
        "schema_version": 1,
        "exe_sha256": im.sha256,
        "load_address": hex(im.base),
        "verified_instruction_count": sum(map(len, CHECKS.values())) + len(producer_checks),
        "dispatch_pointer_checks": len(table_checks),
        "field": {"structure": "effective pilot / MELT_PILOT_WORK",
                  "offset": 2, "type": "unsigned byte", "name": "level",
                  "confidence": "direct debug label and byte dataflow"},
        "debug_label": {"address": "0x80052020", "file_offset": im.offset(0x80052020),
                        "text": " level=%2d\\n", "raw_load": "0x80077C64",
                        "effective_load": "0x800781D8"},
        "copy": {"source": "[0x8013BD38] + 12 * uint8(index) + 2",
                 "destination": "effective pilot + 2",
                 "load": "0x800B3F30", "store": "0x800B3F38"},
        "effective_debug": {"base": "sp + 0x1C8", "base_setup": "0x800777E0",
                            "builder_call": "0x80078198", "load": "sp + 0x1CA",
                            "formatter_call": "0x800781DC"},
        "policy_operand_sources": {
            "local": {"base": "sp + 0x1C0", "builder_call": "0x80093D00",
                      "pilot_index": "byte at sp + 0x1F (local effective robot + 0xF)"},
            "global": {"base": "[0x8013BD30]", "same_builder_witness": "0x80096CD0"}},
        "policy_comparison": {"address": "0x80094074",
                              "predicate": "local_effective_pilot.level < global_effective_pilot.level",
                              "branch_if_false": "0x800940A8"},
        "small_synthetic_comparison_samples": comparisons,
        "growth_support": "0x800B46C0 returns zero growth below level 2; otherwise sums level-1 entries",
        "defender_subject_witness": {
            "scope": "Specific static VM sequence 0x80011D00..0x80011D16 only; no all-path guarantee",
            "start": "0x80011D00", "length": 22, "file_offset": im.offset(0x80011D00),
            "sha256": hashlib.sha256(im.read(0x80011D00, 22)).hexdigest(),
            "commands": [{"address": hex(a), "length": len(b), "meaning": m} for a,b,m in script],
            "identity_chain": "BFFD -> C13C -> unit+2 -> global robot -> robot+0xF -> global pilot",
            "preservation": "Reviewed intervening VM commands preserve current-unit selection and global pilot ID/level. Nested pilot builders use stack destinations.",
            "important_exception": "Global pilot is not wholly read-only: B81A4 may call B8BE4 to update global pilot +0x10; that helper does not write +0 or +2.",
            "limitations": "Static command and helper inspection; no runtime execution, asynchronous-engine proof or alternate-script coverage"
        },
        "scope": "Static, hash-bound byte verification. Debug UI and script were not executed.",
        "verified_groups": {name: [hex(a) for a in checks] for name, checks in CHECKS.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe")
    parser.add_argument("inspector_directory", help="Directory containing existing inspect_srw3_rules.py and mips_scan.py")
    parser.add_argument("--output")
    args = parser.parse_args()
    result = json.dumps(verify(args.exe, args.inspector_directory), indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(result)
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
