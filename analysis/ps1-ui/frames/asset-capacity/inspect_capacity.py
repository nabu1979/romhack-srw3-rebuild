# SPDX-License-Identifier: MIT
"""Static two-asset capacity measurement. Emits only counts, addresses and hashes.

Optional private artifacts contain copyrighted derived data: keep them private.
No ROM is patched and no game/emulator is started. New files only, never replace.
"""
import argparse
import hashlib
import importlib.util
import json
import struct
from pathlib import Path
from codec import decode, encode, require

DELTA = 0x8000F800
IDENTITIES = [(1230848,'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'),
              (1269760,'8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d')]
REVIEW_SHA = '9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def u32(data,address):
    require(DELTA <= address <= DELTA+len(data)-4, 'word address bound')
    return struct.unpack_from('<I',data,address-DELTA)[0]

def read(data,address,size):
    require(size>=0 and DELTA<=address<=DELTA+len(data)-size, 'read bound')
    return data[address-DELTA:address-DELTA+size]

def load_decoder(path):
    require(sha(path.read_bytes()) == REVIEW_SHA, 'Independent reviewer identity')
    spec = importlib.util.spec_from_file_location('independent_review',path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module.decode_lz

CAPTURE_IDENTITIES = {'initial.ui': 'd6c226fc6e01e52e837fa24e2bb6d6bfcbe546874ba6a76f068438e6f9a17263', 'capture-0005-f000480.ui': '4bacc0eee5f4c5d31619092c4a95ac064bcd2013144225743ea2a8819ae18792', 'capture-0019-f001680.ui': '744946cd5806173270e8c2b457fb462c49b5a7b5019f99034fc3402c12dd761c', 'final.ui': '77aa85114d705caf7838ac9f96adfab181d1c7f187ef90a22018b92179708a56'}

def inspect(third, f, independent, captures):
    for data,(size,digest) in zip((third,f),IDENTITIES):
        require((len(data),sha(data))==(size,digest), 'Input identity mismatch')
    require(set(captures)==set(CAPTURE_IDENTITIES),'Capture set')
    capture_rows=[]
    for name,digest in CAPTURE_IDENTITIES.items():
        data=captures[name]
        require(len(data)==8448 and sha(data)==digest,'Existing capture identity')
        states=[struct.unpack_from('<III',data,offset+0x1130) for offset in (0,3796)]
        require(all((state[2]&4)==0 for state in states),'Extra map gate changed')
        capture_rows.append({'label':name,'sha256':digest,
            'extra_map_pointers':[hex(state[0]) for state in states],
            'raw_cell_adjustments':[state[1]&65535 for state in states],
            'extra_map_gate_bits':[(state[2]>>2)&1 for state in states]})
    atlas_start, map_start = 0x80037040,0x8004DFA8
    atlas,ac = decode(read(third,atlas_start,8192))
    original_map,mc = decode(read(third,map_start,8192))
    fa,_ = decode(read(f,0x80036BB0,8192)); fm,_ = decode(read(f,0x8004D8B8,8192))
    require(independent(read(third,atlas_start,8192))==(atlas,ac), 'Original atlas independent decode')
    require(independent(read(third,map_start,8192))==(original_map,mc), 'Original map independent decode')
    n,aux = struct.unpack_from('>HH',atlas); fn,faux = struct.unpack_from('>HH',fa)
    require((n,aux,fn,faux,len(atlas),len(fm))==(176,512,80,512,17252,656),'Asset layout')
    require(read(third,atlas_start-4,4)==b'bk01' and read(third,map_start-4,4)==b'sc01','Record headers')
    require(u32(third,0x80037038)==atlas_start-4 and u32(third,0x80037FA0)==0x80037FA4,'Atlas neighbors')
    table=0x80036EA8
    require(table+u32(third,table)==map_start-4,'Resource0 pointer')
    require(table+4+u32(third,table+4)==map_start+mc,'Next map boundary')
    require(read(third,map_start+mc,4)==b'sc01','Next map header')
    require(atlas_start+ac==0x80037F9C and read(third,0x80037F9C,4)==bytes(4),'Atlas padding')
    tp = atlas[4+n*2+aux:]; fp = fa[4+fn*2+faux:]
    require(len(tp)==len(fp)==16384,'Pixel length')
    cells = struct.unpack_from('>320H',fm,16)
    require(all(v>>12==0 for v in cells),'F palette bank')
    ids=sorted({v&4095 for v in cells}); slots=list(range(259,282))
    require(len(ids)==len(slots)==23,'Tile count')
    remap=dict(zip(ids,slots)); pixels=bytearray(tp)
    require(all(not any(tp[s*32:(s+1)*32]) for s in slots),'Candidate slots not zero')
    for old,new in remap.items():
        pixels[new*32:(new+1)*32]=fp[old*32:(old+1)*32]
    require(all(pixels[i*32:(i+1)*32]==tp[i*32:(i+1)*32] for i in range(512) if i not in slots),'Old pixels changed outside slots')
    candidate = struct.pack('>HH',n+16,aux)+atlas[4:4+n*2]+fa[4:36]+atlas[4+n*2:4+n*2+aux]+pixels
    duplicate_variant=bytearray(atlas[:4+n*2+aux]+pixels)
    duplicate_variant[4+7*32:4+8*32]=fa[4:36]
    raws = {'original_atlas':atlas,'original_map':original_map,
            'append_bank11_atlas':candidate,'replace_bank7_atlas':bytes(duplicate_variant)}
    for bank in (11,7,5):
        raws['remap_bank%d_map'%bank]=fm[:16]+struct.pack('>320H',*((bank<<12)|remap[v&4095] for v in cells))
    artifacts={}; rows={}
    for name,raw in raws.items():
        compressed,counts=encode(raw)
        require(independent(compressed)==(raw,len(compressed)),'Independent roundtrip '+name)
        budget=3936 if name.endswith('atlas') else 174
        rows[name]={'decoded_bytes':len(raw),'decoded_sha256':sha(raw),'optimal_compressed_bytes':len(compressed),
                    'compressed_sha256':sha(compressed),'next_boundary_span_budget_bytes':budget,
                    'fits_boundary_span':len(compressed)<=budget,'remaining_or_excess_bytes':budget-len(compressed),
                    'independent_roundtrip':True,'tokens':counts}
        artifacts[name+'.decoded']=raw; artifacts[name+'.compressed']=compressed
    # Limited table census, not whole-program ownership proof.
    maps=[]
    for at in range(table,0x80036FC4,4):
        address=at+u32(third,at)+4; raw,_=decode(read(third,address,8192))
        w,h=raw[10:12]; start=int.from_bytes(raw[4:8],'big')-4
        require(start==16 and 1<=w<=40 and 1<=h<=28 and len(raw)==(16+w*h*2+3)//4*4,'Map shape')
        maps.append(struct.unpack_from('>'+str(w*h)+'H',raw,16))
    union={v&4095 for m in maps for v in m}
    require(not (set(slots)&union),'Candidate referenced in map census')
    require(u32(third,0x80034044)==0x80034048,'Template anchor')
    addresses=[at+u32(third,at) for at in range(0x80034048,0x800341F4,4)]
    require(min(addresses)==0x800341F4 and all(0x800341F4<=v<0x80036EA4 for v in addresses),'Template region')
    starts=sorted(set(addresses)); hits=[]; dynamic=[]
    for i,start in enumerate(addresses):
        end=min([v for v in starts if v>start]+[0x80036EA4]); raw=read(third,start,end-start)
        for j in range(len(raw)-3):
            if raw[j:j+2]==b'\xf5\x00':
                hits.append({'template_index':i,'address':hex(start+j),'origin_tiles':list(raw[j+2:j+4])})
            if raw[j:j+2]==b'\xf5\xff':
                dynamic.append({'template_index':i,'address':hex(start+j)})
    require([v['template_index'] for v in hits]==[4,5],'Unexpected literal resource0 pattern')
    gates={0x8006A360:0x92220000,0x8006A364:0x92300001,0x8006A374:0x02002821,
           0x8006A394:0x00108040,0x8006A3A8:0x24841200,0x8006A3F4:0x24020070,
           0x80078870:0x00C5102B,0x80078884:0x00A6001B,0x800788C4:0x0067102B,
           0x80070844:0x30A28000,0x80070850:0x8CC21130,0x8007086C:0xA4450870,
           0x800713B4:0x8E021138,0x800713C4:0x10400043,0x800715B4:0x00021302,
           0x800715C4:0x94420244,0x8006A43C:0xA8641403,0x8006A440:0xB8641400}
    for address,value in gates.items():
        require(u32(third,address)==value,'Instruction gate '+hex(address))
    spans=[(0x80054538,0x80054830),(0x8006A324,0x8006A4B8),(0x8007884C,0x800788D8),
           (0x800707F8,0x80070884),(0x800713B4,0x800713E0),(0x8007155C,0x800715D4),
           (0x80034048,0x800341F4),(0x80036EA8,0x80036FC4),(0x800788D8,0x80078B68)]
    palette=atlas[4:4+n*2]
    result={'scope':'Static fixed-layout two-asset capacity; no execution and no free ownership proof',
       'input_sha256':[sha(third),sha(f)],'independent_decoder_source_sha256':REVIEW_SHA,
       'original_boundaries':{
         'atlas':{'header_start':hex(atlas_start-4),'compressed_start':hex(atlas_start),
                  'compressed_consumed':ac,'stream_end_exclusive':hex(atlas_start+ac),'following_zero_padding':4,
                  'next_structural_word':hex(0x80037FA0),'next_font_data':hex(0x80037FA4),
                  'strict_consumed_budget':3932,'including_observed_pad_budget':3936,
                  'allocation_size_metadata_found':False},
         'map':{'header_start':hex(map_start-4),'compressed_start':hex(map_start),'compressed_consumed':mc,
                'next_resource_header':hex(map_start+mc),'padding':0,'compressed_budget':174}},
       'fixed_candidate':{'f_tile_count':23,'selected_zero_slot_range_inclusive':[259,281],
             'pixel_bytes_changed_slots':736,'palette_words_original':176,'palette_words_appended':16,
             'old_nonzero_tile_bytes_preserved':True,'old_palette_bank_count_preserved':11,
             'all_other_489_tile_bytes_preserved':True,'all_original_atlas_bytes_preserved':False,
             'slots_absent_from_71_static_maps':True,'slots_free_ownership_proven':False,
             'loader_tile_range_inclusive':[0,447]},
       'measurements':rows,
       'existing_capture_recheck':capture_rows,
       'scratch_geometry':{'temporary_base':'0x801d0000',
         'original_pixel_base':'0x801d0364','expanded_pixel_base':'0x801d0384',
         'converter_read_and_copyback_bytes':32768,'original_copyback_end_exclusive':'0x801d8364',
         'expanded_copyback_end_exclusive':'0x801d8384','extra_tail_owner_proven':False},
       'palette_contract':{'base_pointer_storage':'0x8013bd24','initial_base':hex(u32(third,0x8013BD24)),
         'source_word_count_bits':16,'transform_loop_bound':'header word count','transparent_loop_bound':'word count // 16',
         'copy_length_original':352,'copy_length_with_bank11':384,'physical_row':489,
         'original_destination_arena_offsets_inclusive':[0x1200,0x135F],
         'expanded_destination_arena_offsets_inclusive':[0x1200,0x137F],
         'row_489_byte_end_exclusive':0x1400,'next_known_palette_write_arena_offset':0x1400,
         'common_upload_arena_bytes':16384,'fade_copy_back_arena_bytes':8192,
         'clut_handle_count':16,'normal_map_safe_raw_banks_at_zero_adjustment':[0,7],
         'bank11_sets_extra_map_bit15':True,'existing_extra_map_gate_observed_enabled':False,
         'bank7_original_equals_banks':[i for i in range(11) if palette[7*32:8*32]==palette[i*32:(i+1)*32]],
         'replacement_bank7_preserves_old_11_banks':False},
       'bounded_consumers':{'template_table_start':'0x80034048','table_end_before_first_target':'0x800341f4',
         'entries':len(addresses),'literal_f5_resource0_byte_patterns':hits,
         'dynamic_f5_ff_byte_pattern_count':len(dynamic),'pattern_scan_is_not_full_opcode_decode':True,
         'other_resource0_consumer_proven':False,'global_resource0_exclusivity_proven':False,
         'raw_map_bank_union':sorted({v>>12 for m in maps for v in m}),
         'non_map_font_logical_bank':3,'known_direct_sprite_tile':223},
       'source_spans':[{'start':hex(a),'end_exclusive':hex(b),'sha256':sha(read(third,a,b-a))} for a,b in spans],
       'conclusions':{'fixed_candidate_atlas_in_place':False,'fixed_candidate_map_in_place':True,
          'append_bank11_raw_map_preserves_normal_path':False,
          'global_all_layout_compression_impossibility_proven':False},
       'limits':['Byte-optimal result applies to this exact decoded layout, not every possible tile placement/order.',
         'Zero slots and absent static references do not establish exclusive lifetime ownership.',
         'Bank11 raw cells route to the extra map; observed extra-map gate is off.',
         'Physical bank11 plus a logical 0..7 CLUT-handle remap would need a separate targeted change.',
         'Replacing duplicate bank7 changes original palette data and remains an unapproved alternative.',
         'Palette growth shifts the fixed 32KiB conversion footprint by 32 bytes; new tail ownership is unproven.',
         'No all-scene opcode census, runtime patch, emulator run, hardware validation or integrated test.']}
    return result,artifacts

def fresh_json(path,result,inputs):
    for source in inputs:
        require(path.resolve()!=source.resolve() and not(path.exists() and path.samefile(source)),'Output aliases input')
    with path.open('x',encoding='utf-8') as out:
        json.dump(result,out,indent=2,ensure_ascii=False); out.write('\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('third_exe',type=Path);p.add_argument('f_exe',type=Path)
    p.add_argument('--independent-review',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--private-artifacts',type=Path)
    p.add_argument('--existing-trace',required=True,type=Path)
    a=p.parse_args(); paths=[a.third_exe,a.f_exe,a.independent_review]
    if a.private_artifacts:
        require(not a.private_artifacts.exists(),'Private artifact directory must be fresh')
    trace_paths=[a.existing_trace/name for name in CAPTURE_IDENTITIES]
    paths.extend(trace_paths)
    data=[x.read_bytes() for x in paths]
    captures={name:path.read_bytes() for name,path in zip(CAPTURE_IDENTITIES,trace_paths)}
    result,artifacts=inspect(data[0],data[1],load_decoder(a.independent_review),captures)
    require(all(x.read_bytes()==v for x,v in zip(paths,data)),'Inputs changed')
    fresh_json(a.output,result,paths+[Path(__file__),Path(__file__).with_name('codec.py')])
    if a.private_artifacts:
        a.private_artifacts.mkdir()
        for name,contents in artifacts.items():
            with (a.private_artifacts/name).open('xb') as out:out.write(contents)
    print('PASS: exact-output optimal sizes and independent roundtrips; originals unchanged')

if __name__=='__main__':main()
