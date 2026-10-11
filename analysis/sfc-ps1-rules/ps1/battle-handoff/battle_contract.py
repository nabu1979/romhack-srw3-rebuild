# SPDX-License-Identifier: MIT
"""Small arithmetic contracts for observed normal handoff; no game execution."""
def require(ok, message):
    if not ok: raise ValueError(message)

def enqueue(d4, residual, current, limit):
    require(all(type(v) is int for v in [d4,residual,current,limit]), 'Need integers')
    require(0<=d4<=65535 and 0<=residual<=65535 and 0<=current<=255 and 0<=limit<=255, 'Out of field range')
    n=(limit-current)&255
    if current==255 or n==0:
        return dict(transferred=0,d4=d4,residual=residual,current=current,skipped=True)
    q=d4//n
    next_current=(current+1)&255
    if next_current==limit: next_current=255
    return dict(transferred=q,d4=(d4-q)&65535,residual=(residual+q)&65535,current=next_current,skipped=False)

def drain(residual, hp):
    require(type(residual) is int and type(hp) is int and 0<=residual<=65535 and 0<=hp<=65535,'Out of field range')
    if residual==0: return dict(step=0,residual=0,hp=hp)
    step=max(residual>>2,1)
    return dict(step=step,residual=residual-step,hp=max(hp-step,0))

def raw_row(pointer, resolved):
    require(0x80000000<=pointer<0x80200000 and 0x80000000<=resolved<0x80200000,'Outside KSEG0 RAM')
    delta=resolved-pointer
    require(delta>=0 and delta%30==0,'Not a raw-row boundary')
    index=delta//30
    require(index<=255,'Outside byte index domain')
    return {'index':index,'hp_address':resolved+22,'within_static_116_rows':index<116}

def store_successor(pc, previous_word):
    if pc==0x800d0ce0: return 0x800d0ce8
    op=previous_word>>26; fn=previous_word&63
    branch=(op==1 or 2<=op<=7 or (op==0 and fn in [8,9]) or (16<=op<=19 and (previous_word>>21)&31==8))
    return None if branch else pc+4
