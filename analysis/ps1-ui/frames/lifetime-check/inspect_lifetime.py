# SPDX-License-Identifier: MIT
"""Verify one established private trace; emit compact numeric/hash evidence only."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

EXPECTED = {
    'events.jsonl': (473613, '0525d6452357f15149883955ca2328ceacbc1296f1b35a6e9dfbcf65fca66f1d'),
    'run.json': (860, 'bce6e450727c5621cb4227bf9ed805f79d83134dac026b2dd718546d44c6d16b'),
    'initial.ram': (2097152, 'b38418a4ac4cb6e467baa52b9ad7489446a55eb435a0a594cc0755a538dfeb7b'),
    'final.ram': (2097152, 'f06854508505cab65a6eadfd2d783ce8fb3f0681b531cdc4042761d6bf75e1bc'),
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def identity(b, size, digest):
    require((len(b), sha(b)) == (size, digest), 'Input identity mismatch')

def u32(b, n):
    return struct.unpack_from('<I', b, n)[0]

def portrait(b, layer, buffer):
    require(len(b) == 0x2100 and layer in (0,1) and buffer in (0,1), 'UI capture bound')
    p = layer * 0xED4 + 0x5EC + buffer * 20
    return {'xy': list(struct.unpack_from('<hh', b, p + 8)),
            'wh': list(struct.unpack_from('<HH', b, p + 16)),
            'clut': hex(struct.unpack_from('<H', b, p + 14)[0])}

def write_new(path, inputs, result):
    path = Path(path)
    for src in inputs:
        require(path.resolve() != src.resolve() and not (path.exists() and path.samefile(src)),
                'Output aliases input')
    with path.open('x', encoding='utf-8') as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
        out.write('\n')

def inspect_runtime(root):
    root = Path(root)
    original = {}
    def read(name):
        p = root / name
        b = p.read_bytes()
        original[p] = b
        return b
    fixed = {n: read(n) for n in EXPECTED}
    for name, b in fixed.items():
        identity(b, *EXPECTED[name])
    run = json.loads(fixed['run.json'])
    require(run['returncode'] == 0 and not run['timed_out'] and run['inputs_unchanged'], 'Unsuccessful run')
    require(run['snapshot_restore'] is True, 'Unexpected start route')
    events = [json.loads(line) for line in fixed['events.jsonl'].splitlines()]
    require(len(events) == 1861 and [e['seq'] for e in events] == list(range(1,1862)), 'Incomplete event order')
    completed = events[-1]
    require(completed['kind'] == 'complete' and completed['frame'] == 1922, 'Completion bound')
    closed = [e for e in events if e['kind'] == 'both_closed']
    require(len(closed) == 1 and closed[0]['frame'] == 1802, 'Missing bounded close')
    require(not any(e['kind'] == 'observer_error' for e in events), 'Observer error')
    transfers = [e for e in events if e['kind'] == 'gpu_transfer']
    palette_transfers = [e for e in transfers if [e['x'],e['y'],e['w'],e['h']] == [0,480,256,32]]
    require(len(palette_transfers) == 1656 and all(e['a1'] == 0x8019C000 and e['ra'] == 0x80068E6C for e in palette_transfers), 'Palette transfer contract')
    tail = [e for e in transfers if [e['x'],e['y'],e['w'],e['h']] == [960,368,64,16]]
    require(len(tail) == 1 and tail[0]['frame'] == 1911 and tail[0]['ra'] == 0x8008BBA0, 'Atlas-tail owner contract')
    require(not any(e.get('atlas_overlap') for e in transfers), 'Unexpected atlas 0..447 transfer')
    require(not any(e['kind'] == 'atlas_loader' for e in events), 'Unexpected atlas reload')
    resolved = [e for e in events if e['kind'] == 'resource_resolved']
    require(len(resolved) == 16 and all(e['record'] == 0x8004DFA4 for e in resolved), 'Resource identity')
    require({(e['x'],e['y']) for e in resolved} == {(0,1),(0,19)}, 'Scope escape')
    templates = [e for e in events if e['kind'] == 'template']
    require({e['a0'] for e in templates} == {4,5}, 'Template scope escape')
    captures = sorted(root.glob('capture-*.ui'))
    require(len(captures) == 20, 'Capture count')
    pal_hashes = set()
    portrait_pal_hashes = {0:set(),1:set()}
    measured = {0:set(),1:set()}
    font_pairs = set()
    cluts = set()
    frame_maps = {0:set(),1:set()}
    for p in captures:
        b = read(p.name)
        identity_size = len(b)
        require(identity_size == 0x2100, 'UI capture size')
        pal = read(p.with_suffix('.palette').name)
        require(len(pal) == 0x600, 'Palette capture size')
        pal_hashes.add(sha(pal[:352]))
        font_pairs.add((u32(b,0x24),u32(b,0x28)))
        cluts.add(tuple(struct.unpack_from('<16H',b,0x244)))
        for layer,y in [(0,19),(1,1)]:
            base = layer * 0xED4
            if u32(b,base+0x1134) & 0x1000000:
                for db in (0,1):
                    q = portrait(b,layer,db)
                    require(q == {'xy':[8,164 if layer==0 else 20], 'wh':[40,40], 'clut':'0x7a80' if layer==0 else '0x7ac0'}, 'Portrait geometry')
                    measured[layer].add(db)
                portrait_pal_hashes[layer].add(sha(pal[512+layer*512:544+layer*512]))
                frame_maps[layer].add(sha(b[base+0x870+y*80:base+0x870+y*80+640]))
    require(len(pal_hashes)==1 and all(v=={0,1} for v in measured.values()), 'Stable palette / double-buffer coverage')
    require(font_pairs=={(0x80037FA4,0x801D4A80)}, 'Font pointer contract')
    require(cluts=={tuple(range(0x7A40,0x7A50))}, 'Common CLUT table')
    require(len(frame_maps[0])==len(frame_maps[1])==1 and frame_maps[0]==frame_maps[1], 'Map identity across both layers')
    final_ui=read('final.ui')
    for layer,y in [(0,19),(1,1)]:
        base=layer*0xED4
        require(not (u32(final_ui,base+0x1134)&0x1000000), 'Final layer still active')
        require(sha(final_ui[base+0x870+y*80:base+0x870+y*80+640]) in frame_maps[layer], 'Close unexpectedly changed map')
    same_pal=next(iter(pal_hashes))
    require(same_pal==sha(fixed['initial.ram'][0x19d200:0x19d360]), 'Captured palette differs from fixed original RAM')
    require(final_ui==fixed['final.ram'][0x153798:0x155898], 'Final UI differs from fixed final RAM')
    visible_palette_calls=sum(414<=e['frame']<=1801 for e in palette_transfers)
    inputs={p.name:sha(b) for p,b in original.items()}
    require(all(p.read_bytes()==b for p,b in original.items()), 'Read-only input changed')
    return {
        'run_identity':{'trace_sha256':sha(fixed['events.jsonl']), 'initial_ram_sha256':sha(fixed['initial.ram']),
                        'final_ram_sha256':sha(fixed['final.ram']), 'snapshot_sha256':run['input_sha256']['snapshot'],
                        'disc_sha256':run['input_sha256']['bin'], 'bios_sha256':run['input_sha256']['bios'],
                        'app_sha256':run['app_sha256'], 'observer_sha256':run['observer_sha256'],
                        'inputs_unchanged':True, 'returncode':0, 'timed_out':False},
        'scope':{'start':'existing naturally reached original snapshot', 'new_runs':1,
                 'ram_patch':False, 'register_or_pc_write':False, 'new_install':False,
                 'stop':'both dialogue layers closed, then 120 VSyncs; no next-scene interaction',
                 'vsyncs':1922,'event_count':1861,'private_capture_count':20,
                 'controller':'START frames30..45; CIRCLE every150 frames from300, held15 frames, stopped on close',
                 'cold_boot_observed':False,'f_runtime_observed':False},
        'dialogue':{'template_calls':{str(i):sum(e['a0']==i for e in templates)for i in (4,5)},
                    'resource_0_copies':16,'first_upper_template_frame':413,'first_lower_template_frame':468,
                    'upper_first_active_frame':414,'lower_first_active_frame':469,'both_closed_frame':1802,
                    'portrait_setup_calls':completed['counts']['portrait_setup'],
                    'distinct_sampled_portrait_clut_hashes':{str(k):len(v)for k,v in portrait_pal_hashes.items()},
                    'portrait_geometry':{'upper_xy':[8,20],'lower_xy':[8,164],'wh':[40,40],
                                         'upper_clut':'0x7ac0','lower_clut':'0x7a80','buffers_checked':[0,1]},
                    'frame_map_stable_across_face_changes_and_close':True,'close_clears_visibility_not_map':True,
                    'frame_map_640_bytes_sha256':next(iter(frame_maps[0])),
                    'font_pointer':'0x80037fa4','raster_pointer':'0x801d4a80'},
        'lifetime':{'palette_ram_base':'0x8019c000','frame_palette_ram':'0x8019d200',
                    'palette_transfer_rectangle':[0,480,256,32],'palette_transfer_calls':1656,
                    'visible_interval_vsyncs':1388,'visible_interval_palette_transfers':visible_palette_calls,
                    'palette_transfer_caller':'0x80068e6c','common_clut_row':489,'common_clut_banks':16,
                    'sampled_original_176_word_palette_sha256':same_pal,
                    'sampled_original_palette_equal_count':20,
                    'cpu_palette_writers_seen':sorted(completed['palette_writer_counts']),
                    'fade_source_backup':'0x801de000..0x801e0000',
                    'fade_copyback_stores':['0x800e5938..0x800e5944','0x800e57dc..0x800e57e8'],
                    'fade_row_transform':'0x800e7e44 (256 halfwords per row)',
                    'atlas_0_to_447_uploads_observed':0,'initial_atlas_loader_observed':False,
                    'atlas_448_to_511_reused_rectangle':[960,368,64,16],
                    'atlas_tail_transfer_frame':1911,'atlas_tail_transfer_caller':'0x8008bba0',
                    'exclusive_new_tile_or_clut_ownership_proven':False,
                    'safe_takeover_restore_hook_proven':False},
        'limits':['Palette comparison is sampled; writer evidence proves fades also write this region.',
                  'Exec breakpoints cover three established GPU APIs, not every possible raw GPU/DMA writer.',
                  'Initial atlas upload precedes the restored snapshot; no cold-boot lifetime proof.',
                  'No replacement, new allocation, restoration patch, or all-scene regression was attempted.',
                  'Pointer-valued portrait arguments are reused buffers, not stable character identities.'],
        'private_evidence_set_digest':sha(json.dumps(inputs,sort_keys=True).encode())
    }, list(original)

def main():
    from inspect_sharing import inspect as sharing
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('third_exe',type=Path);p.add_argument('f_exe',type=Path)
    p.add_argument('trace_directory',type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();runtime,inputs=inspect_runtime(a.trace_directory)
    third=a.third_exe.read_bytes();reference=a.f_exe.read_bytes()
    static=sharing(third,reference)
    require(a.third_exe.read_bytes()==third and a.f_exe.read_bytes()==reference, 'Static input changed')
    result={'static':static,'runtime':runtime}
    write_new(a.output,inputs+[a.third_exe,a.f_exe],result)
    print('PASS: bounded original dialogue lifetime verified; exclusive replacement ownership remains unproven')

if __name__=='__main__':
    main()
