# SPDX-License-Identifier: MIT
"""Connect one original RAM delay to its native ISO input, without patching."""
import argparse
import json
import os
from pathlib import Path
import struct
from inspect_render_assets import EXE_SHA, TITLE_SHA, ram_from_snapshot, require, sha

FILE_SHA = "cdd3edd8bf77dcc9f434c1ed4063081bfdf0a5b6ca928b1b4c288f1ff3fbd538"
FILE_LBA = 232428
FILE_SIZE = 53889
FIELD = 0x1ac5


def build(disc, inventory, exe_path, snapshot_path):
    entries = json.loads(inventory.read_text())["iso_entries"]
    matching = [e for e in entries if e["path"] == "THIRD/MAP_EFF.BIN"]
    require(len(matching) == 1 and matching[0]["lba"] == FILE_LBA
            and matching[0]["bytes"] == FILE_SIZE and not matching[0]["directory"],
            "ISO inventory differs")
    exe = exe_path.read_bytes()
    require(sha(exe) == EXE_SHA, "Wrong executable")
    w = lambda a: struct.unpack_from("<I", exe, a - 0x8000f800)[0]
    require(w(0x80122958) == 0x800a59e0, "81/1B dispatch changed")
    require(w(0x8011d190) == 0x80010188, "File22 identity pointer changed")
    p = 0x80010188 - 0x8000f800
    require(exe[p:p + 19] == b"\\THIRD\\MAP_EFF.BIN\0", "File22 identity changed")
    gates = {0x800a5a1c: 0x0c041376,  # StoreImage: cache -> RAM
             0x800a5a30: 0x14620006, 0x800a5a34: 0x24050016,
             0x800a5a54: 0x3c02801c, 0x800a5a58: 0xafa20014,
             0x800a5a6c: 0x0c016197, 0x800a5a70: 0xafa20018}
    for a, value in gates.items():
        require(w(a) == value, "File/cache consumer gate failed: " + hex(a))
    before = disc.stat()
    contents = bytearray()
    sector_sha = None
    with disc.open("rb") as handle:
        for lba in range(FILE_LBA, FILE_LBA + (FILE_SIZE + 2047) // 2048):
            handle.seek(lba * 2352)
            sector = handle.read(2352)
            require(len(sector) == 2352 and sector[15] == 2
                    and sector[16:20] == sector[20:24] and not sector[18] & 0x20,
                    "Expected original Mode2 Form1 sector")
            contents.extend(sector[24:2072])
            if lba == FILE_LBA + FIELD // 2048:
                sector_sha = sha(sector)
    after = disc.stat()
    require((before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            == (after.st_size, after.st_mtime_ns, after.st_ctime_ns), "Disc changed during inspection")
    contents = bytes(contents[:FILE_SIZE])
    require(sha(contents) == FILE_SHA, "Native MAP_EFF input differs")
    snapshot = snapshot_path.read_bytes()
    require(sha(snapshot) == TITLE_SHA, "Wrong title checkpoint")
    ram = ram_from_snapshot(snapshot)
    require(contents == ram[0x1c0000:0x1c0000 + FILE_SIZE], "Native whole file differs from title RAM")
    require(contents[FIELD] == 102, "Delay differs")
    field_lba, user_offset = FILE_LBA + FIELD // 2048, FIELD % 2048
    return {"schema": 1, "scope": "One native delay input field; read only",
            "file": "THIRD/MAP_EFF.BIN", "file_id": 22, "iso_lba": FILE_LBA,
            "file_bytes": FILE_SIZE, "file_sha256": FILE_SHA,
            "original_snapshot_sha256": TITLE_SHA,
            "ram_file_begin": "0x801c0000", "ram_file_end_exclusive": hex(0x801c0000 + FILE_SIZE),
            "whole_file_equals_existing_title_ram": True, "differing_bytes": 0,
            "codec": "none for this file-to-RAM mapping; native file bytes equal RAM bytes",
            "record": "whole file, not an archive record",
            "field": {"ram_address": "0x801c1ac5", "file_offset": hex(FIELD),
                "original_delay_updates": 102, "candidate_delay_updates": 180,
                "native_same_length_change_bytes": 1, "lba": field_lba,
                "user_payload_offset": user_offset,
                "raw_disc_byte_offset": hex(field_lba * 2352 + 24 + user_offset),
                "original_sector_sha256": sector_sha},
            "loader": {"consumer": "0x800a59e0", "load_subcommand": 2,
                "read_queue_call": "0x800a5a6c", "destination": "0x801c0000",
                "cache_restore_subcommand": 0, "cache_store_image_call": "0x800a5a1c",
                "cache_rectangle_words": [918, 0, 106, 256]},
            "consumer_gate_addresses": [hex(a) for a in gates],
            "limits": ["No candidate image written or booted by this inspector",
                "Raw-sector EDC/ECC must be regenerated after a payload edit",
                "Whole-disc/file hash and unchanged ISO extent must be verified by the native builder/auditor"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("disc", "inventory", "exe", "snapshot", "output"):
        p.add_argument("--" + flag, type=Path, required=True)
    a = p.parse_args()
    require(not os.path.lexists(a.output), "Output must be new")
    require(a.output.resolve() not in [x.resolve() for x in (a.disc, a.inventory, a.exe, a.snapshot)],
            "Output aliases input")
    result = build(a.disc, a.inventory, a.exe, a.snapshot)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("PASS: all 53,889 native bytes match existing RAM; one raw delay field identified")


if __name__ == "__main__":
    main()
