# SPDX-License-Identifier: MIT
"""Synthetic native-cache ABI/negative tests. No original game input required.

Run: python test_native_cache.py --evidence model-evidence.json
Also run with python -O and compare the deterministic evidence files.
"""
import argparse
import functools
import hashlib
import json
from pathlib import Path
import sys
import unittest

from native_cache import (generate, ARENA, HELPER, CARRIER, MAGIC, CANARY,
                          ORIGIN, LENGTH, LBA, FIRSTCOUNT, BIAS, R)
from native_model import Machine, MASK

G = generate()
PAIRS = [(0x1000,0x1800),(0x2000,0x2800),(0x3000,0x3800)]
STOPS = {'init': [0x80054310], 'async': [0x80058e04],
         'sync': [0x8005904c], 'scope': [0x80069d38],
         'fill': [0x800589c4,0x80058894], 'bootstrap': [0x80054274]}
COUNTS = {}
EXECUTED = set()
BRANCH_OUTCOMES = set()


def count(name, value=1):
    COUNTS[name] = COUNTS.get(name,0) + value


def checksum(pairs):
    return functools.reduce(int.__xor__, (v for p in pairs for v in p), 0)


def setup(kind, *, state=1, published=True, seed=0):
    m = Machine(G,kind+'_entry',seed=seed)
    fields = {0:MAGIC,4:state,8:LBA,12:LENGTH,16:17 if published else 0,
              20:FIRSTCOUNT,24:7 if published else 0,28:ORIGIN,
              32:checksum(PAIRS),60:CANARY}
    for off,value in fields.items():
        m.put(ARENA+off,value)
    for i,pair in enumerate(PAIRS):
        for j,value in enumerate(pair):
            m.put(ARENA+36+8*i+4*j,value if published else 0xcac00000+8*i+4*j)
            m.put(0x801c0598+8*i+4*j,value)
    m.put(0x80150dd6,ORIGIN & 65535,2)
    m.put(0x80150dd8,ORIGIN >> 16,2)
    m.put(0x80150e58,LENGTH)
    m.put(0x8011d0fc,MASK)
    m.put(0x8013bd3c,0x8019b9c0)
    m.put(0x8019b9d0,255,1)
    m.put(0x8019b9d2,1,1)
    if kind in ('async','sync'):
        mode,index,pointer = ('s1','s4','s0') if kind == 'async' else ('a0','a2','t0')
        m.r[R[mode]],m.r[R[index]] = 17,179
        # Represents the original table load in the hook's jump delay slot.
        m.load = (R[pointer],MASK)
        m.r[R[pointer]] = 0x13572468
    elif kind == 'fill':
        for reg,value in {'v0':0,'s3':MASK,'s5':17,'s2':189,'s4':3,
                          's6':3,'s7':0x801c0000}.items():
            m.r[R[reg]] = value
    elif kind == 'scope':
        m.r[R['v0']] = 0x80010be9
        # The opcode has been fetched, but is still in the load delay.
        m.load = (R['v1'],0xe3)
    return m


def invalidate(m):
    # A preemption that preserves CPU registers and only ends the lifetime.
    m.put(ARENA+24,0)
    m.put(ARENA+4,2)


def run(m, kind, **kw):
    result = m.run(STOPS[kind],**kw)
    EXECUTED.update(m.trace)
    for n,pc in enumerate(m.trace[:-2]):
        if m.code[pc] >> 26 in (4,5):
            BRANCH_OUTCOMES.add((pc,m.trace[n+2]))
    return result


def expected_regs(m):
    regs = m.r[:]
    if m.load:
        regs[m.load[0]] = m.load[1]
    return regs


