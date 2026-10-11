# SPDX-License-Identifier: MIT
"""Clean Python models of selected SLPS-02530 arithmetic, not a full battle engine.
Source: static MIPS dataflow at 0x8007B17C/0x8007B598/0x8007BC0C.
Inputs are already decoded effective stats/factors. Specials, map lookup, state
building, damage application, critical hits and any later RNG are out of scope.
"""
def truncdiv(n,d):
 if d<=0:raise ValueError('Positive denominator required')
 return n//d if n>=0 else -((-n)//d)
def adaptation_factor(robot_rating,pilot_rating):
 if not 0<=robot_rating<=7 or not 0<=pilot_rating<=7:raise ValueError('3-bit ratings required')
 rating=(robot_rating+pilot_rating)//2 if robot_rating and pilot_rating else 0
 return {1:60,2:80,3:100,4:120}.get(rating,0)
def base_damage_core(weapon_power,weapon_terrain_factor,pilot_attack,attack_morale,attack_adaptation,
                     armor,defense_morale,defense_adaptation,map_factor,half=False):
 vals=(weapon_power,weapon_terrain_factor,pilot_attack,attack_morale,attack_adaptation,armor,defense_morale,defense_adaptation,map_factor)
 if any(v<0 for v in vals):raise ValueError('Core stat/factor inputs must be nonnegative')
 attack=weapon_power
 for factor in (weapon_terrain_factor,pilot_attack,attack_morale,attack_adaptation):attack=truncdiv(attack*factor,100)
 defense=truncdiv(armor*defense_morale,100)
 defense=truncdiv(defense*defense_adaptation,100)
 damage=max(0,truncdiv((attack-defense)*map_factor,100))
 if half:damage>>=1
 # Applies only the ordinary minimum/maximum path; special zero/absorption paths are excluded.
 return min(65000,max(10,damage))
def hit_core(att_limit,att_dex,att_hit,att_reaction,def_limit,def_dex,def_evade,def_reaction,
             weapon_hit,map_factor=100,size_factor=100,att_focus=False,def_focus=False,
             att_low_hp_skill=False,def_low_hp_skill=False,disrupted=False,half=False,
             sure_hit=False,def_flash=False):
 if def_flash:return 0
 attack=min(att_limit,att_hit+att_dex)+min(att_limit,att_reaction)+100+weapon_hit
 defense=min(def_limit,def_evade+def_dex)+min(def_limit,def_reaction)
 hit=truncdiv((attack-defense)*map_factor,100)
 hit=truncdiv(hit*size_factor,100)
 hit+=30*bool(att_focus)-30*bool(def_focus)
 hit+=10*bool(att_low_hp_skill)-10*bool(def_low_hp_skill)
 hit=max(hit,0)
 if disrupted:hit>>=1
 if half:hit>>=1
 return 100 if sure_hit else min(hit,100)
