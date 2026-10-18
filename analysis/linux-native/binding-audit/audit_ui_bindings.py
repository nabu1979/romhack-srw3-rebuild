#!/usr/bin/env python3
"""Read-only identity and boundary audit. Does not patch or execute guest code."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

EXPECTED_BOOT = "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319"
# Existing public candidate-manifest expected-original words, not patch words.
SITES = [(2147919780, [2753609836, 40009765]),
         (2147916500, [2407662220, 0]),
         (2147916532, [4200481, 274727059]),
         (2148357728, [1007058966, 885393068]),
         (2147915856, [1006796801, 2353137172])]
BOUNDARIES = [0x8006A72C, 0x8006A7AC, 0x800D5660, 0x8009510C, 0x800957A8]

def audit(boot, dispatch):
    blob = Path(boot).read_bytes()
    if len(blob) < 2048 or blob[:8] != b"PS-X EXE":
        raise ValueError("invalid PS-X EXE header")
    digest = hashlib.sha256(blob).hexdigest()
    load, length = struct.unpack_from("<II", blob, 0x18)
    if len(blob) < 2048 + length:
        raise ValueError("truncated declared payload")
    sites = []
    for address, expected in SITES:
        offset = 2048 + address - load
        if offset < 2048 or offset + 8 > 2048 + length:
            raise ValueError("reference site outside declared payload")
        sites.append({"address": f"0x{address:08X}",
                      "matches_expected_original": list(struct.unpack_from("<II", blob, offset)) == expected})
    text = Path(dispatch).read_text()
    entries = {}
    for address, continuation, function in re.findall(
        r"\{0x([0-9A-Fa-f]+)u, 0x([0-9A-Fa-f]+)u, \d+u, \d+u, (func_[0-9A-Fa-f]+)\}", text):
        entries[int(address, 16)] = (int(continuation, 16), function)
    boundaries = []
    for address in BOUNDARIES:
        entry = entries.get(address)
        boundaries.append({"address": f"0x{address:08X}",
                           "dispatch_present": entry is not None,
                           "function": entry[1] if entry else None,
                           "independent_function_entry": bool(entry and entry[0] == 0)})
    return {"schema": "srw3-ui-static-binding-audit-v1",
            "boot_sha256": digest, "expected_boot_matches": digest == EXPECTED_BOOT,
            "load_address": f"0x{load:08X}", "payload_bytes": length,
            "original_sites": sites, "aot_boundaries": boundaries,
            "game_execution": False, "hooks_applied": False,
            "interpretation": "Identity and static shape only; no lifecycle, result-equivalence or hook safety proof."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boot_exe")
    parser.add_argument("generated_dispatch")
    args = parser.parse_args()
    result = audit(args.boot_exe, args.generated_dispatch)
    print(json.dumps(result, indent=2))
    if not result["expected_boot_matches"] or not all(s["matches_expected_original"] for s in result["original_sites"]):
        raise SystemExit(1)
