# SPDX-License-Identifier: MIT
"""Self-authored MIPS-I candidate for the bounded SFC ordinary final boundary.

Standalone ABI: a0=core u16, a1=current HP u16, a2=flags (hit1, defend2,
critical4, heat8). Returns v0=damage and v1=kill marker 8000 or0.
No RNG, states, game tables, stores, natural adapter or permanent splice.
"""
BASE=0x80154000

def reference(core,hp,hit,defend,critical,heat):
    for n,v in [('core',core),('hp',hp)]:
        if type(v) is not int or not 0<=v<=65535:raise ValueError('Bad '+n)
    for n,v in [('hit',hit),('defend',defend),('critical',critical),('heat',heat)]:
        if type(v) is not int or v not in (0,1):raise ValueError('Bad '+n)
    if not hit:return dict(damage=0,kill_flag=0)
    d=core//2 if defend else core
    if critical or heat:d=min(9999,d*2)
    if d==0:d=1
    kill=d>=hp
    return dict(damage=min(d,hp),kill_flag=0x8000 if kill else 0)

def generate():
    import struct
    words=[];labels={};fixups=[]
    def emit(w):words.append(w)
    def imm(op,rt,rs,n):emit(op<<26|rs<<21|rt<<16|(n&65535))
    def move(d,s):emit(s<<21|d<<11|33)
    def label(n):labels[n]=len(words)
    def branch(op,rs,rt,n):fixups.append((len(words),n));imm(op,rt,rs,0);emit(0)
    move(2,0);move(3,0);imm(12,8,6,1);branch(4,8,0,'finish')
    move(2,4);imm(12,8,6,2);branch(4,8,0,'after_half');emit(2<<16|2<<11|1<<6|2)
    label('after_half');imm(12,8,6,12);branch(4,8,0,'minimum');emit(2<<16|2<<11|1<<6)
    imm(13,9,0,9999);emit(9<<21|2<<16|8<<11|43);branch(4,8,0,'minimum');move(2,9)
    label('minimum');branch(5,2,0,'hp_cap');imm(13,2,0,1)
    label('hp_cap');emit(2<<21|5<<16|8<<11|43);branch(5,8,0,'finish');move(2,5);imm(13,3,0,0x8000)
    label('finish');emit(31<<21|8);emit(0)
    for i,name in fixups:words[i]|=(labels[name]-i-1)&65535
    return b''.join(struct.pack('<I',w) for w in words)

def make_cases():
    cases=[]
    values=[0,1,2,3,9,10,650,651,4999,5000,9999,10000,10200,32767,32768,65535]
    for core in values:
        for flags in (0,1,3,5,9,13,7,11,15):
            c=dict(core=core,hp=65535,hit=flags&1,defend=(flags>>1)&1,critical=(flags>>2)&1,heat=(flags>>3)&1)
            cases.append(dict(name=f'core_{core}_flags_{flags}',**c,expected=reference(**c)))
    for hp in (0,1,2,649,650,651,652):
        for hit in (0,1):
            c=dict(core=651,hp=hp,hit=hit,defend=0,critical=0,heat=0)
            cases.append(dict(name=f'hp_{hp}_hit_{hit}',**c,expected=reference(**c)))
    for hp in (0,1,649,650,651):
        c=dict(core=650,hp=hp,hit=1,defend=0,critical=0,heat=0)
        cases.append(dict(name=f'sfc_source_hp_{hp}',**c,expected=reference(**c)))
    c=dict(core=650,hp=1500,hit=0,defend=0,critical=0,heat=0)
    cases.append(dict(name='sfc_source_miss',**c,expected=reference(**c)))
    for core in (650,651):
        for flags in (0,1,3,5,9,13,7,11,15):
            c=dict(core=core,hp=1500,hit=flags&1,defend=(flags>>1)&1,critical=(flags>>2)&1,heat=(flags>>3)&1)
            if not any(all(r[k]==v for k,v in c.items()) for r in cases):
                cases.append(dict(name=f'sfc_source_core_{core}_flags_{flags}',**c,expected=reference(**c)))
    c=dict(core=0,hp=0,hit=0,defend=0,critical=0,heat=0)
    cases.append(dict(name='sfc_source_miss_hp_zero',**c,expected=reference(**c)))
    c=dict(core=0,hp=0,hit=0,defend=1,critical=0,heat=0)
    cases.append(dict(name='sfc_source_defend_miss_hp_zero',**c,expected=reference(**c)))
    return cases
