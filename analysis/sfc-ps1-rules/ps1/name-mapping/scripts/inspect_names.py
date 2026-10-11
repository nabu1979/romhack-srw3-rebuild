# SPDX-License-Identifier: MIT
"""Read-only, hash-bound name/consumer evidence for supplied SLPS-02530.

Uses the earlier own-code Image and MIPS decoder. Outputs only selected names,
small numerical samples, addresses and hashes, never complete text/font tables.
An optional private PGM preview contains only these selected name glyphs and
must not be committed or redistributed as a game asset.
"""
import argparse, hashlib, json, sys
from pathlib import Path

# Sparse map: every included glyph was visually checked against the original
# 8x16 bitmap reached by the original font consumer. This is not a full codec.
GLYPHS = {
    0x11:'ー', 0x91:'ア', 0x93:'イ', 0x9a:'カ', 0x9b:'ガ', 0xa4:'サ',
    0xaf:'ダ', 0xbf:'バ', 0xc2:'ビ', 0xc4:'フ', 0xc8:'ベ', 0xcf:'ム',
    0xd8:'ラ', 0xda:'ル', 0xdb:'レ', 0xdc:'ロ', 0xdf:'ン', 0xe3:'＝',
}
ROOTS = {'robot':0x80120760, 'pilot_full':0x8011f084,
         'pilot_short':0x8011e150, 'weapon':0x8001c224}
TOKENS = {'robot':0xef00, 'pilot_full':0xf100,
          'pilot_short':0xf300, 'weapon':0xf500}
CHECKS = {
 0x800992c4:'lhu a0, 0(v0)', 0x800992cc:'addiu a0, a0, -4352',
 0x800992d0:'jal 0x800718fc',
 0x8009936c:'lhu a0, 0(v0)', 0x80099374:'addiu a0, a0, -3840',
 0x80099378:'jal 0x800718fc',
 0x800b1564:'lhu a0, 0(v1)', 0x800b156c:'addiu a0, a0, -3840',
 0x800b1570:'jal 0x800718fc',
 0x8009b59c:'lhu a0, 448(sp)', 0x8009b5a4:'addiu a0, a0, -3328',
 0x8009b5a8:'jal 0x800718fc',
 0x8009a6cc:'lhu a0, 44(v0)', 0x8009a6d4:'addiu a0, a0, -2816',
 0x8009a6d8:'jal 0x800718fc',
 0x80070e28:'lw a0, 1888(a0)', 0x80070e4c:'lw a0, -3964(a0)',
 0x80070e70:'lw a0, -7856(a0)', 0x80070e94:'lw a0, -15836(a0)',
 0x80070f50:'jal 0x800697bc',
 0x80086f98:'lw v1, 32672(v1)', 0x80086fc8:'sw v1, 36(s0)',
 0x800a5e24:'lw v1, 32672(v1)', 0x800a5e54:'sw v1, 36(s0)',
 0x8006f7b0:'slti v0, a0, 257', 0x8006f7c0:'lw v1, 36(a1)',
 0x8006f7c4:'sll v0, a0, 5', 0x8006f7c8:'addu a3, v1, v0',
 0x800717a8:'slti v0, a2, 235', 0x800717e0:'jal 0x8006f758',
 0x800717e4:'addu a0, a2, zero',
}
def decode_small(data):
    out=[]
    for b in data:
        if b == 0xff:return ''.join(out)
        if b not in GLYPHS:raise ValueError(f'Unverified glyph/control 0x{b:02x}')
        out.append(GLYPHS[b])
    raise ValueError('No terminator inside bounded sample')
def read_name(im,kind,index):
    count=im.table(ROOTS[kind])['slot_count']
    if not 0 <= index < count:raise ValueError('Index outside dictionary')
    p=im.rel(im.u32(ROOTS[kind]),index)
    raw=im.read(p,32);end=raw.find(b'\xff')
    if end<0:raise ValueError('Name exceeds 31-glyph inspection bound')
    raw=raw[:end+1]
    return dict(kind=kind,id=index,token=hex(TOKENS[kind]+index),
                address=hex(p),file_offset=im.offset(p),name=decode_small(raw),
                encoded_hex=raw.hex(),sha256=hashlib.sha256(raw).hexdigest())
