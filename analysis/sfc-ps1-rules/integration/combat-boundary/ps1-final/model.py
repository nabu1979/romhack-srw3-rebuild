# SPDX-License-Identifier: MIT
"""Bounded PS1 final-damage contract; special helper discovery is excluded."""
SOUL=1<<27
HOT_BLOOD=1<<17
MERCY=1<<22

def integer(name,value,maximum):
    if type(value) is not int or not 0<=value<=maximum:
        raise ValueError('Out of bounded domain: '+name)
    return value

def tail(core, prediction_half=0, weapon_bit9=0, defense_flags=0,
         current_hp=0, maximum_hp=0, weapon_type=0):
    """Fixed EXE helper 800B3E88 returns zero; arithmetic is non-overflowing."""
    for n,v,m in [('core',core,0x7fffffff),('prediction_half',prediction_half,255),
                  ('weapon_bit9',weapon_bit9,1),('defense_flags',defense_flags,0xffffffff),
                  ('current_hp',current_hp,65535),('maximum_hp',maximum_hp,65535),
                  ('weapon_type',weapon_type,255)]:integer(n,v,m)
    damage=core//2 if prediction_half else core
    if weapon_bit9 and defense_flags&0x20:
        if current_hp+damage>0x7fffffff:
            raise ValueError('Tail signed HP-sum overflow is outside bounded contract')
        if current_hp+damage>maximum_hp:
            damage=maximum_hp-current_hp
    if weapon_type>=2 and defense_flags&0x80:
        return 0
    return min(65000,max(10,damage))

def ordinary_postcore(damage, attacker_flags=0, result_flags=2, hp=65535,
                      attacker_skill=0, defender_skill=0, weapon_bit9=0,
                      defense_flags=0, allow_absorption=False):
    """Special helpers return neutral zero; linked target FF; opposite action != FB.

    Models arithmetic and result writes only. No hit/critical RNG, resource use,
    HP mutation, or execution of special helper internals. Nonzero result bits
    7..8 and evade mode 10 are nevertheless handled by the original postcore gate.
    Absorption-flag output is opt-in because its result can exceed u16 and wrap.
    """
    for n,v,m in [('damage',damage,65000),('attacker_flags',attacker_flags,0xffffffff),
                  ('result_flags',result_flags,65535),('hp',hp,65535),
                  ('attacker_skill',attacker_skill,65535),('defender_skill',defender_skill,65535),
                  ('weapon_bit9',weapon_bit9,1),('defense_flags',defense_flags,0xffffffff)]:integer(n,v,m)
    absorb=bool(weapon_bit9 and defense_flags&0x20)
    if absorb and not allow_absorption:raise ValueError('Absorption is outside ordinary contract')
    stages={'input':damage}
    if attacker_flags&SOUL:damage*=3
    elif attacker_flags&HOT_BLOOD:damage*=2
    stages['after_spirit']=damage
    if result_flags&4:damage=damage*15//10
    stages['after_critical']=damage
    if result_flags&0x30==0x20:damage//=2
    stages['after_defend']=damage
    if result_flags&0x30==0x10 or result_flags&0x180 in (0x80,0x100):
        damage=0;result_flags&=~2
    stages['after_special_gates']=damage
    if 1<=damage<=9:damage=10
    stages['after_positive_minimum']=damage
    if attacker_flags&MERCY and attacker_skill>defender_skill and hp-damage<10:
        damage=max(0,hp-10)
    stages['after_mercy']=damage
    if absorb:result_flags|=0x400
    else:
        damage=min(damage,hp)
        if damage>=hp:result_flags|=8
    stages.update(final_register=damage,stored_primary=damage&65535,stored_secondary=damage&65535,
                  result_flags=result_flags&65535)
    return stages
