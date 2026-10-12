# SPDX-License-Identifier: MIT
"""Bounded, read-only comparison of two established dialogue-frame resources.

Reads private originals and existing capture files. Emits hashes/numeric facts
only: never original artwork, palette words, script bytes, RAM, or game text.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

DELTA = 0x8000F800
SPECS = {
    'srw3': {'sha': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
             'size': 1230848, 'atlas': 0x80037040, 'map': 0x8004DFA8,
             'table': 0x80036EA8, 'templates': (0x80035370, 0x8003538E),
             'loader': 0x8006A324, 'decoder': 0x80054538},
    'f': {'sha': '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d',
          'size': 1269760, 'atlas': 0x80036BB0, 'map': 0x8004D8B8,
          'table': 0x80036A18, 'templates': (0x80034F0B, 0x80034F29),
          'loader': 0x80068AB4, 'decoder': 0x800533A8}}
RAM_SHA = 'ad124fc3ab53973489ad653182848f57c36126b6ecf0fcc92b4929ba218b1318'
PIXELS_SHA = '559269dd98087461db07608d4b3dbbfced0a650a49a1d03366012c0d38a6ef7f'
UPPER_PIXELS_SHA = 'd234f1c1efb65d8c93b2cc91fbd58cb949ef0673f0ae9787e59088d678dd6fc7'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def word(b, a):
    return struct.unpack_from('<I', b, a - DELTA)[0]

def decompress(data, max_output=32768, max_input=8192):
    """Replay the established MSB-first LZ decoder; bounded and fail-closed."""
    p = control = bits = 0
    out = bytearray()
    def byte():
        nonlocal p
        if p >= len(data) or p >= max_input:
            raise ValueError('Compressed input exhausted or input bound reached')
        v = data[p]
        p += 1
        return v
    def bit():
        nonlocal control, bits
        if not bits:
            control, bits = byte(), 8
        v = control >> 7
        control = (control << 1) & 255
        bits -= 1
        return v
    while True:
        if bit():
            if len(out) >= max_output:
                raise ValueError('Output bound reached')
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
        if not -len(out) <= offset < 0:
            raise ValueError('Invalid back-reference')
        if len(out) + count > max_output:
            raise ValueError('Output bound reached')
        for _ in range(count):
            out.append(out[offset])

def asset(b, a):
    return decompress(b[a - DELTA:a - DELTA + 8192])

def identity(b, size, expected):
    if len(b) != size or sha(b) != expected:
        raise ValueError('Input identity mismatch')

def inspect_one(b, spec):
    identity(b, spec['size'], spec['sha'])
    table = spec['table']
    if word(b, table - 4) != table or table + word(b, table) + 4 != spec['map']:
        raise ValueError('Resource 0 self-relative pointer mismatch')
    atlas, ac = asset(b, spec['atlas'])
    tilemap, mc = asset(b, spec['map'])
    n, attrs = struct.unpack_from('>HH', atlas)
    start = 4 + 2 * n + attrs
    pal = tuple(struct.unpack_from('>' + str(n) + 'H', atlas, 4))
    pixels = atlas[start:]
    map_start = int.from_bytes(tilemap[4:8], 'big') - 4
    width, height = tilemap[10:12]
    if (width, height, map_start, len(tilemap)) != (40, 8, 16, 656):
        raise ValueError('Unexpected dialogue map shape')
    cells = tuple(struct.unpack_from('>320H', tilemap, map_start))
    templates = [b[a-DELTA:a-DELTA+30] for a in spec['templates']]
    # Only fixed, non-text fields of the two established control templates.
    for t, y, layer in zip(templates, (19, 1), (0, 1)):
        if not (len(t) == 30 and t[15:19] == bytes((0xF5, 0, 0, y))
                and t[22:25] == bytes((0xFC, 7, y+1))
                and t[27:30] == bytes((0xFE, layer, 0xFF))):
            raise ValueError('Dialogue template field mismatch')
    summary = {'exe_sha256': sha(b), 'exe_bytes': len(b),
        'resource_table': hex(table), 'resource_index': 0,
        'map': {'record_address': hex(spec['map']-4), 'compressed_address': hex(spec['map']),
                'compressed_bytes_consumed': mc, 'decoded_bytes': len(tilemap),
                'decoded_sha256': sha(tilemap), 'width_tiles': width, 'height_tiles': height,
                'tile_size_pixels': [8, 8], 'unique_tile_count': len(set(v & 4095 for v in cells)),
                'palette_banks': sorted(set(v >> 12 for v in cells))},
        'atlas': {'record_address': hex(spec['atlas']-4), 'compressed_address': hex(spec['atlas']),
                  'compressed_bytes_consumed': ac, 'decoded_bytes': len(atlas),
                  'decoded_sha256': sha(atlas), 'palette_words': n,
                  'auxiliary_bytes_before_pixels': attrs, 'packed_pixel_bytes': len(pixels),
                  'loader': hex(spec['loader']), 'decoder': hex(spec['decoder']),
                  'upload_rectangle_vram_words': [960, 256, 64, 112]},
        'templates': [{'address': hex(a), 'sha256': sha(t), 'resource_index': 0,
                       'origin_tiles': [0, y], 'text_origin_tiles': [7, y+1],
                       'layer': layer} for a,t,y,layer in zip(spec['templates'],templates,(19,1),(0,1))]}
    return summary, cells, pal, pixels, templates

def border_match(cells, palette, pixels, capture):
    """Compare only the observed frame's outer 8-pixel band; exclude face/text."""
    if len(capture) != 320 * 232 * 2:
        raise ValueError('Unexpected capture dimensions')
    matched = mismatched = transparent = 0
    for y in range(64):
        for x in range(320):
            if not (y < 8 or y >= 56 or x < 8 or x >= 312):
                continue
            v = cells[(y//8)*40 + x//8]
            b = pixels[(v & 4095)*32 + (y%8)*4 + (x%8)//2]
            ci = b >> 4 if not x % 2 else b & 15
            if not ci:
                transparent += 1
                continue
            expected = palette[(v >> 12)*16 + ci] & 0x7FFF
            got = struct.unpack_from('<H', capture, ((y+152)*320+x)*2)[0] & 0x7FFF
            if expected == got:
                matched += 1
            else:
                mismatched += 1
    return {'matched_opaque_pixels': matched, 'mismatched_opaque_pixels': mismatched,
            'excluded_transparent_pixels': transparent, 'checked_region': 'outer 8-pixel frame band',
            'capture_origin': [0,152], 'capture_dimensions': [320,232], 'comparison': 'RGB555 low 15 bits'}

def inspect(third, f, ram, capture):
    identity(ram, 2097152, RAM_SHA)
    identity(capture, 148480, PIXELS_SHA)
    t, tc, tp, tx, tt = inspect_one(third, SPECS['srw3'])
    fs, fc, fp, fx, ft = inspect_one(f, SPECS['f'])
    if tt != ft:
        raise ValueError('The two corresponding templates are not identical')
    current = tuple(struct.unpack_from('<320H', ram, 0x154008 + 19*80))
    matches = sum(a == b for a,b in zip(current,tc))
    if matches != 320:
        raise ValueError('Existing live RAM frame map mismatch')
    ids = sorted(set(v & 4095 for v in fc))
    equal_tiles = sum(tx[i*32:(i+1)*32] == fx[i*32:(i+1)*32] for i in ids)
    used = set()
    for i in ids:
        for x in fx[i*32:(i+1)*32]:
            used.update((x >> 4, x & 15))
    opaque = sorted(used - {0})
    palette_diffs = sum((tp[i] & 0x7fff) != (fp[i] & 0x7fff) for i in opaque)
    border = border_match(tc,tp,tx,capture)
    if border['matched_opaque_pixels'] != 5888 or border['mismatched_opaque_pixels']:
        raise ValueError('Reconstructed original border mismatch')
    # The atlas loader makes each CLUT bank's first entry transparent.
    transformed = b''.join(struct.pack('<H',0 if i%16==0 else (v|0x8000)) for i,v in enumerate(tp))
    palette_ptr = struct.unpack_from('<I',ram,0x13bd24)[0] + 0x1200
    palmatch = transformed == ram[palette_ptr-0x80000000:palette_ptr-0x80000000+len(transformed)]
    if not palmatch:
        raise ValueError('Original atlas palette does not match existing RAM')
    face = ram[0x153d84:0x153d84+20]
    return {'scope':'Two dialogue templates and their shared frame resource only; static originals plus pre-existing captures',
        'games': {'srw3':t,'f':fs}, 'comparison':{
            'template_pairs_byte_identical':2, 'map_different_cells':sum(a!=b for a,b in zip(tc,fc)),
            'f_referenced_tile_count':len(ids), 'same_index_equal_tiles':equal_tiles,
            'same_index_different_tiles':len(ids)-equal_tiles,
            'f_used_palette_bank':0, 'f_used_palette_index_count':len(used),
            'different_used_opaque_palette_entries':palette_diffs,
            'equal_transparent_slot':(tp[0]&0x7fff)==(fp[0]&0x7fff),
            'map_only_transplant_recreates_f_frame':False},
        'existing_capture_validation':{'ram_sha256':sha(ram),'pixels_sha256':sha(capture),
            'map_ram_address':'0x801545f8','map_cells_equal':matches,
            'atlas_palette_ram_address':hex(palette_ptr),'atlas_palette_words_equal':len(tp),
            'frame_pixel_comparison':border,
            'portrait_primitive': {'address':'0x80153d84','command':hex(face[7]),
                'xy':list(struct.unpack_from('<hh',face,8)), 'wh':list(struct.unpack_from('<HH',face,16)),
                'clut':hex(struct.unpack_from('<H',face,14)[0])},
            'font_pointer_at_ui_base_plus_24':hex(struct.unpack_from('<I',ram,0x1537bc)[0]),
            'text_raster_buffer_pointer':hex(struct.unpack_from('<I',ram,0x1537c0)[0])},
        'static_connection': {'template_interpreter':'0x80071720','map_control_f5':'0x8007043c',
            'map_resolve_and_decompress':'0x80070724..0x80070738',
            'map_copy':'0x800707f8..0x80070880','frame_sprite_build':'0x8007124c',
            'tile_index_and_palette_decode':'0x8007155c..0x800715d0',
            'frame_submit':'0x8006e41c','dialogue_setup_candidate':'0x80074818',
            'portrait_loader_candidate':'0x8006eac8','ui_state_base':'0x80153798',
            'layer_stride_bytes':3796,'tilemap_base_offset':2160,'layer_count':2,
            'tilemap_capacity':[40,28],'tile_index_mask':'0x0fff','palette_bank_shift':12},
        'limits':['No new game run or ROM patch; no F runtime capture',
            'Upper briefing is supported by existing visual observation and identical upper-template geometry; no new upper-handler trace',
            'No proof that all windows or other screen-specific frames use resource 0',
            'No spare tile/CLUT allocation or full atlas-user census; do not replace the entire shared atlas',
            'No save compatibility, hardware compatibility or phase-lifetime proof',
            'Portrait/text content and data files are not replacement targets']}

def write_new(path, inputs, result):
    path = Path(path)
    for p in inputs:
        p = Path(p)
        if path.resolve() == p.resolve() or (path.exists() and path.samefile(p)):
            raise ValueError('Output aliases input')
    with path.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('third_exe','f_exe','ram','pixels'):
        p.add_argument(name, type=Path)
    p.add_argument('--output',required=True,type=Path)
    a = p.parse_args()
    paths = [a.third_exe,a.f_exe,a.ram,a.pixels]
    data = [x.read_bytes() for x in paths]
    report = inspect(*data)
    if any(x.read_bytes()!=b for x,b in zip(paths,data)):
        raise RuntimeError('Input changed during read-only inspection')
    write_new(a.output,paths,report)
    print('PASS: 320 map cells, 176 palette words and 5888 original border pixels; inputs unchanged')

if __name__ == '__main__':
    main()
