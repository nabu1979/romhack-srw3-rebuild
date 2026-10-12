# SPDX-License-Identifier: MIT
"""Narrow original bytecode call/return contract. Does not emit game code bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

EXE_SHA256='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'

def decode_call(read, address):
    opcode=read(address,1)[0]
    if opcode not in (5,6):
        raise ValueError('Not a supported call opcode')
    width={5:2,6:4}[opcode]
    operand=address+1
    displacement=int.from_bytes(read(operand,width),'little',signed=True)
    return {'call':address,'opcode':opcode,'operand':operand,'width':width,'signed_displacement':displacement,
            'target':operand+displacement,'return':operand+width}

def inspect(base):
    base=Path(base)
    path=base/'private/inputs/ps1-extracted/boot.exe'
    exe=path.read_bytes()
    if hashlib.sha256(exe).hexdigest()!=EXE_SHA256:
        raise ValueError('Wrong original executable')
    load,size=struct.unpack_from('<II',exe,0x18)
    def read(a,n):
        off=a-load+0x800
        if off<0x800 or off+n>0x800+size:
            raise ValueError('Outside original payload')
        return exe[off:off+n]
    calls=[decode_call(read,a) for a in (0x80011e5c,0x80011e61)]
    expected=[(6,4,25999,0x800183ec,0x80011e61),(5,2,6652,0x8001385e,0x80011e64)]
    for c,e in zip(calls,expected):
        if tuple(c[k] for k in ('opcode','width','signed_displacement','target','return'))!=e:
            raise ValueError('Call contract mismatch')
    saved=[]
    for root in sorted((base/'battle-handoff/private').glob('battle*')):
        number=int(root.name[6:8])
        if not 24<=number<=30:
            continue
        ram=(root/'final.ram').read_bytes()
        if len(ram)!=0x200000:
            raise ValueError('Not full RAM')
        def u32(a):return struct.unpack_from('<I',ram,a&0x1fffff)[0]
        depth=u32(0x8013bf98)
        if not 1<=depth<=16:
            raise ValueError('Invalid VM depth')
        stack=[u32(0x80150d08+4*i) for i in range(depth)]
        expected_return=0x80011e61 if number<30 else 0x80011e64
        if expected_return not in stack or (number==30 and 0x80013861 not in stack):
            raise ValueError('Saved VM stack disagrees')
        saved.append({'run':root.name,'ram_sha256':hashlib.sha256(ram).hexdigest(),'vm_parameter':u32(0x8013bf78),'opcode':u32(0x8013bf7c),'depth':depth,'return_stack_sha256':hashlib.sha256(json.dumps(stack,separators=(',',':')).encode()).hexdigest(),'expected_return_present':True})
    if len(saved)!=7:
        raise ValueError('Expected all seven original animation/map-return saved states')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=EXE_SHA256:
        raise ValueError('Original changed')
    return {'source_exe_sha256':EXE_SHA256,'calls':calls,'saved_states':saved,'correction':'80011E5C calls animation root 800183EC. 80011E61 calls map-return root 8001385E. The latter must be preserved.','new_dynamic_runs':0}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    result=json.dumps(inspect(a.base),indent=2)+'\n'
    if a.output:
        with a.output.open('x') as f:f.write(result)
    else:print(result,end='')
