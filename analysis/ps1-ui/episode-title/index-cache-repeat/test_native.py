# SPDX-License-Identifier: MIT
"""Execute emitted MIPS-I with branch/load delays; not a PS1/CD runtime test."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import unittest
import native_cache as n

p = Path(__file__).resolve().parent.parent / 'index-cache-native/native_model.py'
s = importlib.util.spec_from_file_location('repeat_machine', p)
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
R, MASK = n.m.R, 0xFFFFFFFF
PAIRS = ((2261919,2286502),(2286498,2301672),(2301668,2305573))
G = n.emit(PAIRS,root_target=0x80202900,init_target=0x8020E9C0,header_frame_delta=0x90)
SP = 0x801FFB00
STOPS = dict(scope=[0x80069D38],sync=[0x8005904C],async_=[0x80058E04],
             header=[0x800589C4,0x80058894],root=[G['root_target']],init=[0x80004000])


def state(depth=0):
    c=m.Machine(G,'scope'); c.put_bytes(n.BASE,G['code'])
    for off in range(0,n.STATE_BYTES,4): c.put(n.STATE+off,0)
    c.put(n.ROOT_SLOT,n.ROOT_VALUE); c.put(n.VM_DEPTH,depth)
    for i in range(depth): c.put(n.VM_PREFIX+4*i,0x80011000+4*i)
    c.put(n.DIR_ORIGIN,n.ORIGIN&65535,2);c.put(n.DIR_ORIGIN+2,n.ORIGIN>>16,2)
    c.put(n.DIR_LENGTH,n.LENGTH);c.put(n.INDEX_SLOT,MASK)
    for i,v in enumerate(x for p in PAIRS for x in p): c.put(0x801C0598+4*i,v)
    return c.mem


def invoke(mem,kind,*,pc=None,index=179,mode=17,pointer=MASK,seed=0,sp=SP,before=None,changes=None):
    c=m.Machine(G,'async' if kind=='async_' else kind,memory=mem,seed=seed)
    c.r[R['sp']]=sp
    if kind=='scope':
        c.r[R['v0']]=n.START if pc is None else pc;c.load=(R['v1'],0x80)
    if kind in ('async_','sync'):
        mode_r,index_r,ptr_r=('s1','s4','s0') if kind=='async_' else ('a0','a2','t0')
        c.r[R[mode_r]],c.r[R[index_r]]=mode,index
        c.load=(R[ptr_r],pointer);c.r[R[ptr_r]]=0xDEADCAFE
        c.put(n.VM,n.HEADER_ISSUER if index==189 else n.ISSUERS[max(0,min(2,index-179))])
    if kind=='header':
        for r,v in dict(v0=0,s5=17,s2=189,s3=MASK,s4=3,s6=3,s7=0x801C0000).items(): c.r[R[r]]=v
        c.r[R['sp']]=sp-0x90
    if changes:
        for r,v in changes.items(): c.r[R[r]]=v
    original=c.snapshot()
    if c.load: original['r'][c.load[0]]=c.load[1]
    if kind=='init':
        # External baseline initializer stub: test call order, not its behavior.
        c.code[G['init_target']]=0x03E00008;c.code[G['init_target']+4]=0
    c.run(STOPS[kind],before=before)
    c.original=original
    return c


def field(mem,off): return sum(mem.get(n.STATE+off+i,0)<<(8*i) for i in range(4))
def put(mem,addr,v):
    for i in range(4): mem[addr+i]=(v>>(8*i))&255

def fill(mem,sp=SP):
    invoke(mem,'sync',index=189,sp=sp)
    return invoke(mem,'header',sp=sp)

def active(depth=0):
    mem=state(depth);invoke(mem,'scope');fill(mem);return mem


class Tests(unittest.TestCase):
    def abi(self,c,changes):
        expected=c.original['r'][:]
        for r,v in changes.items():expected[R[r]]=v&MASK
        self.assertEqual(c.r,expected)
        self.assertEqual((c.hi,c.lo),(c.original['hi'],c.original['lo']))
        allowed=[(n.STATE,n.STATE+n.STATE_BYTES),(c.original['r'][29]-80,c.original['r'][29])]
        for _,a,w,_ in c.writes:self.assertTrue(any(lo<=a and a+w<=hi for lo,hi in allowed),hex(a))
        self.assertFalse(any(a==n.INDEX_SLOT for _,a,_,_ in c.writes))
    def test_budget_immutable_data(self):
        self.assertLessEqual(n.BASE+len(G['code']),n.LIMIT)
        self.assertEqual(G['code'][-24:],struct.pack('<6I',*(v for p in PAIRS for v in p)))
    def test_cold_init_chains_and_zeroes(self):
        mem=active(15);c=invoke(mem,'init')
        self.assertIn(G['init_target'],c.trace)
        self.assertEqual(bytes(mem.get(n.STATE+i,0) for i in range(n.STATE_BYTES)),bytes(n.STATE_BYTES))
    def test_initial_repeat_and_later_context(self):
        mem=state()
        for generation,depth in [(1,0),(2,0),(3,2),(4,15)]:
            put(mem,n.VM_DEPTH,depth)
            for i in range(depth):put(mem,n.VM_PREFIX+4*i,0x80012000+4*i+generation*100)
            c=invoke(mem,'scope');self.abi(c,{'v0':n.START+1})
            self.assertEqual(field(mem,n.GEN),generation);self.assertEqual(field(mem,n.VALID),0)
            c=fill(mem);self.abi(c,{'v0':189*8})
            self.assertEqual(field(mem,n.VALID),generation)
            for idx in (179,180,181):
                for kind,ptr in [('async_','s0'),('sync','t0')]:
                    c=invoke(mem,kind,index=idx);self.abi(c,{ptr:G['pairs']-179*8,'v0':MASK})
                    addr=c.r[R[ptr]]+idx*8
                    self.assertEqual((c.get(addr),c.get(addr+4)),PAIRS[idx-179])
            invoke(mem,'scope',pc=n.END)
            self.assertEqual((field(mem,n.ACT),field(mem,n.VALID)),(0,0))
    def test_end_and_outside_fetch_invalidate(self):
        for pc in (n.END,n.START-1,n.END+1,0x80011DCA):
            mem=active();c=invoke(mem,'scope',pc=pc);self.abi(c,{'v0':pc+1})
            self.assertEqual(field(mem,n.VALID),0)
    def test_root_clear_preserves_generation_and_chains(self):
        mem=active();c=invoke(mem,'root');self.abi(c,{})
        self.assertEqual(c.pc,G['root_target']);self.assertEqual(field(mem,n.GEN),1)
        self.assertEqual([field(mem,o) for o in (n.ACT,n.VALID,n.PENDING)],[0,0,0])
        invoke(mem,'scope');fill(mem);self.assertEqual(field(mem,n.VALID),2)
    def test_context_change_invalidation(self):
        for addr,value in [(n.ROOT_SLOT,n.ROOT_VALUE+4),(n.VM_DEPTH,1),(n.VM_PREFIX,0x80014000)]:
            mem=active(2);put(mem,addr,value)
            c=invoke(mem,'async_');self.abi(c,{'s0':MASK,'v0':MASK})
            self.assertEqual(field(mem,n.VALID),0)
    def test_unsupported_start_and_generation_exhaustion(self):
        for off,value in [(n.VM_DEPTH,16),(n.ROOT_SLOT,0),(n.VM_PREFIX,0x80200000),(n.STATE+n.GEN,MASK)]:
            mem=state(2);put(mem,off,value);invoke(mem,'scope')
            self.assertEqual(field(mem,n.ACT),0)
        mem=state();put(mem,n.STATE+n.GEN,MASK-1);invoke(mem,'scope');fill(mem)
        self.assertEqual(field(mem,n.VALID),MASK)
        invoke(mem,'scope');self.assertEqual(field(mem,n.GEN),MASK);self.assertEqual(field(mem,n.ACT),0)
    def test_unknown_requests_preserve_pointer(self):
        for kind,ptr in [('sync','t0'),('async_','s0')]:
            for mode,idx,pointer in [(18,179,MASK),(17,178,MASK),(17,182,MASK),(0x2011,179,MASK),(17,179,0x801A0000)]:
                mem=active();c=invoke(mem,kind,index=idx,mode=mode,pointer=pointer)
                self.abi(c,{ptr:pointer,'v0':MASK})
    def test_wrong_issuer_file_identity_or_pair_fails_closed(self):
        for addr,value in [(n.VM,n.ISSUERS[0]+1),(n.DIR_LENGTH,n.LENGTH+1),(n.DIR_ORIGIN,0),(n.INDEX_SLOT,0x801A0000)]:
            mem=active()
            def corrupt(c):
                if c.step_count==0:put(mem,addr,value)
            c=invoke(mem,'async_',before=corrupt);self.assertEqual(c.r[R['s0']],MASK)
        for i in range(6):
            mem=state();invoke(mem,'scope');invoke(mem,'sync',index=189)
            put(mem,0x801C0598+i*4,0xBAD);invoke(mem,'header')
            self.assertEqual(field(mem,n.VALID),0)
    def test_owned_pair_corruption_is_rejected(self):
        for i in range(6):
            for kind,reg in [('sync','t0'),('async_','s0')]:
                mem=active();put(mem,G['pairs']+4*i,0xBAD00000+i)
                c=invoke(mem,kind);self.assertEqual(c.r[R[reg]],MASK)
                self.assertEqual(field(mem,n.VALID),0)

    def test_header_failure_replays_original_result(self):
        for result,stop in [(MASK,0x80058894),(1,0x800589C4),(0x80000000,0x800589C4)]:
            mem=state();invoke(mem,'scope');invoke(mem,'sync',index=189)
            c=invoke(mem,'header',changes={'v0':result});self.abi(c,{'v0':189*8})
            self.assertEqual(c.pc,stop);self.assertEqual(field(mem,n.VALID),0)
    def test_receipt_is_sync_frame_bound(self):
        mem=state();invoke(mem,'scope');invoke(mem,'async_',index=189)
        self.assertEqual(field(mem,n.PENDING),0)
        invoke(mem,'header');self.assertEqual(field(mem,n.VALID),0)
        for bad in ('missing','frame','overlap','restart','root'):
            mem=state();invoke(mem,'scope')
            if bad!='missing':invoke(mem,'sync',index=189)
            if bad=='overlap':invoke(mem,'sync',index=189,sp=SP-0x100)
            if bad=='restart':invoke(mem,'scope')
            if bad=='root':invoke(mem,'root')
            invoke(mem,'header',sp=SP-8 if bad=='frame' else SP)
            self.assertEqual(field(mem,n.VALID),0,bad)
    def test_interrupted_old_frame_cannot_complete_new_receipt(self):
        mem=state();invoke(mem,'scope');invoke(mem,'sync',index=189)
        invoke(mem,'root');invoke(mem,'scope');invoke(mem,'sync',index=189,sp=SP-0x200)
        invoke(mem,'header',sp=SP);self.assertEqual(field(mem,n.VALID),0)
        invoke(mem,'scope');fill(mem);self.assertEqual(field(mem,n.VALID),3)
    def test_generation_change_at_each_header_instruction(self):
        base=state();invoke(base,'scope');invoke(base,'sync',index=189)
        probe=invoke(copy.deepcopy(base),'header')
        for step in range(probe.step_count+1):
            mem=copy.deepcopy(base);done=False
            def interrupt(c):
                nonlocal done
                if not done and c.step_count==step:
                    done=True;put(mem,n.STATE+n.GEN,2);put(mem,n.STATE+n.VALID,0)
                    put(mem,n.STATE+n.PENDING,0)
            invoke(mem,'header',before=interrupt)
            c=invoke(mem,'async_');self.assertEqual(c.r[R['s0']],MASK,step)
    def test_invalidation_at_each_lookup_instruction_never_stales_pairs(self):
        base=active();probe=invoke(copy.deepcopy(base),'async_')
        for step in range(probe.step_count+1):
            mem=copy.deepcopy(base);done=False
            def interrupt(c):
                nonlocal done
                if not done and c.step_count==step:
                    done=True
                    for off in (n.ACT,n.VALID,n.PENDING):put(mem,n.STATE+off,0)
            c=invoke(mem,'async_',before=interrupt);ptr=c.r[R['s0']]
            self.assertIn(ptr,(MASK,G['pairs']-179*8))
            if ptr!=MASK:self.assertEqual((c.get(ptr+179*8),c.get(ptr+179*8+4)),PAIRS[0])
    def test_no_writes_to_immutable_pairs_on_repeat(self):
        mem=state()
        for _ in range(4):
            for c in (invoke(mem,'scope'),fill(mem),invoke(mem,'async_'),invoke(mem,'root')):
                self.assertFalse(any(n.BASE<=a<n.LIMIT for _,a,_,_ in c.writes))

if __name__=='__main__':unittest.main(verbosity=2)
