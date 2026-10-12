#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent, offline saved-trace audit. Never imports or runs the producer.

Only numeric/hash results leave the private inputs. No emulator, installation,
network, source modification, raw asset export, or trace export is performed.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import struct

PUBLIC_FILES = {'REPORT_ja.md', 'SHA256SUMS.json', 'analyze_runtime.py',
                'evidence.json', 'observe_runtime.lua', 'publication_manifest.json',
                'run_runtime.py', 'test_runtime.py'}
KEY_KINDS = {'controller', 'exe_entry', 'atlas_loader', 'gpu_transfer',
             'resource_resolved', 'template', 'portrait_setup', 'dialogue_setup',
             'vm_fetch', 'vm_return', 'sound_enqueue', 'sequence_play',
             'sequence_volume', 'voice_handler', 'voice_stop_handler',
             'both_closed', 'map_copy_completed'}
THIRD_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
F_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
LAYER_STRIDE = 0xed4


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def decode_record(data, address):
    """Separate implementation of bounded MSB-control LZ, including overlap."""
    cursor = address - 0x8000f800
    start = cursor
    control, mask = 0, 0
    result = bytearray()
    def take():
        nonlocal cursor
        require(cursor < len(data) and cursor - start < 8192, 'LZ input bound')
        value = data[cursor]
        cursor += 1
        return value
    def flag():
        nonlocal control, mask
        if mask == 0:
            control, mask = take(), 128
        answer = bool(control & mask)
        mask >>= 1
        return answer
    while True:
        if flag():
            require(len(result) < 32768, 'LZ output bound')
            result.append(take())
            continue
        if flag():
            packed = (take() << 8) | take()
            distance = 0x2000 - (packed >> 3)
            count = packed & 7
            if count:
                count += 2
            else:
                count = take()
                if count == 0:
                    return bytes(result), cursor - start
                count += 1
        else:
            count = 2 + 2 * int(flag()) + int(flag())
            distance = 256 - take()
        require(0 < distance <= len(result), 'LZ invalid backreference')
        require(len(result) + count <= 32768, 'LZ output bound')
        for unused in range(count):
            result.append(result[len(result) - distance])


def load_atlas(raw):
    require(len(raw) >= 4, 'Atlas header missing')
    words, auxiliary = struct.unpack_from('>HH', raw)
    start = 4 + 2 * words + auxiliary
    require(words % 16 == 0 and len(raw) == start + 16384, 'Atlas shape')
    palette = struct.unpack_from('>' + str(words) + 'H', raw, 4)
    return palette, raw[start:], auxiliary


def load_map(raw):
    require(len(raw) == 656 and raw[10:12] == bytes([40, 8]), 'Map shape')
    require(int.from_bytes(raw[4:8], 'big') - 4 == 16, 'Map cell offset')
    return struct.unpack_from('>320H', raw, 16)


def permitted_assets(original_atlas, changed_atlas, original_map, changed_map):
    require(len(original_atlas) == len(changed_atlas) == 17252, 'Atlas length')
    allowed = set(range(228, 260)) | set(range(9156, 9892))
    differences = [i for i, (a, b) in enumerate(zip(original_atlas, changed_atlas)) if a != b]
    require(all(i in allowed for i in differences), 'Atlas unauthorized range')
    require(not any(original_atlas[9156:9892]), 'Selected tiles not zero')
    require(original_map[:16] == changed_map[:16], 'Map header changed')
    cells = load_map(changed_map)
    require(all(c >> 12 == 7 and 259 <= (c & 4095) <= 281 for c in cells), 'Map bank/slot contract')
    require(all((c & 0x8000) == 0 for c in cells), 'Map extra-path bit')
    return len(differences), sum(a != b for a, b in zip(original_map, changed_map))


def texture_upload(raw):
    unused, tile_data, unused_aux = load_atlas(raw)
    destination = bytearray(14336)
    for tile_y in range(14):
        for tile_x in range(32):
            number = tile_y * 32 + tile_x
            for row in range(8):
                for column in range(4):
                    v = tile_data[number * 32 + row * 4 + column]
                    destination[(tile_y * 8 + row) * 128 + tile_x * 4 + column] = (v & 15) * 16 + (v >> 4)
    return bytes(destination)