def preview(im,names,path):
    # 8x16 one-bit narrow glyph, stored in 32-byte slots (2 bytes per row).
    # The consumer uses the first byte for indices below 257.
    font=im.u32(0x80037fa0);scale=4;w=32*8*scale;h=len(names)*20*scale
    pix=bytearray([255])*(w*h)
    for row,item in enumerate(names):
        raw=bytes.fromhex(item['encoded_hex'])[:-1]
        for col,code in enumerate(raw):
            glyph=im.read(font+32*code,32)
            for y in range(16):
                for x in range(8):
                    if glyph[2*y] & (0x80>>x):
                        for dy in range(scale):
                            start=((row*20+y)*scale+dy)*w+(col*8+x)*scale
                            pix[start:start+scale]=b'\0'*scale
    Path(path).write_bytes(f'P5\n{w} {h}\n255\n'.encode()+pix)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe');p.add_argument('inspector_directory')
    p.add_argument('--output');p.add_argument('--private-preview')
    args=p.parse_args();sys.path.insert(0,args.inspector_directory)
    from inspect_srw3_rules import Image
    from mips_scan import decode
    im=Image(args.exe)
    for pc,expected in CHECKS.items():
        assert decode(im.u32(pc),pc)==expected,hex(pc)
    for high,target in ((0xef,0x80070e24),(0xf1,0x80070e48),
                        (0xf3,0x80070e6c),(0xf5,0x80070e90)):
        assert im.u32(0x800105c4+4*(high-0xec))==target
    assert im.u32(0x80037fa0)==0x80037fa4
    names=[read_name(im,k,i) for k,i in (
        ('robot',1),('pilot_full',151),('pilot_full',181),
        ('pilot_short',151),('weapon',1),('weapon',2),('weapon',3))]
    assert [n['name'] for n in names]==[
        'ガンダム','アムロ＝レイ','アムロ＝レイ','アムロ',
        'ビームサーベル','ビームライフル','バルカン']
    robot=im.robot(1);robot['name_status']='consumer-and-font-linked';robot['name']='ガンダム'
    pilots=[]
    for i in (151,181):
        s=im.pilot(i,levels=(1,10));s['name_status']='consumer-and-font-linked'
        s['name']='アムロ＝レイ';pilots.append(s)
    # A same-name unused-looking slot and resource-ID mismatches prevent the
    # tempting but invalid deductions: unique name => unique unit, or +0&511
    # => name ID. They do not assign semantics to that record bitfield.
    empty=im.pilot(10,levels=(1,))
    assert read_name(im,'pilot_full',10)['name']=='アムロ＝レイ'
    assert empty['base']==[0]*7
    contrasts=[]
    for kind,root,idx in [('robot',0x80021458,2),('pilot',0x80027e6c,151)]:
        a=im.rel(im.u32(root),idx);field=im.u16(a)&511
        assert field != idx
        contrasts.append(dict(kind=kind,stat_id=idx,record_first_9_bits=field,
                              conclusion='This record field is not the UI dictionary index'))
    font=im.u32(0x80037fa0)
    glyphs=[dict(code=hex(b),unicode=c,address=hex(font+32*b),
                 sha256=hashlib.sha256(im.read(font+32*b,32)).hexdigest())
            for b,c in sorted(GLYPHS.items())]
    report=dict(schema_version=1,exe_sha256=im.sha256,
        verification='Static original instruction checks plus private original-font pixel inspection; no full-game UI trace',
        instruction_checks=len(CHECKS),dispatch_checks=4,
        tables={k:im.table(v) for k,v in ROOTS.items()},names=names,
        robot_sample=robot,pilot_samples=pilots,
        duplicate_name_caveat={'zero_base_slot':10,'nonzero_base_slots':[151,181],
            'identity_limit':'Same displayed name alone does not establish scenario-era/portrait/roster identity'},
        invalid_shortcuts=contrasts,font={'pointer':'0x80037fa0','base':hex(font),
            'stride':32,'narrow_width':8,'height':16,'row_stride':2,
            'mapping_scope':'Only listed glyphs visually checked; E3 is equals, not middle dot',
            'glyphs':glyphs})
    if args.private_preview:preview(im,names,args.private_preview)
    out=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.output:Path(args.output).write_text(out)
    else:print(out,end='')
if __name__=='__main__':main()
