# SPDX-License-Identifier: MIT
"""Relocatable MIPS-I core derived from the frozen ordinary-pair budget source.

No ROM/media patcher or loader. Defaults are symbolic model addresses;
explicit code_base/state_base arguments relocate the self-authored core.
The assembler is the existing approved self-authored native_cache.py assembler.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT/'episode-title/index-cache-native/native_cache.py'
if not SOURCE.is_file():
    SOURCE = ROOT/'episode-title/index-cache-native/public/native_cache.py'
PIN = '4fecb919ca95a50b64ea9d781ea1d181c01c9f1971dd88a6716d088b73bd2e96'
if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != PIN:
    raise ValueError('Pinned approved self-authored assembler source')
spec = importlib.util.spec_from_file_location('square_existing_assembler', SOURCE)
n = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = n
spec.loader.exec_module(n)
R = n.R
CODE, STATE = 0x81000000, 0x81010000
MAGIC, CANARY = 0x53514B31, 0x51CAFE51
IDLE, PROMPT, DECISION, SEMANTIC, JOIN, AWAIT, ARMED, ACTIVE, FAULT = range(9)
PARAM, OPCODE, DEPTH, STACK = 0x8013BF78, 0x8013BF7C, 0x8013BF98, 0x80150D08
RAW_BASE, RAW0, RAW1 = 0x8019AC28, 0x8019AD4C, 0x8019AED2
SMALL = ['v0','v1','t0','t1','t2','t3','t4','t5','ra']
FULL = [r for r in n.REG if r not in ('zero','sp')]
SMALL_SIZE, FULL_SIZE = 64, 160
SO = {r:16+4*i for i,r in enumerate(SMALL)}
FO = {r:16+4*i for i,r in enumerate(FULL)}
CALLEES = {'limits':0x800D700C, 'phase':0x800D716C,
           'attacker_en':0x80064694, 'defender_en':0x8006450C,
           'hp':0x80064578, 'drain':0x800D0B98, 'side_end':0x800D7B60}


class Assembler(n.Assembler):
    def __init__(self,base,release=False):
        super().__init__(base)
        self.release=release
        # Original callees preserve these o32 registers; the release helper
        # never uses them. k0/k1 remain saved because they are not that contract.
        untouched={'s2','s3','s4','s5','s6','s7','gp','fp'} if release else set()
        self.full=[r for r in FULL if r not in untouched]
        self.fo={r:16+4*i for i,r in enumerate(self.full)}
        self.hi_offset=16+len(self.full)*4
        self.locals=self.hi_offset+8
        self.full_size=(self.locals+(4 if release else 16)+15)//16*16

    def j(self,target,link=False):
        if isinstance(target,int):
            pc=self.base+4*len(self.rows)
            n.need(0 <= target <= 0xFFFFFFFF and target % 4 == 0,'Aligned32-bit jump')
            n.need(((pc+4)^target)&0xF0000000 == 0,'MIPS jump256MiB region')
        super().j(target,link)

    def load(self, reg, offset, base, width=4):
        self.mem({1:36,2:37,4:35}[width],reg,offset,base,width=width)
        self.nop()  # Deliberate, explicit R3000A load delay.

    def store(self, reg, offset, base, width=4):
        op = {1:40,2:41,4:43}[width]
        self.i(op,reg,base,offset,{1:'sb',2:'sh',4:'sw'}[width])

    def read(self, reg, address, width=4):
        n.need(reg != 't5', 't5 reserved for absolute memory address')
        self.li('t5',address)
        self.load(reg,0,'t5',width)

    def write(self, reg, address, width=4):
        n.need(reg != 't5', 't5 reserved for absolute memory address')
        self.li('t5',address)
        self.store(reg,0,'t5',width)

    def ck(self, reg, value, fail, temp='t4'):
        n.need(reg != temp, 'Check scratch must be distinct')
        self.li(temp,value); self.b(5,reg,temp,fail); self.nop()

    def eq(self, left, right, label):
        self.b(4,left,right,label); self.nop()

    def ne(self, left, right, label):
        self.b(5,left,right,label); self.nop()

    def go(self, target):
        self.j(target); self.nop()

    def call(self, target):
        self.j(target,True); self.nop()

    def ret(self):
        self.jr('ra'); self.nop()

    def checked(self, target, fail):
        self.call(target); self.eq('v0','zero',fail)

    def save(self, full=False):
        names,size,offset = (self.full,self.full_size,self.fo) if full else (SMALL,SMALL_SIZE,SO)
        self.add('sp','sp',-size)
        for reg in names:
            self.store(reg,offset[reg],'sp')
        if full:
            self.emit(R['t1']<<11|16,'mfhi t1'); self.store('t1',self.hi_offset,'sp')
            self.emit(R['t1']<<11|18,'mflo t1'); self.store('t1',self.hi_offset+4,'sp')

    def restore(self, full=False):
        names,size,offset = (self.full,self.full_size,self.fo) if full else (SMALL,SMALL_SIZE,SO)
        if full:
            self.load('t1',self.hi_offset,'sp'); self.emit(R['t1']<<21|17,'mthi t1')
            self.load('t1',self.hi_offset+4,'sp'); self.emit(R['t1']<<21|19,'mtlo t1')
        # Explicit nops avoid accidental last-register and RA load hazards.
        for reg in names:
            self.load(reg,offset[reg],'sp')
        self.add('sp','sp',size)


def dependencies(word):
    """Exact GPR read/write sets for this generator's admitted instruction set."""
    op,rs,rt,rd,fn=word>>26,(word>>21)&31,(word>>16)&31,(word>>11)&31,word&63
    if op==0:
        if fn in (0,2,3):return {rt},{rd}
        if fn==8:return {rs},set()
        if fn in (16,18):return set(),{rd}
        if fn in (17,19):return {rs},set()
        if fn==13:return set(),set()
        if fn in (33,35,36,37,38,43):return {rs,rt},{rd}
    if op==2:return set(),set()
    if op==3:return set(),{31}
    if op in (4,5):return {rs,rt},set()
    if op==15:return set(),{rt}
    if op in (9,11,12,13,14,35,36,37):return {rs},{rt}
    if op in (40,41,43):return {rs,rt},set()
    raise ValueError('Unrecognized dependency opcode')


