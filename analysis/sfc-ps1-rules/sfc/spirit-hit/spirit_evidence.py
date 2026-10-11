"""Selected spirit definitions, original custom glyphs and code-span hashes."""
from pathlib import Path
import argparse,json,hashlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom,cpu_to_rom,U16
READINGS={0x189:'必',0x158:'中',0x2f5:'集',0x71:'ひ',0x88:'ら',0x80:'め',0x4c:'き'}
SPIRITS=[(9,0x1000),(10,0x800),(12,0x400)]
def codes(raw):
    out=[];i=0
    while i<len(raw):
        c=raw[i];i+=1
        if c in (0xf0,0xf1,0xf2):
            if i==len(raw):raise ValueError('Truncated selected extended glyph')
            c=((c-0xef)<<8)|raw[i];i+=1
        if c not in READINGS:raise ValueError('Outside visually read glyph subset')
        out.append(c)
    return out

def extract(d):
    cat=0x19;cp=0x5277+cat*3;table=int.from_bytes(d[cp:cp+3],'little');font=int.from_bytes(d[0x80003:0x80006],'little');base=cpu_to_rom(font)
    out=[];glyphset=set()
    for sid,bit in SPIRITS:
        entry=sid+0x10;slot=cpu_to_rom(table)+2*entry;ptr=table&0xff0000|U16(d,slot);off=cpu_to_rom(ptr);end=d.index(255,off,off+16);raw=d[off:end];cs=codes(raw);glyphset.update(cs)
        setter=0x020000|U16(d,0x168b5+sid*2)
        out.append({'spirit_id':sid,'status_bit':hex(bit),'setter_cpu':hex(setter),'dispatch_slot_file':hex(0x168b5+sid*2),'name_key':hex(0x1900+entry),'name_table_cpu':hex(table),'name_pointer_slot_file':hex(slot),'name_cpu':hex(ptr),'name_file':hex(off),'name_bytes':raw.hex(' '),'name_with_terminator_sha256':hashlib.sha256(d[off:end+1]).hexdigest(),'glyph_codes':[hex(c)for c in cs],'text':''.join(READINGS[c]for c in cs)})
    glyphs=[]
    for c in sorted(glyphset):
        lo=base+(c*16 if c<256 else c*32-0x1000);n=16 if c<256 else 32
        glyphs.append({'code':hex(c),'reading':READINGS[c],'file':hex(lo),'bytes':n,'sha256':hashlib.sha256(d[lo:lo+n]).hexdigest()})
    spans={'spirit_dispatch':(0x16892,0x168d5),'name_id_queue':(0xd40d,0xd459),'focus_attacker':(0x1b69,0x1b98),'focus_defender':(0x1c28,0x1c5e),'normal_overrides':(0x15a91,0x15aad),'counter_overrides':(0x15c07,0x15c23),'extended_font_4bpp':(0x4bc6,0x4c39),'font_mode_dispatch':(0x493d,0x4945),'font_mode_setup_consumer':(0x83ef,0x8402),'font_mode_setup_script':(0x6193,0x6198),'spirit_ui_script':(0x6ab0,0x6ab5),'name_template_call':(0x1e951,0x1e954)}
    return {'source_sha256':hashlib.sha256(d).hexdigest(),'spirits':out,'font':{'base_cpu':hex(font),'base_file':hex(base),'selected_glyphs':glyphs,'small_offset':'code*16','large_offset':'code*32-0x1000','renderer_condition':'WRAM $0E1A bit15 set (4bpp output branch)'},'spans':{n:{'file_start':hex(lo),'file_end_exclusive':hex(hi),'sha256':hashlib.sha256(d[lo:hi]).hexdigest()}for n,(lo,hi)in spans.items()}}

def render_private(d,e,path):
    scale=4;w=128*scale;h=3*20*scale;pix=bytearray(w*h)
    for row,s in enumerate(e['spirits']):
        x0=0
        for c in [int(x,16)for x in s['glyph_codes']]:
            base=int(e['font']['base_file'],16);o=base+(c*16 if c<256 else c*32-0x1000);n=16 if c<256 else 32;b=d[o:o+n]
            for y in range(16):
                for x in range(8 if c<256 else 16):
                    v=b[y]if x<8 else b[16+y]
                    if v&(128>>(x&7)):
                        for dy in range(scale):
                            q=(row*20*scale+y*scale+dy)*w+(x0+x)*scale;pix[q:q+scale]=bytes([1])*scale
            x0+=8 if c<256 else 16
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w')as f:
        f.write(f'P1\n{w} {h}\n')
        for y in range(h):f.write(' '.join(str(z)for z in pix[y*w:(y+1)*w])+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',required=True);p.add_argument('--output',required=True);p.add_argument('--private-render');a=p.parse_args();d=load_rom(a.rom);e=extract(d);Path(a.output).write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n')
    if a.private_render:render_private(d,e,a.private_render)
