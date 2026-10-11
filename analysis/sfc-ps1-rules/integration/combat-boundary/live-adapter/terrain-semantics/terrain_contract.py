"""Read-only, bounded semantic terrain evidence. No execution or proprietary assets."""
from pathlib import Path
import argparse, hashlib, json, struct
PS1_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SFC_SHA='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
PS1_SPANS={
 'joint_selector':(0x8007bc0c,0x8007be38),
 'weapon_selector':(0x8007b794,0x8007b938),
 'tile_damage_selector':(0x8007b730,0x8007b794),
 'tile_hit_selector':(0x8007b1d4,0x8007b24c),
 'status_rank_print_order':(0x80099404,0x80099434),
 'status_space_rank_consumer':(0x800727d0,0x8007281c),
 'status_template_resolver':(0x80071720,0x8007178c),
 'glyph_prefix_consumer':(0x800717a8,0x800717e8),
 'font_consumer':(0x8006f7b0,0x8006f7cc),
 'status_template':(0x80035241,0x8003535a),
 'tile_cursor_consumer':(0x8009aac0,0x8009aaf4),
 'tile_name_queue':(0x8009ad10,0x8009ad48),
 'tile_dictionary_dispatch':(0x80070f44,0x80070f64),
 'tile24_name':(0x8001b643,0x8001b64c),
}
SFC_SPANS={
 'joint_decode':(0x16dc,0x1746),
 'joint_coefficients':(0x1b98,0x1ba7),
 'weapon_coefficients':(0x1cc9,0x1cd1),
 'combat_slot_and_tile_selector':(0x1cd1,0x1d1e),
 'combined_status_rank_order':(0xc98c,0xc9c2),
 'unit_status_rank_order':(0xcae4,0xcb06),
 'status_terrain_template':(0x1ce47,0x1ce6c),
 'font_initializer':(0x658,0x67c),
 'wide_glyph_consumer_4bpp':(0x4bc6,0x4bf3),
 'glyph_prefix_consumer':(0x4828,0x4843),
 'tile_popup_producer':(0xc63d,0xc67b),
 'tile_popup_name_template':(0x1c63b,0x1c641),
 'nested_dictionary_resolver':(0x4ecf,0x4f29),
 'tile_dictionary_category_pointer':(0x52bc,0x52bf),
 'space_name':(0x373b5,0x373ba),
 'first_scenario_tileset_selector':(0xb87b,0xb8b3),
 'first_scenario_metadata':(0x30000,0x30007),
 'class_lookup_producer':(0xb92a,0xb97b),
 'tileset2_class_rle_pointer':(0x2fab2,0x2fab4),
 'tileset2_class_rle':(0x2fb1c,0x2fb3e),
 'class20_replacement':(0xbd85,0xbdb8),
}

def require(ok,message):
    if not ok: raise ValueError(message)

def digest(b): return hashlib.sha256(b).hexdigest()
def u16(b,o): return struct.unpack_from('<H',b,o)[0]
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def ps1off(a): return a-0x80010000+0x800

def natural_space_slot(*, global_mode_byte, movement_state, tile_id):
    """Only the fully investigated natural branch. Do not generalize grade numbers."""
    if type(global_mode_byte) is not int or not 0<=global_mode_byte<=255:
        raise ValueError('Expected a byte')
    if type(movement_state)is not int or type(tile_id)is not int or (global_mode_byte&15)!=9 or movement_state!=1 or tile_id!=24:
        raise ValueError('Unestablished terrain semantic branch')
    return {'semantic':'space','ps1_slot':3,'sfc_slot':1,
            'ps1_tile_label':'宇宙空間','sfc_tile_label':'宇宙',
            'sfc_exact_tile_class':None,
            'sfc_scope':{'scenario_index':0,'tileset_selector':2,'raw_class_domain':'0..63 via original producer; relevant stream max49'},
            'sfc_same_label_class_candidates':[24,36,37,38],
            'sfc_candidate_tile_damage_percent':100,
            'sfc_candidate_tile_hit_percent':100,
            'tile_damage_percent':100,'tile_hit_percent':100,
            'coefficient_basis':'Source-derived agreement of all same-label SFC space candidates; not neutral injection',
            'scope':'Bounded semantic coefficient consensus proven; exact class remains nonunique.'}

