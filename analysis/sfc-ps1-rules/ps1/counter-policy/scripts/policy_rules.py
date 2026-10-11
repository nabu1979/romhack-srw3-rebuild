# SPDX-License-Identifier: MIT
"""Own-code models of bounded PS1/SFC automatic counter-policy routing."""
CHOICE='defend_or_evade'
WEAPON='weapon_selection'
UNABLE='unable'

def unpack_policy(word0,word4):
    return ((word0>>31)&1)|((word4&1)<<1)

def ps1_primary(mode,hit,damage,hp,local_level,current_level,special_gate=True):
    if mode not in range(4):raise ValueError('Policy must be 0..3')
    if not all(0<=v<=255 for v in (hit,local_level,current_level)):
        raise ValueError('Byte inputs required')
    if not all(0<=v<=65535 for v in (damage,hp)):raise ValueError('u16 inputs required')
    lethal=hit!=0 and damage>=hp and bool(special_gate)
    if mode==3 or mode==1 and lethal or mode==2 and (lethal or local_level<current_level):
        return CHOICE
    return WEAPON

def ps1_after_weapon_failure(mode):
    """Only after both weapon attempts returned FB; their AI is outside scope."""
    if mode not in (0,1,2):raise ValueError('No primary weapon branch for mode3')
    return UNABLE if mode==0 else CHOICE

def sfc_primary(mode,core_damage,current_hp,maximum_hp):
    """SFC02D666 verified separately; encoding0/1/2/3 means00/40/80/C0."""
    if mode not in range(4):raise ValueError('Policy must be0..3')
    if not all(0<=v<=65535 for v in (core_damage,current_hp,maximum_hp)):
        raise ValueError('u16 inputs required')
    return CHOICE if mode==3 or mode==1 and core_damage>=current_hp or mode==2 and current_hp<=maximum_hp//2 else WEAPON
