#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only byte checks for the exact SLPS02530 level display chain.

The decimal checks below replay the evidenced arithmetic, not the game CPU.
They do not establish screen visibility, UI entry reachability, or BIOS behavior.
"""
import argparse, hashlib, json, struct
from pathlib import Path

EXPECTED_SHA256 = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
RAM_FILE_DELTA = 0x8000f800
WORDS = {
    # Menu initialization registers two actual screen handlers.
    0x80087310:0x3c048016,0x80087320:0x2484c640,
    0x80087324:0x3c03800a,0x80087328:0x24638fcc,
    0x8008732c:0xac830004,
    0x80087348:0x3c03800a,0x8008734c:0x24639c9c,
    0x80087350:0xac830010,
    # Dispatcher loads the current byte opcode and invokes the registered handler.
    0x8006b8e8:0x3c028014,0x8006b8ec:0x8c42bf78,
    0x8006b8f0:0x3c038016,0x8006b8f4:0x90420000,
    0x8006b8f8:0x2463c640,0x8006b8fc:0x00021080,
    0x8006b900:0x00431021,0x8006b904:0x8c420000,
    0x8006b908:0x00000000,0x8006b90c:0x0040f809,
    0x8006b910:0x00000000,
    # Both screen handlers render selected original text templates.
    0x800994ac:0x0c01c5c8,0x800994b0:0x24040001,
    0x8009a4ac:0x0c01c5c8,0x8009a4b0:0x24040008,
    0x80071754:0x3c048003,0x80071758:0x8c844044,
    0x80071778:0x0c01a5ef,

    # First UI caller (function 80098fcc), plus neighboring pilot-name anchor.
    0x800992d8:0x3c028014,0x800992dc:0x8c42bd30,
    0x800992e0:0x00002021,0x800992e4:0x90460002,
    0x800992e8:0x0c01c710,0x800992ec:0x00802821,
    0x80099360:0x3c028014,0x80099364:0x8c42bd30,
    0x80099368:0x240500ff,0x8009936c:0x94440000,
    0x80099374:0x2484f100,0x80099378:0x0c01c63f,
    # Independent pilot-details caller (function 80099c9c).
    0x80099fc4:0x3c028014,0x80099fc8:0x8c42bd30,
    0x80099fcc:0x00002021,0x80099fd0:0x90460002,
    0x80099fd4:0x0c01c710,0x80099fd8:0x00802821,
    # Number wrapper's ordinary zero-flag path.
    0x80071c54:0x308200f0,0x80071c5c:0x00029102,
    0x80071cc8:0x30850008,0x80071ccc:0x30910007,
    0x80071cd4:0x324300ff,0x80071cd8:0x10600025,
    0x80071d70:0x10a00004,0x80071d74:0x27a40010,
    0x80071d84:0x3c058014,0x80071d88:0x24a5bd6c,
    0x80071d8c:0x0c042a08,0x80071d90:0x00000000,
    0x80071d94:0x02202021,0x80071d98:0x0c01cb77,
    0x80071d9c:0x27a50010,0x80071dd4:0xa2020000,
    0x80071de0:0x0c01cab3,
    # Long and decimal switch-table entries, argument fetch, decimal loop.
    0x80054234:0x8010aaf0,0x80054214:0x8010ab28,
    0x8010a824:0xafa60008,0x8010a838:0x27a20258,
    0x8010aaf8:0x34420040,0x8010ab30:0x8c440000,
    0x8010ab58:0x04810004,0x8010ac10:0x3c05cccc,
    0x8010ac14:0x34a5cccd,0x8010ac18:0x00850019,
    0x8010ac24:0x00004010,0x8010ac28:0x000818c2,
    0x8010ac2c:0x00031080,0x8010ac30:0x00431021,
    0x8010ac34:0x00021040,0x8010ac38:0x00821023,
    0x8010ac3c:0x24420030,0x8010ac40:0x00602021,
    0x8010ac44:0x1480fff4,0x8010ac48:0xa2220000,
    # Zero-style glyph conversion: c -> (c - 0x30)*1 + 0x30.
    0x80072df8:0x24060030,0x80072e50:0x24040001,
    0x80072e90:0x2442ffd0,0x80072e94:0x00440018,
    0x80072e98:0x00004012,0x80072ea0:0x00e81021,
    0x80072ebc:0xa0a20000,
    # Ring-buffer output copies glyph byte v1, increments pointers only.
    0x80072b60:0x90830000,0x80072bb4:0x24420001,
    0x80072bc4:0x24840001,0x80072bd4:0xa0430000,
}

def decimal_replay(n):
    """Replay AC10..AC7C for an unsigned byte; minimum precision is one."""
    digits = []
    while n:
        q = ((n * 0xcccccccd) >> 32) >> 3
        digits.append(chr(n - 10*q + 0x30))
        n = q
    return ''.join(reversed(digits)) or '0'

def inspect(path):
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    assert digest == EXPECTED_SHA256, digest
    assert blob[:8] == b'PS-X EXE'
    failures = []
    for address, expected in WORDS.items():
        got = struct.unpack_from('<I',blob,address-RAM_FILE_DELTA)[0]
        if got != expected:
            failures.append({'address':hex(address),'expected':hex(expected),'got':hex(got)})
    assert not failures, failures
    assert blob[0x8013bd6c-RAM_FILE_DELTA:0x8013bd70-RAM_FILE_DELTA] == b'%ld\0'
    assert blob[0x8013bca0-RAM_FILE_DELTA:0x8013bcac-RAM_FILE_DELTA] == bytes(12)
    u32=lambda a:struct.unpack_from('<I',blob,a-RAM_FILE_DELTA)[0]
    assert u32(0x80034044)==0x80034048
    templates=[]
    for index,address,label in [(1,0x80035241,0x800352aa),(8,0x800354c6,0x80035503)]:
        entry=0x80034048+4*index
        assert (entry+u32(entry))&0xffffffff==address
        assert blob[label-RAM_FILE_DELTA:label-RAM_FILE_DELTA+3]==bytes.fromhex('dbc8da')
        templates.append({'index':index,'address':hex(address),'level_label_address':hex(label),
            'label':'レベル','glyphs':'DB C8 DA',
            'label_reading_source':'Previously bitmap-verified sparse mapping in name-mapping/scripts/inspect_names.py'})
    for n in range(256):
        out = decimal_replay(n)
        assert out == str(n), (n,out)
        assert ''.join(chr((ord(c)-48)*1+48) for c in out) == out
    return {
      'source_sha256':digest,
      'checked_instruction_or_table_words':len(WORDS),
      'format_address':'0x8013BD6C','format':'%ld',
      'ui_consumers':[
        {'function':'0x80098FCC','load':'0x800992E4','call':'0x800992E8'},
        {'function':'0x80099C9C','load':'0x80099FD0','call':'0x80099FD4'}],
      'input':'lbu effective_pilot[2] from pointer at 0x8013BD30',
      'wrapper':'0x80071C40','decimal_formatter':'0x8010A820',
      'arithmetic_model_test_count':256,
      'numeric_compensation':0,
      'handler_registration':{'table':'0x8015C640','index_1':'0x80098FCC','index_4':'0x80099C9C'},
      'handler_dispatch':'0x8006B8E8..0x8006B910',
      'selected_screen_templates':templates,
      'scope':'Static byte-checked chain and exhaustive byte-domain arithmetic replay; no live-game execution or screenshot.'
    }

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('exe',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=inspect(args.exe)
    text=json.dumps(result,indent=2)+'\n'
    if args.output:args.output.write_text(text)
    print(text,end='')
