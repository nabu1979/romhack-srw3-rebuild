"""Frozen self-authored arithmetic functions. No file access, CPU or PRNG engine.
The only inputs are explicit Python values; no live-state interpretation.
"""

def combat_core(*, pilot_attack_scaled, weapon_power, weapon_terrain_percent,
                attack_terrain_percent, attack_morale, defense_value,
                defense_terrain_percent, defense_morale, tile_damage_percent,
                weapon_accuracy, attacker_accuracy, defender_evasion,
                size_percent, tile_hit_percent):
    """$009D1E..$009E1A only. Not the final battle outcome or all modifiers."""
    bounds={'pilot_attack_scaled':(pilot_attack_scaled,2550),'weapon_power':(weapon_power,2550),
            'weapon_terrain_percent':(weapon_terrain_percent,100),'attack_terrain_percent':(attack_terrain_percent,100),
            'attack_morale':(attack_morale,200),'defense_value':(defense_value,3060),
            'defense_terrain_percent':(defense_terrain_percent,100),'defense_morale':(defense_morale,200),
            'tile_damage_percent':(tile_damage_percent,100),'weapon_accuracy':(weapon_accuracy,255),
            'attacker_accuracy':(attacker_accuracy,510),'defender_evasion':(defender_evasion,765),
            'size_percent':(size_percent,140),'tile_hit_percent':(tile_hit_percent,100)}
    for name,(value,maximum) in bounds.items():
        if not isinstance(value,int) or not 0<=value<=maximum:raise ValueError(f'{name} outside explicitly bounded model domain')
    weapon_component=weapon_power*weapon_terrain_percent//100
    attack=(pilot_attack_scaled+weapon_component)*(attack_terrain_percent*attack_morale)
    defense=defense_value*(defense_terrain_percent*defense_morale)
    damage=max(0,attack-defense)//10000
    damage=damage*tile_damage_percent//100
    hit=max(0,weapon_accuracy+attacker_accuracy-defender_evasion)
    hit=hit*size_percent//100
    hit=hit*tile_hit_percent//100
    return {'damage_core':damage,'hit_core':min(255,hit)}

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
