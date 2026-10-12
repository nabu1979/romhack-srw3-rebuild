# SPDX-License-Identifier: MIT
"""Independent bounded audit. Reads originals/one saved trace; never runs a game.

Raw mode recomputes facts from private assets, captured events, and UI snapshots.
Public-only mode checks certificate arithmetic/producer agreement, not raw truth.
Output contains numbers and hashes, never game pixels, cells, palette, or text.
"""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path

DELTA = 0x8000F800
THIRD_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
F_SHA = '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d'
EVENT_SHA = '0525d6452357f15149883955ca2328ceacbc1296f1b35a6e9dfbcf65fca66f1d'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hashfile(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        while b := f.read(1024 * 1024):
            h.update(b)
    return h.hexdigest()


def signed16(value):
    value &= 65535
    return value - 65536 if value & 32768 else value


def lui_offset(high, immediate):
    return ((high << 16) + signed16(immediate)) & 0xFFFFFFFF


def decode(src, bound=32768):
    """Independent bounded MSB-control LZ implementation, with overlapping copies."""
    p, remaining, control = 0, 0, 0
    out = bytearray()
    def take():
        nonlocal p
        need(p < len(src) and p < 8192, 'Truncated or oversized compressed stream')
        v = src[p]
        p += 1
        return v
    def bit():
        nonlocal remaining, control
        if remaining == 0:
            control, remaining = take(), 8
        remaining -= 1
        return (control >> remaining) & 1
    while True:
        if bit():
            need(len(out) < bound, 'Output bound')
            out.append(take())
            continue
        if bit():
            pair = take() * 256 + take()
            distance = 8192 - (pair >> 3)
            length = pair & 7
            if length:
                length += 2
            else:
                length = take()
                if length == 0:
                    return bytes(out)
                length += 1
        else:
            length = 2 * bit() + bit() + 2
            distance = 256 - take()
        need(0 < distance <= len(out), 'Back-reference bound')
        need(len(out) + length <= bound, 'Output bound')
        for _ in range(length):
            out.append(out[len(out) - distance])


def map_lane(cell, adjustment=0):
    return 'extra' if ((cell+adjustment)&0xFFFF)&0x8000 else 'normal'


def u32(b, n):
    return struct.unpack_from('<I', b, n)[0]


def u16(b, n):
    return struct.unpack_from('<H', b, n)[0]


def asset(b, address):
    return decode(b[address-DELTA:address-DELTA+8192])


def cells(blob):
    need(len(blob) >= 16, 'Map header')
    w, h = blob[10:12]
    start = int.from_bytes(blob[4:8], 'big') - 4
    end = start + w*h*2
    need(start == 16 and 1 <= w <= 40 and 1 <= h <= 28, 'Map shape')
    need(len(blob) == (end+3)//4*4, 'Map padding')
    return struct.unpack_from('>' + str(w*h) + 'H', blob, start)


def pixels(blob):
    colors, aux = struct.unpack_from('>HH', blob)
    p = blob[4+colors*2+aux:]
    need(len(p) == 16384 and aux == 512, 'Atlas shape')
    return p


def audit_static(t, f):
    need((len(t),sha(t)) == (1230848,THIRD_SHA), 'Third original identity')
    need((len(f),sha(f)) == (1269760,F_SHA), 'F original identity')
    original_pixels = pixels(asset(t,0x80037040))
    f_pixels = pixels(asset(f,0x80036BB0))
    fs = {v & 4095 for v in cells(asset(f,0x8004D8B8))}
    addresses, sets, nonzero = [], [], []
    need(u32(t,0x80036EA4-DELTA)==0x80036EA8, 'Table start anchor')
    need(u32(t,0x80036FC4-DELTA)==0x80036FC8, 'Table end anchor')
    for a in range(0x80036EA8,0x80036FC4,4):
        address = (a + struct.unpack_from('<i',t,a-DELTA)[0]) & 0xFFFFFFFF
        need(0x8004DFA4 <= address < 0x80050700, 'Record bound')
        cc = cells(asset(t,address+4))
        ids = {v & 4095 for v in cc}
        need(max(ids)<448, 'Uploaded tile bound')
        addresses.append(address)
        sets.append(ids)
        nonzero.append(sum(1 for v in cc if v & 4095 and v>>12==0))
    other = set().union(*sets[1:])
    per_tile=[]
    for tile in sorted(fs):
        refs=[i for i,ids in enumerate(sets)if i and tile in ids]
        opacity=lambda pp:sum(bool(v)for b in pp[tile*32:tile*32+32]for v in (b>>4,b&15))
        per_tile.append([tile,len(refs),len({addresses[i]for i in refs}),opacity(f_pixels),opacity(original_pixels)])
    all_ids = set().union(*sets)
    zero_tiles = {i for i in range(512) if not any(original_pixels[32*i:32*i+32])}
    absent = set(range(448))-all_ids
    result = {
        'table_entries':len(sets),'distinct_records':len(set(addresses)),
        'alias_groups':[[i for i,a in enumerate(addresses) if a==r] for r,c in Counter(addresses).items() if c>1],
        'per_tile_numeric_summary_sha256':sha(json.dumps(per_tile).encode()),
        'f_tiles':len(fs),'f_same_index_different':sum(original_pixels[i*32:i*32+32]!=f_pixels[i*32:i*32+32] for i in fs),
        'f_tiles_shared_with_others':len(fs & other),
        'other_entries_intersect_f':sum(bool(s & fs) for s in sets[1:]),
        'f_references_skip_zero':0 in fs,
        'f_indices_blank_in_original':len(fs & zero_tiles),
        'f_indices_blank_in_f':sum(not any(f_pixels[i*32:i*32+32]) for i in fs),
        'f_tiles_with_64_opaque_pixels':sum(all((b>>4)and(b&15)for b in f_pixels[i*32:i*32+32])for i in fs),
        'f_total_transparent_pixels':sum((b>>4==0)+(b&15==0)for i in fs for b in f_pixels[i*32:i*32+32]),
        'third_same_index_transparent_pixels':sum((b>>4==0)+(b&15==0)for i in fs for b in original_pixels[i*32:i*32+32]),
        'other_entries_with_drawn_bank0_cells':sum(n>0 for n in nonzero[1:]),
        'uploaded_absent_from_static_table':len(absent),
        'absent_and_zero_filled':len(absent & zero_tiles),
        'unused_ownership_proven':False,
    }
    need((result['f_tiles'],result['f_same_index_different'],result['f_tiles_shared_with_others'],result['other_entries_intersect_f'])==(23,23,23,70),'Sharing result')
    return result, cells(asset(t,0x8004DFA8))


def audit_instructions(t):
    def instruction(address, op, immediate=None, rs=None, rt=None):
        w=u32(t,address-DELTA)
        need(w>>26==op and (immediate is None or w&65535==immediate), 'Opcode/field '+hex(address))
        need(rs is None or (w>>21)&31==rs, 'rs '+hex(address))
        need(rt is None or (w>>16)&31==rt, 'rt '+hex(address))
        return w
    instruction(0x80068E44,15,0x8014,rt=5)
    instruction(0x80068E48,35,0xBD24,rs=5,rt=5)
    instruction(0x8006A398,15,0x8014,rt=4)
    instruction(0x8006A39C,35,0xBD24,rs=4,rt=4)
    instruction(0x8006A3A8,9,0x1200,rs=4,rt=4)
    need(lui_offset(0x8014,0xBD24)==0x8013BD24,'Signed address calculation')
    for a,v in [(0x80068E4C,480),(0x80068E54,256),(0x80068E5C,32),
                (0x8006A3DC,960),(0x8006A3E4,256),(0x8006A3EC,64),(0x8006A3F4,112),
                (0x8008BB80,960),(0x8008BB88,368),(0x8008BB90,16),
                (0x80086FF4,48),(0x80086FF8,489)]:
        instruction(a,9,v,rs=0)
    instruction(0x80086FD4,9,489,rs=0,rt=5)
    instruction(0x80086FD8,41,0x244)
    instruction(0x80087024,41,0x10,rs=29,rt=2)
    for a in (0x8008715C,0x800871A4): instruction(a,37,0x10,rs=29,rt=7)
    for a in (0x80087168,0x800871B0): instruction(a,41,0xE,rs=16,rt=7)
    instruction(0x80071564,12,0xFFF)
    w=instruction(0x80071568,4,rs=4,rt=0)
    need(0x8007156C+4*signed16(w)==0x800715D4,'Tile zero skip target')
    instruction(0x80070838,37,0x1134)
    need(u32(t,0x80070840-DELTA)&63==33,'Runtime map addition')
    instruction(0x80070844,12,0x8000,rs=5,rt=2)
    w=instruction(0x80070848,4,rs=2,rt=0)
    need(0x8007084C+4*signed16(w)==0x80070868,'Normal map branch')
    instruction(0x80070850,35,0x1130,rs=6,rt=2)
    instruction(0x80070864,41,0,rs=2,rt=5)
    instruction(0x8007086C,41,0x870,rs=2,rt=5)
    instruction(0x800713B4,35,0x1138,rs=16,rt=2)
    w=instruction(0x800713BC,0)
    need(w&63==2 and (w>>6)&31==2,'Extra renderer shift')
    instruction(0x800713C0,12,1,rs=2,rt=2)
    w=instruction(0x800713C4,4,rs=2,rt=0)
    need(0x800713C8+4*signed16(w)==0x800714D4,'Extra renderer skip')
    for address,target in [(0x80068E64,0x80104D78),(0x8008BB98,0x80104D78),(0x8008700C,0x80109730)]:
        w=instruction(address,3)
        need(((address+4)&0xF0000000)|((w&0x3FFFFFF)<<2)==target,'Call target')
    return {'palette_pointer_global':'0x8013bd24','signed_low_offset':signed16(0xBD24),
            'frame_clut_row':489,'font_clut_row':489,'font_clut_bank':3,
            'font_clut':hex((489<<6)|(48>>4)),
            'skip_zero_verified':True,'runtime_map_offset_addition_verified':True,
            'adjusted_cell_bit15_routes_to_extra_map':True,'extra_renderer_gate_bit':2}


def trace_counts(events):
    need([e['seq'] for e in events]==list(range(1,len(events)+1)), 'Event continuity')
    need(not any(e['kind']=='observer_error' for e in events),'Observer error')
    complete=[e for e in events if e['kind']=='complete']
    need(len(complete)==1 and complete[0] is events[-1], 'Terminal event')
    states=[e for e in events if e['kind']=='state_change']
    active=lambda e: any(e['state']['layers'][str(i)]['active'] for i in (0,1))
    start=next(e['frame'] for e in states if active(e))
    close=next(e['frame'] for e in states if e['frame']>start and not active(e))
    visible=set()
    for i,e in enumerate(states):
        if active(e): visible.update(range(e['frame'],states[i+1]['frame'] if i+1<len(states) else complete[0]['frame']))
    transfers=[e for e in events if e['kind']=='gpu_transfer']
    palette=[e for e in transfers if tuple(e[k]for k in ('x','y','w','h'))==(0,480,256,32)]
    need(all(e['a1']==0x8019C000 and e['ra']==0x80068E6C for e in palette),'Transfer call/source')
    tail=[e for e in transfers if tuple(e[k]for k in ('x','y','w','h'))==(960,368,64,16)]
    need(len(tail)==1 and tail[0]['ra']==0x8008BBA0, 'Tail call')
    perframe=Counter(e['frame']for e in palette if e['frame']in visible)
    first_template=lambda n:next(e['frame']for e in events if e['kind']=='template'and e['a0']==n)
    first_active=lambda n:next(e['frame']for e in states if e['state']['layers'][str(n)]['active'])
    return {'runs':sum(e['kind']=='snapshot_restored' for e in events), 'events':len(events),
            'vsyncs':complete[0]['frame'],'upper_template':first_template(5),'lower_template':first_template(4),
            'upper_active':first_active(1),'lower_active':first_active(0),'close':close,
            'after_close':complete[0]['frame']-close,'visible_vsyncs':len(visible),
            'palette_calls_all':len(palette),'palette_calls_visible':sum(perframe.values()),
            'visible_vsyncs_without_palette_transfer':len(visible-set(perframe)),
            'max_palette_calls_per_visible_vsync':max(perframe.values()),
            'tail_transfer_frame':tail[0]['frame'],'tail_transfer_rectangle':[960,368,64,16],
            'atlas_loader_events':sum(e['kind']=='atlas_loader'for e in events),
            'register_or_ram_edit':False,'replacement_implemented':False}


def audit_raw(root):
    root=Path(root)
    trace=root/'frames/lifetime-check/private/natural-01'
    sources={}
    def read(p):
        p=Path(p); b=p.read_bytes(); sources[p]=sha(b); return b
    t=read(root/'private/inputs/ps1-extracted/boot.exe')
    f=read(root/'private/f-ui-reference/extracted/boot.exe')
    static,map0=audit_static(t,f)
    instructions=audit_instructions(t)
    raw=read(trace/'events.jsonl');need(sha(raw)==EVENT_SHA,'Trace identity')
    ev=[json.loads(x)for x in raw.splitlines()]
    counts=trace_counts(ev)
    run=json.loads(read(trace/'run.json'))
    need(run['returncode']==0 and not run['timed_out'] and run['inputs_unchanged'] and run['snapshot_restore'],'Run status')
    observer=read(root/'frames/lifetime-check/public/observe_lifetime.lua')
    need(sha(observer)==run['observer_sha256'],'Actual observer identity')
    need(not re.search(rb'(?:regs\.(?:pc|GPR[^\n]*?)\s*=|mem:write|ram\s*\[[^\]]+\]\s*=)',observer),'Observer edit API')
    originals={'cue':'private/inputs/disc/srw3.cue','bin':'private/inputs/disc/srw3.bin',
               'bios':'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin',
               'snapshot':'battle-handoff/private/replay/run02/final.snapshot',
               'card1':'battle-handoff/private/replay/run02/new-card1.mcd','card2':'battle-handoff/private/replay/run02/new-card2.mcd'}
    for key,p in originals.items():
        need(hashfile(root/p)==run['input_sha256'][key],'Current protected input hash: '+key)
    initial=read(trace/'initial.ram');finalram=read(trace/'final.ram')
    need(sha(initial)=='b38418a4ac4cb6e467baa52b9ad7489446a55eb435a0a594cc0755a538dfeb7b','Initial RAM identity')
    need(sha(finalram)=='f06854508505cab65a6eadfd2d783ce8fb3f0681b531cdc4042761d6bf75e1bc','Final RAM identity')
    need(u32(initial,0x13BD24)==0x8019C000,'Captured source palette arena')
    atlas=asset(t,0x80037040)
    words=struct.unpack_from('>176H',atlas,4)
    expected_palette=b''.join(struct.pack('<H',0 if i%16==0 else v|0x8000)for i,v in enumerate(words))
    need(initial[0x19D200:0x19D360]==expected_palette,'Initial original palette')
    mapbytes=struct.pack('<320H',*map0)
    face_hashes={0:set(),1:set()};font_checks=0;map_checks=0;extra_checks=0;captures=sorted(trace.glob('capture-*.ui'))
    for p in captures:
        ui=read(p);need(len(ui)==0x2100,'UI size')
        pal=read(p.with_suffix('.palette'));need(len(pal)==0x600,'Palette size')
        need(pal[:352]==expected_palette,'Sampled original palette')
        meta=json.loads(read(p.with_suffix('.json')))
        pix=read(p.with_suffix('.pixels'));need((meta['width'],meta['height'],len(pix))==(320,232,148480),'Image shape')
        need(tuple(u16(ui,0x244+2*i) for i in range(16))==tuple(range(0x7A40,0x7A50)),'CLUT bank table')
        for layer,y in ((0,19),(1,1)):
            base=layer*0xED4
            need(u32(ui,base+0x1130)==(0x801EF740 if layer==0 else 0x801EEE80),'Extra map pointer')
            need(u32(ui,base+0x1138)&4==0,'Extra renderer gate')
            extra_checks+=1
            for off in (0x38C,0x3A0,0x3B4,0x3C8):
                need(ui[base+off+7]==0x65 and u16(ui,base+off+14)==0x7A43,'Font primitive CLUT')
                font_checks+=1
            if u32(ui,base+0x1134)&0x1000000:
                need(ui[base+0x870+y*80:base+0x870+y*80+640]==mapbytes,'Captured original map')
                map_checks+=1
                for db in (0,1):
                    off=base+0x5EC+20*db
                    need(struct.unpack_from('<hh',ui,off+8)==(8,164 if layer==0 else 20),'Portrait XY')
                    need(struct.unpack_from('<HH',ui,off+16)==(40,40),'Portrait size')
                    need(u16(ui,off+14)==(0x7A80 if layer==0 else 0x7AC0),'Portrait CLUT')
                yy=164 if layer==0 else 20
                crop=b''.join(pix[((yy+r)*320+8)*2:((yy+r)*320+48)*2]for r in range(40))
                face_hashes[layer].add(sha(crop))
    final=read(trace/'final.ui')
    need(final==finalram[0x153798:0x153798+0x2100],'Final UI agrees with captured RAM')
    for layer,y in ((0,19),(1,1)):
        base=layer*0xED4
        need(not u32(final,base+0x1134)&0x1000000,'Closed visibility')
        need(final[base+0x870+y*80:base+0x870+y*80+640]==mapbytes,'Retained closed map')
    need(all(hashfile(p)==digest for p,digest in sources.items()),'Audit mutated/read race')
    result={'schema':1,'mode':'independent_private_raw_recalculation', 'static':static,
            'instructions':instructions,'trace':counts,
            'captures':{'count':len(captures),'font_primitive_checks':font_checks,'active_map_matches':map_checks,
                        'extra_pointer_and_clear_gate_checks':extra_checks,
                        'distinct_lower_face_crops':len(face_hashes[0]),'distinct_upper_face_crops':len(face_hashes[1])},
            'integrity':{'protected_current_hashes_match_recorded_before':True,'runner_recorded_inputs_unchanged':True,
                         'observed_lua_matches_recorded_hash':True,'originals_unchanged_during_audit':True,
                         'third_sha256':sha(t),'f_sha256':sha(f),'events_sha256':sha(raw),'observer_sha256':sha(observer)},
            'boundaries':{'safe_tile_or_clut_ownership_proven':False,'bank11_data_only_addition_supported':False,'vram_only_loss':'inference from next normal upload; no injection performed',
                          'portrait_id_from_pointer':False,'cold_boot_observed':False,'tail_payload_captured':False,
                          'all_scenes_covered':False,'replacement_implemented':False}}
    validate_certificate(result)
    return result


def validate_certificate(r):
    s,t=r['static'],r['trace']
    need((s['table_entries'],s['distinct_records'])==(71,70),'Table count')
    need((s['f_tiles'],s['f_same_index_different'],s['f_tiles_shared_with_others'],s['other_entries_intersect_f'])==(23,23,23,70),'Sharing count')
    need(not s['f_references_skip_zero'] and s['f_indices_blank_in_original']==s['f_indices_blank_in_f']==0,'Blank interpretation')
    need((t['runs'],t['vsyncs'],t['close'],t['after_close'])==(1,1922,1802,120),'Trace scope')
    need((t['palette_calls_all'],t['visible_vsyncs'],t['palette_calls_visible'],t['visible_vsyncs_without_palette_transfer'])==(1656,1388,1364,24),'Palette counts')
    need(t['tail_transfer_frame']==1911 and t['max_palette_calls_per_visible_vsync']==1,'Transfer scope')
    need(r['instructions']['adjusted_cell_bit15_routes_to_extra_map'] is True and r['captures']['extra_pointer_and_clear_gate_checks']==40,'Extra map boundary')
    need(r['instructions']['font_clut_bank']==3 and r['instructions']['signed_low_offset']==-17116,'Instruction inference')
    need(r['boundaries']['safe_tile_or_clut_ownership_proven'] is False and r['boundaries']['replacement_implemented'] is False,'Boundary overclaim')


def compare_producer(r, p):
    validate_certificate(r)
    s,t=p['static'],p['runtime']
    need(s['table_region']['entry_count']==r['static']['table_entries'] and s['table_region']['distinct_record_count']==r['static']['distinct_records'],'Producer table mismatch')
    z=s['sharing']
    for a,b in [('f_tile_count','f_tiles'),('other_entries_intersecting_f_tile_set','other_entries_intersect_f')]:
        need(z[a]==r['static'][b], 'Producer sharing mismatch '+a)
    need(z['each_f_tile_has_other_entry'] is True and z['all_f_same_index_tiles_differ'] is True,'Producer sharing Boolean')
    need(sum(row['other_entry_references']>0 for row in s['per_tile'])==r['static']['f_tiles_shared_with_others'],'Producer per-tile sharing')
    per_tile=[[row[k]for k in ('tile_index','other_entry_references','other_distinct_record_references','f_nontransparent_pixels','third_nontransparent_pixels')]for row in sorted(s['per_tile'],key=lambda x:x['tile_index'])]
    need(sha(json.dumps(per_tile).encode())==r['static']['per_tile_numeric_summary_sha256'],'Producer per-tile reference and opacity mismatch')
    need(s['static_addresses']['font_palette_bank']==3 and s['static_addresses']['font_clut']=='0x7a43','Producer font mismatch')
    for a,b in [('palette_transfer_calls','palette_calls_all'),('visible_interval_vsyncs','visible_vsyncs'),('visible_interval_palette_transfers','palette_calls_visible'),('atlas_tail_transfer_frame','tail_transfer_frame')]:
        need(t['lifetime'][a]==r['trace'][b], 'Producer lifetime mismatch '+a)
    need(t['scope']['vsyncs']==r['trace']['vsyncs'] and t['dialogue']['both_closed_frame']==r['trace']['close'],'Producer time mismatch')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--root',type=Path);g.add_argument('--public-only',type=Path,help='Audit JSON certificate; no raw verification')
    p.add_argument('--producer-result',type=Path)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    result=audit_raw(a.root) if a.root else json.loads(a.public_only.read_text())
    validate_certificate(result)
    if a.producer_result:
        compare_producer(result,json.loads(a.producer_result.read_text()))
        if a.root: result['producer_result_sha256']=hashfile(a.producer_result)
    if a.output:
        need(a.root is not None,'Public-only never mints raw audit evidence')
        forbidden=[a.producer_result] if a.producer_result else []
        for src in forbidden: need(a.output.resolve()!=src.resolve(),'Output aliases input')
        with a.output.open('x')as f: json.dump(result,f,indent=2);f.write('\n')
    print('PASS: '+('independent saved-raw recomputation' if a.root else 'public-only consistency; raw not rerun'))

if __name__=='__main__':
    main()
