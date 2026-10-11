# SPDX-License-Identifier: MIT
"""Read-only, hash-bound inspection of three battle action labels and producers.

No game asset export beyond an optional private preview of five short labels.
The sparse glyph mapping below was visually verified against the original font.
Requires the existing own-code inspect_srw3_rules.py and mips_scan.py directory.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

GLYPHS = {
    0x165: '反', 0x155: '撃', 0x302: '開', 0x236: '始',
    0x10a: '武', 0x156: '器', 0x171: '回', 0x172: '避',
    0x17b: '防', 0x17c: '御', 0x251: '不', 0x179: '能',
}
CHECKS = {
    # Original consumer: three sentinel values map to menu table 7 [255-action].
    0x8009b5f0: 'addiu v0, v0, 5',
    0x8009b5f4: 'andi v0, v0, 0xff',
    0x8009b5f8: 'sltiu v0, v0, 3',
    0x8009b608: 'lw a0, -29388(a0)',
    0x8009b60c: 'jal 0x800697bc',
    0x8009b610: 'addiu a1, zero, 7',
    0x8009b624: 'addiu a1, zero, 255',
    0x8009b628: 'subu a1, a1, v0',
    0x8009b62c: 'jal 0x800697bc',
    0x8009b63c: 'jal 0x80072acc',
    # Menu builder chooses labels 0..3 and stores the choice mapping.
    0x8009b888: 'addiu s4, v0, 9824',
    0x8009b8a8: 'addiu a1, zero, 7',
    0x8009b8b4: 'andi a1, s0, 0xffff',
    0x8009b8c0: 'jal 0x80072acc',
    0x8009b8c8: 'addu v0, s1, s4',
    0x8009b8d0: 'sb s0, 0(v0)',
    0x8009b8d8: 'slti v0, s0, 4',
    0x8009b928: 'jal 0x8007463c',
    # UI entry points are assembled at runtime, so raw pointer searches miss them.
    0x80087310: 'lui a0, 0x8016',
    0x80087320: 'addiu a0, a0, -14784',
    0x80087390: 'lui v1, 0x800a',
    0x80087394: 'addiu v1, v1, -19896',
    0x80087398: 'sw v1, 40(a0)',
    0x8008739c: 'lui v1, 0x800a',
    0x800873a0: 'addiu v1, v1, -18580',
    0x800873a4: 'sw v1, 44(a0)',
    0x8006b8f0: 'lui v1, 0x8016',
    0x8006b8f4: 'lbu v0, 0(v0)',
    0x8006b8f8: 'addiu v1, v1, -14784',
    0x8006b904: 'lw v0, 0(v0)',
    0x8006b90c: 'jalr ra, v0',
    # Cursor-to-choice helper.
    0x8006aeac: 'addiu v0, v0, 9824',
    0x8006aeb4: 'lbu v0, 0(v1)',
    0x8006aebc: 'sll v0, v0, 1',
    0x8006aec4: 'ori v0, v0, 0x5001',
    # Explicit bytecode action handler.
    0x80093bc8: 'lw a3, -16520(a3)',
    0x80093bd4: 'lbu a0, 1(a3)',
    0x80093be0: 'addiu v0, a0, 4',
    0x80093be4: 'andi v0, v0, 0xff',
    0x80093be8: 'sltiu v0, v0, 2',
    0x80093bf8: 'sb a0, -16211(at)',
    # Distinct bytecode subcommand dispatcher.
    0x80093508: 'lbu v0, 0(v0)',
    0x8009350c: 'addiu v1, v1, 10080',
    0x80093520: 'jalr ra, v0',
    # Automatic selection and no-valid-weapon sentinel.
    0x80093f48: 'jal 0x8007c654',
    0x80093f88: 'jal 0x8007c33c',
    0x80093f98: 'sb v0, -16211(at)',
    0x800941cc: 'sb v0, -16211(at)',
    0x8007c34c: 'addiu s2, zero, 251',
    0x8007c5d4: 'addu s2, t0, zero',
    0x8007c630: 'andi v0, s2, 0xff',
    0x8007c6cc: 'addiu v1, zero, 252',
    0x8007c70c: 'addiu v1, zero, 253',
}

def decode_codes(raw):
    out = []
    i = 0
    while i < len(raw):
        code = raw[i]
        i += 1
        if code == 0xff:
            return out
        if 0xeb <= code <= 0xf5:
            if i == len(raw):
                raise ValueError('Truncated glyph')
            code = ((code - 0xeb) << 8) | raw[i]
            i += 1
        if code not in GLYPHS:
            raise ValueError(f'Unverified glyph {code:#x}')
        out.append(code)
    raise ValueError('No terminator inside bounded label')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe')
    p.add_argument('inspector_directory')
    p.add_argument('--output')
    p.add_argument('--private-preview')
    a = p.parse_args()
    sys.path.insert(0, a.inspector_directory)
    from inspect_srw3_rules import Image
    from mips_scan import decode
    im = Image(a.exe)
    for pc, expected in CHECKS.items():
        actual = decode(im.u32(pc), pc)
        assert actual == expected, (hex(pc), expected, actual)
    assert im.u32(0x80122768) == 0x80093bc4
    assert im.u32(0x8012276c) == 0x80093c88
    assert im.u32(0x80037fa0) == 0x80037fa4
    root = im.u32(0x80018d34)
    table = im.rel(root, 7)
    labels = []
    for i in range(5):
        address = im.rel(table, i)
        bounded = im.read(address, 20)
        raw = bounded[:bounded.index(0xff)+1]
        codes = decode_codes(raw)
        labels.append(dict(index=i, address=hex(address), file_offset=im.offset(address),
                           label=''.join(GLYPHS[c] for c in codes),
                           glyph_codes=[hex(c) for c in codes],
                           encoded_hex=raw.hex(), sha256=hashlib.sha256(raw).hexdigest()))
    assert [x['label'] for x in labels] == ['反撃開始', '武器', '回避', '防御', '反撃不能']
    report = dict(
        exe_sha256=im.sha256,
        verification='Static original instructions plus private original-font pixel inspection; not a live game input trace',
        action_array='0x8013c0ac', display_consumer='0x8009b248',
        ui_root_pointer='0x80018d34', ui_root=hex(root), nested_table_index=7,
        nested_table=hex(table), instruction_checks=len(CHECKS), labels=labels,
        action_labels=[dict(value=hex(v), signed_byte=v-256,
                            table_index=255-v, label=labels[255-v]['label'])
                       for v in (0xfd, 0xfc, 0xfb)],
        producers={
            'explicit_bytecode_action': {
                'function': '0x80093bc4', 'dispatch_table': '0x80122760', 'subopcode': 2,
                'operation': 'If byte at [8013BF78]+1 is FC or FD, copy to 8013C0AD; other arguments choose a weapon through the menu selection state.',
                'constant_write': '0x80093bf8',
            },
            'automatic_action': {
                'function': '0x80093c88', 'dispatch_table': '0x80122760', 'subopcode': 3,
                'operation': 'Tactical decision branches call 8007C33C for a weapon and/or 8007C654 for FC/FD, then write 8013C0AD.',
                'weapon_selector': '0x8007c33c', 'weapon_selector_default': '0xfb',
                'defense_or_evade_selector': '0x8007c654',
            },
        },
        menu_evidence={
            'builder': '0x8009b76c',
            'operation': 'Draws labels 0..3; may omit weapon row when all candidates have bit12 set. Saves visible row to semantic choice mapping at 80152660; initializes menu with 8007463C.',
            'runtime_ui_dispatch': {
                'table': '0x8015c640',
                'display_consumer_index': 10,
                'display_consumer_setup': ['0x80087390', '0x80087394', '0x80087398'],
                'menu_builder_index': 11,
                'menu_builder_setup': ['0x8008739c', '0x800873a0', '0x800873a4'],
                'dispatch_lookup': '0x8006b8e8..0x8006b910',
                'operation': 'lui/addiu constructs function addresses and stores slots 10/11. Dispatcher indexes the table with byte [8013BF78] and calls through jalr.',
            },
            'cursor_choice_helper': '0x8006ae90',
            'helper_operation': 'Returns 0x5001 | (80152660[80156168[8013C12C]] << 1).',
            'limit': 'The complete controller input to menu branch to bytecode subopcode 2 path is not proved here. Explicit handler and automatic handler are distinct; their existence alone does not prove every player/AI entry condition.',
        },
        glyphs=[dict(code=hex(c), unicode=u, address=hex(0x80037fa4+32*c),
                     sha256=hashlib.sha256(im.read(0x80037fa4+32*c,32)).hexdigest())
                for c,u in sorted(GLYPHS.items())],
    )
    if a.private_preview:
        from PIL import Image as PILImage, ImageDraw
        pic = PILImage.new('RGB', (700, 100*len(labels)), 'white')
        draw = ImageDraw.Draw(pic)
        for row, label in enumerate(labels):
            draw.text((2,row*100+2), f"index {row}, {label['address']}, {label['encoded_hex']}", fill='black')
            x = 10
            for c in map(lambda t: int(t,16), label['glyph_codes']):
                g = im.read(0x80037fa4+32*c, 32)
                width = 8 if c < 257 else 16
                for y in range(16):
                    for dx in range(width):
                        if g[y*2+dx//8] & (128 >> (dx%8)):
                            draw.rectangle((x+dx*4,row*100+24+y*4,x+dx*4+3,row*100+27+y*4),fill='black')
                x += width*4
        pic.save(a.private_preview)
    out = json.dumps(report, ensure_ascii=False, indent=2)+'\n'
    if a.output:
        Path(a.output).write_text(out)
    else:
        print(out, end='')

if __name__ == '__main__':
    main()
