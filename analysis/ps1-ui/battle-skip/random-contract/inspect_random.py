#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only hash/field gate for one fixed PS1 EXE, BIOS and restored RAM.
No game/BIOS byte ranges, user paths, or memory dumps appear in the result.
"""
import argparse, hashlib, json, struct
from pathlib import Path
EXE_SHA='c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BIOS_SHA='23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f'

def need(condition,message):
    if not condition: raise ValueError(message)
def u32(blob,offset):return struct.unpack_from('<I',blob,offset)[0]
def sha(blob):return hashlib.sha256(blob).hexdigest()
def signed16(x):return (x&65535)-(65536 if x&32768 else 0)
def step(seed):
    need(type(seed) is int and 0<=seed<2**32,'uint32 seed required')
    state=(seed*1103515245+12345)&0xffffffff
    return state,(state>>16)&0x7fff

def audit(exe,bios,ram):
    need(sha(exe)==EXE_SHA,'original EXE identity mismatch')
    need(sha(bios)==BIOS_SHA,'fixed OpenBIOS identity mismatch')
    need(len(ram)==2**21,'2 MiB restored RAM required')
    need(exe[:8]==b'PS-X EXE','PS-X EXE header required')
    base,n=struct.unpack_from('<II',exe,0x18)
    def ew(a):return u32(exe,a-base+0x800)
    def bw(a):return u32(bios,a-0xbfc00000)
    def fields(w):return (w>>26,(w>>21)&31,(w>>16)&31,w&65535)
    def stub(a,selector):
        op,rs,rt,imm=fields(ew(a));need((op,rs,rt,imm)==(9,0,10,160),'A0 stub vector')
        w=ew(a+4);need(w>>26==0 and (w>>21)&31==10 and w&63==8,'A0 tail-jump')
        need(fields(ew(a+8))==(9,0,9,selector),'A0 delay selector')
    stub(0x8010a7f0,47);stub(0x8010a800,48)
    # The saved RAM vector and dispatcher establish table selection, not a guessed BIOS ABI.
    need(fields(u32(ram,0xa0))==(9,0,8,0x2990),'restored A0 vector')
    need(u32(ram,0xa4)>>26==0 and (u32(ram,0xa4)>>21)&31==8 and u32(ram,0xa4)&63==8,'A0 vector jump')
    need(fields(u32(ram,0x2990))==(15,0,8,0),'dispatch table high')
    need(fields(u32(ram,0x2994))==(9,8,8,0x200),'dispatch table low')
    need(sha(ram[0x2990:0x29b0])=='a2d70cf098a6b5481446fb7daf0c53b5499c3c20aa096104dfd36e86699c4d55','restored dispatcher identity')
    need(u32(ram,0x2bc)==0xbfc062fc and u32(ram,0x2c0)==0xbfc06328,'restored rand/srand slots')
    need(fields(bw(0xbfc062fc))==(15,0,3,1),'rand state base')
    op,rs,rt,imm=fields(bw(0xbfc06300));need((op,rs,rt)==(35,3,4),'rand state load')
    state=(65536+signed16(imm))&0xffffffff;need(state==0x8464,'rand state EA')
    need(fields(bw(0xbfc06318))==(43,3,2,imm),'rand store EA')
    need(fields(bw(0xbfc06328))==(15,0,2,1),'srand state base')
    need(fields(bw(0xbfc06330))==(43,2,4,imm),'srand delay store EA')
    need(sha(bios[0x62fc:0x6334])=='a0d339089a12695b6b007bdceb29e5dc74ad18c937de19658a22be0f2a991d0c','PRNG instruction region')
    calls={}
    for target in [0x8010a7f0,0x8010a800]:
        found=[]
        for off in range(0x800,0x800+n,4):
            w=u32(exe,off);pc=base+off-0x800
            if w>>26==3 and (((pc+4)&0xf0000000)|((w&0x3ffffff)<<2))==target:found.append(f'{pc:08X}')
        calls[f'{target:08X}']=found
    need(calls['8010A800']==['80068FEC'],'direct srand caller gate')
    ranges={}
    for label,start,end in [('game_rand_srand_stubs',0x8010a7f0,0x8010a810),('reseed_branch_and_call',0x80068fc8,0x80069000),('frame_seed_write',0x80068adc,0x80068af4),('seed_query_negative_branch',0x800fcec8,0x800fcee0),('counter_increment',0x800fd798,0x800fd7c8),('counter_init',0x800fd740,0x800fd794)]:
        ranges[label]={'start':f'{start:08X}','end_exclusive':f'{end:08X}','sha256':sha(exe[start-base+0x800:end-base+0x800])}
    return {'schema':'srw3-fixed-openbios-random-static-v1','scope':'fixed original restored RAM; no new guest execution','input_sha256':{'exe':sha(exe),'bios':sha(bios),'ram':sha(ram)},'gates_passed':True,'rand':{'entry':'BFC062FC','state_physical':'00008464','store':'BFC06318','post_store':'BFC0631C','jr':'BFC06320','delay_mask':'BFC06324','return_register':'v0','state_formula':'(state*1103515245+12345) mod 2^32','return_formula':'(state>>16)&32767'},'srand':{'entry':'BFC06328','jr':'BFC0632C','delay_store':'BFC06330','argument':'a0','return_value_defined':False},'restore_seed_matches_game_source':u32(ram,state)==u32(ram,0x13c020),'direct_jal_candidates_not_reachability':calls,'range_hash_gates':ranges,'bios_rand_srand_range_sha256':sha(bios[0x62fc:0x6334])}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('exe',type=Path);ap.add_argument('bios',type=Path);ap.add_argument('ram',type=Path);ap.add_argument('--output',type=Path);a=ap.parse_args()
    inputs=[a.exe,a.bios,a.ram];data=[p.read_bytes() for p in inputs];r=audit(*data)
    need([p.read_bytes() for p in inputs]==data,'inputs changed during inspection')
    text=json.dumps(r,ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(text)
    else:print(text,end='')
