"""Read-only, revision-gated SRW3 SFC scenario-index-0 evidence.

Self-authored bounded parser. No ROM, font, script or map bytes are embedded or
written. It does not emulate gameplay or claim full opcode coverage.
"""
from pathlib import Path
from hashlib import sha256
import argparse, json, os, struct, tempfile

EXPECTED = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
U16 = lambda d, o: struct.unpack_from('<H', d, o)[0]

def cpu_to_rom(a):
    bank, low = a >> 16, a & 0xffff
    if bank in (0x7e, 0x7f) or low < 0x8000:
        raise ValueError('Not a high-half LoROM address')
    return ((bank & 0x7f) << 15) | (low & 0x7fff)

def decompress(d, start, end, maximum=4096):
    """Model file 0x85a..0x8f8, source and output bounded.

    Control bits are MSB-first and interleaved with literals/reference operands.
    Overlapping back references copy forward, as the original routine does.
    """
    pos, bits, count = start, 0, 0
    out = bytearray()
    def byte():
        nonlocal pos
        if pos >= end: raise ValueError('Compressed source overrun')
        v=d[pos]; pos+=1; return v
    def bit():
        nonlocal bits, count
        if not count: bits=byte(); count=8
        v=bits >> 7; bits=(bits << 1)&255; count-=1; return v
    while True:
        if bit():
            out.append(byte())
        else:
            if bit():
                word=(byte()<<8)|byte()
                delta=(word>>3)-8192
                n=word&7
                if n: n+=2
                else:
                    n=byte()
                    if not n: return bytes(out), pos
                    n+=1
            else:
                n=(bit()<<1|bit())+2
                delta=byte()-256
            if delta>=0 or len(out)+delta<0:
                raise ValueError('Reference outside produced data')
            for _ in range(n): out.append(out[len(out)+delta])
        if len(out)>maximum: raise ValueError('Output limit exceeded')

def span(d, a, b):
    return {'start':hex(a),'end_exclusive':hex(b),'bytes':b-a,
            'sha256':sha256(d[a:b]).hexdigest()}

def guard_output(source, output):
    source, output = Path(source), Path(output)
    if source.resolve()==output.resolve():
        raise ValueError('Output aliases input; refusing write')
    if output.exists() and os.path.samefile(source,output):
        raise ValueError('Output aliases input; refusing write')

def atomic_json(source, output, value):
    """Replace only the result path, never mutate a linked source inode."""
    source,output=Path(source),Path(output)
    guard_output(source,output)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=output.parent,
                                         prefix='.sfc-evidence-',delete=False) as f:
            tmp=Path(f.name)
            json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
            f.flush();os.fsync(f.fileno())
        guard_output(source,output)
        os.replace(tmp,output);tmp=None
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)

