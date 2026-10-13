# SPDX-License-Identifier: MIT
"""Read only two previously identified first-scenario weapon entries.
No code decoding, image parser, complete table export, or native modification.
"""
import argparse
import hashlib
import json
from pathlib import Path

EXE_SHA256='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'

def extract(data):
    if hashlib.sha256(data).hexdigest()!=EXE_SHA256 or data[:8]!=b'PS-X EXE':
        raise ValueError('Require the exact provided original EXE')
    def read(address,width):
        offset=address-0x80010000+0x800
        if type(address) is not int or width not in (1,2,4) or not 0x800<=offset<=min(len(data),0x800+1228800)-width:
            raise ValueError('Read outside verified EXE payload')
        return int.from_bytes(data[offset:offset+width],'little')
    if int.from_bytes(data[0x18:0x1c],'little')!=0x80010000 or int.from_bytes(data[0x1c:0x20],'little')!=1228800:
        raise ValueError('Unexpected load layout')
    def record(pointer,ident):
        base=read(pointer,4);first=read(base,4)
        if first%4 or type(ident) is not int or not 0<=ident<first//4:
            raise ValueError('Record ID outside established offset table')
        entry=base+ident*4;address=(entry+read(entry,4))&0xffffffff
        read(address,1)
        return address
    out=[]
    for robot_id,slot,weapon_id in [(30,0,120),(234,3,869)]:
        robot=record(0x80021458,robot_id);found=[];terminated=False
        for i in range(32):
            p=robot+0x30+4*i;word=read(p,2)
            if word==0:terminated=True;break
            if word>>11==slot:
                if (word&0x7ff)!=weapon_id:raise ValueError('Selected weapon ID changed')
                found.append(p)
        if not terminated or len(found)!=1:raise ValueError('Ambiguous or unterminated selected slot')
        weapon=record(0x8002bd58,weapon_id)
        out.append(dict(robot_id=robot_id,weapon_slot=slot,weapon_id=weapon_id,
            base_en=read(weapon+0x0d,2),base_power=read(weapon+5,2),base_ammo=read(weapon+0x0c,1),
            qualification_byte=read(weapon+0x10,1),list_condition_mask=read(found[0]+2,1)&0xc0,
            equipment_group=read(found[0]+2,1)&0x3f))
    return dict(source_exe_sha256=EXE_SHA256,selected=out,
        scope='Known selected scalar fields only; full eligibility comes from neither zero qualification nor this table alone')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exe',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=a.exe.resolve(strict=True);target=a.output.resolve()
    if target==source or target.exists():raise ValueError('Fresh distinct output required')
    data=source.read_bytes();result=extract(data)
    if source.read_bytes()!=data:raise ValueError('Protected original changed')
    with target.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')

if __name__=='__main__':main()
