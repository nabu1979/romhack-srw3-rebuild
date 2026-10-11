"""Selected level mapping addresses, hashes and small Amuro samples."""
from pathlib import Path
import argparse,hashlib,json
from level_rules import load_rom,amuro_stats
SPANS={'normal_slot_save':(0x30f8,0x3138),'slot_pointers':(0x3138,0x3141),'normal_slot_load':(0x3141,0x3170),
       'roster_growth_working_bridge':(0x2547,0x258a),'growth_step_source':(0x26c9,0x26d0),
       'growth_dispatch':(0x26be,0x2739),'ui_level_producer':(0xcb23,0xcb2a),
       'decimal_formatter':(0x2b8b,0x2bc9),'number_consumer_f5':(0x4e9f,0x4ecf),
       'numeric_glyph_fetch':(0x4d9e,0x4dc6),'level_label_and_numeric_command':(0x1d0fc,0x1d102),
       'roster_flag_clear':(0xaabc,0xaace),'roster_flag_set':(0xaae4,0xaaec),
       'active_roster_filter':(0xf8fe,0xf905),'alternate_roster_to_working':(0xfa11,0xfa1d)}
def extract(d):
    pointers=[int.from_bytes(d[o:o+3],'little')for o in range(0x3138,0x3141,3)]
    glyphs=[]
    for code in [0,0xdb,0xc8,0xda,*range(0x30,0x3a)]:
        lo=0x80856+code*16;glyphs.append({'code':hex(code),'file':hex(lo),'bytes':16,'sha256':hashlib.sha256(d[lo:lo+16]).hexdigest()})
    return {'source_sha256':hashlib.sha256(d).hexdigest(),'relation':{'ordinary_roster_word':'$10ED + 2*r','ordinary_roster_level_byte':'$10EE + 2*r','temporary_level_byte':'DP $13','growth_steps_word':'DP $06','working_level_byte':'$1587 + slot_offset','raw_to_display_addend':0,'tested_raw_levels':[0,1,2,9,10,50,98,99],'level_0':'synthetic boundary only, not a claim of ordinary playable level'},
            'normal_save':{'source_first':'$001000','source_last_inclusive':'$0012F4','payload_bytes':0x2f5,'slot_bases':[hex(p)for p in pointers],'roster_level_offset_from_slot_base':'0xEE + 2*r','roster_slot0_level_addresses':[hex(p+0xee)for p in pointers],'validation':'static code, no SRAM routine executed'},
            'ui':{'pilot_detail_text_key':'0x007a','template_file':'0x1d005','level_label_bytes':'db c8 da','level_label_file':'0x1d0fc','numeric_command_file':'0x1d100','numeric_command_bytes':'f5 82','width':2,'digit_codes':'0x30..0x39','padding_code':'0x00'},
            'amuro_id3_samples':[{'raw_level':x,'displayed_level':x,'growth_steps':x,'stats':amuro_stats(d,x)}for x in (0,1,2,10,99)],
            'spans':{n:{'file_start':hex(lo),'file_end_exclusive':hex(hi),'sha256':hashlib.sha256(d[lo:hi]).hexdigest()}for n,(lo,hi)in SPANS.items()},'selected_font_glyphs':glyphs}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--output',required=True);a=p.parse_args();Path(a.output).write_text(json.dumps(extract(load_rom(a.rom)),ensure_ascii=False,indent=2)+'\n')
