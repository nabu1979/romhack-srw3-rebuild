#!/usr/bin/env python3
# Private authored source review; no new license grant.
import hashlib, json, re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=0x8000f800

def verify(root=ROOT, mutate=None):
    pins=json.loads((HERE/'source-pins.json').read_text());checks=0
    def need(ok,label):
        nonlocal checks
        checks+=1
        if not ok:raise ValueError(label)
    for name,digest in pins['files'].items():need(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,'source '+name)
    boot=(root/'private/project/disc/SLPS_025.30').read_bytes()
    if mutate:boot=mutate(boot)
    def data(a,n):
        need(BASE<=a and 0<=n and a-BASE+n<=len(boot),'bounds')
        return boot[a-BASE:a-BASE+n]
    def word(a):return int.from_bytes(data(a,4),'little')
    def cmd(a,*parts):need(tuple(data(a,len(parts)))==parts,'command')
    def rel(a,target,width=2):need(a+int.from_bytes(data(a,width),'little',signed=True)==target,'relative target')
    def imm(a,op,rs,rt,v):
        w=word(a);need((w>>26,w>>21&31,w>>16&31,w&65535)==(op,rs,rt,v&65535),'instruction fields '+hex(a)+' actual '+str((w>>26,w>>21&31,w>>16&31,w&65535)))
    def calls(a,z):
        result=[]
        for p in range(a,z,4):
            w=word(p)
            if w>>26==3:result.append((p,((p+4)&0xf0000000)|((w&0x3ffffff)<<2)))
            need(not(w>>26==0 and w&63==9),'no indirect call in cursor handlers')
        return result
    for span in pins['boot_spans']:
        a,z=int(span['begin'],16),int(span['end_exclusive'],16)
        need(hashlib.sha256(data(a,z-a)).hexdigest()==span['sha256'],'span '+span['name'])
    need(word(0x8011dc08+0x84*4)==0x800887d8,'84 dispatch')
    for i,target in enumerate((0x8008881c,0x80088870,0x800889a8,0x800889e0)):
        need(word(0x801225ac+4*i)==target,'cursor subdispatch')
    need(calls(0x8008881c,0x80088e94)==[(0x80088e50,0x80076940)],'sole cursor helper')
    need(calls(0x80076940,0x80076b94)==[],'scroll helper has no calls')
    # Each writer base is the literal cursor struct, the unchanged CPU stack,
    # or one of the two display words. Full span pins bind the intervening flow.
    imm(0x8008882c,15,0,2,0x8015);imm(0x80088830,9,2,2,984)
    imm(0x800888cc,15,0,6,0x8015);imm(0x800888d0,9,6,6,984)
    imm(0x800889b0,15,0,2,0x8015);imm(0x800889c4,9,2,2,984)
    imm(0x800889bc,43,1,4,-16520) # 84/02 advances the original operand once.
    imm(0x800889e4,15,0,5,0x8015);imm(0x800889e8,9,5,6,984)
    imm(0x80076b70,43,1,2,-16268);imm(0x80076b88,43,1,2,-16264)
    # Exact finite 119C0 context-zero branch and cursor loop.
    cmd(0x800119c0,0x12);rel(0x800119c3,0x800119c5)
    cmd(0x800119c5,0x85,3,1);rel(0x800119c8,0x800119f2)
    cmd(0x800119f2,0x0a,1,0);cmd(0x800119f5,0x84,0);cmd(0x800119f7,0x52,0,1,0x7e)
    target=[0x11a15]*4+[0x11a7b,0x11a7e,0x11a87,0x11a87,0x11a81,0x11a84,0x11a81,0x11a84,0x11a15]
    for i,t in enumerate(target):rel(0x800119fb+2*i,0x80000000+t)
    cmd(0x80011a15,0x52,0,0,0x60)
    for i,t in enumerate([0x11a23,0x11a37,0x11a4b,0x11a55,0x119c0]):rel(0x80011a19+2*i,0x80000000+t)
    for a in [0x11a23,0x11a37,0x11a4b,0x11a55]:cmd(0x80000000+a,5);rel(0x80000001+a,0x80013a15)
    cmd(0x80013a15,0x52,0,0,8);rel(0x80013a19,0x80013a1f);rel(0x80013a1b,0x80013a23);rel(0x80013a1d,0x80013a23)
    cmd(0x80013a1f,0x84,2,4,4);cmd(0x80013a23,8)
    for a,x,y in [(0x11a30,255,0),(0x11a44,1,0),(0x11a4e,0,255),(0x11a58,0,1),(0x11a5f,255,255),(0x11a66,255,1),(0x11a6d,1,255),(0x11a74,1,1)]:cmd(0x80000000+a,0x84,1,x,y)
    for a,value in [(0x11a7b,1),(0x11a7e,0),(0x11a81,2),(0x11a84,3)]:cmd(0x80000000+a,0x11,value,8)
    cmd(0x80011a87,0x84,3);cmd(0x80011a89,3);rel(0x80011a8a,0x800119c0)
    # Menu selection is a mapped halfword, not its visible screen row.
    need(word(0x80122760+2*4)==0x80093bc4,'89/02 writer')
    imm(0x80093bd0,35,3,3,-16200);imm(0x80093c0c,36,3,3,-16084)
    imm(0x80093c10,9,2,2,30112);imm(0x80093c4c,9,5,5,-16212)
    # Check writer instruction by destination, independently of formula prose.
    imm(0x80093c78,40,4,2,0)
    # Original automatic/default response computation is retained, not reimplemented.
    need(word(0x80122760+3*4)==0x80093c88,'89/03 response dispatcher')
    for a in (0x80093f98,0x80093fc0,0x800940e8,0x80094110,0x800941a0,0x800941cc):imm(a,40,1,2,-16211)
    for a in (0x8009420c,0x80094228,0x8009423c):imm(a,40,1,2,-16260)
    imm(0x8009424c,40,1,0,-16260)
    cmd(0x80011d14,0x89,3);cmd(0x80011d16,0x53,0,10)
    imm(0x80087390,15,0,3,0x800a);imm(0x80087394,9,3,3,-19896);imm(0x80087398,43,4,3,40)
    # Non-player target branches retain the original root, not selected-target identity.
    cmd(0x80011d1c,0x85,1)
    for a,t in [(0x11d1e,0x11d26),(0x11d20,0x11d39),(0x11d22,0x11d26),(0x11d24,0x11d26),
                (0x11d2b,0x11d36),(0x11d2d,0x11d33),(0x11d2f,0x11d36),(0x11d31,0x11d36)]:rel(0x80000000+a,0x80000000+t)
    cmd(0x80011d26,0x82,3,1);cmd(0x80011d29,0x85,1);cmd(0x80011d33,3);rel(0x80011d34,0x80011dc7)
    cmd(0x80011dc7,0x0a,1,0);cmd(0x80011dca,0x52,0,0,0x10)
    for a,t in [(0x11dce,0x11dfb),(0x11dd0,0x11dd4),(0x11dd2,0x11dc7)]:rel(0x80000000+a,0x80000000+t)
    return {'schema':'normal-target-response-source-v1','checks':checks,'guest_execution':False,'runtime_capture':False,'native_ready':False,'response_selection_retained':True}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
