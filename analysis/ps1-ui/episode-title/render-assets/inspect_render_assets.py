# SPDX-License-Identifier: MIT
"""Read-only, revision-bound title-render evidence. No game run or patch output.

Original EXE and existing run03/04/05 snapshots stay private. Output contains
hashes, consumer addresses and bounded decoded geometry, never pixel/game data.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct

EXE_SHA = "c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7"
TITLE_SHA = "cdbd88321e89468fc80eb8a7a16b487a1bb750e725840cc0ab3b9e8ac040db17"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def varint(data, pos):
    value = 0
    for shift in range(0, 70, 7):
        require(pos < len(data), "Truncated protobuf varint")
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
    raise ValueError("Excessive protobuf varint")


def fields(data):
    pos = 0
    while pos < len(data):
        tag, pos = varint(data, pos)
        number, wire = tag >> 3, tag & 7
        require(number > 0, "Invalid protobuf field")
        if wire == 2:
            size, pos = varint(data, pos)
            require(pos + size <= len(data), "Truncated protobuf field")
            yield number, wire, data[pos:pos + size]
            pos += size
        elif wire == 0:
            value, pos = varint(data, pos)
            yield number, wire, value
        elif wire in (1, 5):
            size = 8 if wire == 1 else 4
            require(pos + size <= len(data), "Truncated protobuf fixed field")
            pos += size
        else:
            raise ValueError("Unsupported protobuf wire type")


def ram_from_snapshot(data):
    outer = [v for n, k, v in fields(data) if (n, k) == (3, 2)]
    require(len(outer) == 1, "Missing/duplicate memory container")
    inner = [v for n, k, v in fields(outer[0]) if (n, k) == (1, 2)]
    require(len(inner) == 1 and len(inner[0]) == 8388608,
            "Unexpected memory backing")
    return inner[0]


def page(value):
    return {"handle": hex(value), "x_words": (value & 15) * 64,
            "y": (value >> 4 & 1) * 256, "depth_bits": [4, 8, 16, None][value >> 7 & 3]}


def build(exe_path, replay):
    exe = exe_path.read_bytes()
    require(sha(exe) == EXE_SHA, "Unrecognized EXE revision")
    require(exe[:8] == b"PS-X EXE", "Not a PS-X EXE")
    base = struct.unpack_from("<I", exe, 0x18)[0]
    ew = lambda address: struct.unpack_from("<I", exe, address - base + 0x800)[0]
    gates = {
        0x80122934: 0x800a578c,  # VM 81/12 consumer
        0x800a57d8: 0x0c01db33,  # background loader
        0x800a5804: 0x0c04138e,  # MoveImage
        0x800a5868: 0xaca30128,  # enable screen slot0
        0x800a5870: 0xaca40254,  # enable screen slot1
        0x80075088: 0x9202012b,  # screen enable read
        0x80075090: 0x30420001,
        0x8011d330: 0x800618a4,
        0x8011d3a8: 0x80061c60,  # FA/02 palette interpolation
        0x80061d60: 0x0c017e55,
        0x8005f99c: 0x3463c000,
        0x8005f9a0: 0x3042ffff,
        0x8005f9e4: 0xa6820000,
        0x8005ce9c: 0x0c042614,  # SetPolyFT4
        0x80109858: 0x2402002c,
        0x8005ccdc: 0x00431021,  # resource palette + object palette base
        0x8005d880: 0x0c0425cc,  # GetClut
        0x8005d884: 0x24a501e0,
        0x8005c820: 0x00021cc3,  # position 3 fractional bits
        0x8005cd4c: 0x24020100,  # identity scale
        0x80075a14: 0x960200e4,  # actual map pages, not reset drawenv
        0x80075a50: 0x960200e6,
        0x80086dfc: 0xac820128,  # fixed slot clear
    }
    for address, expected in gates.items():
        require(ew(address) == expected, "Consumer gate failed: " + hex(address))
    op_address = 0x80010c77
    offset = op_address - base + 0x800
    require(exe[offset:offset + 3] == bytes([0x81, 0x12, 0x96]),
            "Background call moved")
    filename = ew(0x8011d138 + 17 * 4)
    pos = filename - base + 0x800
    require(exe[pos:pos + 12] == b"\\EFFECT.BIN\0", "Archive identity changed")
    snapshots = {}
    title = None
    for number in (3, 4, 5):
        raw = (replay / f"run{number:02}" / "final.snapshot").read_bytes()
        if number == 4:
            require(sha(raw) == TITLE_SHA, "Wrong natural title checkpoint")
        ram = ram_from_snapshot(raw)
        require(ram[0xa578c:0xa579c] == exe[0xa578c - 0x10000 + 0x800:0xa579c - 0x10000 + 0x800],
                "Snapshot EXE bytes disagree")
        u16 = lambda a: struct.unpack_from("<H", ram, a & 0x1fffff)[0]
        s16 = lambda a: struct.unpack_from("<h", ram, a & 0x1fffff)[0]
        screens = []
        enabled = []
        for i in range(36):
            address = 0x801579f8 + i * 0x12c
            value = ram[(address + 0x12b) & 0x1fffff] & 1
            if value:
                enabled.append(i)
            if i < 2:
                screens.append({"slot": i, "enable_address": hex(address + 0x12b),
                                "enabled": value, "geometry": [s16(address + 8), s16(address + 10),
                                u16(address + 16), u16(address + 18)],
                                "texture_page": page(u16(address + 0x128)),
                                "ordering_table_slot": ram[(address + 0x12a) & 0x1fffff]})
        require(enabled == ([0, 1] if number == 4 else []), "Unexpected overlay ownership")
        snapshots[f"run{number:02}"] = {
            "sha256": sha(raw), "map_flags": hex(u16(0x801503d8)),
            "enabled_screen_slots": enabled, "screens_0_1": screens,
            "map_palette_512_bytes_sha256": sha(ram[0x19c000:0x19c200])}
        if number == 4:
            title = ram
    u16 = lambda a: struct.unpack_from("<H", title, a & 0x1fffff)[0]
    u32 = lambda a: struct.unpack_from("<I", title, a & 0x1fffff)[0]
    definition_base = u32(0x8015336c)
    first, count = u16(0x801533ae), u16(0x801533ee)
    require((first, count) == (199, 65), "Title sprite group changed")
    definitions = [definition_base + (first + i) * 14 for i in range(count)]
    title_pages = sorted({u16(a) for a in definitions})
    title_palettes = sorted({u16(a + 2) for a in definitions})
    require(title_pages == [8, 9, 10, 11] and title_palettes == [0, 1, 2], "Title atlas changed")
    active = []
    palette_bases = set()
    object_base = u32(0x80153360)
    for i in range(u16(0x80153352)):
        a = object_base + i * 40
        flags = u32(a)
        if flags & 3 == 3 and u16(a + 8) >> 8 == 2:
            palette_bases.add(flags >> 23)
            require((u16(a + 12), u16(a + 14)) == (256, 256), "Title scale changed")
            active.append(i)
    require(active, "No active title glyphs in checkpoint")
    require(palette_bases == {256, 263}, "Title palette bases changed")
    map_pages = [u16(0x801504bc), u16(0x801504be)]
    require(map_pages == [0x1d, 0x1c], "Map page state changed")
    map_cluts = [u16(0x801503fc + 2 * i) for i in range(16)]
    require(map_cluts == list(range(0x7800, 0x7810)), "Map CLUT state changed")
    palette_ops = []
    for a, target in [(0x801c1ae0, 0x1000), (0x801c1aea, 0x1010),
                      (0x801c1af4, 0x1020), (0x801c1b8d, 0x1000),
                      (0x801c1b9c, 0x1000)]:
        pos = a & 0x1fffff
        require(title[pos:pos + 2] == bytes([0xfa, 2]), "Palette opcode moved")
        require((u16(a + 2), u16(a + 4)) == (target, 16), "Palette span changed")
        palette_ops.append({"script_pc": hex(a), "destination_index": target, "color_count": 16,
                            "ram_begin": hex(0x8019c000 + target * 2)})
    require(title[0x1c1bbc] == 0xe0 and (u16(0x801c1bbd), u16(0x801c1bbf)) == (0x1020, 16),
            "Palette copy span changed")
    return {"schema": 1, "scope": "Original SLPS-02530 first-title static/existing-snapshot evidence only",
            "exe_sha256": EXE_SHA, "snapshots": snapshots,
            "background": {"call_pc": hex(op_address), "consumer": "0x800a578c",
                "archive_file_id": 17, "archive_name": "EFFECT.BIN", "archive_index": 151,
                "upload_loader": "0x80076ccc", "move_image_call_pc": "0x800a5804",
                "move_rectangle_words": [448, 0, 64, 256], "move_destination": [704, 256],
                "screen_enable_consumer": "0x80075088",
                "candidate_scope": "Skip this three-byte call only; no game bytes are emitted"},
            "title_glyphs": {"resource_group": 2, "definition_count": count,
                "definition_bytes_sha256": sha(title[(definition_base + first * 14) & 0x1fffff:
                    (definition_base + (first + count) * 14) & 0x1fffff]),
                "texture_pages": [page(x) for x in title_pages], "resource_palette_indices": title_palettes,
                "object_palette_bases": sorted(palette_bases), "clut_y": 496,
                "possible_clut_x_words": [0, 16, 32, 112, 128, 144],
                "active_glyph_objects": active, "primitive": "POLY_FT4, GP0 base code 0x2c",
                "primitive_setup": "0x80109850", "position_fractional_bits": 3,
                "identity_scale": 256, "scale_or_font_changes_required": False,
                "palette_interpolation_calls": palette_ops,
                "additional_palette_copy_pc": "0x801c1bbc",
                "bounded_palette_ram_span": ["0x8019e000", "0x8019e060"]},
            "map": {"actual_texture_page_fields": ["0x801504bc", "0x801504be"],
                "texture_pages": [page(x) for x in map_pages], "clut_y": 480,
                "palette_ram_span": ["0x8019c000", "0x8019c200"],
                "palette_and_glyph_texture_regions_disjoint": True},
            "consumer_gate_addresses": [hex(a) for a in gates],
            "limits": ["No modified execution or dynamic GPU-write trace in this inspection",
                "Opaque background is an independent enabled overlay; map-bit-only visual layering was not tested",
                "Global 70/46 and 70/47 fades use separate whole-palette processing and must retain their protocol",
                "Candidate must fail closed if screen slots 0/1 are enabled before the skipped call",
                "Candidate runtime must verify map pixels/palette, absent background, title completion and return"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe", type=Path, required=True)
    p.add_argument("--replay", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    require(not os.path.lexists(a.output), "Output must be a new path")
    out = a.output.resolve()
    for original in (a.exe, a.replay):
        source = original.resolve()
        require(out != source and source not in out.parents, "Output is within protected input")
    result = build(a.exe, a.replay)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("PASS: bounded render evidence only; no game execution or patch produced")


if __name__ == "__main__":
    main()
