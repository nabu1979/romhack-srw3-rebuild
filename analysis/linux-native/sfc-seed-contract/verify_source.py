#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only identity/span checker and bounded raw branch-pattern scan.

This does not execute, interpret, emulate, disassemble, or patch ROM code.
It does not read SRAM and does not emit original ROM bytes or table values.
"""
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED_SIZE = 1572864
EXPECTED_SHA256 = "1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34"
SPANS = (
    ("reset_through_initializer_call", 0x0000, 0x0032,
     "8cbd943ff91e60e3cd3752f1cb169f80be9f10d1f6d6b96fb5df8171768d4560"),
    ("initializer", 0x2D98, 0x2DCF,
     "76ce20ed7584b67bb6eb7ec6238ee460e66dd406914e3f640edc3565b927e70b"),
    ("generator", 0x2DCF, 0x2E03,
     "e381abfa4d41038872c59a98d9f9dace7a60079bbbde83504d108b9c369c7fa2"),
    ("table_a_64_words", 0x10000, 0x10080,
     "47e1b05236f36243e6604aea11a68882b7d79d1a1fb0d3a93cd317a9a1fd829b"),
    ("table_b_64_words", 0x10100, 0x10180,
     "1c07425284085a2918d6a118cc9de18fd2d29d39de391071ed13b1ba62ef0322"),
    ("table_c_64_words", 0x10200, 0x10280,
     "bb3171ffc84b3cc1f0bb757e7262847e06f4d9b9e169088b39ea039c8ee81343"),
)


def candidates(data, opcode, instruction_size, address_low16):
    """All byte-aligned candidates; the long form permits any bank operand.

    Matches are not validated instruction boundaries or proven call edges.
    """
    low, high = address_low16 & 255, address_low16 >> 8
    return [i for i in range(len(data) - instruction_size + 1)
            if data[i] == opcode and data[i + 1] == low
            and data[i + 2] == high]


def verify(data):
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != EXPECTED_SIZE or digest != EXPECTED_SHA256:
        raise ValueError("unsupported source identity or size; no analysis performed")
    spans = []
    for name, start, end, expected in SPANS:
        actual = hashlib.sha256(data[start:end]).hexdigest()
        if actual != expected:
            raise ValueError(f"span hash mismatch: {name}")
        spans.append({"name": name, "file_start": hex(start),
                      "file_end_exclusive": hex(end), "sha256": actual})
    scans = {}
    for label, opcode, length in (("JSR_absolute", 0x20, 3),
                                  ("JMP_absolute", 0x4C, 3),
                                  ("JSL_any_bank", 0x22, 4),
                                  ("JML_any_bank", 0x5C, 4)):
        scans[label] = [hex(i) for i in candidates(data, opcode, length, 0xAD98)]
    expected = {"JSR_absolute": ["0x2f"], "JMP_absolute": [],
                "JSL_any_bank": [], "JML_any_bank": []}
    if scans != expected:
        raise ValueError("raw candidate scan differed from reviewed source")
    reset_vector = int.from_bytes(data[0x7FFC:0x7FFE], "little")
    if reset_vector != 0x8000 or data[0x7FD5] != 0x20:
        raise ValueError("reviewed LoROM header/vector changed")
    return {
        "status": "pass", "method": "read_only_hash_and_raw_pattern_checks",
        "source_size": len(data), "source_sha256": digest,
        "spans": spans, "header_map_mode": "0x20",
        "reset_vector_bank0": hex(reset_vector),
        "raw_candidates_to_low16_ad98": scans,
        "scan_limitations": [
            "Byte patterns may be data rather than instructions.",
            "No absence-of-other-calls or reachability proof.",
            "Indirect, computed, relative, copied, and alternate-entry paths excluded."
        ],
        "rom_code_executed": False, "rom_bytes_exported": False,
        "rom_tables_exported": False, "sram_read": False,
        "seed_selected": False, "campaign_contract_established": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="explicit local owned headerless source")
    args = parser.parse_args()
    # A fixed upper bound prevents accidentally loading arbitrary large files.
    with args.rom.open("rb") as source:
        data = source.read(EXPECTED_SIZE + 1)
    try:
        result = verify(data)
    except ValueError as exc:
        parser.exit(1, f"verification failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
