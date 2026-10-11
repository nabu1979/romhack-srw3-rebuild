"""Bounded SFC SRW3 prepared-hit and status-override models.
Labels are tied to original spirit definition/name consumers in the report.
"""
FOCUS=0x0400; FLASH=0x0800; SURE_HIT=0x1000

def effective_intuition(raw,status):
    if not 0<=raw<=255 or not 0<=status<=65535:raise ValueError('Expected u8 intuition/u16 status')
    return min(255,raw+(50 if status&FOCUS else 0))

def prepared_hit(*,accuracy,limit,intuition,attacker_status,defense_base,defender_intuition,defender_status,weapon_accuracy,size_percent=100,tile_percent=100):
    for x in (accuracy,limit,intuition,defender_intuition,weapon_accuracy):
        if not 0<=x<=255:raise ValueError('Expected byte statistic')
    if not 0<=defense_base<=510 or size_percent not in (80,100,120,140) or not 0<=tile_percent<=100:raise ValueError('Outside bounded prepared-hit domain')
    attack=min(accuracy,limit)+effective_intuition(intuition,attacker_status)
    defense=defense_base+effective_intuition(defender_intuition,defender_status)
    hit=max(0,weapon_accuracy+attack-defense)
    hit=hit*size_percent//100
    hit=hit*tile_percent//100
    return {'attacker_accuracy':attack,'defender_evasion':defense,'hit_core':min(255,hit)}

def adjusted_hit(hit,attacker_status,defender_status,*,evade=False,capability_zero=False):
    if not 0<=hit<=255:raise ValueError('Expected u8 prepared hit')
    if not 0<=attacker_status<=65535 or not 0<=defender_status<=65535:raise ValueError('Expected u16 status')
    if evade:hit//=2
    if capability_zero:hit=0
    if attacker_status&SURE_HIT:hit=100
    if defender_status&FLASH:hit=0
    return hit
