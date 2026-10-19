#!/usr/bin/env python3
# Private authored offline source test; no new license grant.
"""Original instructions over synthetic RAM. No game, save or guest capture."""
import hashlib,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from concrete_source import Machine,boot_source
SCRIPT=0x80012779
ACCEPTED=(0,1,3,4,5,6,7)
SPANS=((0x80089098,0x800890dc),(0x80089728,0x80089740),
       (0x80069af4,0x80069b20),(0x80069bfc,0x80069c48))

def continue_original(m,raw):
    m.r=[0]*32;m.r[2]=raw;m.r[16]=0x80010490;m.r[28]=0x8013bcf0
    m.r[29]=0x801ff000;m.pending=None;m.stores=[];m.steps=0;pc=0x80069af4
    while pc!=0x80069ad4:
        if m.steps>=100:raise ValueError('finite main continuation budget')
        target=m.instruction(pc)
        if target is None:pc+=4
        else:m.instruction(pc+4,True);pc=target
    if m.pending:raise ValueError('unconsumed original load')

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name,digest in json.loads((HERE/'source-pins.json').read_text())['files'].items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
                raise ValueError('source identity '+name)
        cls.boot=boot_source()
    def machine(self,value):
        m=Machine(self.boot,SPANS);m.put(0x8013bf78,SCRIPT+1)
        m.put(0x8013bf7c,0x85);m.put(0x8013c048,value,1)
        return m
    def test_leaf_all_byte_values_no_store(self):
        for value in range(256):
            m=self.machine(value);before=bytes(m.mem)
            self.assertEqual(m.call(0x80089728),0x5001|(value<<1))
            self.assertEqual(bytes(m.mem),before);self.assertEqual(m.stores,[])
            self.assertEqual(m.get(0x8013bf78),SCRIPT+1)
    def test_real_primary_subdispatch_all_byte_values(self):
        for value in range(256):
            m=self.machine(value);before=bytearray(m.mem)
            self.assertEqual(m.get(0x8011dc08+0x85*4),0x80089098)
            self.assertEqual(m.get(0x801225c8+8*4),0x80089728)
            self.assertEqual(m.call(0x80089098),0x5001|(value<<1))
            before[0x1feff8:0x1feffc]=(0xf0000000).to_bytes(4,'little')
            self.assertEqual(m.mem,before)
            self.assertEqual(m.stores,[(0x800890a8,0x801feff8,4)])
            self.assertEqual(m.get(0x8013bf78),SCRIPT+1)
            self.assertEqual(m.r[29],0x801ff000)
    def test_eight_bounded_main_continuations(self):
        for value in range(8):
            m=self.machine(value);raw=m.call(0x80089098)
            before=bytearray(m.mem);m.put(0x8013bfa0,99);before[0x13bfa0:0x13bfa4]=(99).to_bytes(4,'little')
            continue_original(m,raw)
            target=0x80012790 if value in ACCEPTED else 0x8001278b
            self.assertEqual(m.get(0x8013bf78),target+1)
            self.assertEqual(m.get(0x8013bf7c),8 if value in ACCEPTED else 0x8e)
            self.assertEqual(m.get(0x8013bfa0),0)
            expected=[(0x80069c04,0x8013bfa0,4),(0x80069c0c,0x8013bf78,4),
                      (0x80069c2c,0x8013bf78,4),(0x80069c38,0x8013bf78,4),
                      (0x80069c3c,0x8013bf7c,4)]
            self.assertEqual(m.stores,expected)
            for a,n,v in ((0x8013bfa0,4,0),(0x8013bf78,4,target+1),(0x8013bf7c,4,8 if value in ACCEPTED else 0x8e)):
                off=a-0x80000000;before[off:off+n]=v.to_bytes(n,'little')
            self.assertEqual(m.mem,before)
if __name__=='__main__':unittest.main()
