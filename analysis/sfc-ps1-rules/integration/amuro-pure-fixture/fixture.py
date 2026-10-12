"""One explicit L8 mirror fixture, not a live builder or battle outcome engine."""
from pure_model import combat_core, ordinary_final, boolean

FIXTURE_CURRENT_HP = 1500  # Explicit historical case input, not a max-HP rule.

EXPECTED_SAMPLE = {
    'pilot_id':3, 'unit_id':39, 'weapon_id':56, 'level_input':8, 'growth_terms':8,
    'piloting':47, 'accuracy':77, 'attack':34, 'reaction':73, 'sp':86,
    'intuition_raw':200, 'hp_max':1500, 'en_max':100, 'limit':145,
    'armor_raw':12, 'armor_battle_scale':120, 'weapon_power':550,
    'weapon_accuracy_unsigned':100,
}
CONTROL_VALUES = {
    'upgrade_stages':0, 'parts_bonus':0, 'morale_both':100,
    'weapon_terrain_percent':100, 'unit_pilot_terrain_percent_both':100,
    'tile_damage_percent':100, 'tile_hit_percent':100, 'size_percent':100,
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def prepare_named_fixture(sample, controls):
    """Freeze only the saved L8 neutral preparation; reject a new live guess."""
    require(sample == EXPECTED_SAMPLE, 'Only documented L8 sample admitted')
    require(all(type(v) is int for v in sample.values()), 'Numeric inputs require exact integers')
    require(all(type(controls.get(k)) is int and controls[k] == v for k,v in CONTROL_VALUES.items()), 'Documented neutral controls required')
    s = sample
    capped_piloting = min(s['piloting'],s['limit'])
    capped_reaction = min(s['reaction'],s['limit'])
    return dict(pilot_attack_scaled=s['attack']*10, weapon_power=s['weapon_power'],
        weapon_terrain_percent=controls['weapon_terrain_percent'],
        attack_terrain_percent=controls['unit_pilot_terrain_percent_both'],
        attack_morale=controls['morale_both'],
        defense_value=s['armor_raw']*10+capped_piloting+capped_reaction,
        defense_terrain_percent=controls['unit_pilot_terrain_percent_both'],
        defense_morale=controls['morale_both'],
        tile_damage_percent=controls['tile_damage_percent'],
        weapon_accuracy=s['weapon_accuracy_unsigned'],
        attacker_accuracy=min(s['accuracy'],s['limit'])+s['intuition_raw'],
        defender_evasion=capped_piloting+capped_reaction+s['intuition_raw'],
        size_percent=controls['size_percent'], tile_hit_percent=controls['tile_hit_percent'])

def run_named_fixture(sample, controls, *, hit, defend, heat, natural_critical):
    """Hit and natural critical are resolved inputs, never predicted from hit57.
    Heat uses the same single doubled branch; no PRNG state or HP mutation.
    """
    for key,value in [('hit',hit),('defend',defend),('heat',heat),('natural_critical',natural_critical)]:
        boolean(key,value)
    prepared = prepare_named_fixture(sample,controls)
    core = combat_core(**prepared)
    final = ordinary_final(core_damage=core['damage_core'],current_hp=FIXTURE_CURRENT_HP,
        hit=hit,defend=defend,critical=heat or natural_critical)
    return {'prepared':prepared,'core':core,'resolved':{'hit':hit,'defend':defend,'heat':heat,'natural_critical':natural_critical},'final':final}
