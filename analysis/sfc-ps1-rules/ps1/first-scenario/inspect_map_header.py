# SPDX-License-Identifier: MIT
"""Decode only the first 12 output bytes of selector-1's map block 0.

No terrain or artwork is emitted. The two boundary fields are not assigned an
inclusive/exclusive convention or converted into a displayed map size.
"""
import argparse
from pathlib import Path
from inspect_selector1 import EXE_SHA, EXE_SIZE, archive_block, sha, safe_output, u32
from effective_address import lui_memory_address
MAP_SHA='e5f4c77348691aed14ea62a8014f70f69f7eac096bc37e76ac90e5cb343b94b0'

def prefix12(data):
    p=0;control=0;left=0;out=bytearray()
    def byte():
        nonlocal p
        if p>=len(data):raise ValueError('Compressed input exhausted')
        v=data[p];p+=1;return v
    def bit():
        nonlocal control,left
        if not left:control=byte();left=8
        v=(control>>7)&1;control=(control<<1)&255;left-=1;return v
    while len(out)<12:
        if bit():out.append(byte());continue
        if bit():
            pair=(byte()<<8)|byte();offset=(pair>>3)-8192;length=pair&7
            if length:length+=2
            else:
                length=byte()
                if not length:raise ValueError('Terminated before 12-byte header')
                length+=1
        else:
            length=2*bit()+bit()+2;offset=byte()-256
        if not -len(out)<=offset<0:raise ValueError('Back-reference before output')
        for _ in range(length):
            out.append(out[offset])
            if len(out)==12:break
    return bytes(out),p

def inspect(exe,m):
    if (len(exe),sha(exe))!=(EXE_SIZE,EXE_SHA) or (len(m),sha(m))!=(296600,MAP_SHA):
        raise ValueError('Unestablished input revision')
    word=lambda a:u32(exe,a-0x8000f800)
    gates={0x80086250:0x24040001,0x80086298:0x90460010,0x800862ac:0x24c6ffff,
           0x800862c0:0x3484004a,0x800862c4:0x0c01514e,
           0x8008630c:0x92820000,0x80086314:0xa2020004,
           0x80086318:0x92820001,0x80086324:0xa2020005,
           0x800546b0:0x30e20100,0x80054700:0x000610c2,0x80054704:0x2403e000,
           0x8005470c:0x30c60007,0x80054718:0x24c60002,0x800547dc:0x24c60002,
           0x800a5464:0x904203dc,0x800a5488:0x90420000,
           0x800a54f4:0x904203dd,0x800a54d8:0x90620000,0x800a54b4:0x90420001}
    for a,w in gates.items():
        if word(a)!=w:raise ValueError('Map consumer gate mismatch')
    audits=[]
    for a,z,expected in [(0x800a5460,0x800a5464,0x801503dc),
                         (0x800a54f0,0x800a54f4,0x801503dd)]:
        actual=lui_memory_address([word(p) for p in range(a,z+4,4)])
        if actual!=expected:raise ValueError('Boundary-field address mismatch')
        audits.append({'start':hex(a),'end':hex(z),'effective_address':hex(actual)})
    filename=word(0x8011d13c)-0x8000f800
    if exe[filename:filename+11]!=b'\\3_MAP.BIN\0':raise ValueError('File1 identity mismatch')
    a,z=archive_block(m,0);head,used=prefix12(m[a+0x4a:z])
    if (a,z,head[10],head[11])!=(0x378,0x952,26,27):raise ValueError('Map0 header changed')
    return {'input_sha256':{'exe':EXE_SHA,'map':MAP_SHA},'file_id':1,
            'filename':'\\3_MAP.BIN','scenario_selector':1,'map_state_field':'state+0x10',
            'map_state_value':1,'archive_index':0,
            'block':{'start':hex(a),'end_exclusive':hex(z),'length':z-a,'sha256':sha(m[a:z])},
            'compressed_header_offset':hex(a+0x4a),'compressed_bytes_consumed':used,
            'decoded_prefix_length':12,'decoded_prefix_sha256':sha(head),
            'boundary_fields':{'decoded_offset_0A_x':26,'decoded_offset_0B_y':27,
                               'x_global':'0x801503dc','y_global':'0x801503dd'},
            'consumer_semantics':'Field 0A substitutes for a unit x coordinate, and field 0B for y, in the unlimited-range branch (sentinel99).',
            'size_status':'Boundary values only; width/height versus inclusive maximum coordinate convention not established',
            'instruction_gates':{hex(a):hex(w) for a,w in gates.items()},
            'effective_address_audits':audits,
            'decoder_span':{'start':'0x80054538','end_exclusive':'0x80054824',
                            'sha256':sha(exe[0x80054538-0x8000f800:0x80054824-0x8000f800])},
            'limits':['Stops after 12 output bytes; no terrain or map payload extraction',
                      'No new emulator run or general decompression correctness claim',
                      'Original decoder literal-run optimization is represented by equivalent per-bit literals']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe');p.add_argument('map');p.add_argument('--output',required=True)
    a=p.parse_args();paths=[Path(a.exe),Path(a.map)];data=[p.read_bytes() for p in paths]
    report=inspect(*data)
    if any(sha(p.read_bytes())!=sha(b) for p,b in zip(paths,data)):raise RuntimeError('Input changed')
    safe_output(a.output,paths,report);print('PASS: 12-byte map-header analysis; inputs unchanged')

if __name__=='__main__':main()
