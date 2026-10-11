"""Read-only SRW3/SFC evidence parser and small independent rule models.
No ROM bytes or full unit/pilot tables are embedded. Own an exact input ROM.
"""
from pathlib import Path
from hashlib import sha256
import json, struct, argparse
EXPECTED_SHA256='1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
U16=lambda d,o:struct.unpack_from('<H',d,o)[0]

def cpu_to_rom(a):
    bank=(a>>16)&255; low=a&65535
    if bank in (0x7e,0x7f) or low<0x8000: raise ValueError('Not a high-half LoROM ROM address')
    return ((bank&0x7f)<<15)|(low&0x7fff)

def load_rom(path):
    d=Path(path).read_bytes()
    if sha256(d).hexdigest()!=EXPECTED_SHA256: raise ValueError('Unexpected ROM SHA-256; offsets are revision-specific')
    return d

def unit_fields(d,unit_id):
    if not 1<=unit_id<=0xcf: raise ValueError('Outside observed pointer slots, not a claim all slots are playable units')
    ptr=U16(d,0x20fc2+unit_id*2); off=cpu_to_rom(0x040000|ptr)
    return {'unit_id':unit_id,'rom_offset':hex(off),'hp':U16(d,off+0x14),'en':d[off+0x13], 'limit':d[off+0x12],'armor_raw':d[off+0x11]}

def upgrade(base,packed):
    if not 0<=packed<=0xffff: raise ValueError('Packed upgrades must fit 16 bits')
    return {'hp':min(65535,base['hp']+300*(packed&7)),
            'en':min(255,base['en']+10*((packed>>3)&7)),
            'limit':min(255,base['limit']+10*((packed>>6)&7)),
            'armor_raw':min(255,base['armor_raw']+5*((packed>>9)&7))}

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

MENU=('limit','armor_raw','en','hp')
SHIFTS=(6,9,3,0)
CAPS=(255,255,255,9999)

def next_cost(d,base,packed,menu_index):
    if not 0<=menu_index<4:raise ValueError('Unknown menu index')
    level=(packed>>SHIFTS[menu_index])&7
    # UI blocks an already capped value and max stage. HP display cap is 9999,
    # whereas arithmetic routine saturates at 65535 and does not clamp at 9999.
    if upgrade(base,packed)[MENU[menu_index]]>=CAPS[menu_index] or level==7:return None
    return U16(d,0xf346+16*menu_index+2*level)