def border_reference(atlas, tilemap):
    palette, pixels, unused = load_atlas(atlas)
    cells = load_map(tilemap)
    opaque, transparent = [], 0
    for y in range(64):
        for x in range(320):
            if 8 <= x < 312 and 8 <= y < 56:
                continue
            value = cells[y // 8 * 40 + x // 8]
            tile, bank = value & 4095, value >> 12
            require(tile < 512 and bank * 16 + 15 < len(palette), 'Border index range')
            packed = pixels[tile * 32 + (y & 7) * 4 + (x & 7) // 2]
            index = (packed >> 4) if x % 2 == 0 else (packed & 15)
            if index == 0:
                transparent += 1
            else:
                opaque.append((x, y, palette[bank * 16 + index] & 32767))
    return opaque, transparent


def border_mismatch(screen, expected, top):
    require(len(screen) == 148480, 'Pixel shape')
    words = struct.unpack('<74240H', screen)
    return sum((words[(y + top) * 320 + x] & 32767) != color for x, y, color in expected)


def verify_border_set(screens, expected, top):
    for screen in screens:
        require(border_mismatch(screen,expected,top) == 0, 'Any active border differs from original F')


def verify_palette(left, right):
    require(len(left) == len(right) == 16384 and left[:0x12e0] == right[:0x12e0] and left[0x1300:] == right[0x1300:], 'Palette outside bank7 changed')


def verify_text_pixels(before, after, palette, layers):
    """Bidirectional font-bank3 color test in active dialogue text rectangles.

This complements glyph/non-frame packet equality; zero raster buffers alone
cannot establish rendered text. Neither image is a one-sided selection mask.
"""
    require(len(before) == len(after) == 148480 and len(palette) == 16384, 'Text evidence shape')
    colors = {word & 32767 for word in struct.unpack_from('<16H',palette,0x1260)[1:]}
    colors.discard(0)
    left, right = struct.unpack('<74240H',before), struct.unpack('<74240H',after)
    checked = 0
    for layer, top in ((0,152),(1,8)):
        if not layers[str(layer)]['active']:
            continue
        for y in range(top+8,top+56):
            for x in range(56,312):
                pos = y*320+x
                a,b = left[pos] & 32767, right[pos] & 32767
                if a in colors or b in colors:
                    require(a == b, 'Font-bank3 text pixel changed')
                    checked += 1
    return checked


def parse_primitives(raw):
    at, records = 0, []
    while at < len(raw):
        require(len(raw) - at >= 16, 'Primitive truncated header')
        frame, caller, pointer, size = struct.unpack_from('<4I', raw, at)
        at += 16
        require(size in range(4, 65, 4) and at + size <= len(raw), 'Primitive payload length')
        records.append((frame, caller, pointer, raw[at:at + size]))
        at += size
    return records


def primitive_comparison(left, right):
    require(len(left) == len(right), 'Primitive count changed')
    same = changed = bank7 = 0
    for a, b in zip(left, right):
        require(a[:3] == b[:3] and len(a[3]) == len(b[3]), 'Primitive timing/address/size')
        if a[3] == b[3]:
            same += 1
        else:
            require(a[1] == 0x800715d4 and len(a[3]) >= 12, 'Non-frame primitive difference')
            require(a[3][:8] == b[3][:8] and a[3][12:] == b[3][12:], 'Non-UV/CLUT primitive difference')
            require(b[3][3] & 0xfc in (0x64, 0x74, 0x7c), 'Changed primitive not sprite')
            require(struct.unpack_from('<H', b[3], 10)[0] == 0x7a47, 'Changed frame CLUT not bank7')
            changed += 1
        if len(b[3]) >= 12 and b[3][3] & 0xfc in (0x64, 0x74, 0x7c):
            bank7 += struct.unpack_from('<H', b[3], 10)[0] == 0x7a47
    require(bank7 == changed, 'Unexpected bank7 sprite consumer')
    return {'total': len(left), 'identical': same, 'frame_uv_clut_only': changed, 'bank7_sprites': bank7}


def canonical_events(events, all_events=False):
    answer = []
    for sequence, event in enumerate(events, 1):
        require(event['seq'] == sequence, 'Event sequence discontinuity')
        if not all_events and event['kind'] not in KEY_KINDS:
            continue
        item = {k: v for k, v in event.items() if k != 'seq'}
        if all_events:
            if item['kind'] == 'observer_armed':
                item.pop('mode')
            if item['kind'] in ('atlas_postdecode', 'target_map_postdecode'):
                item.pop('changed_bytes')
            if item['kind'] == 'complete':
                item.pop('write_bytes')
        answer.append(item)
    return answer


def close_check(events):
    seen_upper = seen_lower = False
    close = None
    for event in events:
        if 'state' not in event:
            continue
        layers = event['state']['layers']
        active = [layers[str(l)]['active'] for l in (0, 1)]
        seen_lower |= active[0]
        seen_upper |= active[1]
        if seen_upper and seen_lower and not any(active) and close is None:
            close = event['frame']
        if close is not None:
            require(not any(active), 'Layer reopened during close tail')
    last = events[-1]
    require(last['kind'] == 'complete' and close == last['closed'], 'Close-state inconsistency')
    require(last['frame'] - close == 120, 'Close tail is not 120 VSync')
    require(not any(e['down'] for e in events if e['kind'] == 'controller' and e['frame'] >= close), 'Input pressed after close')
    return close, last['frame']


def compare_regions(left, right, layers):
    require(len(left) == len(right) == 148480, 'Pixel shape')
    outside = face = 0
    for y in range(232):
        active_row = any(layers[str(l)]['active'] and top <= y < top + 64 for l, top in [(0, 152), (1, 8)])
        for x in range(320):
            pos = 2 * (y * 320 + x)
            if left[pos:pos+2] == right[pos:pos+2]:
                continue
            if not active_row:
                outside += 1
            if any(layers[str(l)]['active'] and 8 <= x < 48 and top <= y < top+40 for l, top in [(0, 164), (1, 20)]):
                face += 1
    require(outside == 0, 'Changed pixels outside active frames')
    require(face == 0, 'Changed portrait pixels')
    return outside, face


def negative_controls(atlas, candidate, original_map, candidate_map, events, primitives, screen, expected, layers, text_palette):
    outcomes = {}
    def reject(name, callback):
        try:
            callback()
        except (ValueError, KeyError, struct.error):
            outcomes[name] = 'rejected'
        else:
            raise ValueError('Negative control accepted: ' + name)
    bad = bytearray(candidate); bad[0] ^= 1
    reject('atlas_header_write', lambda: permitted_assets(atlas, bad, original_map, candidate_map))
    bad_map = bytearray(candidate_map); bad_map[0] ^= 1
    reject('map_header_write', lambda: permitted_assets(atlas, candidate, original_map, bad_map))
    bank8 = bytearray(candidate_map); bank8[16] = 0x81
    reject('bank8_extra_path', lambda: permitted_assets(atlas, candidate, original_map, bank8))
    for kind, field in [('controller', 'down'), ('vm_fetch', 'opcode'), ('sound_enqueue', 'a0'), ('resource_resolved', 'template'), ('state_change', 'pc')]:
        altered = copy.deepcopy(events)
        event = next(x for x in altered if x['kind'] == kind)
        event[field] = int(event[field]) ^ 1
        reject('event_' + kind, lambda: require(canonical_events(events, True) == canonical_events(altered, True), 'Event mismatch'))
    altered = copy.deepcopy(events); altered.pop(20)
    reject('missing_event', lambda: canonical_events(altered, True))
    altered = copy.deepcopy(events); altered[-1]['frame'] -= 1
    reject('close_plus119', lambda: close_check(altered))
    altered = list(primitives); f, c, p, payload = altered[0]
    altered[0] = (f + 1, c, p, payload)
    reject('primitive_frame_shift', lambda: primitive_comparison(primitives, altered))
    altered = list(primitives); payload = bytearray(altered[0][3]); payload[4] ^= 1
    altered[0] = (*altered[0][:3], bytes(payload))
    reject('primitive_position_change', lambda: primitive_comparison(primitives, altered))
    reject('primitive_truncation', lambda: parse_primitives(b'\0' * 15))
    bad_screen = bytearray(screen); bad_screen[0] ^= 1
    reject('outside_pixel_change', lambda: compare_regions(screen, bad_screen, layers))
    bad_face = bytearray(screen); bad_face[(20 * 320 + 8) * 2] ^= 1
    reject('portrait_pixel_change', lambda: compare_regions(screen, bad_face, layers))
    x, y, unused = expected[0]
    bad_border = bytearray(screen); bad_border[((y + 8) * 320 + x) * 2] ^= 1
    require(border_mismatch(bad_border, expected, 8) == 1, 'Opaque mutation not detected exactly once')
    outcomes['one_opaque_border_pixel'] = 'detected_exactly_one'
    reject('one_good_88_bad_border_captures', lambda: verify_border_set([screen]+[bad_border]*88,expected,8))
    bad_palette=bytearray(16384); bad_palette[0x12df]=1
    reject('one_byte_outside_bank7_palette', lambda: verify_palette(bytes(16384),bad_palette))
    colors={v & 32767 for v in struct.unpack_from('<16H',text_palette,0x1260)[1:]}
    colors.discard(0)
    positions=[y*320+x for y in range(16,64) for x in range(56,312)]
    screen_words=struct.unpack('<74240H',screen)
    text_pos=next((p for p in positions if (screen_words[p]&32767) in colors),None)
    nontext_pos=next((p for p in positions if (screen_words[p]&32767) not in colors),None)
    require(text_pos is not None and nontext_pos is not None, 'Text negative-control locations absent')
    bad_text=bytearray(screen); bad_text[text_pos*2] ^= 1
    reject('one_font_color_text_pixel_changed', lambda: verify_text_pixels(screen,bad_text,text_palette,layers))
    inserted_text=bytearray(screen); struct.pack_into('<H',inserted_text,nontext_pos*2,min(colors))
    reject('one_font_color_text_pixel_inserted', lambda: verify_text_pixels(screen,inserted_text,text_palette,layers))
    return outcomes


def audit(root):
    producer = root / 'frames/runtime-prototype'
    public = producer / 'public'
    baseline = producer / 'private/baseline-02'
    candidate = producer / 'private/candidate-02'
    failed_runs = [producer/'private/baseline-01',producer/'private/candidate-01']
    old_observer = producer/'private/observe-startup-v1.lua'
    require({x.name for x in public.iterdir() if x.is_file()} == PUBLIC_FILES, 'Producer public fixed eight-file set')
    inputs = list(public.iterdir()) + [x for d in (baseline, candidate, *failed_runs) for x in d.rglob('*') if x.is_file()] + [old_observer]
    third_path = root / 'private/inputs/ps1-extracted/boot.exe'
    f_path = root / 'private/f-ui-reference/extracted/boot.exe'
    art = root/'frames/asset-capacity/private/generated-normal'
    fixed_inputs = {
        'app':root/'private/tools/redux/squashfs-root/AppRun',
        'bios':root/'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin',
        'cue':root/'private/inputs/disc/srw3.cue',
        'disc':root/'private/inputs/disc/srw3.bin',
        'exe':third_path,
        'card1':root/'battle-handoff/private/replay/run01/new-card1.mcd',
        'card2':root/'battle-handoff/private/replay/run01/new-card2.mcd',
        'original_atlas':art/'original_atlas.decoded',
        'candidate_atlas':art/'replace_bank7_atlas.decoded',
        'original_map':art/'original_map.decoded',
        'candidate_map':art/'remap_bank7_map.decoded',
        'observer':public/'observe_runtime.lua',
        'runner':public/'run_runtime.py'}
    inputs = sorted(set(inputs + list(fixed_inputs.values()) + [f_path]))
    before = {str(x.relative_to(root)): file_digest(x) for x in inputs}
    for name, value in json.loads((public / 'SHA256SUMS.json').read_text()).items():
        require(file_digest(public / name) == value, 'Producer checksum mismatch')
    third, f = third_path.read_bytes(), f_path.read_bytes()
    require(digest(third) == THIRD_SHA and digest(f) == F_SHA, 'Original executable identity')
    original_atlas, original_size = decode_record(third, 0x80037040)
    original_map, original_map_size = decode_record(third, 0x8004dfa8)
    f_atlas, unused = decode_record(f, 0x80036bb0)
    f_map, unused = decode_record(f, 0x8004d8b8)
    oa, ca = (candidate / 'original_atlas.bin').read_bytes(), (candidate / 'candidate_atlas.bin').read_bytes()
    om, cm = (candidate / 'original_map.bin').read_bytes(), (candidate / 'candidate_map.bin').read_bytes()
    require(oa == original_atlas and om == original_map, 'Original saved asset differs from independent decode')
    changed_atlas, changed_map = permitted_assets(oa, ca, om, cm)
    f_palette, f_pixels, f_aux = load_atlas(f_atlas)
    palette, original_pixels, aux = load_atlas(oa)
    cp, candidate_pixels, caux = load_atlas(ca)
    require(len(palette) == len(cp) == 176 and aux == caux == f_aux == 512, 'Atlas geometry changed')
    f_cells, c_cells = load_map(f_map), load_map(cm)
    f_ids = sorted(set(c & 4095 for c in f_cells))
    slotmap = dict(zip(f_ids, range(259, 282)))
    require(len(f_ids) == 23 and all(c >> 12 == 0 for c in f_cells), 'F reference geometry')
    require(cm[:16] == f_map[:16], 'Candidate F header mismatch')
    require(c_cells == tuple(0x7000 | slotmap[c & 4095] for c in f_cells), 'Candidate mapping not F reference')
    require(cp[7*16:8*16] == f_palette[:16], 'Candidate bank7 not F palette')
    for old, new in slotmap.items():
        require(candidate_pixels[new*32:(new+1)*32] == f_pixels[old*32:(old+1)*32], 'Candidate tile not F reference')
    expected, transparent = border_reference(f_atlas, f_map)
    require(border_reference(ca, cm) == (expected, transparent), 'Independent F border differs from candidate')
    be = [json.loads(s) for s in (baseline/'events.jsonl').read_text().splitlines()]
    ce = [json.loads(s) for s in (candidate/'events.jsonl').read_text().splitlines()]
    require(canonical_events(be) == canonical_events(ce), 'Selected event mismatch')
    require(canonical_events(be, True) == canonical_events(ce, True), 'Full event mismatch outside declared injection metadata')
    close, final = close_check(ce)
    require(close_check(be) == (close, final), 'Baseline close differs')
    require(all(a['frame'] <= b['frame'] for a, b in zip(ce, ce[1:])), 'Frame order')
    kinds = dict(sorted(Counter(x['kind'] for x in ce).items()))
    controllers = [(e['frame'], e['button'], e['down']) for e in ce if e['kind'] == 'controller']
    expected_controller = [(3900,'START',True),(3930,'START',False),(4500,'START',True),(4530,'START',False),(5400,'CIRCLE',True),(5430,'CIRCLE',False),(8430,'START',True),(8445,'START',False)]
    expected_controller += [(frame, 'CIRCLE', down) for start in range(8700, close, 150) for frame, down in [(start, True), (start+15,False)] if frame < close]
    expected_controller += [(close, 'CIRCLE', False)]
    require(controllers == expected_controller, 'Input schedule mismatch')
    atlas_events = [e for e in ce if e['kind'] == 'atlas_postdecode']
    require(len(atlas_events) == 1 and atlas_events[0]['frame'] == 5660 and atlas_events[0]['pc'] == 0x8006a354 and atlas_events[0]['changed_bytes'] == changed_atlas, 'Atlas injection event')
    require([e['frame'] for e in ce if e['kind'] == 'atlas_loader'] == [1664,5660], 'Atlas lifecycle')
    pending_template = pending_resource = None
    map_counts = Counter()
    for e in ce:
        kind = e['kind']
        if kind == 'template':
            pending_template = e
        elif kind == 'resource_resolved':
            pending_resource = e
        elif kind == 'target_map_postdecode':
            t, r = pending_template, pending_resource
            require(t is not None and r is not None and t['a0'] == r['template'] == e['template'], 'Template/map dispatch association')
            lower = e['template'] == 4
            require(e['template'] in (4,5) and t['frame'] == r['frame'] == e['frame'], 'Template/map timing')
            require(r['record'] == 0x8004dfa4 and r['originx'] == 0 and r['originy'] == (19 if lower else 1), 'Resource0/origin contract')
            pointer = 0x80035380 if lower else 0x8003539e
            require(r['pointer'] == pointer and r['buffer'] == e['buffer'] == 0x801c0000, 'Map source/destination pointers')
            off = pointer - 0x8000f800
            require(third[off-1] == 0xf5 and third[off] == 0 and third[off+1] == 0 and third[off+2] == (19 if lower else 1), 'Original template F5 operand identity')
            require(e['pc'] == 0x80070740 and e['changed_bytes'] == changed_map, 'Map injection extent/location')
            layer = '0' if lower else '1'
            require(t['state']['layers'][layer]['adjust'] == 0 and t['state']['layers'][layer]['extra_gate'] == 0, 'Map bank/path adjustment')
            map_counts[str(e['template'])] += 1
            pending_template = pending_resource = None
    require(sum(map_counts.values()) == 16 and ce[-1]['write_bytes'] == changed_atlas+16*changed_map, 'Total injection bytes')
    for e in ce:
        if 'state' in e:
            require(all(v['adjust'] == 0 and v['extra_gate'] == 0 for v in e['state']['layers'].values()), 'Observed extra-map path enabled')
    for d, changed in [(baseline, False), (candidate, True)]:
        run = json.loads((d/'run.json').read_text())
        require(run['returncode'] == 0 and not run['timed_out'] and run['inputs_unchanged'], 'Unsuccessful run metadata')
        require(run['ram_injection'] == changed and not run['disc_patch'] and not run['snapshot_restore'] and run['pc_or_register_writes'] == 0, 'Run mode metadata')
        require(run['input_sha256']['observer'] == file_digest(public/'observe_runtime.lua') and run['input_sha256']['runner'] == file_digest(public/'run_runtime.py'), 'Executed-source hashes')
        require(run['input_sha256'] == {k:before[str(v.relative_to(root))] for k,v in fixed_inputs.items()}, 'Current fixed inputs differ from run input hashes')
        require((d/'loaded-exe.payload').read_bytes() == third[2048:], 'Loaded executable differs from original file')
        require((d/'atlas-before.bin').read_bytes() == oa and (d/'atlas-after.bin').read_bytes() == (ca if changed else oa), 'Recorded atlas before/after')
        for name, raw in [('original_atlas.bin',oa),('candidate_atlas.bin',ca),('original_map.bin',om),('candidate_map.bin',cm)]:
            require((d/name).read_bytes() == raw, 'Saved run asset identity')
        require((d/'atlas-upload-1672.bin').read_bytes() == texture_upload(oa), 'Startup atlas upload altered')
        require((d/'atlas-upload-5668.bin').read_bytes() == texture_upload(ca if changed else oa), 'Scene atlas upload not expected 448 tiles')
        uploads = [e for e in (ce if changed else be) if e['kind']=='gpu_transfer' and e['api']=='LoadImage' and e['atlas']]
        require([(e['frame'],e['x'],e['y'],e['w'],e['h'],e['ra']) for e in uploads] == [(1672,960,256,64,112,0x8006a400),(5668,960,256,64,112,0x8006a400)], 'Natural upload rectangle/timing/caller')
        for layer, frame, top in [(0,8869,19),(1,8814,1)]:
            stored = struct.unpack('<1120H', (d/f'map-{frame:06d}-layer{layer}.bin').read_bytes())
            require(stored[top*40:(top+8)*40] == (c_cells if changed else load_map(om)), 'Actual copied layer map differs')
            require(not any(stored[:top*40]+stored[(top+8)*40:]), 'Copied map affected outside target rectangle')
    bp = parse_primitives((baseline/'primitives.bin').read_bytes())
    cp_records = parse_primitives((candidate/'primitives.bin').read_bytes())
    primitive_result = primitive_comparison(bp, cp_records)
    names = {p.stem for p in baseline.glob('capture-*.json')}
    require(names == {p.stem for p in candidate.glob('capture-*.json')} and len(names) == 117, 'Capture set/coverage')
    counts, both, face_geometry = Counter(), [], set()
    total_opaque_comparisons = active_border_comparisons = 0
    face_palettes = {0:set(), 1:set()}
    screen_for_test = layers_for_test = palette_for_test = None
    zero_rasters = nonzero_rasters = text_pixels = text_captures = 0
    final_capture_frame = None
    for stem in sorted(names | {'initial','final'}):
        bm = json.loads((baseline/(stem+'.json')).read_text())
        cm_meta = json.loads((candidate/(stem+'.json')).read_text())
        require(bm == cm_meta and (bm['width'],bm['height'],bm['bpp']) == (320,232,0), 'Capture geometry/state mismatch')
        bscreen, screen = [(d/(stem+'.pixels')).read_bytes() for d in (baseline,candidate)]
        layers = bm['state']['layers']
        compare_regions(bscreen, screen, layers)
        bui, cui = [(d/(stem+'.ui')).read_bytes() for d in (baseline,candidate)]
        require(len(bui) == len(cui) == 8448, 'UI capture length')
        for layer in (0,1):
            base = layer * LAYER_STRIDE
            for ui in (bui,cui):
                flags, gate = struct.unpack_from('<II',ui,base+0x1134)
                require(bool(flags & 0x1000000) == layers[str(layer)]['active'] and flags & 65535 == 0 and gate & 4 == 0, 'UI raw flags disagree with reported state')
            if layers[str(layer)]['active']:
                for db in (0,1):
                    off = base+0x5ec+db*20
                    require(bui[off+4:off+20] == cui[off+4:off+20], 'Portrait primitive changed')
                    x,y = struct.unpack_from('<hh',cui,off+8)
                    w,h = struct.unpack_from('<HH',cui,off+16)
                    clut = struct.unpack_from('<H',cui,off+14)[0]
                    require((x,y,w,h,clut) == (8,164 if layer==0 else 20,40,40,0x7a80 if layer==0 else 0x7ac0), 'Portrait geometry/CLUT contract')
                    face_geometry.add((layer,db,x,y,w,h,clut))
        bfont, cfont = [(d/(stem+'.font')).read_bytes() for d in (baseline,candidate)]
        require(len(bfont) == len(cfont) == 8192 and bfont == cfont, 'Font raster mismatch')
        if any(bfont):
            nonzero_rasters += 1
        else:
            zero_rasters += 1
        bpal, cpal = [(d/(stem+'.palette')).read_bytes() for d in (baseline,candidate)]
        verify_palette(bpal,cpal)
        current_text_pixels=verify_text_pixels(bscreen,screen,bpal,layers)
        text_pixels += current_text_pixels
        text_captures += current_text_pixels > 0
        for layer in (0,1):
            face_palettes[layer].add(digest(cpal[0x1400+layer*512:0x1420+layer*512]))
        if stem in names:
            active = tuple(layers[str(l)]['active'] for l in (0,1))
            counts[str(sum(active))] += 1
            for layer, top in [(0,152),(1,8)]:
                if active[layer]:
                    verify_border_set([screen],expected,top)
                    active_border_comparisons += len(expected)
            if all(active):
                mismatch = [border_mismatch(screen,expected,top) for top in (152,8)]
                require(mismatch == [0,0], 'Any both-active capture differs from original F border')
                total_opaque_comparisons += len(expected)*2
                both.append({'frame':bm['frame'],'pixel_sha256':digest(screen)})
                if screen_for_test is None:
                    screen_for_test, layers_for_test, palette_for_test = screen, layers, bpal
        if stem == 'final':
            final_capture_frame = bm['frame']
    require(final_capture_frame == final, 'Final capture does not reach close+120')
    require((zero_rasters,nonzero_rasters) == (62,57) and text_pixels > 0, 'Raster/text evidence coverage')
    # Compare actual initial/final RAM engine code, not merely runner declarations.
    code_spans = [(0x8006a324,0x8006a4b8),(0x80070700,0x800708a0),(0x800713b4,0x800715d8),(0x80071720,0x800718e4)]
    for d in (baseline,candidate):
        for label in ('initial','final'):
            ram = (d/(label+'.ram')).read_bytes()
            require(len(ram) == 2097152, 'RAM shape')
            for start,end in code_spans:
                require(ram[start-0x80000000:end-0x80000000] == third[start-0x8000f800:end-0x8000f800], 'Observed engine code modified')
    negatives = negative_controls(oa,ca,om,cm,ce,cp_records,screen_for_test,expected,layers_for_test,palette_for_test)
    baseline_rep = (baseline/f"capture-{both[0]['frame']:06d}.pixels").read_bytes()
    wrong_reference = [border_mismatch(baseline_rep,expected,top) for top in (152,8)]
    require(all(n > 0 for n in wrong_reference), 'Baseline negative control unexpectedly matches F border')
    historical=[]
    for d in failed_runs:
        run=json.loads((d/'run.json').read_text())
        ev=[json.loads(line) for line in (d/'events.jsonl').read_text().splitlines()]
        canonical_events(ev,True)
        require(run['returncode']==3 and not run['timed_out'] and run['inputs_unchanged'], 'Historical guard-stop metadata')
        require(run['input_sha256']['observer']==file_digest(old_observer) and run['input_sha256']['runner']==file_digest(public/'run_runtime.py'), 'Historical source hash mismatch')
        require(sum(e['kind']=='exe_entry' for e in ev)==1 and [e['frame'] for e in ev if e['kind']=='atlas_loader']==[1664,5660], 'Historical cold-boot/loader coverage')
        errors=[e for e in ev if e['kind']=='observer_error']
        require(len(errors)==1 and errors[0]['frame']==5660 and 'Repeated atlas acquisition unsupported' in errors[0]['error'], 'Historical stop cause')
        require(ev[-1]['kind']=='complete' and ev[-1]['frame']==5660 and ev[-1]['reason']=='observer error' and ev[-1]['map_copies']==0 and not ev[-1]['upper_seen'] and not ev[-1]['lower_seen'], 'Historical pre-dialogue guard stop')
        historical.append({'mode':run['mode'],'returncode':run['returncode'],'stop_frame':ev[-1]['frame'],'events':len(ev),'inputs_unchanged':True,'observer_sha256':run['input_sha256']['observer']})
    claimed=json.loads((public/'evidence.json').read_text())
    attempt=claimed['attempt_accounting']
    require(attempt['successful_runtime_pairs']==1 and attempt['observer_guard_stop_pairs_before_dialogue']==1 and attempt['total_emulator_starts']==4 and attempt['first_attempt_stop_frame']==5660 and attempt['first_attempt_observer_sha256']==file_digest(old_observer) and attempt['first_attempt_inputs_unchanged'], 'Attempt-accounting claim mismatch')
    after = {str(x.relative_to(root)):file_digest(x) for x in inputs}
    require(before == after, 'Audit changed an input')
    return {
        'schema':1,
        'scope':'Independent offline audit of one saved cold-boot RAM-injection pair; no new game run; no disc patch.',
        'result':'PASS_WITH_BOUNDED_EVIDENCE_LIMITS',
        'inputs':{'files_hashed_before_and_after':len(inputs),'unchanged':True,
                  'manifest_sha256':digest(json.dumps(before,sort_keys=True).encode()),
                  'producer_public_sha256':{name:file_digest(public/name) for name in sorted(PUBLIC_FILES)},
                  'third_exe_sha256':digest(third),'f_exe_sha256':digest(f),
                  'baseline_events_sha256':file_digest(baseline/'events.jsonl'),
                  'candidate_events_sha256':file_digest(candidate/'events.jsonl')},
        'injection':{'atlas_changed_bytes':changed_atlas,'map_changed_bytes_per_copy':changed_map,
                     'map_copies_by_template':dict(sorted(map_counts.items())),
                     'total_ram_bytes_written':changed_atlas+16*changed_map,
                     'atlas_injection_frame':5660,'natural_upload_frame':5668,
                     'atlas_upload_tiles':448,'old_other_tiles_preserved':489,
                     'old_other_banks_preserved':10,'raw_map_bank':7,
                     'extra_map_gate_zero_in_all_observed_states':True,
                     'reference_assets_independently_decoded':True,
                     'original_atlas_stream_bytes':original_size,'original_map_stream_bytes':original_map_size},
        'events':{'total_per_run':len(ce),'selected_equal':len(canonical_events(ce)),
                  'full_equal_after_only_declared_injection_metadata_removed':len(canonical_events(ce,True)),
                  'kind_counts':kinds,'input_schedule_exact':True,
                  'audio_waveform_captured':False},
        'primitives':primitive_result,
        'captures':{'periodic_pairs':len(names),'additional_initial_final_pairs':2,
                    'active_layer_count_distribution':dict(sorted(counts.items())),
                    'both_active_f_reference_matches':len(both),'opaque_pixels_per_border':len(expected),
                    'transparent_pixels_per_border_excluded':transparent,
                    'opaque_reference_comparisons':total_opaque_comparisons,
                    'all_active_border_opaque_comparisons':active_border_comparisons,
                    'border_mismatches':0,'outside_active_frame_pixel_differences':0,
                    'portrait_pixel_differences':0,'font_pairs_equal_including_endpoints':len(names)+2,
                    'captured_font_buffers_all_zero_pairs':zero_rasters,
                    'captured_font_buffers_nonzero_equal_pairs':nonzero_rasters,
                    'font_bank3_color_classified_text_pixels_bidirectionally_checked':text_pixels,
                    'capture_pairs_with_nonzero_font_color_text_evidence':text_captures,
                    'font_color_text_pixel_differences':0,
                    'palette_outside_bank7_pairs_equal_including_endpoints':len(names)+2,
                    'portrait_geometry':sorted(face_geometry),
                    'portrait_palette_unique_hash_counts_including_endpoints':{str(l):len(v) for l,v in face_palettes.items()},
                    'representatives':[both[0],both[len(both)//2],both[-1]]},
        'close':{'first_both_closed_after_both_active':close,'final_frame':final,'tail_vsync':final-close,
                 'no_reopen_or_new_press_in_observed_tail':True},
        'negative_controls':{'rejected_or_detected':negatives,
                             'baseline_vs_f_border_mismatches':wrong_reference},
        'attempt_accounting':{'saved_emulator_start_records':len(historical)+2,
                              'successful_runs':2,'guard_stopped_runs':historical,
                              'additional_audit_emulator_starts':0,
                              'producer_appended_attempt_accounting_verified':True},
        'limits':[
            'Observed audio/VM/input event equality is not audio waveform equality or a proof of all code paths.',
            'No full raw-GPU/DMA or memory-write log; exact writes also depend on hash-matched observer code and saved snapshots.',
            'Non-target map checks exist in observer, but no complete census of all decoded non-target maps is emitted; zero reported conflicts is not an independently countable whole-run non-target census.',
            'Captured pixels are sampled; 117 periodic pairs plus initial/final do not prove every intervening frame.',
            'The 8192-byte captured font buffers include 62 all-zero and 57 nonzero pairs. Buffer equality alone is not evidence of all rendered text; the gate additionally checks font-bank3 nonzero colors in both screenshot directions within active text rectangles and non-frame primitive equality.',
            'Bank7 replaces old palette data. Zero tiles and absent observed consumers do not establish permanent free ownership.',
            'Nothing is manually restored at close. No ownership/release claim after close+120 or in other scenes.',
            'Fixed candidate in-place compressed fit, disc integration, hardware, other scenes and combined patches are outside this audit.',
            'Producer analyzer requires at least one good border capture and does not reject nonzero portrait pixel differences; independent audit here requires every both-active capture and zero portrait differences.'
        ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    allowed = root/'frames/runtime-review'
    require(allowed in output.parents and not output.exists(), 'Output must be new under runtime-review')
    result = audit(root)
    with output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,sort_keys=True)
        stream.write('\n')
    print('PASS: offline independent runtime audit; original inputs unchanged')


if __name__ == '__main__':
    main()
