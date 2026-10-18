#!/usr/bin/env python3
"""Read-only, pinned ordinary-card/PST comparison. No repair or guest execution."""
import functools
import hashlib
import json
from pathlib import Path
import struct
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CARD_SIZE = 131072
SYS_NAME = b'BISLPS-02530SRW3SYS'

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def checksum(payload):
    require(len(payload) == 0x1e80, 'SYS payload length')
    # 57F20 initializes these four words before summing the same buffer.
    data = bytearray(payload)
    data[0x200:0x208] = struct.pack('<4H', 0, 65535, 0, 65535)
    total = sum(data) & 65535
    xor = functools.reduce(lambda a, b: a ^ b, data, 0)
    return [total, total ^ 65535, xor, xor ^ 65535]

def card(data):
    require(len(data) == CARD_SIZE and data[:2] == b'MC', 'raw card geometry/magic')
    entries = []
    for block in range(1, 16):
        frame = data[block*128:(block+1)*128]
        require(functools.reduce(lambda a,b: a ^ b, frame, 0) == 0, 'directory checksum')
        entries.append({'block':block, 'status':frame[0],
                        'length':int.from_bytes(frame[4:8], 'little'),
                        'next':int.from_bytes(frame[8:10], 'little'),
                        'name':frame[10:31].split(b'\0',1)[0].decode('ascii', errors='backslashreplace')})
    # Inspect block 1 as evidence only. Never treat an SC signature as a file.
    payload = data[8192:8192+0x1e80]
    stored = list(struct.unpack_from('<4H', payload, 0x200))
    sys_entries = [e['block'] for e in entries if e['status'] == 0x51 and e['name'] == SYS_NAME.decode()]
    return {'sha256':sha(data), 'directory':entries, 'sys_first_blocks':sys_entries,
            'all_directory_free':all(e['status'] == 0xa0 for e in entries),
            'block1':{'sc_signature':payload[:2] == b'SC',
                      'is_named_sys_file':1 in sys_entries,
                      'continue_marker_218':payload[0x218],
                      'stored_checksum':stored, 'computed_checksum':checksum(payload),
                      'checksum_valid':stored == checksum(payload),
                      'prior_checksum_u32_208':list(struct.unpack_from('<4I', payload, 0x208)),
                      'payload_sha256':sha(payload)}}

def state_ram(data):
    require(len(data) >= 36, 'state header')
    header = struct.unpack_from('<9I', data)
    require(header[0] == 0x50535842 and header[1] == 9 and header[7] == 19, 'pinned state geometry')
    pos = 36
    sections = {}
    for _ in range(header[7]):
        require(pos + 16 <= len(data), 'section header')
        tag, flags, length = struct.unpack_from('<IIQ', data, pos)
        pos += 16
        require(tag not in sections and flags in (0,1), 'section duplicate/flags')
        require(length <= len(data)-pos, 'section length')
        raw = data[pos:pos+length]
        pos += length
        if flags:
            require(len(raw) >= 4, 'compressed length')
            size, = struct.unpack_from('<I', raw)
            require(size <= 8*1024*1024, 'inflate bound')
            stream = zlib.decompressobj()
            result = stream.decompress(raw[4:], size+1)
            require(stream.eof and not stream.unused_data and not stream.unconsumed_tail and len(result) == size, 'inflate framing')
            raw = result
        sections[tag] = raw
    require(pos == len(data), 'state trailing bytes')
    require(2 in sections and len(sections[2]) == 0x200000, 'RAM section')
    return sections[2]

def saved_rifle_fields(data):
    view = card(data)
    require(view['sys_first_blocks'] == [1] and view['block1']['checksum_valid'], 'qualified SYS file required')
    payload = data[8192:8192+0x1e80]
    rows = [[0]*18 for _ in range(74)]
    row, col, offset = 0, 0, 0x314
    while row < 74:
        require(offset < 0x5f8, 'ammo compressed region')
        value = payload[offset]
        offset += 1
        if value == 255:
            row += 1
            col = 0
        else:
            require(col < 18, 'ammo row overflow')
            rows[row][col] = value
            col += 1
    actors = []
    for slot, expected_row, robot in [(10,0,1),(62,22,224)]:
        record = payload[0x5f8+16*slot:0x5f8+16*(slot+1)]
        index = record[2]
        require(index == expected_row, 'actor robot row')
        mech = payload[0x1008+30*index:0x1008+30*(index+1)]
        require(int.from_bytes(mech[:2], 'little') == robot, 'robot identity')
        actors.append({'actor_slot':slot, 'robot_row':index, 'robot_id':robot,
                       'hp':int.from_bytes(mech[22:24], 'little'),
                       'en':int.from_bytes(mech[24:26], 'little'),
                       'ammo_row':rows[slot]})
    return {'card_sha256':sha(data), 'actors':actors, 'compressed_ammo_end':hex(offset)}

def changed_ranges(a, b):
    require(len(a) == len(b), 'comparison lengths')
    result = []
    for i, (x,y) in enumerate(zip(a,b)):
        if x == y:
            continue
        if result and result[-1][1] == i:
            result[-1][1] = i+1
        else:
            result.append([i,i+1])
    return [{'start':hex(a0), 'end_exclusive':hex(z), 'before':a[a0:z].hex(), 'after':b[a0:z].hex()} for a0,z in result]

def main():
    evidence = json.loads((HERE/'source-evidence.json').read_text())
    raw = {}
    for name, expected in evidence['files'].items():
        data = (ROOT/name).read_bytes()
        require(sha(data) == expected, 'source mismatch: '+name)
        raw[name] = data
    names = ['private/sfc-gundam-rifle-native-run006/first-save-card-copy/card1.mcd',
             'private/sfc-gundam-rifle-native-run006/saves/card1.mcd',
             'private/run009/saves/card1.mcd']
    results = {name:card(raw[name]) for name in names}
    ram_name = 'private/sfc-gundam-rifle-native-run006/saves/openbios/state_8013C000_slot10.pst'
    ram = state_ram(raw[ram_name])
    cached = ram[0x4e28:0x4e48]
    baseline = raw[names[2]][128:160]
    require(cached == baseline, 'cached first TOC differs from baseline first entry')
    require(cached != raw[names[0]][128:160], 'expected blank-card/cache mismatch absent')
    out = {'schema':'srw-card-static-comparison-v1', 'guest_executed':False,
           'cards_written':False, 'cards':results,
           'first_to_second':changed_ranges(raw[names[0]],raw[names[1]]),
           'ordinary_save_controls':{n:saved_rifle_fields(raw[n]) for n in [
               'private/run009/saves/card1.mcd',
               'private/sfc-gundam-rifle-native-run007/saves/card1.mcd',
               'private/sfc-gundam-rifle-cold004/saves/card1.mcd']},
           'pst':{'path':ram_name, 'sha256':sha(raw[ram_name]),
                  'cached_toc_first_entry_cpu':'80004e28', 'cached_entry_sha256':sha(cached),
                  'cached_entry_matches_baseline_directory_first32':True,
                  'cached_entry_matches_new_card_directory_first32':False,
                  'no_card_image_section_in_pinned_19_section_schema':True},
           'conclusion':'Both new cards contain a checksum-valid block1 payload but no allocated SYS directory entry; the saved RAM TOC describes baseline SYS. This is static evidence, not a captured runtime branch.'}
    for name, expected in evidence['files'].items():
        require(sha((ROOT/name).read_bytes()) == expected, 'input changed: '+name)
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main()