def pilot_growth(d,base,group,pattern,steps):
    if not 0<=base<=255 or not 0<=group<5 or not 0<=pattern<8 or not 0<=steps<=100:raise ValueError('Outside validated growth-model domain')
    ptr=U16(d,0x22ab7+2*(group*8+pattern));off=cpu_to_rom(0x040000|ptr)
    inc=sum((d[off+i//2]>>(4 if i%2==0 else 0))&15 for i in range(steps))
    return min(255,base+inc)

def pilot_sample(d,pid=3,steps=(0,1,2,10,50,99)):
    ptr=U16(d,0x20000+pid*2);off=cpu_to_rom(0x040000|ptr);desc=U16(d,off+0xb)
    fields=[]
    # Descriptor is consumed from its low 3 bits in SP -> field10 -> 0F -> 0E -> 0D order.
    for offset,group,shift in [(0x11,4,0),(0x10,3,3),(0xf,2,6),(0xe,1,9),(0xd,0,12)]:
        pattern=(desc>>shift)&7
        fields.append({'record_offset':hex(offset),'group':group,'pattern':pattern,'base':d[off+offset], 'at_steps':{str(n):pilot_growth(d,d[off+offset],group,pattern,n) for n in steps}})
    return {'pilot_id':pid,'record_rom_offset':hex(off),'growth_descriptor':hex(desc),'fields':fields,'note':'steps is the RAM level byte passed directly; visible level correspondence and names not asserted'}

def evidence(d):
    h=d[0x7fc0:0x8000]
    spans={'upgrade_formula':(0x2a2a,0x2a7e),'upgrade_u8_helper':(0x2642,0x2669),'multiply8':(0x31b7,0x31d1),'multiply16by8':(0x31d1,0x31ff),'upgrade_menu':(0xf2bf,0xf332),'upgrade_menu_tables':(0xf332,0xf386),'upgrade_commit':(0xf386,0xf3f8),'pilot_growth':(0x2669,0x26be),'pilot_growth_dispatch':(0x26be,0x2739),'growth_pointer_table':(0x22ab7,0x22b07),'attacker_prepare':(0x1b18,0x1b98),'defender_prepare':(0x1ba7,0x1c5e),'weapon_prepare':(0x1c66,0x1cc9),'combat_core':(0x1d1e,0x1e1b),'divide100':(0x3444,0x3476),'pilot_terrain_decode':(0x16dc,0x1711),'unit_terrain_decode':(0x1711,0x1746),'joint_terrain_coefficients':(0x1b98,0x1ba7),'weapon_terrain_coefficients':(0x1cc9,0x1cd1),'size_coefficients':(0x1c5e,0x1c66)}
    vectors={name:hex(U16(d,off)) for name,off in [('native_COP',0x7fe4),('native_BRK',0x7fe6),('native_ABORT',0x7fe8),('native_NMI',0x7fea),('native_IRQ',0x7fee),('emulation_COP',0x7ff4),('emulation_ABORT',0x7ff8),('emulation_NMI',0x7ffa),('emulation_RESET',0x7ffc),('emulation_IRQ_BRK',0x7ffe)]}
    costs={MENU[i]:list(struct.unpack_from('<8H',d,0xf346+16*i)) for i in range(4)}
    return {'rom_sha256':sha256(d).hexdigest(),'bytes':len(d),'header':{'title':h[:21].decode('shift_jis'),'offset':'0x7fc0','map_mode':hex(h[0x15]),'cartridge_type':hex(h[0x16]),'rom_size_exponent':h[0x17],'sram_size_exponent':h[0x18],'destination':h[0x19],'publisher':hex(h[0x1a]),'version':h[0x1b], 'checksum':hex(U16(h,0x1e)),'complement':hex(U16(h,0x1c)),'linear_sum':hex(sum(d)&65535),'mirrored_sum':hex((sum(d)+sum(d[0x100000:]))&65535)},'vectors':vectors,'spans':{k:{'start':hex(a),'end_exclusive':hex(b),'sha256':sha256(d[a:b]).hexdigest()} for k,(a,b) in spans.items()},'upgrade_costs':costs,'upgrade_bits':dict(zip(MENU,SHIFTS)),'upgrade_caps':dict(zip(MENU,CAPS)),'unit_sample':[unit_fields(d,i) for i in (1,2,3)],'pilot_sample':pilot_sample(d),'source_notes':{'pilot_3_identity_and_labels':{'url':'https://w.atwiki.jp/kotan2132/pages/13.html','basis':'Published pointer 0x20006 -> 0x8182 and example bytes exactly match this ROM. Name/field semantics have not been checked against rendered game UI.','name':'Amuro (external identity match)','field_labels':{'0x0a':'intuition (static)','0x0d':'piloting','0x0e':'accuracy','0x0f':'attack','0x10':'reaction','0x11':'SP'}},'unit_format':{'url':'https://medaka.5ch.io/test/read.cgi/gameurawaza/1383096877','basis':'2014 author observation used as a locator; offset consumer verified independently in supplied ROM.'}},'terrain_coefficients':{'pilot_record_field':'0x07','unit_record_field':'0x08','weapon_record_field':'0x0a','packed_slot_width_bits':3,'decoded_slot_count':5,'joint_rank_sum_table':list(d[0x1b98:0x1ba7]),'weapon_rank_table':list(d[0x1cc9:0x1cd1]),'size_table':list(struct.unpack_from('<4H',d,0x1c5e)),'joint_rule':'index=pilot_rank+unit_rank; no averaging; each rank 0..7','terrain_slot_labels':'not assigned without game UI/position consumer verification'},'combat_core_example':combat_core(pilot_attack_scaled=180,weapon_power=1000,weapon_terrain_percent=100,attack_terrain_percent=100,attack_morale=100,defense_value=296,defense_terrain_percent=100,defense_morale=100,tile_damage_percent=100,weapon_accuracy=100,attacker_accuracy=259,defender_evasion=296,size_percent=100,tile_hit_percent=100)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('rom');p.add_argument('--output');a=p.parse_args();result=json.dumps(evidence(load_rom(a.rom)),ensure_ascii=False,indent=2)
    if a.output:Path(a.output).write_text(result+'\n')
    else: print(result)