def write_evidence(source, output):
    source,output=Path(source),Path(output)
    guard_output(source,output)  # Before reading any ROM content.
    before=source.read_bytes();result=inspect(before)
    if sha256(source.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError('Source changed during read')
    guard_output(source,output)  # Before any result write.
    atomic_json(source,output,result)

def inspect(d):
    if len(d)!=1572864 or sha256(d).hexdigest()!=EXPECTED:
        raise ValueError('Unexpected input revision')
    index=0
    meta=0x30000+index*7
    map_start=cpu_to_rom(0x050000|U16(d,0x28000+2*index))
    map_end=cpu_to_rom(0x050000|U16(d,0x28002+2*index))
    tiles, consumed=decompress(d,map_start,map_end)
    if len(tiles)!=4096 or not map_start<consumed<=map_end:
        raise ValueError('Selected map size or compressed boundary changed')
    width,height=d[meta],d[meta+1]
    active=bytes(tiles[y*64+x] for y in range(height) for x in range(width))
    ptr_slot=0x301c0
    deployment_start=cpu_to_rom(0x060000|U16(d,ptr_slot))
    cursor=deployment_start
    enemies=[]
    while U16(d,cursor)!=0xffff:
        if len(enemies)>=32 or d[cursor+1]&0x80:
            raise ValueError('Unparsed conditional record in selected enemy list')
        enemies.append({'file':hex(cursor),'x':d[cursor],'y':d[cursor+1],
                        'pilot_id':d[cursor+2],'level_raw':d[cursor+3],
                        'unit_id':d[cursor+4],'ai_script_index':d[cursor+5],
                        'packed_flags':hex(U16(d,cursor+6))})
        cursor+=8
    enemy_end=cursor;cursor+=2
    # The second (neutral-slot) 8-byte list is empty in this exact scene.
    if U16(d,cursor)!=0xffff: raise ValueError('Expected empty second list')
    neutral_end=cursor;cursor+=2
    roster=[]
    while U16(d,cursor)!=0xffff:
        if len(roster)>=20:raise ValueError('Roster bound')
        roster.append({'file':hex(cursor),'pilot_id':d[cursor],
                       'level_raw':d[cursor+1],'unit_id':d[cursor+2],
                       'unit_flags':hex(d[cursor+3])})
        cursor+=4
    roster_end=cursor;cursor+=2
    # E2/03 then reads a two-byte carrier coordinate;
    # E2/04 starts the following three-byte explicit pilot placements.
    carrier_coordinate=U16(d,cursor);cursor+=2
    placements=[]
    while U16(d,cursor)!=0xffff:
        if len(placements)>=20:raise ValueError('Placement bound')
        pid=d[cursor+2]
        match=[r for r in roster if r['pilot_id']==pid]
        if len(match)!=1:raise ValueError('Ambiguous selected roster association')
        placements.append({'file':hex(cursor),'x':d[cursor],'y':d[cursor+1],
                           'pilot_id':pid,'unit_id':match[0]['unit_id'],
                           'level_raw':match[0]['level_raw']})
        cursor+=3
    deployment_end=cursor+2
    if deployment_end!=cpu_to_rom(0x060000|U16(d,ptr_slot+2)):
        raise ValueError('Selected deployment boundary mismatch')
    if not all(x['x']<width and x['y']<height for x in enemies+placements):
        raise ValueError('Selected placement out of bounds')
    event_refs=[]
    for n,table_slot in enumerate((0xb7f3,0xb7f6,0xb7f9,0xb7fc)):
        table_cpu=int.from_bytes(d[table_slot:table_slot+3],'little')
        slot=cpu_to_rom(table_cpu)+index*2
        ptr=U16(d,slot)
        event_refs.append({'resume_word_wram':hex(0x12f8+2*n),
                           'table_pointer_file':hex(table_slot),
                           'table_cpu':hex(table_cpu),'entry_pointer_file':hex(slot),
                           'entry_cpu':hex((table_cpu&0xff0000)|ptr) if ptr else None,
                           'entry_file':hex(cpu_to_rom((table_cpu&0xff0000)|ptr)) if ptr else None})
    first_dialogue=[]
    start=cpu_to_rom(0x079915)
    # First event is C0 flag, ten CB speaker/text references, and a 00 yield.
    if d[start]!=0xc0:raise ValueError('Selected event start changed')
    event_cursor=start+3
    while d[event_cursor]==0xcb:
        if len(first_dialogue)>=16:raise ValueError('Selected dialogue bound')
        first_dialogue.append({'file':hex(event_cursor),'pilot_reference':d[event_cursor+1],
                               'text_key':hex(U16(d,event_cursor+2))})
        event_cursor+=4
    if d[event_cursor]!=0:raise ValueError('Expected selected event yield')
    amuro_roster=next(r for r in roster if r['pilot_id']==3)
    amuro_pos=next(r for r in placements if r['pilot_id']==3)
    amuro_pilot_file=cpu_to_rom(0x040000|U16(d,0x20006))
    gundam_file=cpu_to_rom(0x040000|U16(d,0x20fc2+2*39))
    carriers=[]
    for r in roster:
        u=cpu_to_rom(0x040000|U16(d,0x20fc2+2*r['unit_id']))
        if d[u+4]&0x40:
            carriers.append({'pilot_id':r['pilot_id'],'unit_id':r['unit_id'],
                             'stat_record_file':hex(u),'flag_field_file':hex(u+4),
                             'x':carrier_coordinate&255,'y':carrier_coordinate>>8})
    if len(carriers)!=1:raise ValueError('Selected carrier not unique')
    selected_names=[]
    for key,reading in [(0x1112,'ブライト'),(0x12b0,'ホワイトベース'),
                        (0x1113,'カイ'),(0x1244,'ガンキャノン'),
                        (0x1129,'さやか'),(0x123a,'アフロダイA')]:
        table_slot=0x5277+3*(key>>8)
        table=int.from_bytes(d[table_slot:table_slot+3],'little')
        slot=cpu_to_rom(table)+2*(key&255)
        off=cpu_to_rom((table&0xff0000)|U16(d,slot))
        end=d.index(255,off,off+32)
        if any(v>=0xf0 for v in d[off:end]):
            raise ValueError('Selected name needs an unsupported text command')
        selected_names.append({'key':hex(key),'reading':reading,'pointer_slot_file':hex(slot),
                               'string':span(d,off,end+1),
                               'basis':'Original 8x16 font, private selected-name render visually inspected; no game UI run'})
    ranges={
        'vm_entry':(0x325,0x394),'scene_index_event_refs':(0xbcda,0xbd57),
        'scene_index_map_loader':(0xb87b,0xb907),'map_decompressor':(0x85a,0x8f9),
        'deployment_table_select':(0xab34,0xab4f),'enemy_list_consumer':(0xab4f,0xabbd),
        'roster_and_carrier_consumer':(0xac1d,0xacdf),'pilot_placement_consumer':(0xacdf,0xad6b),
        'enemy_field_writer':(0x2739,0x282b),'roster_field_writer':(0x249f,0x2511),
        'friendly_field_writer':(0x2511,0x2595),'event_selector':(0x1eb1,0x1f34),
        'event_fetch_dispatch':(0x9505,0x9531),'event_dialogue_handler':(0xa7a4,0xa846),
        'event_bit_set':(0xa552,0xa560),'event_bit_helper':(0x1fc8,0x1fea),
        'first_dialogue_phase':(start,event_cursor+1),'generic_deployment_script':(0x380de,0x3814c),
        'main_initial_deployment_call':(0x634b,0x634f),'main_scene_event_call_and_save':(0x6369,0x6370),
        'first_deployment_records':(deployment_start,deployment_end),
        'reset_wram_clear':(0x11,0x2f),'main_script_initialization':(0x5c6,0x5cd),
        'initial_counter_and_state_setup':(0xb814,0xb852),
        'title_menu_choice_return':(0xdfaf,0xdfe6),'title_menu_destination_0':(0x60d0,0x60d2),
        'first_choice_branch_to_prologue':(0x617c,0x6184),'prologue_then_map_branch':(0x7072,0x707b),
        'map_entry_script':(0x62bd,0x62cc),
        'pilot_id_roster_lookup':(0x1002,0x101e),'unit_id_roster_lookup':(0x101e,0x1042),
        'coordinate_tile_to_pixel_and_grid':(0x10df,0x1116),
        'coordinate_sprite_consumers':(0x23f6,0x2426),
    }
    return {
        'source':{'sha256':sha256(d).hexdigest(),'bytes':len(d),'mapping':'headerless LoROM'},
        'scope':{'internal_scenario_index':index,'runtime_executed':False,
                 'first_scenario_basis':'Cold reset clears $1000; initial setup increments $1001 to 1; title choice 0 branches to $E139, then $E17C/$F072 and map entry $E2BD. Map/event loaders use $1000=0. Static path; not UI execution.',
                 'first_scenario_identification':'strong static evidence; cold-boot route and selected consumer checked, full title/prologue runtime not executed',
                 'ps1_scene_equivalence':'not asserted by this SFC-only report'},
        'map':{'metadata_file':hex(meta),'width_tiles':width,'height_tiles':height,
               'tileset_selector':d[meta+2]&15,'backing_stride_tiles':64,
               'pointer_slot_file':'0x28000','compressed':span(d,map_start,consumed),
               'next_map_pointer_file_offset':hex(map_end),
               'uninterpreted_gap_before_next_map_bytes':map_end-consumed,
               'decompressed_bytes':len(tiles),'decompressed_sha256':sha256(tiles).hexdigest(),
               'decoder_validation':'Static model plus synthetic tests; original decompressor not executed',
               'active_tiles':len(active),'active_sha256':sha256(active).hexdigest(),
               'active_distinct_tile_codes':len(set(active)),
               'semantic_terrain_labels':'not assigned'},
        'deployment':{'pointer_slot_file':hex(ptr_slot),'span':span(d,deployment_start,deployment_end),
                      'enemy_count':len(enemies),'neutral_count':0,'roster_added_count':len(roster),
                      'explicit_friendly_placement_count':len(placements),
                      'carrier_coordinate_word':hex(carrier_coordinate),
                      'carrier_placement':carriers[0],
                      'enemy_list_terminator_file':hex(enemy_end),
                      'neutral_list_terminator_file':hex(neutral_end),
                      'roster_list_terminator_file':hex(roster_end),
                      'enemy_rows':enemies,'roster_additions':roster,'friendly_placements':placements},
        'identity_connection':{'pilot_id':3,'pilot_name':'アムロ レイ','unit_id':39,'unit_name':'ガンダム',
                               'roster':amuro_roster,'placement':amuro_pos,
                               'pilot_stat_file':hex(amuro_pilot_file),'unit_stat_file':hex(gundam_file),
                               'name_basis':'Existing revision-gated name-mapping report; names are not inferred from IDs across platforms'},
        'additional_selected_names':selected_names,
        'event':{'resume_refs':event_refs,'opening_flag_id':U16(d,start+1),
                 'opening_flag_wram_byte':'0x102b','opening_flag_mask':'0x80',
                 'dialogue_refs':first_dialogue,'yield_file':hex(event_cursor),
                 'resume_after_yield_file':hex(event_cursor+1),
                 'text_payloads_included':False,
                 'semantic_phase':'first scene-specific script reached from generic setup; player timing unverified'},
        'spans':{k:span(d,*v) for k,v in ranges.items()},
        'limitations':['Static bounded parser, not an emulator trace',
                       'Only scenario index 0; no full opcode or scenario corpus',
                       'Map topology hash is not a PS1 topology comparison',
                       'No all-name decoding or dialogue text extraction',
                       'AI script index and packed flags are retained numerically, not fully interpreted'],
    }

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',required=True);ap.add_argument('--output',required=True)
    args=ap.parse_args();write_evidence(args.rom,args.output)
