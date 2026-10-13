# SPDX-License-Identifier: MIT
"""Host-only fixed diagnostic acceptance check. Not a deployed native observer.

Any False result must stop/discard before SFC arithmetic or HP/resource commit.
A later game diagnostic requires wiring and verifying equivalent observation.
"""
import generate_candidate as gen

def before_arithmetic(r,m):
    sp=r[29];issues=[]
    def eq(name,actual,expected):
        if actual!=expected:issues.append(name)
    if m.read(sp+0x404,4)!=0x80095284:return {'observe':False,'accepted':True,'issues':[]}
    side=0 if (r[30],r[21],r[20])==(62,7,1) else 1 if (r[30],r[21],r[20])==(7,62,2) else None
    if side is None:return {'observe':False,'accepted':True,'issues':[]}
    result=0x8013c110 if side==0 else 0x8013c108
    eq('result_pointer',m.read(sp+0x3ec,4),result)
    if issues:return {'observe':True,'accepted':False,'issues':issues}
    eq('result_flags',m.read(result,2),3 if side==0 else 2)
    eq('prepared_weapon_pointer',r[19],sp+0x10+20*r[20])
    if issues:return {'observe':True,'accepted':False,'issues':issues}
    eq('prediction_half',m.read(sp+0x3d8,1),0);eq('linked',m.read(sp+0x5d0,1),255)
    eq('selected_weapon_id',m.read(r[19]+44,2),825 if side==0 else 784)
    for address,want,name in [(0x8013bd28,0x8019a218,'unit_base'),(0x8013bd34,0x8019ac28,'robot_base'),(0x8013bd38,0x8019a6b8,'pilot_base'),(0x8013bd3c,0x8019b9c0,'resource_base')]:eq(name,m.read(address,4),want)
    if issues:return {'observe':True,'accepted':False,'issues':issues}
    for side_name,u,robot,p,row,rid,pid,lv,unitword,flags,hp,en in [('enemy',0x8019a5f8,0x8019aebc,0x8019a7c0,22,224,322,4,0x2b161303,8,800,91),('gm',0x8019a288,0x8019ad36,0x8019a724,9,211,170,2,0x0f091403,1,900,80)]:
        eq(side_name+'_packed_unit',m.read(u,4),unitword);eq(side_name+'_status',m.read(u+8,4),65535)
        if issues:return {'observe':True,'accepted':False,'issues':issues}
        eq(side_name+'_robot_id',m.read(robot,2),rid);eq(side_name+'_variant_hp_upgrade',m.read(robot+2,2),flags)
        eq(side_name+'_other_upgrades',m.read(robot+4,2)|(m.read(robot+6,1)&1),0)
        eq(side_name+'_parts',m.read(robot+18,2)|m.read(robot+20,2),0)
        eq(side_name+'_pilot_row',m.read(robot+16,1),row)
        if issues:return {'observe':True,'accepted':False,'issues':issues}
        eq(side_name+'_pilot_id_level',m.read(p,4)&0xffffff,pid|(lv<<16));eq(side_name+'_morale',m.read(p+9,1),100)
        eq(side_name+'_hp',m.read(robot+22,2),hp);eq(side_name+'_en',m.read(robot+24,2),en)
    eq('gm_ammo',m.read(0x8019bb49,1),8)
    eq('space_mode',m.read(0x80150391,1)&15,9);eq('prepared_defender_tile',r[17],24);eq('prepared_tile_factor',r[23],100)
    eq('attack_morale',m.read(sp+0x379,1),100);eq('defense_morale',m.read(sp+0x3a9,1),100)
    return {'observe':True,'accepted':not issues,'issues':issues}

def resolved_neutral_result(side,amount,flags,neutral):
    expected=(325,3) if side==0 else (357,2)
    return bool(neutral and (amount,flags)==expected)