def compact_load_nops(a):
    """Remove only a load's nop when the next instruction is independent.

    Preserve labelled nops and branch-delay nops. Relocate all symbolic fixups
    before assembly; never rewrite original game instructions or media.
    """
    labels=set(a.labels.values()); remove=set()
    for i in range(len(a.rows)-2):
        w=a.rows[i]['word']
        if w>>26 not in (35,36,37):continue
        if a.rows[i+1]['word'] or a.rows[i+1]['pc'] in labels:continue
        if i and (a.rows[i-1]['word']>>26 in (1,2,3,4,5,6,7) or
                  a.rows[i-1]['word']>>26==0 and a.rows[i-1]['word']&63 in (8,9)):
            continue
        register=(w>>16)&31
        reads,writes=dependencies(a.rows[i+2]['word'])
        if register not in reads|writes:remove.add(i+1)
    index={};count=0
    for i in range(len(a.rows)+1):
        index[i]=count
        if i not in remove:count+=1
    a.labels={k:a.base+4*index[(v-a.base)//4] for k,v in a.labels.items()}
    a.fix=[(index[i],label,kind) for i,label,kind in a.fix]
    a.rows=[dict(row,pc=a.base+4*index[i]) for i,row in enumerate(a.rows) if i not in remove]
    return len(remove)


def generate(release=False, compact_loads=False, *, code_base=CODE, state_base=STATE):
    CODE,STATE=code_base,state_base
    for name,address in [('code_base',CODE),('state_base',STATE)]:
        n.need(type(address) is int and 0x80000000 <= address < 0x90000000 and address % 4 == 0,
               name+' must be an aligned KSEG0/symbolic0x8 address')
    n.need(STATE+64 <= 0x90000000, 'State address arithmetic must not wrap')
    a = Assembler(CODE,release)
    sections = []
    def section(name):
        sections.append((name,a.base+len(a.rows)*4)); a.label(name)
    def phase(value):
        a.li('t1',value); a.store('t1',4,'t0')
    def valid(fail):
        a.li('t0',STATE); a.checked('state_valid',fail)
    def owner(fail):
        a.checked('identity',fail); a.checked('prefix',fail)
    def pair(reg, lo, hi):
        a.read(reg,lo,2); a.read('t2',hi,2)
        a.shift(0,'t2','t2',16,'sll'); a.rr(37,reg,reg,'t2','or')
    def zero_queues(fail):
        for address,width in ((0x80157428,2),(0x8015742A,2),(0x8015742C,2),
                              (0x8015742E,1),(0x8015742F,1),(0x80157430,1)):
            a.read('t1',address,width); a.ne('t1','zero',fail)
    def original_call(name):
        a.call(CALLEES[name])
        if not release:a.mov('s2','v0'); a.call('protected')
    retreg='v0' if release else 's2'

    # Separate initialization entry; no loader or patch location is selected.
    section('init_entry'); a.save(); a.li('t0',STATE)
    a.mov('t1','t0'); a.li('t2',16); a.label('init_loop')
    a.store('zero',0,'t1'); a.add('t1','t1',4); a.add('t2','t2',-1)
    a.ne('t2','zero','init_loop')
    for offset,value in ((0,MAGIC),(12,1),(60,CANARY)):
        a.li('t1',value); a.store('t1',offset,'t0')
    a.restore(); a.ret()

    # Patch8006A7A4: j input_entry; or s0,s3,v0.
    section('input_entry'); a.save()
    a.store('zero',-0x3F94,'at',2)  # Original synthetic clear exactly once.
    valid('input_end'); a.checked('eligible','input_clear')
    a.load('t1',4,'t0'); a.li('t2',PROMPT); a.ne('t1','t2','input_new')
    a.checked('prefix','input_new'); a.go('input_released')
    a.label('input_new'); a.call('clear'); phase(PROMPT)
    a.load('t1',12,'t0'); a.store('t1',16,'t0')
    a.li('t1',STACK); a.add('t2','t0',24); a.li('t3',6)
    a.label('capture_prefix'); a.load('t4',0,'t1'); a.store('t4',0,'t2')
    a.add('t1','t1',4); a.add('t2','t2',4); a.add('t3','t3',-1)
    a.ne('t3','zero','capture_prefix')
    a.label('input_released')
    a.read('t1',0x801557E4,2); a.read('t2',0x801557F4,2)
    a.rr(37,'t1','t1','t2','or'); a.i(12,'t1','t1',0x80,'andi')
    a.ne('t1','zero','input_admission'); a.li('t1',1); a.store('t1',8,'t0')
    a.label('input_admission'); a.load('t1',8,'t0'); a.eq('t1','zero','input_end')
    a.load('t1',SO['v0'],'sp'); a.ne('t1','zero','input_end')
    for address in (0x801557E2,0x801557E4,0x801557F2,0x801557F4):
        a.read('t1',address,2); a.ck('t1',0x80,'input_end')
    for address in (0x801557E6,0x801557F6):
        a.read('t1',address,2); a.i(12,'t1','t1',0x80,'andi'); a.ne('t1','zero','input_end')
    a.ck('s0',0x80,'input_end'); a.load('t1',20,'t0'); a.add('t1','t1',1)
    a.store('t1',20,'t0'); a.store('t1',48,'t0'); phase(DECISION)
    a.store('zero',8,'t0'); a.i(13,'s0','s0',0x20,'ori'); a.go('input_end')
    a.label('input_clear'); a.call('clear')
    a.label('input_end'); a.restore(); a.go(0x8006A7AC)

    section('dispatch_entry'); a.save(); valid('dispatch_end')
    a.load('t1',4,'t0'); a.eq('t1','zero','dispatch_end')
    a.li('t2',ACTIVE); a.eq('t1','t2','fault')
    a.li('t2',FAULT); a.eq('t1','t2','fault')
    a.li('t2',PROMPT); a.ne('t1','t2','dispatch_request')
    a.checked('eligible','dispatch_clear'); a.checked('prefix','dispatch_clear')
    a.go('dispatch_end')
    a.label('dispatch_request'); owner('dispatch_clear')
    a.load('t1',4,'t0'); a.i(11,'t2','t1',AWAIT,'sltiu')
    a.ne('t2','zero','dispatch_transition'); a.read('t2',PARAM)
    a.li('t3',0x80011D56); a.eq('t2','t3','dispatch_clear')
    a.label('dispatch_transition'); a.load('t1',4,'t0'); a.read('t2',PARAM)
    a.li('t3',JOIN); a.ne('t1','t3','dispatch_animation')
    a.ck('t2',0x80011DFC,'dispatch_end'); phase(AWAIT); a.go('dispatch_end')
    a.label('dispatch_animation'); a.ck('t1',AWAIT,'dispatch_end')
    a.ck('t2',0x80011E5D,'dispatch_end'); a.read('t1',OPCODE)
    a.ck('t1',6,'dispatch_end'); phase(ARMED); a.go('dispatch_end')
    a.label('dispatch_clear'); a.call('clear')
    a.label('dispatch_end'); a.restore(); a.load('v0',0x28C,'gp'); a.go(0x80069ADC)

    # Patch80069AF4: j return_entry; addu v1,v0,zero.
    section('return_entry'); a.save(); valid('return_end')
    a.load('t1',4,'t0'); a.i(11,'t2','t1',DECISION,'sltiu')
    a.ne('t2','zero','return_end'); a.li('t2',ACTIVE); a.eq('t1','t2','fault')
    a.li('t2',FAULT); a.eq('t1','t2','fault'); owner('return_clear')
    a.load('t1',4,'t0'); a.li('t2',DECISION); a.ne('t1','t2','return_semantic')
    a.read('t1',PARAM); a.ck('t1',0x80011D56,'return_clear')
    a.read('t1',OPCODE); a.ck('t1',0x51,'return_clear')
    a.load('t1',SO['v0'],'sp'); a.ck('t1',0x5002,'return_clear')
    a.load('t1',20,'t0'); a.load('t2',48,'t0'); a.ne('t1','t2','return_clear')
    phase(SEMANTIC); a.go('return_end')
    a.label('return_semantic'); a.ck('t1',SEMANTIC,'return_end')
    a.read('t1',PARAM); a.ck('t1',0x80011D5F,'return_clear')
    a.read('t1',OPCODE); a.ck('t1',0x51,'return_clear')
    a.load('t1',SO['v0'],'sp'); a.ck('t1',0x5001,'return_clear')
    for address,value in ((0x8013C12C,11),(0x80156173,0),(0x80152660,0)):
        a.read('t1',address,1); a.ck('t1',value,'return_clear')
    phase(JOIN); a.go('return_end')
    a.label('return_clear'); a.call('clear')
    a.label('return_end'); a.restore()
    a.b(4,'v1','zero','return_zero'); a.shift(3,'a0','v1',12,'sra')
    a.go(0x80069B00); a.label('return_zero'); a.go(0x80069D48)

    section('reset_entry'); a.save(); valid('reset_end'); a.call('clear')
    a.load('t1',12,'t0'); a.add('t1','t1',1); a.store('t1',12,'t0')
    a.label('reset_end'); a.restore(); a.li('v0',0x80010000)
    a.load('v0',0x614,'v0'); a.go(0x80069858)

    section('adapter_entry'); a.save(True); valid('adapter_original')
    a.load('t1',4,'t0'); a.li('t2',ACTIVE); a.eq('t1','t2','fault')
    a.li('t2',FAULT); a.eq('t1','t2','fault'); a.ck('t1',ARMED,'adapter_reject')
    owner('adapter_reject')
    for address,value in ((PARAM,0x8001845F),(OPCODE,0x70),(DEPTH,7),(STACK+24,0x80011E61)):
        a.read('t1',address); a.ck('t1',value,'adapter_reject')
    a.load('t1',a.fo['ra'],'sp'); a.ck('t1',0x800D4708,'adapter_reject')
    a.checked('preflight','adapter_reject')
    a.read('t1',PARAM); a.store('t1',a.locals,'sp')
    if not release:
        pair('t1',RAW0,RAW1); a.store('t1',a.locals+4,'sp')
        pair('t1',0x8013C112,0x8013C10A); a.store('t1',a.locals+8,'sp')
    a.store('zero',8,'t0'); a.store('zero',48,'t0'); phase(ACTIVE)
    a.mov('s0','zero'); a.mov('s1','zero')
    a.label('side_start'); a.eq('s0','zero','side_first_operand')
    a.li('t1',0x801636DB); a.go('side_operand_ready')
    a.label('side_first_operand'); a.li('t1',0x801606DB)
    a.label('side_operand_ready'); a.write('t1',PARAM)
    original_call('limits')
    if not release:
        a.ck(retreg,0x6003,'fault')
        for address in (0x80157431,0x80157432):
            a.read('t1',address,1); a.ck('t1',1,'fault')
    original_call('phase')
    if not release:
        a.ck(retreg,0x6001,'fault')
        a.shift(0,'t1','s0',1,'sll'); a.add('t1','t1',5)
        a.read('t2',0x80151450); a.ne('t1','t2','fault')
    for name in ('attacker_en','defender_en','hp'):
        original_call(name)
    a.label('queue_check')
    a.read('t1',0x80157428,2); a.read('t2',0x8015742A,2)
    a.rr(37,'t1','t1','t2','or'); a.read('t2',0x8015742C,2)
    a.rr(37,'t1','t1','t2','or'); a.eq('t1','zero','queue_done')
    a.add('s1','s1',1); a.i(11,'t1','s1',97,'sltiu'); a.eq('t1','zero','fault')
    original_call('drain'); a.go('queue_check')
    a.label('queue_done')
    if not release:
        for address in (0x8015742E,0x8015742F,0x80157430):
            a.read('t1',address,1); a.ck('t1',255,'fault')
        a.eq('s0','zero','check_result_first'); a.read('t1',0x8013C10C,2)
        a.go('check_result_ready'); a.label('check_result_first'); a.read('t1',0x8013C114,2)
        a.label('check_result_ready'); a.ne('t1','zero','fault')
    original_call('side_end')
    if not release:zero_queues('fault')
    a.ne('s0','zero','side_second_done'); a.ck(retreg,0x500B,'fault')
    if not release:a.read('t1',0x80151450); a.ck('t1',3,'fault')
    a.li('s0',1); a.go('side_start')
    a.label('side_second_done'); a.ck(retreg,0x5001,'fault')
    if not release:a.read('t1',0x80151450); a.ck('t1',7,'fault')
    a.load('t1',a.locals,'sp'); a.write('t1',PARAM); a.li('t0',STATE); a.call('clear')
    a.restore(True); a.li('v0',0x6001); a.ret()
    a.label('adapter_reject'); a.li('t0',STATE); a.call('clear')
    a.label('adapter_original'); a.restore(True); a.li('a2',0x801606AC); a.go(0x800D5668)

    section('state_valid')
    a.load('t1',0,'t0'); a.ck('t1',MAGIC,'bool_false')
    if not release:a.load('t1',60,'t0'); a.ck('t1',CANARY,'bool_false')
    a.load('t1',4,'t0'); a.i(11,'t2','t1',9,'sltiu'); a.eq('t2','zero','bool_false')
    a.go('bool_true')

    section('clear')
    for offset in ((4,8,16,48,52,56) if release else (4,8,16,24,28,32,36,40,44,48,52,56)):
        a.store('zero',offset,'t0')
    a.ret()

    section('eligible')
    for address,value,width in ((PARAM,0x80011D56,4),(OPCODE,0x51,4),
        (0x80011D56,1,2),(0x8013C12C,11,1),(0x80156173,0,1),
        (0x80152660,0,1),(DEPTH,6,4),(STACK+20,0x800173B1,4)):
        a.read('t1',address,width); a.ck('t1',value,'bool_false')
    a.go('identity')  # Tail-call preserves helper return address.

    section('identity'); a.li('t1',0x80156010); a.li('t2',1); a.li('t3',16)
    a.label('identity_loop'); a.load('t4',0,'t1',2)
    a.i(14,'t5','t2',0xFFFF,'xori'); a.ne('t4','t5','bool_false')
    a.shift(0,'t2','t2',1,'sll'); a.add('t1','t1',2); a.add('t3','t3',-1)
    a.ne('t3','zero','identity_loop'); a.go('bool_true')

    section('prefix')
    a.load('t1',12,'t0'); a.load('t2',16,'t0'); a.ne('t1','t2','bool_false')
    a.read('t1',DEPTH); a.i(11,'t2','t1',6,'sltiu'); a.ne('t2','zero','bool_false')
    a.i(11,'t2','t1',17,'sltiu'); a.eq('t2','zero','bool_false')
    a.li('t1',STACK); a.add('t2','t0',24); a.li('t3',6)
    a.label('prefix_loop'); a.load('t4',0,'t1'); a.load('t5',0,'t2')
    a.ne('t4','t5','bool_false'); a.add('t1','t1',4); a.add('t2','t2',4)
    a.add('t3','t3',-1); a.ne('t3','zero','prefix_loop'); a.go('bool_true')

    section('preflight')
    for address,value,width in ((0x8013C110,3,2),(0x8013C108,2,2),
        (0x80151450,1,4),(0x8015627E,0,2),
        (0x8013BD34,RAW_BASE,4),(0x8013C116,0,2),(0x8013C10E,0,2)):
        a.read('t1',address,width); a.ck('t1',value,'bool_false')
    if not release:a.read('t1',0x80153554); a.ck('t1',0,'bool_false')
    zero_queues('bool_false')
    if not release:
        a.li('t1',0x801574E2); a.li('t2',16); a.label('table_zero_loop')
        a.load('t3',0,'t1',2); a.ne('t3','zero','bool_false')
        a.add('t1','t1',2); a.add('t2','t2',-1); a.ne('t2','zero','table_zero_loop')
    for address in (0x801606DA,0x801636DA):
        a.read('t1',address,2); a.ck('t1',0x0E70,'bool_false')
        a.read('t1',address+2,2); a.ck('t1',0x0101,'bool_false')
    # Values are read dynamically, never pinned to336/326 or900/800.
    # Scope is the known pair of raw rows and descriptor owners, not all battles.
    for record,desc,raw in ((0x8013C110,0x8015D948,RAW0),(0x8013C108,0x8015A428,RAW1)):
        a.read('t1',record+2,2); a.eq('t1','zero','bool_false')
        a.read('t2',record+4,2); a.ne('t1','t2','bool_false')
        a.read('t2',desc+14,2); a.rr(43,'t3','t1','t2','sltu')
        a.eq('t3','zero','bool_false')
        a.read('t1',raw,2); a.ne('t1','t2','bool_false')
        a.read('t1',desc+16,2); a.rr(43,'t3','t1','t2','sltu')
        a.ne('t3','zero','bool_false')
    a.go('bool_true')

    # Post-consumption invariant failure never branches to original animation.
    if not release:
        section('protected'); a.li('t0',STATE)
        a.load('t1',4,'t0'); a.ck('t1',ACTIVE,'fault')
        for address,value,width in ((0x8013C110,3,2),(0x8013C108,2,2),(DEPTH,7,4)):
            a.read('t1',address,width); a.ck('t1',value,'fault')
        pair('t1',RAW0,RAW1); a.load('t3',a.locals+4,'sp'); a.ne('t1','t3','fault')
        pair('t1',0x8013C112,0x8013C10A); a.load('t3',a.locals+8,'sp'); a.ne('t1','t3','fault')
        a.ret()

    section('bool_true'); a.li('v0',1); a.ret()
    section('bool_false'); a.mov('v0','zero'); a.ret()
    section('fault'); a.li('t0',STATE); phase(FAULT)
    a.li('t1',1); a.store('t1',52,'t0')
    a.label('fault_stop'); a.emit((0x534B<<6)|13,'break 0x534b')
    a.go('fault_stop')  # Diagnostic-only terminal path, not a shipping recovery.

    removed_nops=compact_load_nops(a) if compact_loads else 0
    helper = a.finish()
    n.need(len(helper) % 4 == 0 and CODE+len(helper) <= 0x90000000, 'Code address arithmetic must not wrap')
    n.need(CODE+len(helper) <= STATE or STATE+64 <= CODE, 'Code and state must not overlap')
    spans = []
    for i,(name,_) in enumerate(sections):
        begin=a.labels[name]
        end = a.labels[sections[i+1][0]] if i+1<len(sections) else CODE+len(helper)
        spans.append({'name':name,'begin':begin,'end_exclusive':end,'bytes':end-begin})
    # Exact 2-word contracts, emitted as metadata only, never written to an EXE.
    def jump(label): return 0x08000000|(a.labels[label]>>2&0x3FFFFFF)
    hooks = [
        {'site':0x8006A7A4,'entry':'input_entry','words':[jump('input_entry'),0x02628025],'resume':[0x8006A7AC]},
        {'site':0x80069AD4,'entry':'dispatch_entry','words':[jump('dispatch_entry'),0],'resume':[0x80069ADC]},
        {'site':0x80069AF4,'entry':'return_entry','words':[jump('return_entry'),0x00401821],'resume':[0x80069B00,0x80069D48]},
        {'site':0x800D5660,'entry':'adapter_entry','words':[jump('adapter_entry'),0],'resume':[0x800D5668,0x800D4708]},
        {'site':0x80069850,'entry':'reset_entry','words':[jump('reset_entry'),0],'resume':[0x80069858]},
    ]
    return {'helper':helper,'rows':a.rows,'bootstrap_rows':[], 'labels':a.labels,
            'sections':spans,'hooks':hooks, 'stack':{'small_frame_bytes':SMALL_SIZE,
            'adapter_frame_bytes':a.full_size,'outgoing_argument_bytes_in_each_frame':16,
            'nested_original_callee_bytes':None}, 'state_bytes':64,
            'code_base':CODE,'state_base':STATE,
            'release_partition':release,'removed_load_nops':removed_nops}


def budget(release=False,compact_loads=False, *, code_base=CODE, state_base=STATE):
    g = generate(release,compact_loads,code_base=code_base,state_base=state_base); code = len(g['helper']); total = (code+64+15)//16*16
    return {'schema':'srw3-square-native-concrete-budget-v1',
        'code_bytes':code,'code_words':code//4,'state_bytes':64,
        'owned_code_state_rounded16_bytes':total,'hook_replacement_bytes':40,
        'shortfall_against928_owner_bytes':total-928,
        'code_shortfall_against128_fragmented_padding_bytes':code-128,
        'sections':g['sections'],'stack':g['stack'],
        'helper_sha256':hashlib.sha256(g['helper']).hexdigest(),
        'release_partition':release,'removed_load_nops':g['removed_load_nops'],
        'assembler_source_sha256':PIN,'placement_selected':False,'loader_implemented':False,
        'game_media_generated':False,'native_game_execution':False,
        'limits':['Concrete conservative implementation size, not a mathematical optimum.',
                  'Diagnostic BREAK after post-consumption invariant failure is not a shipping recovery policy.',
                  'Original callees are modeled by contract stubs in synthetic tests, not executed.',
                  'External original-callee stack high-water is separate and unmeasured.']}


if __name__ == '__main__':
    print(json.dumps(budget(),indent=2))
