"""Small revision-specific SRW3/SFC identity evidence; no complete tables/assets."""
from pathlib import Path
import argparse,hashlib,json,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom,cpu_to_rom,unit_fields
u16=lambda d,o:struct.unpack_from('<H',d,o)[0]
# Only glyphs visually read in the selected original-font samples.
GLYPHS={0:' ',0x11:'ー',0x91:'ア',0x93:'イ',0x9a:'カ',0x9b:'ガ',0xa4:'サ',0xaf:'ダ',
        0xbf:'バ',0xc2:'ビ',0xc4:'フ',0xc8:'ベ',0xcf:'ム',0xd8:'ラ',0xda:'ル',0xdb:'レ',0xdc:'ロ',0xdf:'ン'}
SELECTIONS=[('pilot_full',0x1003),('pilot_short',0x1103),('gundam',0x1227),
            ('beam_saber',0x1334),('beam_rifle',0x1338),('vulcan',0x146a)]
SPANS={'direct_name_resolver':(0x47cd,0x47f1),'text_loop_to_glyph_call':(0x4804,0x490e),
       'nested_name_resolver':(0x4ecf,0x4f29),'command_dispatch':(0x5257,0x5277),
       'name_category_pointers':(0x52a7,0x52b6),'font_pointer_initializer':(0x658,0x67c),
       'font_pointer_header':(0x80003,0x80006),'glyph_renderer_small_branch':(0x490e,0x4997),
       'unit_stat_pointer_consumer':(0x1683,0x169b),'pilot_stat_pointer_consumer':(0x16dc,0x16f4),'unit_and_pilot_name_queue':(0xc904,0xc925),
       'weapon_name_and_stat_consumer':(0xcc56,0xcc7d),'unit_weapon_list_producer':(0x1746,0x1798),
       'weapon_combat_prepare':(0x1c66,0x1cc9),'text_mode_command':(0x4e7a,0x4e9f),
       'unit_ui_script_bridge':(0x66a9,0x66ae),'pilot_ui_script_bridge':(0x66f8,0x66fd),
       'short_name_ui_script_bridge':(0x63ab,0x63b0),'weapon_ui_script_bridge':(0x6719,0x671e),
       'main_script_dispatch':(0x325,0x35b),'opcode_32_dispatch_entry':(0x5efb,0x5eff),
       'opcode_1a_1b_entries':(0x5e9b,0x5ea3),'ui_subcommand_dispatch':(0xc077,0xc07e),
       'unit_pilot_weapon_subcommand_entries':(0xc0c4,0xc0ce),
       'text_1a_1b_name_entry_callers':(0x8460,0x8479),
       'unit_name_template_call':(0x1cdcb,0x1cdce),'full_pilot_template_call':(0x1cde4,0x1cde7),
       'dedicated_pilot_template_call':(0x1d0e5,0x1d0e8),'short_pilot_template_call':(0x1be58,0x1be5b),
       'weapon_template_call':(0x1d346,0x1d349)}
def span_info(d,lo,hi):return {'file_start':hex(lo),'file_end_exclusive':hex(hi),'sha256':hashlib.sha256(d[lo:hi]).hexdigest()}
def resolve_name(d,key):
    if not isinstance(key,int) or not 0<=key<=0xffff:raise ValueError('Name key must fit 16 bits')
    cat,idx=key>>8,key&255
    if cat not in (0x10,0x11,0x12,0x13,0x14):raise ValueError('Outside the categories checked here')
    cp=0x5277+3*cat;table=int.from_bytes(d[cp:cp+3],'little');slot=cpu_to_rom(table)+2*idx
    ptr=(table&0xff0000)|u16(d,slot);off=cpu_to_rom(ptr)
    end=d.find(b'\xff',off,off+32)
    if end<0:raise ValueError('No bounded short-string terminator')
    raw=d[off:end]
    try:text=''.join(GLYPHS[c] for c in raw)
    except KeyError as ex:raise ValueError('Glyph outside visually checked subset') from ex
    return {'key':hex(key),'category':hex(cat),'entry_id':idx,'category_pointer_file':hex(cp),
            'pointer_table_cpu':hex(table),'entry_pointer_file':hex(slot),'string_cpu':hex(ptr),
            'string_file':hex(off),'string_bytes':raw.hex(' '),'text':text,
            'string_with_terminator_sha256':hashlib.sha256(d[off:end+1]).hexdigest()}
def gundam_weapon_entries(d):
    # Only this selected record, whose five entries have no bit15 condition tail.
    off=cpu_to_rom(0x040000|u16(d,0x20fc2+39*2))+0x16;out=[]
    for i in range(6):
        w=u16(d,off+2*i)
        if w==0:return out
        if w&0x8000:raise ValueError('Conditional tail not supported by selected-record parser')
        wid=w&0x3ff;stat=cpu_to_rom(0x040000|u16(d,0x22f21+wid*2))
        out.append({'slot':i,'entry_file':hex(off+2*i),'raw':hex(w),'weapon_id':wid,
                    'stat_pointer_file':hex(0x22f21+wid*2),'stat_record_file':hex(stat),
                    'power_raw':d[stat+5],'power':d[stat+5]*10,'range':d[stat+4],
                    'accuracy':d[stat+6],'ammo':d[stat+7]})
    raise ValueError('Missing selected-record terminator')
def evidence(d):
    selected=[{'label':label,**resolve_name(d,key)} for label,key in SELECTIONS]
    used=sorted({c for x in selected for c in bytes.fromhex(x['string_bytes'])})
    font=int.from_bytes(d[0x80003:0x80006],'little');base=cpu_to_rom(font)
    return {'source_sha256':hashlib.sha256(d).hexdigest(),'selected_names':selected,
            'unit':{**unit_fields(d,39),'name_key':'0x1227','pointer_file':'0x21010','armor_battle_scaled':120,'move':d[0x215dc+15]},
            'pilot':{'pilot_id':3,'pointer_file':'0x20006','record_file':hex(cpu_to_rom(0x040000|u16(d,0x20006))),
                     'full_name_key':'0x1003','short_name_key':'0x1103'},
            'gundam_weapon_entries':gundam_weapon_entries(d),
            'font':{'base_cpu':hex(font),'base_file':hex(base),'glyph_width':8,'glyph_height':16,'bytes_per_glyph':16,
                    'selected_glyphs':[{'code':hex(c),'reading':GLYPHS[c],**span_info(d,base+c*16,base+(c+1)*16)}for c in used]},
            'spans':{n:span_info(d,*r)for n,r in SPANS.items()}}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();Path(a.output).write_text(json.dumps(evidence(load_rom(a.rom)),ensure_ascii=False,indent=2)+'\n')
