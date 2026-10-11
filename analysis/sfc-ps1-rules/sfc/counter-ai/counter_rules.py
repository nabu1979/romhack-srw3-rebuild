"""Exact bounded model of SFC SRW3 defender policy dispatch/defend-evade slice.
Stats are raw prepared values; UI labels are documented separately.
"""
def choose(*, policy, predicted_damage, working_damage, current_hp, maximum_hp,
           armor_raw, intuition_raw, working_hit, weapon_flags=0):
    if policy not in (0,0x40,0x80,0xc0):raise ValueError('Unknown policy bits')
    if any(not 0<=v<=65535 for v in (predicted_damage,working_damage,current_hp,maximum_hp)):raise ValueError('u16 input required')
    if any(not 0<=v<=255 for v in (armor_raw,intuition_raw,working_hit)):raise ValueError('u8 input required')
    flags=weapon_flags&0xc0
    # Route IDs correspond only to stops at the next branch, not whole AI behavior.
    route=1 if policy==0 else 2 if policy==0x80 and current_hp>maximum_hp//2 else 3 if policy==0x40 and predicted_damage<current_hp else 0
    if route:return {'flags':flags,'damage':working_damage,'hit':working_hit,'route':route,'intuition':intuition_raw}
    evade=(predicted_damage+1)//2>=current_hp or intuition_raw>=armor_raw*5
    return {'flags':flags|(0x200 if evade else 0x100),'damage':working_damage if evade else working_damage//2,
            'hit':working_hit//2 if evade else working_hit,'route':0,'intuition':intuition_raw}
