"""Bounded SFC ordinary-attack post-core semantics. No ROM bytes embedded.
Weapon/capability special branches must be neutral; caller/AI selection is external.
"""

def uint(name, value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'{name}: expected integer 0..{maximum}')
    return value


def boolean(name, value):
    if type(value) is not bool:
        raise ValueError(f'{name}: expected bool')
    return value


def critical_outcome(*, attacker_reaction, attacker_limit, defender_reaction,
                     defender_limit, attacker_flag_0100=False, heat=False,
                     rng_word=None):
    """02DAD4..02DB1F: raw RNG low byte, not mod100. heat = status4000.
    threshold256 is INC-byte wrap's unconditional branch, without a draw.
    """
    for name, value in [('attacker_reaction', attacker_reaction),
                        ('attacker_limit', attacker_limit),
                        ('defender_reaction', defender_reaction),
                        ('defender_limit', defender_limit)]:
        uint(name, value, 255)
    boolean('attacker_flag_0100', attacker_flag_0100); boolean('heat', heat)
    delta = max(0, min(attacker_reaction, attacker_limit) -
                   min(defender_reaction, defender_limit))
    if attacker_flag_0100:
        delta //= 2
    threshold = delta + 1
    if heat or threshold == 256:
        return {'critical': True, 'threshold': None if heat else threshold,
                'rng_draws': 0, 'reason': 'heat' if heat else 'threshold_wrap'}
    uint('rng_word', rng_word, 65535)
    return {'critical': (rng_word & 255) < threshold, 'threshold': threshold,
            'rng_draws': 1, 'reason': 'raw_low_byte_comparison'}


def ordinary_final(*, core_damage, current_hp, hit, defend=False, critical=False,
                   raw_u16_boundary=False):
    """One neutral ordinary damage result through 02DBD1; not HP commit.
    core <=10200 is established prepared-core domain. raw_u16_boundary admits
    artificial u16 inputs only for instruction carry/edge tests, not reachable play.
    critical is ONE shared doubled branch, whether random or heat-induced.
    Miss skips the hit-only zero->1 step. Current-HP cap can yield zero.
    """
    for name, value in [('hit',hit),('defend',defend),('critical',critical),
                        ('raw_u16_boundary',raw_u16_boundary)]:boolean(name,value)
    uint('core_damage',core_damage,65535 if raw_u16_boundary else 10200)
    uint('current_hp',current_hp,65535)
    defense_stage = core_damage // 2 if defend else core_damage
    if not hit:
        return {'after_defend': defense_stage, 'after_critical': None,
                'before_hp_cap': None, 'damage_result': 0,
                'lethal_flag': False, 'result_flags': 0x20 | (0x100 if defend else 0)}
    critical_stage = min(9999, defense_stage * 2) if critical else defense_stage
    minimum_stage = max(1, critical_stage)
    lethal = minimum_stage >= current_hp
    flags = (0x100 if defend else 0) | (0x10 if critical else 0) | (0x8000 if lethal else 0)
    return {'after_defend':defense_stage, 'after_critical':critical_stage,
            'before_hp_cap':minimum_stage, 'damage_result':min(minimum_stage,current_hp),
            'lethal_flag':lethal, 'result_flags':flags}


PAIRED_CORE = dict(pilot_attack_scaled=340, weapon_power=550,
    weapon_terrain_percent=100, attack_terrain_percent=100, attack_morale=100,
    defense_value=240, defense_terrain_percent=100, defense_morale=100,
    tile_damage_percent=100, weapon_accuracy=100, attacker_accuracy=277,
    defender_evasion=320, size_percent=100, tile_hit_percent=100)


def vectors():
    """Small named boundaries, never an all-scenario or all-opcode search."""
    out=[]
    for core in [0,1,2,3,9,10,650,651,4999,5000,9999,10000,10200]:
        for defend,critical in [(False,False),(True,False),(False,True),(True,True)]:
            out.append(dict(name=f'core{core}_def{int(defend)}_crit{int(critical)}',
                            core_damage=core,current_hp=65535,hit=True,
                            defend=defend,critical=critical))
    for hp in [0,1,649,650,651]:
        out.append(dict(name=f'hp_cap_{hp}',core_damage=650,current_hp=hp,hit=True))
    out.append(dict(name='miss_zero_not_minimum_one',core_damage=650,current_hp=1500,hit=False))
    out.append(dict(name='miss_hp_zero',core_damage=0,current_hp=0,hit=False))
    out.append(dict(name='defend_miss_hp_zero',core_damage=0,current_hp=0,hit=False,defend=True))
    for core in [32767,32768,65535]:
        out.append(dict(name=f'artificial_u16_carry_{core}',core_damage=core,
                        current_hp=65535,hit=True,critical=True,raw_u16_boundary=True))
    return out
