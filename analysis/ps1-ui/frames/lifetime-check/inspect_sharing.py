# SPDX-License-Identifier: MIT
"""Identity-locked, read-only UI sharing census; outputs numbers and hashes only.

The 71-entry static region is bounded evidence, not an unused-slot proof.
No EXE, tile pixels, palette words, map arrays, font data or game text is emitted.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

DELTA = 0x8000F800
THIRD_ID = (1230848, 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7')
F_ID = (1269760, '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decompress(data, max_output=32768, max_input=8192):
    """Bounded MSB-first LZ decoder matching the established frame inspection."""
    p = control = bits = 0
    out = bytearray()

    def byte():
        nonlocal p
        require(p < len(data) and p < max_input, 'Compressed input bound')
        value = data[p]
        p += 1
        return value

    def bit():
        nonlocal control, bits
        if not bits:
            control, bits = byte(), 8
        value = control >> 7
        control = (control << 1) & 255
        bits -= 1
        return value

    while True:
        if bit():
            require(len(out) < max_output, 'Output bound')
            out.append(byte())
            continue
        if bit():
            pair = (byte() << 8) | byte()
            offset, count = (pair >> 3) - 8192, pair & 7
            if count:
                count += 2
            else:
                count = byte()
                if not count:
                    return bytes(out), p
                count += 1
        else:
            count, offset = 2 * bit() + bit() + 2, byte() - 256
        require(-len(out) <= offset < 0, 'Invalid back-reference')
        require(len(out) + count <= max_output, 'Output bound')
        for _ in range(count):
            out.append(out[offset])


def word(data, address):
    return struct.unpack_from('<I', data, address - DELTA)[0]


def asset(data, address):
    require(DELTA <= address < DELTA + len(data), 'Asset address out of range')
    offset = address - DELTA
    return decompress(data[offset:offset + 8192])


def map_cells(data, address):
    decoded, _ = asset(data, address)
    require(len(decoded) >= 16, 'Short map')
    w, h = decoded[10:12]
    start = int.from_bytes(decoded[4:8], 'big') - 4
    end = start + w * h * 2
    require(start == 16 and 1 <= w <= 40 and 1 <= h <= 28
            and len(decoded) == (end + 3) // 4 * 4, 'Map shape/padding mismatch')
    return struct.unpack_from('>' + str(w * h) + 'H', decoded, start)


def atlas(data, address, expected_palette_words):
    decoded, consumed = asset(data, address)
    require(len(decoded) >= 4, 'Short atlas')
    words, auxiliary = struct.unpack_from('>HH', decoded)
    pixels = decoded[4 + words * 2 + auxiliary:]
    require((words, auxiliary, len(pixels)) == (expected_palette_words, 512, 16384),
            'Unexpected atlas layout')
    return pixels, {'decoded_sha256': sha(decoded), 'decoded_bytes': len(decoded),
                    'compressed_bytes_consumed': consumed, 'palette_words': words,
                    'palette_banks': words // 16, 'auxiliary_bytes': auxiliary,
                    'stored_tile_count': len(pixels) // 32}


def inspect(third_exe, f_exe):
    """Accept two immutable EXE byte strings; return public-safe aggregate/23 rows."""
    require((len(third_exe), sha(third_exe)) == THIRD_ID, 'Third EXE identity mismatch')
    require((len(f_exe), sha(f_exe)) == F_ID, 'F EXE identity mismatch')
    start, end = 0x80036EA8, 0x80036FC4
    require(word(third_exe, start - 4) == start
            and word(third_exe, end) == 0x80036FC8, 'Table anchors mismatch')
    maps, addresses = [], []
    for entry in range(start, end, 4):
        record = entry + word(third_exe, entry)
        require(0x8004DFA4 <= record < 0x80050700, 'Record out of bounded region')
        cells = map_cells(third_exe, record + 4)
        require(all((v & 4095) < 448 and (v >> 12) < 11 for v in cells),
                'Map reference outside inspected upload/palette')
        maps.append(cells)
        addresses.append(record)
    fc = map_cells(f_exe, 0x8004D8B8)
    require(len(fc) == 320 and all(v >> 12 == 0 for v in fc), 'Unexpected F map')
    ftiles = {v & 4095 for v in fc}
    tp, third_atlas = atlas(third_exe, 0x80037040, 176)
    fp, f_atlas = atlas(f_exe, 0x80036BB0, 80)
    require(len(ftiles) == 23, 'Unexpected F tile count')
    tile_union = {v & 4095 for cells in maps for v in cells}
    banks = {v >> 12 for cells in maps for v in cells if v & 4095}
    authored = {i for i in range(512) if any(tp[i * 32:(i + 1) * 32])}
    absent = set(range(448)) - tile_union
    rows = []
    for tile in sorted(ftiles):
        refs = [i for i, cells in enumerate(maps) if i and any(v & 4095 == tile for v in cells)]
        ft, tt = fp[tile * 32:(tile + 1) * 32], tp[tile * 32:(tile + 1) * 32]
        opaque = lambda data: sum(bool(n) for b in data for n in (b >> 4, b & 15))
        rows.append({'tile_index': tile, 'f_dialogue_cells': sum(v & 4095 == tile for v in fc),
                     'f_nontransparent_pixels': opaque(ft), 'third_nontransparent_pixels': opaque(tt),
                     'same_index_pixels_equal': ft == tt, 'f_all_zero_tile': not any(ft),
                     'renderer_skip_tile_zero': tile == 0, 'f_tile_sha256': sha(ft), 'third_tile_sha256': sha(tt),
                     'other_entry_references': len(refs),
                     'other_distinct_record_references': len({addresses[i] for i in refs}),
                     'other_map_cell_references': sum(v & 4095 == tile for cells in maps[1:] for v in cells)})
    return {
        'scope': '71 contiguous static table entries; raw cell references before runtime adjustment',
        'third_exe_sha256': sha(third_exe), 'f_exe_sha256': sha(f_exe),
        'table_region': {'start': hex(start), 'end_exclusive': hex(end),
                         'sha256': sha(third_exe[start - DELTA:end - DELTA]),
                         'entry_count': len(maps), 'distinct_record_count': len(set(addresses)),
                         'duplicate_entry_groups': [[i for i, a in enumerate(addresses) if a == r]
                            for r in sorted(set(addresses)) if addresses.count(r) > 1]},
        'third_atlas': third_atlas, 'f_atlas': f_atlas,
        'static_map_union': {'tile_ids_including_skip_zero': len(tile_union), 'max_tile_index': max(tile_union),
                            'palette_banks': sorted(banks), 'uploaded_tiles_absent_from_region': len(absent),
                            'absent_but_authored_nonzero_tiles': len(absent & authored),
                            'absent_and_zero_filled_tiles': len(absent - authored),
                            'spare_allocation_proven': False},
        'sharing': {'f_tile_count': len(ftiles),
                    'each_f_tile_has_other_entry': all(row['other_entry_references'] > 0 for row in rows),
                    'other_entries_intersecting_f_tile_set': sum(any(v & 4095 in ftiles for v in cells) for cells in maps[1:]),
                    'other_entries_with_nonzero_bank_0_cells': sum(any(v & 4095 and v >> 12 == 0 for v in cells) for cells in maps[1:]),
                    'all_f_same_index_tiles_differ': all(not row['same_index_pixels_equal'] for row in rows),
                    'third_resource_0_tile_count': len({v & 4095 for v in maps[0]}),
                    'resource_11_shares_all_resource_0_tiles': {v & 4095 for v in maps[0]} <= {v & 4095 for v in maps[11]}},
        'per_tile': rows,
        'static_addresses': {'atlas_loader': '0x8006a324', 'atlas_upload_rect_words': [960, 256, 64, 112],
                            'loader_uploaded_tile_count': 448, 'frame_renderer': '0x8007124c',
                            'shared_clut_table': '0x801539dc', 'shared_clut_row': 489,
                            'font_clut': '0x7a43', 'font_palette_bank': 3,
                            'palette_pointer_storage': '0x8013bd24',
                            'palette_pointer_initial_value': hex(word(third_exe, 0x8013BD24)),
                            'atlas_palette_arena_offset': 4608},
        'limits': ['Runtime map copy adds layer UI+0x1134 low16 to each raw cell.',
                   'No dynamic-map, direct-sprite, overlay, or all-phase census.',
                   'Absence from this table and zero-filled pixels do not prove free ownership.',
                   'No runtime tracing, emulator execution, original-file modification, or allocation proof.'],
    }


def write_new(path, inputs, result):
    path = Path(path)
    for source in (*inputs, Path(__file__)):
        require(path.resolve() != source.resolve()
                and not (path.exists() and path.samefile(source)), 'Output aliases input/source')
    with path.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('third_exe', type=Path)
    parser.add_argument('f_exe', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    paths = (args.third_exe, args.f_exe)
    data = tuple(p.read_bytes() for p in paths)
    result = inspect(*data)
    require(all(p.read_bytes() == d for p, d in zip(paths, data)), 'Input changed during inspection')
    write_new(args.output, paths, result)
    print('PASS: 71 bounded entries; each of 23 nonblank F tiles is shared; no spare allocation proven')


if __name__ == '__main__':
    main()
