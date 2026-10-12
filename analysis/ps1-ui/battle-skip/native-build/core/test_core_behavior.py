# SPDX-License-Identifier: MIT
"""Synthetic generated-instruction tests; no game/BIOS instruction execution."""
import json
from pathlib import Path
import unittest

from relocatable_square import (generate,budget,R,CODE,STATE,MAGIC,CANARY,PARAM,
    OPCODE,DEPTH,STACK,RAW_BASE,RAW0,RAW1,IDLE,PROMPT,DECISION,SEMANTIC,
    JOIN,AWAIT,ARMED,ACTIVE,FAULT,CALLEES,dependencies)
from core_model import Machine, MASK, require

G = generate()
PREFIX = [0x80010000+i*0x100 for i in range(5)]+[0x800173B1]
STOPS = {'input':[0x8006A7AC],'dispatch':[0x80069ADC],
         'return':[0x80069B00,0x80069D48],'reset':[0x80069858],
         'adapter':[0x800D5668,0x800D4708,G['labels']['fault_stop']],
         'init':[0x80004000]}
SITES = {h['entry'].removesuffix('_entry'):h['site'] for h in G['hooks']}


class StubMachine(Machine):
    def __init__(self,kind,seed=0):
        super().__init__(G,kind+'_entry',seed=seed)
        for hook in G['hooks']:
            for index,word in enumerate(hook['words']):
                self.code[hook['site']+4*index] = word
        self.r[R['gp']] = 0x8013BCF0
        self.original_calls = []
        self.inject = None

    def original_stub(self):
        require(self.branch is None and self.load is None,'No pending delay at original callee')
        address,ra = self.pc,self.r[31]
        name = next(n for n,a in CALLEES.items() if a==address)
        self.original_calls.append(name)
        side = int(bool(self.get(0x80151450)&2))
        attacker = 0x8015A428 if side==0 else 0x8015D948
        defender = 0x8015D948 if side==0 else 0x8015A428
        result = 0x8013C110 if side==0 else 0x8013C108
        value = 0xABC00000+len(self.original_calls)
        if name=='limits':
            p = self.get(PARAM)
            self.put(0x80157431,self.get(p+1,1),1)
            self.put(0x80157432,self.get(p+2,1),1)
            value = 0x6003
        elif name=='phase':
            self.put(0x80151450,self.get(0x80151450)^4); value = 0x6001
        elif name=='attacker_en':
            cost = self.get(attacker+24,2)
            self.put(attacker+24,0,2); self.put(0x8015742A,cost,2)
            self.put(0x8015742F,255,1)
        elif name=='defender_en':
            cost = self.get(defender+27,1)
            self.put(defender+27,0,1); self.put(0x8015742C,cost,2)
            self.put(0x80157430,255,1)
        elif name=='hp':
            damage = self.get(result+4,2)
            self.put(result+4,0,2); self.put(0x80157428,damage,2)
            self.put(0x8015742E,255,1)
        elif name=='drain':
            for q,desc,offset,shift in ((0x80157428,defender,14,2),
                (0x8015742A,attacker,18,2),(0x8015742C,defender,18,3)):
                remaining = self.get(q,2)
                if remaining:
                    step = max(remaining>>shift,1)
                    self.put(q,remaining-step,2)
                    current = self.get(desc+offset,2)
                    if not(offset==18 and current==999):
                        self.put(desc+offset,max(current-step,0),2)
        elif name=='side_end':
            for address,width in ((0x80157428,2),(0x8015742A,2),(0x8015742C,2),
                                  (0x8015742E,1),(0x8015742F,1),(0x80157430,1)):
                self.put(address,0,width)
            self.put(0x80151450,3 if side==0 else 7)
            value = 0x500B if side==0 else 0x5001
        if self.inject:
            value = self.inject(self,name,value)
        for i in list(range(1,16))+[24,25,26,27,31]:
            self.r[i] = (0xC0A10000+i*0x123+len(self.original_calls))&MASK
        self.hi,self.lo = 0xDDDDEEEE,0xFFFFCCCC
        self.r[R['v0']] = value
        self.pc = ra

    def run_kind(self,kind):
        self.pc = SITES.get(kind,G['labels'][kind+'_entry'])
        self.branch = self.load = None
        def intercept(m):
            if m.pc in CALLEES.values():
                m.original_stub()
        return super().run(STOPS[kind],limit=300000,before=intercept)


