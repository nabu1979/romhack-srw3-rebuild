# SPDX-License-Identifier: MIT
"""Bounded, static UI-pool repack feasibility. No ROM output or game execution.

Only public-safe counts, addresses and hashes go to the JSON report. Optional
private output contains derived game assets and must not be published.
"""
import argparse
import hashlib
import importlib.util
import json
import struct
from pathlib import Path

DELTA = 0x8000F800
THIRD_ID = (1230848, 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7')
F_ID = (1269760, '8b02aae34321c7f4286d9ad9ca995d7ccddec49e6b4c842b8da56c5655d10d9d')
CODEC_SHA = '629cf33933c1788e8121c9bab4c82e13d256d4c8781b3a85222c6527427d5558'
REVIEW_SHA = '9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e'
POOL_START, POOL_END = 0x8003703C, 0x800506EF
FONT_SLOT, FONT_START, FONT_END = 0x80037FA0, 0x80037FA4, 0x8004DFA4
TABLE_START, TABLE_END = 0x80036EA8, 0x80036FC4


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(data, address, size):
    require(size >= 0 and DELTA <= address <= DELTA + len(data) - size, 'Read bound')
    return data[address - DELTA:address - DELTA + size]


def u32(data, address):
    return struct.unpack('<I', read(data, address, 4))[0]


def align4(value):
    return (value + 3) & ~3


def signed_address_parts(address):
    """LUI high plus signed LW/ADDIU immediate, not ORI concatenation."""
    low = address & 65535
    signed_low = low if low < 32768 else low - 65536
    high = ((address + 32768) >> 16) & 65535
    require(((high << 16) + signed_low) & 0xffffffff == address, 'Signed address')
    return high, low


def pack_pool(original, pool_start, atlas_record, font, records):
    """Contiguous record bytes, exact duplicate records share an address.

    The untouched tail is preserved, not claimed as a general free allocation.
    records is the logical record list, including pre-existing aliases.
    """
    slot = align4(pool_start + len(atlas_record))
    font_start = slot + 4
    prefix = bytearray(atlas_record)
    prefix.extend(bytes(slot - pool_start - len(prefix)))
    prefix.extend(struct.pack('<I', font_start))
    prefix.extend(font)
    unique, targets = {}, []
    for record in records:
        if record not in unique:
            unique[record] = pool_start + len(prefix)
            prefix.extend(record)
        targets.append(unique[record])
    required = len(prefix)
    result = {'required_bytes': required, 'remaining_bytes': len(original)-required,
              'font_slot': slot, 'font_start': font_start,
              'map_start': font_start + len(font),
              'end_exclusive': pool_start + required, 'targets': targets,
              'unique_record_count': len(unique)}
    if required <= len(original):
        result['pool'] = bytes(prefix) + original[required:]
    return result


def load_module(path, digest, name):
    require(sha(path.read_bytes()) == digest, 'Source identity: '+name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def assess(third, f, codec, independent):
    require((len(third), sha(third)) == THIRD_ID, 'Third identity')
    require((len(f), sha(f)) == F_ID, 'F identity')
    require(u32(third, TABLE_START-4) == TABLE_START, 'Map table anchor')
    require(u32(third, TABLE_END) == TABLE_END+4, 'Following table anchor')
    require(u32(third, 0x80037038) == POOL_START, 'Atlas anchor')
    require(u32(third, FONT_SLOT) == FONT_START, 'Font anchor')
    require(read(third, 0x800506EF, 1) == b'\0' and u32(third, 0x800506F0) == 0x800506F4,
            'Independent following structure')
    font = read(third, FONT_START, FONT_END-FONT_START)
    require(len(font) == 0x16000, 'Complete rawfont span')
    entries = [at+u32(third,at) for at in range(TABLE_START,TABLE_END,4)]
    starts = sorted(set(entries))
    require(len(entries)==71 and len(starts)==70 and starts[0]==FONT_END, 'Map cardinality')
    raws, encoded, original_records, detail = {}, {}, {}, []
    for index, start in enumerate(starts):
        require(read(third,start,4)==b'sc01', 'Map header')
        compressed = read(third,start+4,8192)
        raw, consumed = codec.decode(compressed)
        require(independent(compressed)==(raw,consumed), 'Original independent decode')
        next_start = starts[index+1] if index+1<len(starts) else POOL_END
        require(start+4+consumed==next_start, 'Contiguous exact end')
        w,h=raw[10:12]
        require(int.from_bytes(raw[4:8],'big')==20 and 1<=w<=40 and 1<=h<=28
                and len(raw)==align4(16+w*h*2), 'Map shape')
        optimal,_=codec.encode(raw)
        require(independent(optimal)==(raw,len(optimal)), 'Recompressed independent decode')
        raws[start],encoded[start]=raw,b'sc01'+optimal
        original_records[start]=read(third,start,consumed+4)
        detail.append({'indices':[i for i,p in enumerate(entries) if p==start],
                       'original_header':hex(start),'original_stream_bytes':consumed,
                       'recompressed_stream_bytes':len(optimal),'decoded_sha256':sha(raw),
                       'original_record_sha256':sha(original_records[start])})
    require(original_records[entries[16]]==original_records[entries[17]], 'Exact original duplicate')
    require([i for i,p in enumerate(entries) if p==entries[63]]==[63,69], 'Original alias')
    atlas,ac=codec.decode(read(third,POOL_START+4,8192))
    fa,_=codec.decode(read(f,0x80036BB0,8192))
    fm,_=codec.decode(read(f,0x8004D8B8,8192))
    require(independent(read(third,POOL_START+4,8192))==(atlas,ac),'Original atlas independent')
    require((ac,len(atlas),len(fa),len(fm))==(3932,17252,17060,656),'Atlas sizes')
    require(read(third,POOL_START,4)==b'bk01' and read(third,POOL_START+4+ac,4)==bytes(4),'Atlas boundary')
    n,aux=struct.unpack_from('>HH',atlas);fn,faux=struct.unpack_from('>HH',fa)
    require((n,aux,fn,faux)==(176,512,80,512),'Atlas layout')
    pixel_offset=4+n*2+aux; f_pixel_offset=4+fn*2+faux
    old_pixels=atlas[pixel_offset:]; f_pixels=fa[f_pixel_offset:]
    f_cells=struct.unpack_from('>320H',fm,16)
    require(all(v>>12==0 for v in f_cells),'F source bank')
    ids=sorted({v&4095 for v in f_cells}); slots=list(range(259,282))
    require(len(ids)==len(slots)==23,'23 source tiles')
    remap=dict(zip(ids,slots)); new_atlas=bytearray(atlas)
    require(all(not any(old_pixels[s*32:(s+1)*32]) for s in slots),'Original zero slots')
    for old,new in remap.items():
        new_atlas[pixel_offset+new*32:pixel_offset+(new+1)*32]=f_pixels[old*32:(old+1)*32]
    new_atlas[4+7*32:4+8*32]=fa[4:36]
    new_atlas=bytes(new_atlas)
    for tile in range(512):
        if tile not in slots:
            require(new_atlas[pixel_offset+tile*32:pixel_offset+(tile+1)*32]
                    ==old_pixels[tile*32:(tile+1)*32],'Existing tile changed')
    require(new_atlas[:4+7*32]==atlas[:4+7*32]
            and new_atlas[4+8*32:pixel_offset]==atlas[4+8*32:pixel_offset], 'Header/other palette/aux changed')
    new_map=fm[:16]+struct.pack('>320H',*((7<<12)|remap[v&4095] for v in f_cells))
    atlas_enc,_=codec.encode(new_atlas); map_enc,_=codec.encode(new_map)
    require((len(atlas_enc),len(map_enc))==(4354,87),'Fixed candidate sizes')
    require(independent(atlas_enc)==(new_atlas,len(atlas_enc)),'Candidate atlas independent')
    require(independent(map_enc)==(new_map,len(map_enc)),'Candidate map independent')
    records=[encoded[p] for p in entries]; records[0]=b'sc01'+map_enc
    original_pool=read(third,POOL_START,POOL_END-POOL_START)
    plan=pack_pool(original_pool,POOL_START,b'bk01'+atlas_enc,font,records)
    retained=pack_pool(original_pool,POOL_START,b'bk01'+atlas_enc,font,records+[encoded[entries[0]]])
    require(plan['remaining_bytes']==67 and retained['remaining_bytes']==-111,'Capacity totals')
    pool=plan['pool']
    require(len(pool)==len(original_pool),'Outer pool size changed')
    require(pool[plan['required_bytes']:]==original_pool[plan['required_bytes']:],'Tail changed')
    require(pool[plan['font_start']-POOL_START:plan['map_start']-POOL_START]==font,'Rawfont changed')
    for i,(old,new) in enumerate(zip(entries,plan['targets'])):
        raw,consumed=independent(pool[new-POOL_START+4:])
        require(raw==(new_map if i==0 else raws[old]),'Candidate decoded logical map changed')
        require(consumed==len(records[i])-4,'Candidate stream consumed mismatch')
    pointer_rows=[]
    for index,(old,new) in enumerate(zip(entries,plan['targets'])):
        at=TABLE_START+index*4
        pointer_rows.append({'index':index,'entry':hex(at),'old_target':hex(old),'new_target':hex(new),
                             'expected_old_word':hex(old-at),'new_word':hex(new-at)})
    instruction_patches=[]
    new_high,new_low=signed_address_parts(plan['font_slot'])
    for high_at,low_at in [(0x80086F94,0x80086F98),(0x800A5E20,0x800A5E24)]:
        hi,lo=u32(third,high_at),u32(third,low_at)
        require(hi==0x3C038003 and lo==0x8C637FA0,'Font LUI/LW identity')
        for at,old,new in [(high_at,hi,(hi&0xffff0000)|new_high),(low_at,lo,(lo&0xffff0000)|new_low)]:
            instruction_patches.append({'address':hex(at),'expected_old_word':hex(old),'new_word':hex(new)})
    maps_original=sum(len(r) for r in original_records.values())
    maps_optimal=sum(len(r) for r in encoded.values())
    dedup_saving=maps_optimal-sum(len(r) for r in set(encoded.values()))
    public={'scope':'Static fixed original outer UI pool; conditional resource0/bank7 candidate only; no ROM or execution',
        'input_sha256':[sha(third),sha(f)],'codec_sha256':CODEC_SHA,'independent_decoder_sha256':REVIEW_SHA,
        'original':{'pool_start':hex(POOL_START),'pool_end_exclusive':hex(POOL_END),'pool_bytes':len(original_pool),
          'pool_sha256':sha(original_pool),'font_slot':hex(FONT_SLOT),'font_start':hex(FONT_START),
          'font_end_exclusive':hex(FONT_END),'font_bytes':len(font),'font_sha256':sha(font),
          'map_entries':len(entries),'unique_records':len(starts),'map_region_bytes':maps_original,
          'all_70_records_contiguous':True,'following_padding_bytes_not_used':1,
          'following_structure_word':'0x800506f0','following_structure_target':'0x800506f4'},
        'capacity':{'same_decoded_all_maps_recompression_saved_bytes':maps_original-maps_optimal,
          'exact_original_duplicate_indices':[16,17],'dedup_recompressed_record_saved_bytes':dedup_saving,
          'existing_alias_indices':[63,69],'resource0_replacement_saved_bytes':87,
          'map_region_saved_total_bytes':487,'atlas_growth_including_alignment_bytes':420,
          'atlas_stream_bytes':4354,'atlas_padding_bytes':2,'remaining_known_pool_bytes':67,
          'original_resource0_additional_record_bytes':178,'retain_original_resource0_extra_shortfall_bytes':111,
          'replace_resource0_fits':True,'retain_original_resource0_and_f_variant_fits':False},
        'candidate':{'font_slot':hex(plan['font_slot']),'font_start':hex(plan['font_start']),
          'font_address_delta':plan['font_start']-FONT_START,'map_start':hex(plan['map_start']),
          'map_end_exclusive':hex(plan['end_exclusive']),'unique_map_records':plan['unique_record_count'],
          'pool_bytes':len(pool),'pool_sha256':sha(pool),'font_sha256':sha(font),
          'atlas_decoded_sha256':sha(new_atlas),'atlas_compressed_sha256':sha(atlas_enc),
          'resource0_decoded_sha256':sha(new_map),'resource0_compressed_sha256':sha(map_enc),
          'all_70_nonzero_index_logical_maps_decode_identically':True,
          'all_original_nonzero_tiles_preserved':True,'other_489_tiles_preserved':True,
          'unchanged_rawfont_bytes':len(font),'other_palette_and_aux_preserved':True,
          'original_palette_bank7_modified':True,'original_resource0_retained_in_pool':False,
          'all_streams_independently_decoded':True,'unused_tail_bytes_preserved_in_place':67},
        'required_updates':{'atlas_absolute_pointer_changed':False,'font_slot_moved':True,
          'font_slot_value':hex(plan['font_start']),'font_lui_lw_instruction_patches':instruction_patches,
          'map_table_entries_retargeted':sum(a!=b for a,b in zip(entries,plan['targets'])),
          'map_table_encoding':'target - entry_address; table and its absolute anchor remain fixed',
          'signed_address_high_changes_from':'0x8003','signed_address_high_changes_to':hex(new_high),
          'signed_address_low_changes_from':'0x7fa0','signed_address_low_changes_to':hex(new_low)},
        'limits':['A data-only asset-pool candidate is not an executable patch or deployment.',
          'Resource0 is replaced; retaining both old and F resource0 in this pool is 111 bytes too large.',
          'Bank7 is changed. Consumer/lifetime isolation and conditional dispatch are not implemented or proven.',
          'Zero tiles and absent static references do not prove spare ownership.',
          'Deduplication changes pointer identity of resource17; unknown address-sensitive consumers are not excluded.',
          'Address consumers and bounded execution comparison remain required before native adoption.',
          'No new RAM/VRAM/CD/ISO region, rawfont compression, original input modification, game run, or external write.']}
    private={'old_map_records':detail,'self_relative_pointer_updates':pointer_rows,
             'font_instruction_updates':instruction_patches,'font_pointer_storage_old':hex(FONT_SLOT),
             'font_pointer_storage_new':hex(plan['font_slot']),'font_pointer_value_new':hex(plan['font_start'])}
    return public,private,pool


def write_fresh(path, data):
    with path.open('xb') as stream:
        stream.write(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('third_exe',type=Path); parser.add_argument('f_exe',type=Path)
    parser.add_argument('--codec-source',type=Path,required=True)
    parser.add_argument('--independent-review',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--private-artifacts',type=Path)
    args=parser.parse_args()
    sources=[args.third_exe,args.f_exe,args.codec_source,args.independent_review,Path(__file__)]
    require(not args.output.exists(),'Output must be fresh')
    require(args.output.resolve() not in [p.resolve() for p in sources],'Output aliases input')
    if args.private_artifacts:
        require(not args.private_artifacts.exists(),'Private directory must be fresh')
    snapshots=[p.read_bytes() for p in sources]
    codec=load_module(args.codec_source,CODEC_SHA,'bounded_codec')
    review=load_module(args.independent_review,REVIEW_SHA,'independent_review')
    public,private,pool=assess(snapshots[0],snapshots[1],codec,review.decode_lz)
    require([p.read_bytes() for p in sources]==snapshots,'Input/source changed')
    write_fresh(args.output,(json.dumps(public,indent=2,ensure_ascii=False)+'\n').encode())
    if args.private_artifacts:
        args.private_artifacts.mkdir()
        write_fresh(args.private_artifacts/'asset_pool_candidate.bin',pool)
        write_fresh(args.private_artifacts/'relocation_plan.json',(json.dumps(private,indent=2)+'\n').encode())
    print('PASS: resource0 replacement candidate fits by 67 bytes; dual resource0 exceeds by 111; no ROM generated')


if __name__=='__main__':
    main()
