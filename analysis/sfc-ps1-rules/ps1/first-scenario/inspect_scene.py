# SPDX-License-Identifier: MIT
"""Bounded selector-1 entry4/continuation evidence, with three named samples.

The entry2 C7 record is reported separately as a byte-pattern candidate because
the display-script path preceding it has not been decoded. No game is executed.
"""
import argparse
import json
from pathlib import Path
import struct
from inspect_selector1 import inspect_bytes, safe_output, sha, u32
from effective_address import lui_memory_address

GATES = {
    0x800c29f8:0x24026003, 0x800c25b8:0x24026002, 0x80086d38:0x24026001,
    0x80087dc4:0x24026002, 0x800883dc:0x24026002, 0x800c25dc:0x24026002,
    0x800c33c8:0x24026003, 0x80088494:0x24620001, 0x8008849c:0xac22bf78,
    0x80088520:0x24026001, 0x800c0678:0x3402f000, 0x800c1d88:0xac626488,
    0x800c1db0:0xac22bf78, 0x800c63e0:0x2442000c, 0x800c63fc:0x24026003,
    0x800c6344:0x90640001, 0x800c6348:0x90650002, 0x800c63bc:0x316601ff,
    0x800c63c0:0x000b3a42, 0x800c6350:0xafa20010, 0x800c61a8:0x30e5003f,
    0x800c6184:0x30a4003f, 0x800c6260:0x24026002, 0x8008bc8c:0x24026002,
    0x800b20d0:0x24050001, 0x800b215c:0x00451021, 0x800b217c:0xacc20000,
    0x800b4f5c:0x24026004, 0x800b7fbc:0x00052a42, 0x800b7fcc:0x321001ff,
    0x800b49cc:0xa4510000, 0x800b49d0:0xa0500002, 0x800b4b9c:0x94420000,
    0x800ca598:0x90a20010, 0x80086250:0x24040001, 0x80086298:0x90460010,
    0x800862ac:0x24c6ffff,
}
# Includes subopcode in argument length. 82/02 advances BF78 by one in its
# handler before return 6001; treating the return alone as the length is wrong.
PREFIX = [
    (0xc4,15,3,0x800c29bc), (0xc4,0,2,0x800c2598),
    (0x80,1,1,0x80086244), (0x80,11,2,0x80087914),
    (0x82,0,2,0x800881ac), (0x0a,None,2,0x80069fe4),
    (0xc4,1,2,0x800c25bc), (0xc0,6,3,0x800c33a4),
    (0x0a,None,2,0x80069fe4), (0x82,0,2,0x800881ac),
    (0x0a,None,2,0x80069fe4), (0x82,2,2,0x80088488),
    (0x0a,None,2,0x80069fe4), (0xe9,None,0,0x800c0664),
]
GLYPHS = {0x11:'ー',0x91:'ア',0x93:'イ',0x9a:'カ',0x9b:'ガ',0x9c:'キ',
          0xa8:'ス',0xaf:'ダ',0xb7:'ト',0xbd:'ノ',0xc5:'ブ',0xc8:'ベ',
          0xca:'ホ',0xcf:'ム',0xd2:'ャ',0xd8:'ラ',0xdc:'ロ',0xdd:'ワ',0xdf:'ン'}

def fixed_walk(data, start, rules):
    rows=[]; p=start
    for op, sub, argc, handler in rules:
        if data[p] != op or (sub is not None and data[p+1] != sub):
            raise ValueError('Bounded command sequence mismatch')
        rows.append({'offset':hex(p), 'opcode':hex(op), 'subopcode':sub,
                     'effective_argument_advance':argc, 'handler':hex(handler)})
        p += 1 + argc
    return p, rows