def base(kind,phase=IDLE,seed=0):
    m = StubMachine(kind,seed)
    for off,value in ((0,MAGIC),(4,phase),(8,0),(12,1),(16,1),(20,3),(48,3),(60,CANARY)):
        m.put(STATE+off,value)
    for i,value in enumerate(PREFIX):
        m.put(STACK+4*i,value); m.put(STATE+24+4*i,value)
    m.put(DEPTH,6); m.put(PARAM,0x80011D56); m.put(OPCODE,0x51)
    m.put(0x80011D56,1,2); m.put(0x8013C12C,11,1)
    for i in range(16):m.put(0x80156010+2*i,0xFFFF^(1<<i),2)
    return m


def buttons(m,edge=0x80,held=0x80,repeat=0,synthetic=0):
    for p in (0x801557E0,0x801557F0):
        for offset,value in ((2,edge),(4,held),(6,repeat)):
            m.put(p+offset,value,2)
    m.put(0x8013C06C,synthetic,2)
    m.r[R['at']] = 0x80140000
    m.r[R['v0']] = synthetic
    m.r[R['s3']] = edge
    m.r[R['v1']] = edge


def adapter(seed=0,damages=(336,326),hp=(900,800)):
    m = base('adapter',ARMED,seed)
    m.put(DEPTH,7); m.put(STACK+24,0x80011E61)
    m.put(PARAM,0x8001845F); m.put(OPCODE,0x70)
    m.r[R['ra']] = 0x800D4708
    m.put(0x80151450,1); m.put(0x8013BD34,RAW_BASE)
    for p in (0x801606DA,0x801636DA):m.put(p,0x01010E70)
    for i,(record,desc,raw) in enumerate(((0x8013C110,0x8015D948,RAW0),
                                         (0x8013C108,0x8015A428,RAW1))):
        for off,value in ((0,3-i),(2,damages[i]),(4,damages[i]),(6,0)):
            m.put(record+off,value,2)
        m.put(desc+14,hp[i],2); m.put(desc+16,min(hp[i]+100,65535),2)
        m.put(desc+18,80+i*11,2); m.put(raw,hp[i],2)
    return m


