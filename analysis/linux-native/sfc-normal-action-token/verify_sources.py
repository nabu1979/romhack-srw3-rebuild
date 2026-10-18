#!/usr/bin/env python3
# Private prototype additions; no new license grant.
import hashlib
import importlib.util
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def verify():
    pins=json.loads((HERE/'source-pins.json').read_text())
    checks=0
    def need(value,label):
        nonlocal checks
        checks+=1
        if not value:raise ValueError(label)
    for name,digest in pins['files'].items():
        need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,'source: '+name)
    boot=(ROOT/'private/project/disc/SLPS_025.30').read_bytes()
    def word(a):
        need(0x8000F800<=a<=0x8000F800+len(boot)-4,'bounds')
        return int.from_bytes(boot[a-0x8000F800:a-0x8000F800+4],'little')
    def imm(a,op,rs,rt,val):
        w=word(a);need((w>>26,w>>21&31,w>>16&31,w&65535)==(op,rs,rt,val&65535),'immediate')
    # 53 first-menu constructor has TWO operand increments, not raw 6003.
    imm(0x8006B8B8,9,5,2,1);imm(0x8006B8C4,43,1,2,-16520)
    imm(0x80087330,15,0,3,0x800A);imm(0x80087334,9,3,3,-27440);imm(0x80087338,43,4,3,8)
    imm(0x80099520,9,2,2,1);imm(0x80099528,43,1,2,-16520)
    imm(0x800997A4,9,0,2,0x6001)
    # Matching source return arity for menu setup, yield, logical-result write.
    imm(0x8006B098,9,0,2,0x6003);imm(0x8006A5C8,13,0,2,0xD002)
    imm(0x8006AF04,9,0,2,0x6001)
    imm(0x8006B7CC,9,2,2,3);imm(0x8006B7D4,13,2,2,0x5000)
    # Actual menu mapping consumed by 51/03, independently of row appearance.
    imm(0x8006AED0,36,3,3,-16084);imm(0x8006AED4,9,2,2,24936)
    imm(0x8006AEE4,9,2,2,9824);imm(0x8006AEF4,9,2,2,1)
    imm(0x8006AEFC,40,1,2,-16131)
    for name in ('sfc-normal-firstmenu-action-plan','sfc-normal-attack-selection-plan'):
        p=ROOT/'public'/name/'verify_sources.py';spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        verified=m.verify();need(verified['checks']==(300 if 'firstmenu' in name else 333),'prior exact source graph')
    return {'checks':checks,'firstmenu_source_checks':300,'attack_source_checks':333,'native_ready':False,'guest_execution':False}
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