def placements(data, opcode, stride, end):
    if data[opcode] != 0xca or (data[opcode+1],stride) not in ((1,4),(2,12)):
        raise ValueError('Unexpected placement command')
    p=opcode+(3 if stride==12 else 2); first=p; rows=[]
    while p+2 <= end:
        if data[p] == 255 or data[p+1] == 255:
            return rows, p+2, sha(data[first:p+2])
        if len(rows) >= 32 or p+stride > end:
            raise ValueError('Placement bound exceeded')
        if stride==4:
            rows.append({'offset':hex(p), 'x':data[p]&63, 'y':data[p+1]&63,
                         'mode_bits':data[p+1]&192,
                         'pilot_key':int.from_bytes(data[p+2:p+4],'little')})
        else:
            pilot, robot=struct.unpack_from('<HH',data,p+2)
            rel=struct.unpack_from('<h',data,p+7)[0]
            rows.append({'offset':hex(p),'x':data[p],'y':data[p+1],
                         'pilot_key':pilot&511,'level_argument':pilot>>9,
                         'robot_id':robot&511,
                         'relative_aux_target':hex(p+7+rel) if rel else None})
        p+=stride
    raise ValueError('No sentinel within block')

def inspect(exe,sce):
    structure=inspect_bytes(exe,sce)
    word=lambda a:u32(exe,a-0x8000f800)
    for address,expected in GATES.items():
        if word(address)!=expected: raise ValueError('Consumer gate mismatch')
    audits=[]
    for a,z,expected in [(0x800c1d6c,0x800c1d88,0x80156488),
                         (0x800c1dac,0x800c1db0,0x8013bf78),
                         (0x800c62a8,0x800c62ac,0x8013bf78),
                         (0x800b4b7c,0x800b4b80,0x8013bd38),
                         (0x80086270,0x80086274,0x8013bd3c)]:
        actual=lui_memory_address([word(p) for p in range(a,z+4,4)])
        if actual!=expected: raise ValueError('Effective address mismatch')
        audits.append({'start':hex(a),'last':hex(z),'effective_address':hex(actual)})
    start=int(structure['entries'][4]['file_offset'],16)
    end=int(structure['block']['end_exclusive'],16)
    p,walk=fixed_walk(sce,start,PREFIX)
    if p!=0x33b9: raise ValueError('Entry4 continuation changed')
    enemy, p2, enemy_sha=placements(sce,p,12,end)
    p3,bridge=fixed_walk(sce,p2,[(0x90,2,2,0x8008bbc4),(0xe1,None,1,0x800b20b8),(0x0a,None,2,0x80069fe4)])
    allies,after,ally_sha=placements(sce,p3,4,end)
    if (len(enemy),len(allies),p3,after)!=(16,9,0x3486,0x34ae):
        raise ValueError('Selected scene structure changed')
    def name(root,index,expected):
        base=word(root); slot=base+index*4; a=slot+word(slot)
        raw=exe[a-0x8000f800:a-0x8000f800+32]
        if 255 not in raw: raise ValueError('Unbounded name')
        raw=raw[:raw.index(255)+1]
        text=''.join(GLYPHS[g] for g in raw[:-1])
        if text!=expected: raise ValueError('Selected name changed')
        font=word(0x80037fa0)
        return {'id':index,'name':text,'dictionary_root':hex(root),'address':hex(a),
                'encoded_sha256':sha(raw),'glyph_evidence':[{'code':g,'address':hex(font+g*32),
                    'sha256':sha(exe[font+g*32-0x8000f800:font+g*32-0x8000f800+32])} for g in sorted(set(raw[:-1]))]}
    named=[]
    for pilot,label,robot,robot_label,pattern in [(181,'アムロ',1,'ガンダム',0x3356),
            (152,'ブライト',52,'ホワイトベース',0x335b),(159,'カイ',16,'ガンキャノン',0x3378)]:
        # These 5-byte candidates are deliberately NOT promoted to entry2 CFG.
        if sce[pattern]!=0xc7 or int.from_bytes(sce[pattern+1:pattern+3],'little')!=pilot:
            raise ValueError('Targeted C7 candidate changed')
        packed=int.from_bytes(sce[pattern+3:pattern+5],'little')
        if packed&511 != robot: raise ValueError('C7 robot field changed')
        placed=[r for r in allies if r['pilot_key']==pilot]
        if len(placed)!=1: raise ValueError('Selected placement key not unique')
        named.append({'pilot':name(0x8011e150,pilot,label),'placement':placed[0],
                      'roster_candidate':{'offset':hex(pattern),'robot':name(0x80120760,robot,robot_label),
                       'level_argument':packed>>9,'status':'Consumer semantics verified; entry2 command boundary/call path not established'}})
    spans={}
    for label,a,z in [('entry4_vm_lengths',0x80069af4,0x80069d48),
                     ('continuation_return',0x800c1d6c,0x800c1dbc),
                     ('placement_ca02',0x800c6288,0x800c6418),
                     ('placement_ca01',0x800c6108,0x800c6288),
                     ('pilot_key_lookup',0x800b4b78,0x800b4bcc),
                     ('pilot_to_robot_lookup',0x800ca558,0x800ca624),
                     ('c7_candidate_consumer',0x800b4f00,0x800b4f68),
                     ('c7_pair_builder',0x800b7f88,0x800b80e8),
                     ('map_loader',0x80086244,0x80086328)]:
        spans[label]={'start':hex(a),'end_exclusive':hex(z),'sha256':sha(exe[a-0x8000f800:z-0x8000f800])}
    return {'schema_version':1,'input_sha256':structure['input_sha256'],'selector':1,
       'entry4':{'offset':hex(start),'prefix_commands':walk,
                 'prefix_sha256':sha(sce[start:p]),'return_at':hex(p-1),'continuation_at':hex(p),
                 'contract':'E9 saves next script pointer at 80156488 and returns to its caller; caller must invoke the selected continuation again'},
       'creation_group':{'opcode_offset':hex(p),'records':len(enemy),'record_stride':12,
                         'mode':sce[p+2],'sha256':enemy_sha,'next_opcode_offset':hex(p2),
                         'field_contract':'u8 x,y; u16 pilot key in low9 and level argument in high7; u16 robot ID in low9; auxiliary s16 reference is relative to its own field'},
       'bridge':{'commands':bridge,'call_contract':'E1 calls common script index17 with return at argument pointer+1; following placement requires that call to return'},
       'existing_roster_placement':{'opcode_offset':hex(p3),'records':len(allies),'record_stride':4,
           'flagged_records':sum(bool(r['mode_bits']) for r in allies),'sha256':ally_sha,
           'next_opcode_offset':hex(after),'field_contract':'x=byte0&3F; y=byte1&3F; mode=byte1&C0; u16 pilot key at+2; FF in either coordinate terminates'},
       'named_samples':named,
       'map_selection':{'state_field':hex(0x10),'value':sce[start+6],'loader':hex(0x80086244),
                        'file_id':1,'archive_index_formula':'u8(state+0x10)-1',
                        'selected_index':sce[start+6]-1,'dimensions':'not established from the two supplied files'},
       'unresolved_connections':{
           'normal_root_to_entry4':'Not traced; header resolution and local entry4 boundaries only',
           'entry2_to_c7':'Not established; requires more than one or two extra command families',
           'specific_entry2_blockers':[
               {'offset':'0x326b','opcode':'A2/03','handler':'0x800ef85c','issue':'Conditional argument advance (6001 or 6007)'},
               {'offset':'0x3270','opcode':'A0/08','handler':'0x800ef118','issue':'Signed-byte relative loop'},
               {'offset':'0x3273','opcode':'12','handler':'0x8006a23c','issue':'State-indexed relative branch table'},
               {'offset':'0x32ca','opcode':'A3','issue':'Display payload boundary not integrated into a decoder'},
               {'offset':'0x32f0','opcode':'B3','handler':'0x800ca978','issue':'Common-script call and return not followed'}]},
       'instruction_gates':{hex(a):hex(w) for a,w in GATES.items()},'effective_address_audits':audits,
       'consumer_spans':spans,
       'limits':['Read-only static structure, no new emulator run',
                 'Existing natural trace associates first map with selector1 but contains aggregate VM PCs only',
                 'This report does not establish which continuation calls executed in the natural trace',
                 'Entry2 C7 candidates are not a decoded initial-roster execution path',
                 'Level arguments are encoded values, not independently verified displayed levels',
                 'Speaker/portrait/dialogue IDs remain separate from pilot, robot and roster IDs']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('scenario');p.add_argument('--output',required=True)
    a=p.parse_args(); paths=[Path(a.exe),Path(a.scenario)];data=[p.read_bytes() for p in paths]
    report=inspect(*data)
    if any(sha(p.read_bytes())!=sha(b) for p,b in zip(paths,data)): raise RuntimeError('Input changed')
    safe_output(a.output,paths,report);print('PASS: bounded placement/ID evidence; inputs unchanged')

if __name__=='__main__':main()