def sfc_space_factors(*, robot_ranks, pilot_ranks, weapon_ranks):
    """Already identified SFC records only; never feed PS1 rank arrays here."""
    for ranks in (robot_ranks,pilot_ranks,weapon_ranks):
        if len(ranks)!=5 or any(type(v)is not int or not 0<=v<=7 for v in ranks):
            raise ValueError('Five SFC three-bit ranks required')
    return {'joint_percent':30+5*(robot_ranks[1]+pilot_ranks[1]),
            'weapon_percent':[0,40,50,60,70,80,90,100][weapon_ranks[1]],
            'slot':1}

def evidence(ps1_path,sfc_path):
    p=Path(ps1_path).read_bytes();s=Path(sfc_path).read_bytes()
    if digest(p)!=PS1_SHA or digest(s)!=SFC_SHA: raise ValueError('Unestablished source revision')
    ph=lambda a,n:p[ps1off(a):ps1off(a)+n]
    pr=lambda root,i:root+4*i+int.from_bytes(ph(root+4*i,4),'little')
    require(int.from_bytes(ph(0x80034044,4),'little')==0x80034048, "Original source assertion failed: int.from_bytes(ph(0x80034044,4),'little')==0x80034048")
    require(pr(0x80034048,1)==0x80035241, 'Original source assertion failed: pr(0x80034048,1)==0x80035241')
    require(int.from_bytes(ph(0x8001b384,4),'little')==0x8001b388, "Original source assertion failed: int.from_bytes(ph(0x8001b384,4),'little')==0x8001b388")
    require(pr(0x8001b388,24)==0x8001b643, 'Original source assertion failed: pr(0x8001b388,24)==0x8001b643')
    require(int.from_bytes(ph(0x800105c4+19*4,4),'little')==0x80070f44, "Original source assertion failed: int.from_bytes(ph(0x800105c4+19*4,4),'little')==0x80070f44")
    require(int.from_bytes(s[0x52bc:0x52bf],'little')==0x06f2de, "Original source assertion failed: int.from_bytes(s[0x52bc:0x52bf],'little')==0x06f2de")
    require((u16(s,0x372de)-0xf2de)//2==64, 'Original source assertion failed: (u16(s,0x372de)-0xf2de)//2==64')
    target_tileset=s[0x30002]&15
    require(target_tileset==2,'Unexpected first-scenario tileset')
    stream=0x28000+(u16(s,0x2faae+2*target_tileset)&0x7fff)
    require(stream==0x2fb1c,'Unexpected first-scenario class stream')
    cursor=stream
    raw_classes=[]
    while len(raw_classes)<256:
        require(cursor+2<=len(s),'Truncated class stream')
        count,value=s[cursor:cursor+2]
        cursor+=2
        raw_classes.extend([value]*min(count or 256,256-len(raw_classes)))
    require(cursor==0x2fb3e,'Unexpected class stream boundary')
    require(max(raw_classes)<64,'High-bit raw class breaks dictionary/combat correspondence')
    replacements=list(s[0xbdb0:0xbdb8])
    require(all(value<64 for value in replacements),'Class20 replacement introduces high bits')
    class_domain={'scope':'Original first scenario0, tileset2 class producer and class20 replacement',
                  'tileset_selector':target_tileset,'rle_start_file':hex(stream),'rle_end_exclusive_file':hex(cursor),
                  'rle_sha256':digest(s[stream:cursor]),'expanded_count':len(raw_classes),
                  'expanded_sha256':digest(bytes(raw_classes)),'minimum_raw_class':min(raw_classes),
                  'maximum_raw_class':max(raw_classes),'high_bit_values_count':sum(value>=64 for value in raw_classes),
                  'class20_replacement_values':replacements,
                  'limit':'Not a proof for arbitrary corrupted state or other tilesets; no tile matrix is extracted.'}
    candidates=[i for i in range(64) if u16(s,0x372de+2*i)==0xf3b5]
    require(candidates==[24,36,37,38], 'Original source assertion failed: candidates==[24,36,37,38]')
    require(all(i in raw_classes for i in candidates),'Space candidate absent from target tileset')
    pairs={str(i):{'hit_percent':s[0x1e1b+2*i],'damage_percent':s[0x1e1c+2*i],
                   'pair_cpu':hex(0x009e1b+2*i),'name_pointer_cpu':hex(0x06f2de+2*i)} for i in candidates}
    require(all(x['hit_percent']==x['damage_percent']==100 for x in pairs.values()), "Original source assertion failed: all(x['hit_percent']==x['damage_percent']==100 for x in pairs.values())")
    pglyphs={0x1b6:'空',0x1f1:'陸',0x14f:'海',0x50d:'宇',0x50e:'宙',0x260:'間'}
    sglyphs={0x1b6:'空',0x1f1:'陸',0x14f:'海',0x16c:'宇',0x16d:'宙'}
    native=[]
    for robot,pilot,weapon,slot,stage in [(211,170,784,2,0),(224,322,825,1,3)]:
        rr=pr(int.from_bytes(ph(0x80021458,4),'little'),robot)
        pp=pr(int.from_bytes(ph(0x80027e6c,4),'little'),pilot)
        ww=pr(int.from_bytes(ph(0x8002bd58,4),'little'),weapon)
        r=ph(rr+0x1a,1)[0]&7;q=ph(pp+9,1)[0]&7;w=ph(ww+0xb,1)[0]&3
        require((r,q,w)==(4,4,3), 'Original source assertion failed: (r,q,w)==(4,4,3)')
        native.append({'robot_id':robot,'pilot_id':pilot,'weapon_id':weapon,'weapon_slot':slot,'weapon_stage':stage,
                       'robot_rank_source_cpu':hex(rr+0x1a),'robot_rank_mask':7,'pilot_rank_source_cpu':hex(pp+9),
                       'pilot_rank_mask':7,'weapon_rank_source_cpu':hex(ww+0xb),'weapon_rank_mask':3,
                       'robot_rank':r,'pilot_rank':q,'weapon_rank':w,'joint_percent':120,'weapon_percent':100})
    return {'source_sha256':{'ps1':digest(p),'sfc':digest(s)},
      'method':'Static original consumers plus private original-font glyph inspection; no new game execution.',
      'slot_mapping':{'ps1_display_order':[2,0,1,3],'sfc_display_order':[0,2,3,1],
                      'labels':['空','陸','海','宇/宇宙'],'space':{'ps1_slot':3,'sfc_slot':1}},
      'coefficient_consensus_contract':natural_space_slot(global_mode_byte=0x29,movement_state=1,tile_id=24),
      'native_actors':native,'sfc_same_label_space_pairs':pairs,'sfc_raw_class_domain':class_domain,
      'tile_identity_limit':'Exact SFC space class is nonunique. Same-label candidate bonus consensus is100/100; target coefficients are supplied only as a semantic candidate consensus, not an exact class identification.',
      'ps1_spans':{k:{'start_cpu':hex(a),'end_exclusive_cpu':hex(z),'sha256':digest(ph(a,z-a))}for k,(a,z)in PS1_SPANS.items()},
      'sfc_spans':{k:{'start_file':hex(a),'end_exclusive_file':hex(z),'sha256':digest(s[a:z])}for k,(a,z)in SFC_SPANS.items()},
      'ps1_glyphs':[{'code':hex(c),'reading':name,'start_cpu':hex(0x80037fa4+32*c),'bytes':32,'sha256':digest(ph(0x80037fa4+32*c,32))} for c,name in pglyphs.items()],
      'sfc_glyphs':[{'code':hex(c),'reading':name,'start_file':hex(0x80856+32*c-0x1000),'bytes':32,'sha256':digest(s[0x80856+32*c-0x1000:0x80856+32*c-0x1000+32])}for c,name in sglyphs.items()],
      'remaining_unknowns':['Exact SFC class among the four same-label variants','All non-mode9/state1/tile24 mappings and other SFC tilesets','Meaning of SFC fifth decoded slot','Whether shared UI letter grades imply equal numeric rank scales; they are not assumed']}
def validated_space_contract(ps1_path, sfc_path, *, global_mode_byte, movement_state, tile_id):
    """Verify exact source revisions and labels/coefficients, then resolve bounded input."""
    source_evidence=evidence(ps1_path,sfc_path)
    result=natural_space_slot(global_mode_byte=global_mode_byte,movement_state=movement_state,tile_id=tile_id)
    result['source_sha256']=source_evidence['source_sha256']
    result['source_verification']='Exact source hashes and selected original pointer/coefficients assertions passed'
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('ps1_exe');ap.add_argument('sfc_rom');args=ap.parse_args()
    print(json.dumps(evidence(args.ps1_exe,args.sfc_rom),ensure_ascii=False,indent=2))
