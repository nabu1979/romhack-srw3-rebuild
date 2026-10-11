# SPDX-License-Identifier: MIT
"""Own-code bounded models for confirmed original counter-action consumers."""
DEFEND=0xfc
EVADE=0xfd
UNABLE=0xfb

def choose_ps1(half_hit,half_damage,hp):
    """8007C69C core. Inputs are already calculated, not raw combat stats."""
    if not 0<=half_hit<=255 or not 0<=half_damage<=65000 or not 0<=hp<=65535:
        raise ValueError('Input outside the verified integer domain')
    if half_damage<hp and (half_hit>=76 or (half_hit>=65 and half_damage*100//hp<71)):
        return DEFEND
    return EVADE

def hit_tail(raw_hit,evade=False,disrupt=False,sure_hit=False):
    """8007B500 tail; earlier hirameki zero-return and core are outside scope."""
    if not -32768<=raw_hit<=32767:raise ValueError('Signed 16-bit raw rate required')
    value=max(raw_hit,0)
    if disrupt:value//=2
    if evade:value//=2
    return 100 if sure_hit else min(value,100)

def normal_defense_damage(damage,result_flags):
    """80095304..14 only, after soul/hot-blood/critical, before other effects."""
    if not 0<=damage<=0xffffffff:raise ValueError('Unsigned 32-bit damage required')
    return damage//2 if result_flags&0x30==0x20 else damage

def sfc_choice(core_damage,hp,armor_raw,raw_intuition):
    """Comparison oracle from separately verified SFC02D69E; PS1 output codes."""
    if not all(0<=v<=65535 for v in (core_damage,hp)):
        raise ValueError('SFC damage/HP outside u16')
    if not all(0<=v<=255 for v in (armor_raw,raw_intuition)):
        raise ValueError('SFC raw fields outside u8')
    return DEFEND if (core_damage+1)//2<hp and armor_raw*5>raw_intuition else EVADE