class Tests(unittest.TestCase):
    def abi(self,m,before,changes=None,stack=None):
        want = before['r'][:]
        for reg,value in (changes or {}).items():want[R[reg]]=value&MASK
        self.assertEqual(m.r,want)
        self.assertEqual((m.hi,m.lo),(before['hi'],before['lo']))
        if stack==160:stack=G['stack']['adapter_frame_bytes']
        if stack is not None:self.assertEqual(m.min_sp,before['r'][29]-stack)

    def test_generated_budget_and_no_existing_cache_hook(self):
        b=budget(G['release_partition'],bool(G['removed_load_nops']),code_base=CODE,state_base=STATE)
        self.assertEqual(b['code_bytes'],len(G['helper']))
        self.assertEqual(sum(s['bytes'] for s in G['sections']),len(G['helper']))
        self.assertGreater(b['owned_code_state_rounded16_bytes'],928)
        self.assertGreater(b['code_bytes'],128)
        self.assertEqual(len(G['hooks']),5)
        self.assertNotIn(0x80069D30,[h['site'] for h in G['hooks']])
        self.assertEqual(G['state_bytes'],64)
        self.assertEqual(G['code_base'],CODE)
        self.assertEqual(G['state_base'],STATE)

    def test_static_delay_slots_and_instruction_subset(self):
        code={r['pc']:r['word'] for r in G['rows']}
        for pc,w in code.items():
            op,fn=w>>26,w&63
            if op in (2,3,4,5) or op==0 and fn==8:
                self.assertIn(pc+4,code)
                q=code[pc+4]
                self.assertFalse(q>>26 in (1,2,3,4,5,6,7) or
                                 q>>26==0 and q&63 in (8,9))
                if op in (4,5):
                    off=w&0xFFFF;off=off-65536 if off&0x8000 else off
                    self.assertIn(pc+4+4*off,code)
            if op in (35,36,37) and code.get(pc+4)!=0:
                reads,writes=dependencies(code[pc+4])
                self.assertNotIn((w>>16)&31,reads|writes)
            if op==3:
                target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
                self.assertTrue(target in code or target in CALLEES.values())
            self.assertNotIn(op,(16,17,18,19))

    def test_init_and_reset_abi(self):
        for seed in range(5):
            m=base('init',seed=seed);m.put_bytes(STATE,bytes([0xA5])*64)
            before=m.snapshot();m.run_kind('init');self.abi(m,before,stack=64)
            self.assertEqual(m.get(STATE),MAGIC);self.assertEqual(m.get(STATE+60),CANARY)
            self.assertEqual(m.get(STATE+4),IDLE)
            m.put(STATE+4,ARMED);m.put(0x80010614,0x80100000)
            before=m.snapshot();m.run_kind('reset')
            self.abi(m,before,{'v0':0x80100000},64)
            self.assertEqual(m.get(STATE+4),IDLE);self.assertEqual(m.get(STATE+12),2)

    def test_release_then_fresh_single_request_and_abi(self):
        m=base('input');buttons(m,0,0)
        before=m.snapshot();m.run_kind('input');self.abi(m,before,{'s0':0},64)
        self.assertEqual(m.get(STATE+8),1)
        buttons(m);before=m.snapshot();m.run_kind('input')
        self.abi(m,before,{'s0':0xA0},64)
        self.assertEqual(m.get(STATE+4),DECISION)
        self.assertEqual(m.get(STATE+20),4)
        self.assertEqual(m.get(0x801557F2,2),0x80)
        self.assertEqual(m.get(0x801557E2,2),0x80)

    def test_input_negative_cases(self):
        cases=[('preheld',None),('repeat',None),('synthetic',None),
               ('wrong_menu',(0x8013C12C,12,1)),('wrong_mode',(0x80011D57,1,1)),
               ('wrong_row',(0x80156173,1,1)),('wrong_choice',(0x80152660,1,1)),
               ('wrong_depth',(DEPTH,5,4)),('wrong_prefix',(STACK,0x81234560,4)),
               ('wrong_remap',(0x80156010,0xFF00,2)),('wrong_raw',(0x801557E2,0,2))]
        for bit in range(16):
            if bit!=7:cases.append(('chord'+str(bit),(0x801557F2,0x80|(1<<bit),2)))
        for name,mutation in cases:
            with self.subTest(name=name):
                m=base('input',PROMPT);m.put(STATE+8,0 if name=='preheld' else 1)
                buttons(m,repeat=0x80 if name=='repeat' else 0,
                        synthetic=0x20 if name=='synthetic' else 0)
                if mutation:m.put(*mutation)
                before=m.snapshot();m.run_kind('input')
                self.assertNotEqual(m.get(STATE+4),DECISION)
                self.assertEqual(m.r[R['s0']],before['r'][R['s3']]|before['r'][R['v0']])
                self.assertFalse(m.original_calls)

    def test_dispatch_and_return_transition_abi(self):
        m=base('return',DECISION);m.r[R['v0']]=0x5002
        before=m.snapshot();m.run_kind('return')
        self.abi(m,before,{'v1':0x5002,'a0':5},64)
        self.assertEqual(m.get(STATE+4),SEMANTIC)
        m.put(PARAM,0x80011D5F);m.r[R['v0']]=0x5001
        m.run_kind('return');self.assertEqual(m.get(STATE+4),JOIN)
        for parameter,op,want in ((0x80011DFC,0x07,AWAIT),(0x80011E5D,6,ARMED)):
            m.put(PARAM,parameter);m.put(OPCODE,op);before=m.snapshot()
            m.run_kind('dispatch');self.abi(m,before,{'v0':op},64)
            self.assertEqual(m.get(STATE+4),want)
        for value,stop in ((0,0x80069D48),(0xFFFFF000,0x80069B00)):
            z=base('return');z.r[R['v0']]=value;before=z.snapshot();z.run_kind('return')
            expected_a0=(value-0x100000000 if value&0x80000000 else value)>>12
            self.abi(z,before,{'v1':value,'a0':expected_a0},64);self.assertEqual(z.pc,stop)

    def test_pending_owner_and_confirmation_negative_cases(self):
        for address,value,width in ((PARAM,0x80011D68,4),(OPCODE,0x50,4),
            (STACK,0x80009999,4),(STATE+16,2,4),(STATE+48,17,4),
            (0x80156012,0,2)):
            m=base('return',DECISION);m.r[R['v0']]=0x5002;m.put(address,value,width)
            m.run_kind('return');self.assertEqual(m.get(STATE+4),IDLE)
        m=base('return',DECISION);m.r[R['v0']]=0x5004;m.run_kind('return')
        self.assertEqual(m.get(STATE+4),IDLE)
        m=base('dispatch',AWAIT);m.run_kind('dispatch');self.assertEqual(m.get(STATE+4),IDLE)

    def test_original_circle_and_preflight_rejection_are_mutation_free(self):
        mutations=[(STATE+4,IDLE,4),(0x8013C110,0x403,2),(0x8013C108,0xA,2),
            (0x80151450,0x81,4),(0x8015627E,1,2),(0x80153554,1,4),
            (0x8013BD34,RAW_BASE+30,4),(0x801574E4,1,2),
            (0x801606DC,2,1),(0x801636DC,2,1),(0x801636DA,0x1A70,2),
            (0x8013C116,1,2),(0x8013C112,900,2),(0x8013C114,335,2),
            (RAW0,901,2),(0x8015D958,899,2),(STATE+60,0,4),
            (PARAM,0x80018460,4),(DEPTH,8,4),(STACK+24,0x80011E64,4)]
        mutations += [(a,1,w) for a,w in ((0x80157428,2),(0x8015742A,2),
            (0x8015742C,2),(0x8015742E,1),(0x8015742F,1),(0x80157430,1))]
        for address,value,width in mutations:
            with self.subTest(address=hex(address)):
                if G['release_partition'] and address in (STATE+60,0x80153554,0x801574E4):
                    continue  # Explicitly moved to external owner/boot observers.
                m=adapter();m.put(address,value,width);before=m.snapshot()
                tracked={a:m.get(a,w) for a,w in ((PARAM,4),(RAW0,2),(RAW1,2),
                    (0x8013C112,2),(0x8013C114,2),(0x8013C10A,2),(0x8013C10C,2))}
                m.run_kind('adapter');self.assertEqual(m.pc,0x800D5668)
                self.abi(m,before,{'a2':0x801606AC},160);self.assertFalse(m.original_calls)
                self.assertEqual(tracked,{a:m.get(a,4 if a==PARAM else 2) for a in tracked})

    def test_zero_and_death_damage_guards_independently(self):
        for record,hp in ((0x8013C110,900),(0x8013C108,800)):
            for damage in (0,hp,hp+1):
                m=adapter()
                # Keep+2 and+4 equal, so this reaches the independent positivity
                # or nondeath check rather than only the record-consistency guard.
                m.put(record+2,damage,2);m.put(record+4,damage,2)
                m.run_kind('adapter')
                self.assertEqual(m.pc,0x800D5668)
                self.assertFalse(m.original_calls)

    def test_adapter_dynamic_values_consumers_and_full_abi(self):
        for damages,hp in (((336,326),(900,800)),((1,2),(10,20)),
                           ((1234,5678),(9000,10000)),((60000,50000),(65535,65000))):
            m=adapter(damages=damages,hp=hp);before=m.snapshot();m.run_kind('adapter')
            self.assertEqual(m.pc,0x800D4708);self.abi(m,before,{'v0':0x6001},160)
            self.assertEqual(m.get(STATE+4),IDLE)
            self.assertEqual(m.get(PARAM),0x8001845F)
            self.assertEqual((m.get(RAW0,2),m.get(RAW1,2)),hp)
            self.assertEqual((m.get(0x8015D956,2),m.get(0x8015A436,2)),
                             tuple(h-d for h,d in zip(hp,damages)))
            for name in ('limits','phase','attacker_en','defender_en','hp','side_end'):
                self.assertEqual(m.original_calls.count(name),2)
            self.assertLessEqual(m.original_calls.count('drain'),96)
            if damages==(336,326):
                self.assertEqual(m.original_calls.count('drain'),42)
                self.assertEqual(len(m.original_calls),54)

    def test_consumed_fault_never_falls_back(self):
        for fail_name in ('limits','phase','hp','side_end'):
            if G['release_partition'] and fail_name!='side_end':continue
            m=adapter()
            def inject(machine,name,value):
                if name==fail_name:
                    if name=='hp':machine.put(RAW0,machine.get(RAW0,2)-1,2)
                    else:value^=1
                return value
            m.inject=inject;m.run_kind('adapter')
            self.assertEqual(m.pc,G['labels']['fault_stop'])
            self.assertEqual(m.get(STATE+4),FAULT)
            self.assertNotIn(0x800D5668,m.trace)

    def test_only_owned_native_writes(self):
        for kind in ('input','adapter'):
            m=adapter() if kind=='adapter' else base('input',PROMPT)
            if kind=='input':m.put(STATE+8,1);buttons(m)
            start_sp=m.r[R['sp']];m.run_kind(kind)
            for pc,address,width,value in m.writes:
                owner=STATE<=address and address+width<=STATE+64
                stack=start_sp-G['stack']['adapter_frame_bytes']<=address and address+width<=start_sp
                original=(kind=='input' and address==0x8013C06C and width==2) or \
                         (kind=='adapter' and address==PARAM and width==4)
                self.assertTrue(owner or stack or original,(hex(pc),hex(address),width))


def configure(release=False,compact=False, *, code_base=0x81000000,state_base=0x81010000):
    global G,SITES,STOPS,CODE,STATE
    CODE,STATE=code_base,state_base
    G=generate(release,compact,code_base=CODE,state_base=STATE)
    SITES={h['entry'].removesuffix('_entry'):h['site'] for h in G['hooks']}
    STOPS['adapter']=[0x800D5668,0x800D4708,G['labels']['fault_stop']]


if __name__=='__main__':
    unittest.main()
