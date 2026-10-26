# SPDX-License-Identifier: MIT
"""SRW3 repeated MAP-start index scopes; immutable pairs, original I/O fallback.

The old 2-KiB helper is a retained baseline and is deliberately not modified.
This component is linked only into the independently checked 8-MiB core tail.
"""
from pathlib import Path
import importlib.util

p = Path(__file__).resolve().parent.parent / 'index-cache-native/native_cache.py'
s = importlib.util.spec_from_file_location('srw3_baseline_assembler', p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)

BASE, LIMIT, STATE = 0x8020EB00, 0x80210000, 0x8021E000
ACT, GEN, VALID, DEPTH, PREFIX, ROOT, PENDING, FRAME = 0, 4, 8, 12, 16, 80, 84, 88
STATE_BYTES = 96
VM, VM_DEPTH, VM_PREFIX = 0x8013BF78, 0x8013BF98, 0x80150D08
ROOT_SLOT, ROOT_VALUE = 0x80010614, 0x80010618
START, END, HEADER_ISSUER = 0x80010BE9, 0x80010C1E, 0x80010BEA
ISSUERS = (0x80010BFB, 0x80010C07, 0x80010C13)
DIR_ORIGIN, DIR_LENGTH, INDEX_SLOT = 0x80150DD6, 0x80150E58, 0x8011D0FC
ORIGIN, LENGTH = 0x00561847, 3008393


