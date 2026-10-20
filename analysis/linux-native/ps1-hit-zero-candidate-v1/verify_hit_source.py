#!/usr/bin/env python3
"""Read-only source/slot07 check. Emits hashes and metadata, never asset bytes.

Decoder: generated SLPS_025.30_full_115.c, 80054538..8005482C.
Call: full_142.c, 800A51FC..800A52D4 (81/0D/80, source +2).
Image importer: full_161.c, 800DE0B8..800DE3AC (7B/05).
Palette conversion: full_155.c, 800CCF40..800CCFA4.
Descriptor registration: full_119.c, 8005F334..8005F524.

No game execution, guest RAM writes, or source-asset output. Only this authored
helper is persisted. Python output is public-safe verification metadata.
"""
from pathlib import Path
import hashlib
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parents[2]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def iso_extent(disc, lba, size):
    out = bytearray()
    with disc.open("rb") as f:
        for i in range((size + 2047) // 2048):
            f.seek((lba + i) * 2352 + 24)  # MODE2/2352 user data
            block = f.read(2048)
            assert len(block) == 2048
            out += block
    return bytes(out[:size])


def decode_80054538(source):
    """Exact bit/token semantics, with host-only input/output bounds.

    1: literal. 01: 13-bit negative offset, 3-bit length; length zero
    consumes an extension, zero extension terminates. 00: two length
    bits and an 8-bit negative offset. Control bits are consumed MSB first.
    Output is placed at conceptual 801D0002; prefix 0..1 is unused by 7B/05.
    """
    pos, flags, bits = 2, 0, 0
    out = bytearray(2)

    def byte():
        nonlocal pos
        assert pos < len(source), "compressed input truncated"
        value = source[pos]
        pos += 1
        return value

    def bit():
        nonlocal flags, bits
        if not bits:
            flags, bits = byte(), 8
        value = (flags >> 7) & 1
        flags = (flags << 1) & 255
        bits -= 1
        return value

    while True:
        assert len(out) < 0x40000, "host output limit"
        if bit():
            out.append(byte())
            continue
        if bit():
            token = (byte() << 8) | byte()
            delta = (token >> 3) - 8192
            length = token & 7
            if length:
                length += 2
            else:
                length = byte()
                if not length:
                    return out, pos
                length += 1
        else:
            length = (bit() << 1) | bit()
            length += 2
            delta = byte() - 256
        start = len(out) + delta
        assert start >= 2, "back-reference before decoder output"
        for i in range(length):
            out.append(out[start + i])


def state_sections(path):
    data = path.read_bytes()
    assert sha(data) == "7c1f86596c903540397f0a3954b4ad2a0365d3b548fd3be770a01917a6e8c6f2"
    pos, found = 36, {}
    for _ in range(struct.unpack_from("<I", data, 28)[0]):
        tag, flags, size = struct.unpack_from("<IIQ", data, pos)
        block = data[pos + 16:pos + 16 + size]
        assert len(block) == size
        pos += 16 + size
        if tag in (2, 8):
            found[tag] = zlib.decompress(block[4:]) if flags & 1 else block
    assert len(found[2]) == 0x200000 and len(found[8]) == 0x100000
    return data, found[2], found[8]


def crop(vram, x, y, width, height):
    return b"".join(vram[((y + row) * 1024 + x) * 2:
                         ((y + row) * 1024 + x + width) * 2]
                    for row in range(height))


def main():
    effect = iso_extent(ROOT / "input/disc/SRW3_UI_20261013.bin", 212756, 3008393)
    assert sha(effect) == "d67c30b389dbc973228695671b8bcd1cdbd17c12327a9866458bfa75236affeb"
    index = 0xB3 * 8
    begin = index + struct.unpack_from("<I", effect, index)[0]
    end = index + 4 + struct.unpack_from("<I", effect, index + 4)[0]
    assert (begin, end) == (0x228937, 0x22E942)
    packed = effect[begin:end]
    decoded, consumed = decode_80054538(packed)
    count = int.from_bytes(decoded[2:4], "big")
    assert count == 0xC7

    state, ram, vram = state_sections(
        ROOT / "private/run060-map-fallback-guard/saves/openbios/state_8013C000_slot07.pst")
    cache = crop(vram, 832, 0, 86, 256)
    assert ram == (ROOT / "private/map-presentation-20261020/unit/metadata-ram.bin").read_bytes()
    assert cache == (ROOT / "private/map-presentation-20261020/unit/metadata-cache.bin").read_bytes()
    origins = [struct.unpack_from("<HH", ram, 0x123658 + i * 4) for i in range(4)]
    assert origins == [(320, 0), (640, 256), (704, 256), (704, 256)]

    # 800CCF40 sets first colour transparent; swaps bytes and sets bit15
    # for the remaining fifteen colours of every sixteen-colour palette.
    palette_count = int.from_bytes(decoded[6 + count * 16:8 + count * 16], "big")
    palette_start = 8 + count * 16
    palette = bytearray(decoded[palette_start:palette_start + palette_count * 2])
    assert palette_count == 272 and len(palette) == 544
    for group in range(palette_count // 16):
        base = group * 32
        palette[base:base + 2] = b"\0\0"
        for i in range(1, 16):
            a = base + i * 2
            palette[a], palette[a + 1] = palette[a + 1], palette[a] | 0x80
    assert bytes(palette) == cache[0x64C0:0x66E0], "palette source mismatch"

    descriptors, frames = [], []
    for i in range(count):
        raw = decoded[4 + 16 * i:20 + 16 * i]
        assert len(raw) == 16
        source = int.from_bytes(raw[:4], "big")
        page = (raw[4] & 0x30) >> 4
        u, y = ((raw[4] & 15) << 4) | (raw[5] >> 4), raw[6]
        pal, width, height = raw[7], raw[9], raw[11]
        px, py = struct.unpack(">hh", raw[12:16])
        ox, oy = origins[page]
        tpage = ((oy & 0x100) >> 4) | ((ox & 0x3FF) >> 6) | ((oy & 0x200) << 2)
        desc = struct.pack("<HHBBBBhhH", tpage, pal, u, y, width, height, px, py, 0)
        descriptors.append(desc)
        if i not in (1, 2, 3, 4):
            continue
        padded_width = (width + 7) & ~7
        pixels = decoded[source:source + padded_width // 2 * height]
        assert len(pixels) == padded_width // 2 * height
        converted = bytes(((v >> 4) | ((v & 15) << 4)) for v in pixels)
        rect = (ox + (u >> 2), oy + y, padded_width >> 2, height)
        actual = crop(vram, *rect)
        frames.append({
            "descriptor": i,
            "decoded_pixel_offset": hex(source),
            "uv_size": [u, y, width, height],
            "upload_word_rectangle": list(rect),
            "pixel_bytes": len(converted),
            "source_converted_sha256": sha(converted),
            "slot07_vram_sha256": sha(actual),
            "equal": converted == actual,
        })
    desc_blob = b"".join(descriptors)
    assert desc_blob[1 * 14:5 * 14] == cache[0x740E:0x7446], "hit descriptor mismatch"
    assert desc_blob[0xB5 * 14:0xC6 * 14] == cache[0x7DE6:0x7ED4], "existing glyph descriptor control mismatch"
    assert all(frame["equal"] for frame in frames), "hit pixel source mismatch"
    print(json.dumps({
        "result": "PASS",
        "scope": "static source conversion vs existing slot07; no runtime or audio claim",
        "effect_sha256": sha(effect),
        "b3_offsets": [hex(begin), hex(end)],
        "b3_packed_sha256": sha(packed),
        "decoder_consumed_bytes": consumed,
        "decoder_produced_bytes": len(decoded) - 2,
        "unused_prefix_bytes": 2,
        "descriptor_count": count,
        "hit_descriptors_sha256": sha(desc_blob[14:70]),
        "palette_sha256": sha(palette),
        "slot07_sha256": sha(state),
        "frames": frames,
    }, indent=2))


if __name__ == "__main__":
    main()