class NativeCacheTests(unittest.TestCase):
    def abi(self,m,before,changes=None,stack=24):
        changes = changes or {}
        want = before['r'][:]
        for reg,value in changes.items():
            want[R[reg]] = value & MASK
        self.assertEqual(m.r,want)
        self.assertEqual((m.hi,m.lo),(before['hi'],before['lo']))
        self.assertEqual(m.min_sp,before['r'][29]-stack)
        count('abi_paths')

    def snapshot(self,m):
        result = m.snapshot()
        result['r'] = expected_regs(m)
        return result

    def assert_owned(self,m,kind):
        entry_sp = 0x801fff00
        for pc,address,width,value in m.writes:
            stack = entry_sp-(48 if kind == 'fill' else 24) <= address < entry_sp
            arena = ARENA <= address and address+width <= ARENA+64
            tail = ARENA+1984 <= address and address+width <= ARENA+2048
            helper = HELPER <= address and address+width <= HELPER+1920
            self.assertTrue(stack or (kind in ('fill','scope','init','async','sync') and arena)
                            or (kind == 'init' and tail)
                            or (kind == 'bootstrap' and helper),(kind,hex(pc),hex(address)))
            self.assertNotEqual(address,0x8011d0fc)
        count('owned_write_paths')

    def test_budget_and_static_contract(self):
        self.assertLessEqual(len(G['helper']),1920)
        self.assertEqual(len(G['bootstrap']),76)
        self.assertEqual(len(G['carrier']),2048)
        self.assertEqual(HELPER,ARENA+64)
        self.assertEqual(BIAS+179*8,ARENA+36)
        for row in G['rows']:
            word = row['word']; op = word >> 26
            self.assertNotEqual(op,3)  # No JAL in adapters/guard/fill.
            self.assertNotIn(op,(16,17,18,19))
            if op == 0:
                self.assertNotIn(word & 63,(16,17,18,19,24,25,26,27))
        shift = [r['word'] for r in G['rows'] if r['asm']=='sllv v0,s2,s4']
        self.assertEqual(len(shift),1)
        self.assertEqual((shift[0] >> 21 & 31,shift[0] >> 16 & 31), (R['s4'],R['s2']))
        count('static_contracts',7)

    def test_init_metadata_tail_and_recreated_ra(self):
        for seed in range(12):
            m = setup('init',seed=seed)
            m.put_bytes(ARENA,bytes([0xa5])*64)
            m.put_bytes(ARENA+1984,bytes([0x5a])*64)
            m.put_bytes(HELPER,G['helper'].ljust(1920,b'\0'))
            old_code = m.get_bytes(HELPER,1920)
            m.put(0x8013be70,0x80101234)
            before = self.snapshot(m)
            run(m,'init')
            self.abi(m,before,{'ra':0x80101234})
            self.assertEqual(m.get(ARENA),MAGIC)
            self.assertEqual(m.get_bytes(ARENA+4,56),bytes(56))
            self.assertEqual(m.get(ARENA+60),CANARY)
            self.assertEqual(m.get_bytes(ARENA+1984,64),bytes(64))
            self.assertEqual(m.get_bytes(HELPER,1920),old_code)
            self.assertEqual([w for w in m.writes if w[1]==ARENA+24][0][3],0)
            self.assert_owned(m,'init')

    def test_wrapper_hits_and_all_gpr_preservation(self):
        for kind in ('async','sync'):
            pointer = 's0' if kind == 'async' else 't0'
            index = 's4' if kind == 'async' else 'a2'
            for seed in range(12):
                for i in range(179,182):
                    m = setup(kind,seed=seed);m.r[R[index]]=i
                    before = self.snapshot(m);run(m,kind)
                    self.abi(m,before,{pointer:BIAS,'v0':MASK})
                    self.assertEqual(m.get(BIAS+i*8),PAIRS[i-179][0])
                    self.assertEqual(m.get(BIAS+i*8+4),PAIRS[i-179][1])
                    self.assertEqual(m.get(0x8011d0fc),MASK)
                    self.assert_owned(m,kind)
                    count('wrapper_hits')

    def test_wrapper_fallbacks(self):
        mutations = []
        for value in (0,1,16,18,0xffffffff,0x10011):
            mutations.append(('mode',value))
        for value in (0,178,182,0x7fffffff,0xffffffb3,0xffffffff):
            mutations.append(('index',value))
        for value in (0,1,0x801c0000,0xfffffffe):
            mutations.append(('pointer',value))
        for off in (0,4,8,12,16,20,24,28,32,60):
            mutations.append(('meta',off))
        for off in range(36,60,4):
            mutations.append(('pair',off))
        for addr,width in ((0x80150dd6,2),(0x80150dd8,2),(0x80150e58,4)):
            mutations.append(('identity',(addr,width)))
        for kind in ('async','sync'):
            mode,index,pointer = ('s1','s4','s0') if kind=='async' else ('a0','a2','t0')
            for what,value in mutations:
                with self.subTest(kind=kind,what=what,value=value):
                    m=setup(kind); expected_pointer=MASK
                    if what=='mode':m.r[R[mode]]=value
                    elif what=='index':m.r[R[index]]=value
                    elif what=='pointer':m.load=(R[pointer],value);expected_pointer=value
                    elif what in ('meta','pair'):m.put(ARENA+value,m.get(ARENA+value)^1)
                    else:
                        addr,width=value;m.put(addr,m.get(addr,width)^1,width)
                    before=self.snapshot(m);run(m,kind)
                    self.abi(m,before,{pointer:expected_pointer,'v0':MASK})
                    self.assert_owned(m,kind)
                    if what=='identity':
                        self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0))
                    count('wrapper_fallbacks')

    def test_scope_exact_first_start_end_and_fetch(self):
        cases=[(0x80010be9,0,1),(0x80010be9,1,2),(0x80010be9,2,2),
               (0x80010c77,0,2),(0x80010c77,1,2),(0x80010c77,2,2),
               (0x80010be8,0,0),(0x80010bea,0,0),(0x80010c76,1,1),
               (0x80010c78,1,1),(MASK,1,1)]
        for pc,state,want in cases:
            m=setup('scope',state=state,published=False);m.r[R['v0']]=pc
            if pc==0x80010c77:m.put(0x8019b9d0,1,1)
            before=self.snapshot(m);run(m,'scope')
            self.abi(m,before,{'v0':pc+1});self.assertEqual(m.get(ARENA+4),want)
            self.assert_owned(m,'scope');count('scope_cases')
        for address,width in ((ARENA,4),(0x8013bd3c,4),(0x8019b9d0,1),(0x8019b9d2,1)):
            m=setup('scope',state=0,published=False);m.put(address,m.get(address,width)^1,width)
            before=self.snapshot(m);run(m,'scope')
            self.abi(m,before,{'v0':0x80010bea})
            self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0));count('scope_cases')
        for address,values in ((0x8019b9d0,(0,1,2,254)),(0x8019b9d2,(0,2,255))):
            for value in values:
                m=setup('scope',state=0,published=False);m.put(address,value,1)
                before=self.snapshot(m);run(m,'scope')
                self.abi(m,before,{'v0':0x80010bea})
                self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0))
                count('scope_cases');count('map_selector_negative_cases')
        m=setup('scope',state=0,published=False);run(m,'scope')
        m.pc=G['labels']['scope_entry'];m.r[R['v0']]=0x80010c77;run(m,'scope')
        m.pc=G['labels']['scope_entry'];m.r[R['v0']]=0x80010be9;run(m,'scope')
        self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0));count('scope_cases')

    def test_observed_scope_map255_then_map1_lifecycle(self):
        scope=setup('scope',state=0,published=False);run(scope,'scope')
        self.assertEqual(scope.get(ARENA+4),1)
        fill=setup('fill',published=False);fill.mem=scope.mem.copy();run(fill,'fill')
        self.assertEqual((fill.get(ARENA+4),fill.get(ARENA+24)),(1,7))
        pairs=fill.get_bytes(ARENA+36,24)
        for kind in ('async','sync'):
            guard=setup(kind);guard.mem=fill.mem.copy();run(guard,kind)
            self.assertEqual(guard.r[R['s0' if kind=='async' else 't0']],BIAS)
        end=setup('scope');end.mem=fill.mem.copy();end.r[R['v0']]=0x80010c77
        end.put(0x8019b9d0,1,1);run(end,'scope')
        self.assertEqual((end.get(ARENA+4),end.get(ARENA+24)),(2,0))
        for kind in ('async','sync'):
            guard=setup(kind);guard.mem=end.mem.copy();run(guard,kind)
            self.assertEqual(guard.r[R['s0' if kind=='async' else 't0']],MASK)
        restart=setup('scope',state=0,published=False);restart.mem=end.mem.copy()
        restart.put(0x8019b9d0,255,1);run(restart,'scope')
        self.assertEqual((restart.get(ARENA+4),restart.get(ARENA+24)),(2,0))
        self.assertEqual(restart.get_bytes(ARENA+36,24),pairs)
        count('observed_scope_lifecycle',1)

    def test_fill_success_publish_last_and_duplicate(self):
        for seed in range(12):
            m=setup('fill',published=False,seed=seed)
            before=self.snapshot(m);run(m,'fill')
            self.abi(m,before,{'v0':189 << 3},stack=48)
            self.assertEqual(m.pc,0x800589c4)
            self.assertEqual((m.get(ARENA+4),m.get(ARENA+24),m.get(ARENA+16)),(1,7,17))
            self.assertEqual(m.get(ARENA+32),checksum(PAIRS))
            for i,pair in enumerate(PAIRS):
                self.assertEqual((m.get(ARENA+36+i*8),m.get(ARENA+40+i*8)),pair)
            meta_writes=[w for w in m.writes if ARENA <= w[1] < ARENA+64]
            self.assertEqual(meta_writes[-1][1:4],(ARENA+24,4,7))
            self.assert_owned(m,'fill');count('successful_fills')
            prior=m.get_bytes(ARENA+36,24)
            m.pc=G['labels']['fill_entry'];m.r[R['v0']]=0;m.writes=[]
            run(m,'fill')
            self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0))
            self.assertEqual(m.get_bytes(ARENA+36,24),prior)
            self.assertFalse(any(ARENA+36 <= w[1] < ARENA+60 for w in m.writes))
            count('duplicate_fill_rejections')

    def test_fill_header_failures_original_branch_and_shift(self):
        mutations=[('v0',MASK),('v0',1),('s3',0),('s4',2),('s6',4),('s7',0x801c0004),
                   ('s5',16),('s2',188)]
        for reg,value in mutations:
            m=setup('fill',published=False);m.r[R[reg]]=value
            before=self.snapshot(m);condition=m.r[R['v0']]==m.r[R['s3']]
            want_shift=(m.r[R['s2']] << (m.r[R['s4']] & 31)) & MASK
            run(m,'fill');self.abi(m,before,{'v0':want_shift},stack=48)
            self.assertEqual(m.pc,0x80058894 if condition else 0x800589c4)
            self.assertEqual(m.get(ARENA+24),0)
            self.assertEqual(m.get(ARENA+4),1 if reg in ('s5','s2') else 2)
            self.assert_owned(m,'fill');count('fill_header_failures')
        for address,width in ((ARENA,4),(ARENA+60,4),(0x80150dd6,2),
                              (0x80150dd8,2),(0x80150e58,4),(0x8011d0fc,4)):
            m=setup('fill',published=False);m.put(address,m.get(address,width)^1,width)
            before=self.snapshot(m);run(m,'fill')
            self.abi(m,before,{'v0':189 << 3},stack=48)
            self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0))
            count('fill_header_failures')
        for state in (0,2,0xffffffff):
            m=setup('fill',state=state,published=False);run(m,'fill')
            self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(state,0));count('fill_header_failures')

    def test_all_pair_unsigned_bounds(self):
        for i in range(3):
            bias=1432+8*i
            invalid=[(10,9),(0,0x7ffffffc),(0,0x80000000),
                     (0xffffffff,0xffffffff),(0xffffffff-bias,0xffffffff-bias),
                     (0x100000000-bias,0x100000000-bias),
                     (0,LENGTH-bias-3),(0,LENGTH),(0x80000000,0x80000001)]
            valid=[(0,0),(0,LENGTH-bias-4),(LENGTH-bias-4,LENGTH-bias-4)]
            for pair,ok in [(p,False) for p in invalid]+[(p,True) for p in valid]:
                with self.subTest(i=i,pair=pair):
                    m=setup('fill',published=False)
                    m.put(0x801c0598+8*i,pair[0]);m.put(0x801c059c+8*i,pair[1])
                    before=self.snapshot(m);run(m,'fill')
                    self.abi(m,before,{'v0':189 << 3},stack=48)
                    self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(1,7) if ok else (2,0))
                    self.assert_owned(m,'fill');count('pair_bound_cases')

    def test_original_fill_branch_shift_bypass_extremes(self):
        for index in (0,1,189,0x80000000,0xffffffff):
            for shift in (0,1,3,31,32,63,0xffffffff):
                for equal in (False,True):
                    m=setup('fill',published=False);m.r[R['s5']]=16
                    m.r[R['s2']]=index;m.r[R['s4']]=shift
                    m.r[R['v0']]=m.r[R['s3']] if equal else 0
                    before=self.snapshot(m);run(m,'fill')
                    self.abi(m,before,{'v0':(index << (shift & 31)) & MASK},stack=48)
                    self.assertEqual(m.pc,0x80058894 if equal else 0x800589c4)
                    count('original_branch_shift_extremes')

    def test_reserved_memory_access_policy(self):
        policy={p['pc']:p for p in G['access_policy']}
        for kind in ('init','async','sync','scope','fill','bootstrap'):
            m=setup(kind,published=kind not in ('fill','scope'),state=0 if kind=='scope' else 1)
            if kind=='bootstrap':m.put_bytes(CARRIER,G['carrier'])
            run(m,kind)
            for access,events in (('Read',m.reads),('Write',m.writes)):
                for pc,address,width,value in events:
                    if ARENA <= address < ARENA+2048:
                        self.assertIn(pc,policy)
                        p=policy[pc]
                        self.assertEqual(p['kind'],access)
                        self.assertEqual(p['width'],width)
                        self.assertLessEqual(p['address'],address)
                        self.assertLessEqual(address+width,p['address']+p['bytes'])
                        count('declared_reserved_accesses')

    def test_fill_readback_corruption_fails_closed(self):
        for i in range(3):
            for word in range(2):
                m=setup('fill',published=False);address=ARENA+36+8*i+word*4
                fired=[False]
                def damage(mm):
                    if not fired[0] and any(w[1]==address for w in mm.writes):
                        mm.put(address,mm.get(address)^1);fired[0]=True
                run(m,'fill',before=damage)
                self.assertTrue(fired[0]);self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0))
                count('readback_corruption_cases')

    def test_bootstrap_copy_flush_and_loader_sp_ra(self):
        for seed in range(12):
            m=setup('bootstrap',seed=seed)
            m.put_bytes(CARRIER,G['carrier'])
            m.put_bytes(HELPER,bytes([0xa5])*1920)
            before=m.snapshot()
            def verify_flush(mm):
                self.assertEqual(mm.get_bytes(HELPER,1920),G['helper'].ljust(1920,b'\0'))
                self.assertEqual(mm.r[29],before['r'][29]-24)
            m.flush_hook=verify_flush
            run(m,'bootstrap')
            self.assertEqual(m.r[29],before['r'][29]);self.assertEqual(m.r[31],before['r'][31])
            self.assertEqual(m.min_sp,before['r'][29]-24)
            self.assertEqual(len(m.calls),1)
            self.assertEqual(m.calls[0]['pc'],0x8010b140)
            copies=[w for w in m.writes if HELPER <= w[1] < HELPER+1920]
            self.assertEqual(len(copies),480)
            self.assertEqual([w[1] for w in copies],list(range(HELPER,HELPER+1920,4)))
            self.assert_owned(m,'bootstrap');count('bootstrap_cases')

    def test_invalidate_every_guard_boundary(self):
        for kind in ('async','sync'):
            pointer='s0' if kind=='async' else 't0'
            baseline=run(setup(kind),kind)
            for boundary in range(len(baseline.trace)+1):
                m=setup(kind);before=self.snapshot(m);pairs=m.get_bytes(ARENA+36,24);fired=[False]
                def interrupt(mm):
                    if mm.step_count==boundary and not fired[0]:
                        invalidate(mm);fired[0]=True
                run(m,kind,before=interrupt)
                self.assertTrue(fired[0]);self.assertIn(m.r[R[pointer]],(MASK,BIAS))
                self.abi(m,before,{pointer:m.r[R[pointer]],'v0':MASK})
                self.assertEqual(m.get_bytes(ARENA+36,24),pairs)
                self.assertEqual((m.get(ARENA+4),m.get(ARENA+24)),(2,0))
                # An already returned local pointer remains backed by immutable pairs.
                fresh=setup(kind);fresh.mem=m.mem.copy();run(fresh,kind)
                self.assertEqual(fresh.r[R[pointer]],MASK)
                count('guard_invalidation_boundaries')
                if m.r[R[pointer]]==BIAS:count('guard_late_invalidation_safe_local_pointers')

    def test_invalidate_every_fill_boundary_no_rearm(self):
        baseline=run(setup('fill',published=False),'fill')
        for boundary in range(len(baseline.trace)+1):
            m=setup('fill',published=False);before=self.snapshot(m);fired=[False]
            def interrupt(mm):
                if mm.step_count==boundary and not fired[0]:
                    invalidate(mm);fired[0]=True
            run(m,'fill',before=interrupt)
            self.assertTrue(fired[0]);self.abi(m,before,{'v0':189 << 3},stack=48)
            self.assertEqual(m.get(ARENA+4),2)
            self.assertIn(m.get(ARENA+24),(0,7))
            if m.get(ARENA+24)==7:count('fill_late_invalidation_stale_valid_safe')
            pairs=m.get_bytes(ARENA+36,24)
            for kind in ('async','sync'):
                guard=setup(kind);guard.mem=m.mem.copy();run(guard,kind)
                self.assertEqual(guard.r[R['s0' if kind=='async' else 't0']],MASK)
            again=setup('fill',published=False);again.mem=m.mem.copy();run(again,'fill')
            self.assertEqual(again.get_bytes(ARENA+36,24),pairs)
            self.assertFalse(any(ARENA+36<=w[1]<ARENA+60 for w in again.writes))
            scope=setup('scope',state=0,published=False);scope.mem=m.mem.copy();run(scope,'scope')
            self.assertEqual((scope.get(ARENA+4),scope.get(ARENA+24)),(2,0))
            count('fill_invalidation_boundaries')

    def test_published_pairs_immutable_across_invalidation(self):
        m=run(setup('fill',published=False),'fill');pairs=m.get_bytes(ARENA+36,24)
        for phase in ('valid-cleared','ended'):
            m.put(ARENA+24,0)
            if phase=='ended':m.put(ARENA+4,2)
            for kind in ('async','sync'):
                guard=setup(kind);guard.mem=m.mem.copy();run(guard,kind)
                self.assertEqual(guard.r[R['s0' if kind=='async' else 't0']],MASK)
            duplicate=setup('fill',published=False);duplicate.mem=m.mem.copy();run(duplicate,'fill')
            self.assertEqual(duplicate.get_bytes(ARENA+36,24),pairs)
            self.assertFalse(any(ARENA+36<=w[1]<ARENA+60 for w in duplicate.writes))
            count('published_immutability_phases')

    def test_model_has_real_delay_slots_and_step_bound(self):
        # Deliberate synthetic mutations make hazards observable without source bytes.
        m=setup('async');pc=m.pc;m.code[pc]=0  # Remove stack allocation.
        with self.assertRaises(ValueError):run(m,'async',limit=1)
        # The incoming load has not committed before the first adapter instruction.
        m=setup('async');self.assertNotEqual(m.r[R['s0']],MASK);m.step()
        self.assertEqual(m.r[R['s0']],MASK)
        self.assertEqual(m.r[29],0x801fff00-24)
        # Branch outcome is evaluated before its sllv delay slot destroys v0.
        m=setup('fill',published=False);m.r[R['v0']]=MASK;run(m,'fill')
        self.assertEqual(m.pc,0x80058894);self.assertEqual(m.r[R['v0']],189 << 3)
        count('model_sanity_cases',3)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--evidence',type=Path)
    parser.add_argument('--compare-evidence',type=Path)
    args,unittest_args=parser.parse_known_args()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(NativeCacheTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    evidence={'schema':1,'passed':result.wasSuccessful(),'tests_passed':result.wasSuccessful(),
              'normal_optimized_equivalent':False,'tested_optimization_modes':[sys.flags.optimize],
              'tests_run':result.testsRun,
              'native_source_sha256':hashlib.sha256(Path(__file__).with_name('native_cache.py').read_bytes()).hexdigest(),
              'model_source_sha256':hashlib.sha256(Path(__file__).with_name('native_model.py').read_bytes()).hexdigest(),
              'test_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'failures':len(result.failures),'errors':len(result.errors),
              'helper_bytes':len(G['helper']),'helper_limit_bytes':1920,
              'bootstrap_bytes':len(G['bootstrap']),'carrier_bytes':len(G['carrier']),
              'helper_sha256':hashlib.sha256(G['helper']).hexdigest(),
              'bootstrap_sha256':hashlib.sha256(G['bootstrap']).hexdigest(),
              'counts':dict(sorted(COUNTS.items())),
              'coverage':{'generated_instruction_count':len(G['rows'])+len(G['bootstrap_rows']),
                  'executed_instruction_count':len(EXECUTED),
                  'unexecuted_addresses':['%08x'%r['pc'] for r in G['rows']+G['bootstrap_rows'] if r['pc'] not in EXECUTED],
                  'conditional_branch_outcomes':len(BRANCH_OUTCOMES)},
              'scope':'Synthetic generated-code instruction/ABI contract, not emulator or media evidence',
              'scope_start_contract':{'script_pointer':'80010be9','state_pointer':'8019b9c0',
                  'map':255,'selector':1,'initial_state':0,'map1_start_rejected':True},
              'interleaving_contract':{'invalidate_only':True,'assumed_register_preservation_by_synthetic_interrupt':True,
                  'pairs_immutable_after_publish':True,'no_rearm':True,
                  'late_valid_publication_with_ended_state_is_safe':True},
              'unproven':['BIOS FlushCache implementation and hardware cache effects',
                  'Unknown reentry, second heap init, EXE reload and source/owner changes',
                  'All-scene or arbitrary interrupt-handler behavior',
                  'Physical media boot or performance; requires separate runtime observer evidence'],
              'original_game_bytes_embedded':False}
    if args.compare_evidence:
        prior=json.loads(args.compare_evidence.read_text())
        prior['normal_optimized_equivalent']=False
        prior_modes=prior.pop('tested_optimization_modes')
        current_modes=evidence.pop('tested_optimization_modes')
        if sys.flags.optimize != 1 or prior_modes != [0]:
            raise SystemExit('Compare requires fresh normal evidence and this invocation with -O')
        if not result.wasSuccessful() or prior != evidence:
            raise SystemExit('Normal/optimized evidence mismatch')
        evidence['tested_optimization_modes']=[0,1]
        evidence['normal_optimized_equivalent']=True
        args.compare_evidence.write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    if args.evidence:
        args.evidence.parent.mkdir(parents=True,exist_ok=True)
        args.evidence.write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__=='__main__':
    main()