def emit(pairs, *, root_target, init_target, header_frame_delta):
    """Bindings are accepted only by the separate pinned-input integration gate.

    pairs are file17/header words independently read from the accepted SRW3 disc.
    root_target and init_target must be the *existing* accepted core entries.
    header_frame_delta is independently decoded from both native stack frames.
    """
    m.need(len(pairs) == 3 and all(len(p) == 2 for p in pairs), 'Three pairs')
    for i, (lo, hi) in enumerate(pairs):
        m.need(0 <= lo <= hi and hi - lo < 0x7FFFFFFC and
               hi + (179+i)*8 + 4 <= LENGTH, 'Bounded immutable pair')
    for addr in (root_target, init_target):
        m.need(0x80200000 <= addr < BASE and addr % 4 == 0, 'Existing core entry')
    m.need(0 <= header_frame_delta <= 512 and header_frame_delta % 8 == 0,
           'Decoded native frame delta')
    a = m.Assembler(BASE)
    regs = ['v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5',
            't6','t7','t8','t9','ra']
    def ld(r, off=0, base='t0', width=4):
        a.mem({1:36,2:37,4:35}[width], r, off, base); a.nop()
    def st(r, off=0, base='t0'): a.sw(r, off, base)
    def eq(x,y,label): a.b(4,x,y,label); a.nop()
    def ne(x,y,label): a.b(5,x,y,label); a.nop()
    def jump(label): a.j(label); a.nop()
    def ck(r,n,label): a.li('t7',n); ne(r,'t7',label)
    def read(r,addr,width=4): a.li('t6',addr); ld(r,0,'t6',width)
    def save(): m.save(a,regs,80)
    def restore(): m.restore(a,regs,80)
    def invalid():
        a.li('t0',STATE)
        for off in (VALID,PENDING,ACT): st('zero',off)
    def identity(bad):
        read('t1',DIR_ORIGIN,2); ck('t1',ORIGIN & 65535,bad)
        read('t1',DIR_ORIGIN+2,2); ck('t1',ORIGIN >> 16,bad)
        read('t1',DIR_LENGTH); ck('t1',LENGTH,bad)
        read('t1',INDEX_SLOT); ck('t1',0xFFFFFFFF,bad)
    def context(tag,bad):
        a.li('t0',STATE); ld('t1',ACT); ck('t1',1,bad)
        ld('t1',GEN); eq('t1','zero',bad)
        ld('t1',DEPTH); a.i(11,'t2','t1',16,'sltiu'); eq('t2','zero',bad)
        read('t2',VM_DEPTH); ne('t1','t2',bad)
        read('t2',ROOT_SLOT); ck('t2',ROOT_VALUE,bad)
        ld('t3',ROOT); ne('t2','t3',bad)
        eq('t1','zero',tag+'_done')
        a.li('t2',VM_PREFIX); a.li('t3',STATE+PREFIX)
        a.label(tag+'_loop'); ld('t4',0,'t2'); ld('t5',0,'t3')
        ne('t4','t5',bad); a.add('t2','t2',4); a.add('t3','t3',4)
        a.add('t1','t1',-1); ne('t1','zero',tag+'_loop'); a.label(tag+'_done')
    # Chain existing init. No change to its music/skip/image-disabled behavior.
    a.label('init'); a.add('sp','sp',-24); st('ra',20,'sp')
    a.j(init_target,True); a.nop(); a.li('t0',STATE)
    for off in range(0,STATE_BYTES,4): st('zero',off)
    ld('ra',20,'sp'); a.add('sp','sp',24); a.jr('ra'); a.nop()
    # The old root adapter still clears skip ownership and replays native words.
    a.label('root'); a.add('sp','sp',-8); st('t0',0,'sp'); invalid()
    ld('t0',0,'sp'); a.add('sp','sp',8); jump(root_target)
    a.label('scope'); save(); a.li('t0',STATE)
    ck('v0',START,'not_start'); invalid(); ld('t1',GEN)
    ck('t1',0xFFFFFFFF,'increment'); jump('scope_out')
    a.label('increment'); a.add('t1','t1',1); st('t1',GEN)
    read('t1',ROOT_SLOT); ck('t1',ROOT_VALUE,'scope_bad'); st('t1',ROOT)
    read('t1',VM_DEPTH); a.i(11,'t2','t1',16,'sltiu')
    eq('t2','zero','scope_bad'); st('t1',DEPTH)
    eq('t1','zero','scope_publish'); a.li('t2',VM_PREFIX); a.li('t3',STATE+PREFIX)
    a.label('scope_copy'); ld('t4',0,'t2')
    a.li('t5',0x80010000); a.rr(43,'t5','t4','t5','sltu'); ne('t5','zero','scope_bad')
    a.li('t5',0x80200000); a.rr(43,'t5','t4','t5','sltu'); eq('t5','zero','scope_bad')
    st('t4',0,'t3'); a.add('t2','t2',4); a.add('t3','t3',4)
    a.add('t1','t1',-1); ne('t1','zero','scope_copy')
    a.label('scope_publish'); a.li('t1',1); st('t1',ACT); jump('scope_out')
    a.label('not_start'); ld('t1',ACT); eq('t1','zero','scope_out')
    # Any exit, interruption or context change forfeits reuse; normal VM remains.
    a.li('t1',START); a.rr(43,'t2','v0','t1','sltu'); ne('t2','zero','scope_bad')
    a.li('t1',END); a.rr(43,'t2','v0','t1','sltu'); eq('t2','zero','scope_bad')
    context('scope_context','scope_bad'); jump('scope_out')
    a.label('scope_bad'); invalid()
    a.label('scope_out'); restore(); a.j(0x80069D38); a.add('v0','v0',1)
    # Native table load remains in installed hook delay slot. First save insn
    # consumes its load delay. Only this invocation's local pointer can change.
    for kind,reg,mode,index,resume in [('async','s0','s1','s4',0x80058E04),
                                     ('sync','t0','a0','a2',0x8005904C)]:
        a.label(kind); save(); a.mov('t8',reg); a.mov('t6',mode); a.mov('t7',index)
        a.j('lookup',True); a.nop()
        a.label(kind+'_lookup_return')
        if reg == 't0': st('t8',regs.index('t0')*4,'sp')
        else: a.mov(reg,'t8')
        restore(); a.j(resume); a.li('v0',-1)
    a.label('lookup'); a.li('t5',17); ne('t6','t5','lookup_out')
    a.li('t4',0xFFFFFFFF); ne('t8','t4','lookup_out')
    a.li('t5',189); eq('t7','t5','receipt')
    a.add('t5','t7',-179); a.i(11,'t4','t5',3,'sltiu'); eq('t4','zero','lookup_out')
    a.shift(0,'t4','t5',3,'sll'); a.shift(0,'t5','t5',2,'sll')
    a.rr(33,'t4','t4','t5','addu'); a.li('t5',ISSUERS[0]); a.rr(33,'t4','t4','t5','addu')
    read('t5',VM); ne('t4','t5','lookup_bad')
    a.li('t0',STATE); ld('t9',GEN); context('lookup_context','lookup_bad')
    ld('t1',VALID); ne('t1','t9','lookup_out'); identity('lookup_bad')
    # Loaded code is immutable by ownership, but still writable PS1 RAM.
    # Reauthenticate every owned pair before exposing a local parser pointer.
    a.addr('t6','pairs')
    for i,v in enumerate(value for pair in pairs for value in pair):
        ld('t1',i*4,'t6'); ck('t1',v,'lookup_bad')
    ld('t1',GEN); ne('t1','t9','lookup_bad'); ld('t1',VALID); ne('t1','t9','lookup_out')
    ld('t1',ACT); ck('t1',1,'lookup_out')
    a.addr('t8','pairs'); a.add('t8','t8',-179*8); jump('lookup_out')
    a.label('receipt')
    # Only sync wrapper may create a receipt. Return link identifies its caller.
    a.addr('t5','sync_lookup_return'); ne('ra','t5','lookup_out')
    context('receipt_context','lookup_bad'); read('t1',VM); ck('t1',HEADER_ISSUER,'lookup_bad')
    identity('lookup_bad'); ld('t1',PENDING); ne('t1','zero','lookup_bad')
    ld('t1',GEN); st('t1',PENDING); a.add('t1','sp',80); st('t1',FRAME)
    jump('lookup_out')
    a.label('lookup_bad'); invalid()
    a.label('lookup_out'); a.jr('ra'); a.nop()
    a.label('header'); save(); ck('s5',17,'header_out'); ck('s2',189,'header_out')
    a.li('t0',STATE); ld('t9',GEN); context('header_context','header_bad')
    ld('t1',PENDING); ne('t1','t9','header_bad')
    ld('t1',FRAME); a.add('t2','sp',80+header_frame_delta); ne('t1','t2','header_bad')
    st('zero',PENDING); ne('v0','zero','header_bad')
    for r,n in [('s3',0xFFFFFFFF),('s4',3),('s6',3),('s7',0x801C0000)]: ck(r,n,'header_bad')
    read('t1',VM); ck('t1',HEADER_ISSUER,'header_bad'); identity('header_bad')
    for i,v in enumerate(value for pair in pairs for value in pair):
        read('t1',0x801C0598+4*i); ck('t1',v,'header_bad')
    context('publish_context','header_bad'); ld('t1',GEN); ne('t1','t9','header_bad')
    st('t9',VALID); jump('header_out')
    a.label('header_bad'); invalid()
    a.label('header_out'); restore(); a.b(4,'v0','s3','header_failure')
    a.emit(0x02921004,'original sllv v0,s2,s4')
    jump(0x800589C4); a.label('header_failure'); jump(0x80058894)
    a.label('pairs')
    for value in (v for pair in pairs for v in pair): a.emit(value,'immutable pair')
    code = a.finish(); m.need(BASE+len(code) <= LIMIT,'Reserved core tail budget')
    return dict(code=code, rows=a.rows, labels=a.labels, bootstrap_rows=[],
                state=STATE, state_bytes=STATE_BYTES, pairs=a.labels['pairs'],
                root_target=root_target, init_target=init_target,
                header_frame_delta=header_frame_delta)
