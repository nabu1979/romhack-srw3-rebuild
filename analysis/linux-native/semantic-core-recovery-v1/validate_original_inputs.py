#!/usr/bin/env python3
"""Read-only static input validation; no emitted game bytes or execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
from tape import ASSET_SPECS, palette_fragment, require
from test_tape import simulate_palette

ARCHIVE_LBA = 215523
ARCHIVE_SIZE = 1339597
ARCHIVE_SHA256 = "20a271a798875cf37bbd4b16632e6bd2f41c52c95aa5624c1d2b16b06333ca8f"
OFFSETS = {154: (0x6A5FE, 0x6AFA8), 57: (0x23C08, 0x2483F)}


def read_archive(bin_path):
    # Original CUE is MODE2/2352, track1 INDEX01 00:00:00. Authenticate
    # complete extracted archive; there is no arbitrary-offset/hash override.
    out = bytearray()
    with Path(bin_path).open("rb") as stream:
        for sector in range((ARCHIVE_SIZE + 2047) // 2048):
            stream.seek((ARCHIVE_LBA + sector) * 2352)
            raw = stream.read(2352)
            require(len(raw) == 2352, "truncated input sector")
            require(raw[:12] == b"\x00" + b"\xff" * 10 + b"\x00" and raw[15] == 2,
                    "MODE2 raw sector identity")
            require(raw[16:20] == raw[20:24] and not raw[18] & 0x20,
                    "duplicated form1 subheader")
            out.extend(raw[24:2072])
    data = bytes(out[:ARCHIVE_SIZE])
    require(sha256(data).hexdigest() == ARCHIVE_SHA256, "whole original archive mismatch")
    return data


def validate(bin_path):
    archive = read_archive(bin_path)
    results = []
    for asset_id in (154, 57):
        lo, hi = OFFSETS[asset_id]
        derived = asset_id * 4 + struct.unpack_from("<I", archive, asset_id * 4)[0]
        following = (asset_id + 1) * 4 + struct.unpack_from("<I", archive, (asset_id + 1) * 4)[0]
        require((derived, following) == (lo, hi), "source relative table extent")
        asset = archive[lo:hi]
        keep = palette_fragment(asset, asset_id)
        short = palette_fragment(asset, asset_id, four_pass=True)
        old_result, new_result = simulate_palette(keep.fragment), simulate_palette(short.fragment)
        require(old_result[0] == keep.original_passes and new_result[0] == 4,
                "exact finite task pass counts")
        require(old_result[1:] == new_result[1:], "ordered original calls and terminal counter")
        require(sum(call[:1] == b"\xe1" for call in new_result[1]) == 32,
                "all original E1 invocations retained")
        delta = [i for i, (a,b) in enumerate(zip(keep.fragment, short.fragment)) if a != b]
        require(delta == [8, 24 if asset_id == 154 else 38], "exact two fragment-only changes")
        require(not keep.runtime_qualified and not short.runtime_qualified,
                "fragment is not a complete qualified main tape")
        results.append({"asset_id": asset_id, "asset_sha256": keep.source_sha256,
                        "original_main_sha256": ASSET_SPECS[asset_id][4],
                        "fragment_bytes": len(keep.fragment), "original_passes": old_result[0],
                        "retimed_passes": new_result[0], "retiming_byte_changes": len(delta),
                        "ordered_calls_and_terminal_counter_equal": True})
    return {"schema": "srw-semantic-original-fragment-validation-recovery-v1",
            "archive_sha256": ARCHIVE_SHA256, "assets": results,
            "passed": True, "runtime_qualified": False,
            "game_bytes_emitted": False, "game_or_runtime_executed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("bin", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.bin), indent=2))
