# SPDX-License-Identifier: MIT
"""Frozen self-authored enqueue/drain arithmetic only; no game addresses or IO."""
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
