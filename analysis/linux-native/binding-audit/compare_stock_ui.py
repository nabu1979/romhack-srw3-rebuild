#!/usr/bin/env python3
"""Read-only selected static spans; no game execution, patching or hook admission."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

TARGETS = [0x8009426C, 0x8009510C, 0x800957A8, 0x8009B248,
           0x8007C654, 0x80093C88, 0x8007C33C, 0x8007B598,
           0x800B8A14, 0x800B84B8, 0x800B8B9C, 0x800B81A4,
           0x800A99A0, 0x800A9A08, 0x800A9AA8, 0x800A9ADC,
           0x800AE944, 0x800AED20, 0x8006C9C0, 0x8006C5A4,
           0x80057F20, 0x8006A72C, 0x800D5638]
EXPECTED = ["c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7",
            "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319"]

def compare(original, ui, dispatch):
    images = [Path(original).read_bytes(), Path(ui).read_bytes()]
    for blob, expected in zip(images, EXPECTED):
        if hashlib.sha256(blob).hexdigest() != expected:
            raise ValueError("input identity mismatch")
        if blob[:8] != b"PS-X EXE" or struct.unpack_from("<I", blob, 0x18)[0] != 0x80010000:
            raise ValueError("unexpected executable layout")
    ranges = {int(a, 16): int(n, 16) for a, n in re.findall(
        r"\{0x([0-9A-F]+)u, 0x([0-9A-F]+)u\},", Path(dispatch).read_text())}
    rows = []
    for address in TARGETS:
        size = ranges.get(address)
        row = {"address": hex(address), "generated_function_bytes": size}
        if size:
            offset = address - 0x80010000 + 2048
            left, right = [blob[offset:offset + size] for blob in images]
            row.update(complete_spans=len(left) == len(right) == size,
                       identical=left == right,
                       original_sha256=hashlib.sha256(left).hexdigest(),
                       ui_sha256=hashlib.sha256(right).hexdigest())
        rows.append(row)
    return {"schema": "srw3-stock-ui-static-function-comparison-v1",
            "original_boot_sha256": EXPECTED[0], "ui_boot_sha256": EXPECTED[1],
            "ranges_source": "UI AOT dispatch function ranges, not semantic boundary proof",
            "game_execution": False, "functions": rows}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("original_boot")
    p.add_argument("ui_boot")
    p.add_argument("dispatch")
    a = p.parse_args()
    result = compare(a.original_boot, a.ui_boot, a.dispatch)
    print(json.dumps(result, indent=2))
    if not all(row.get("complete_spans") and row.get("identical") for row in result["functions"]):
        raise SystemExit(1)
