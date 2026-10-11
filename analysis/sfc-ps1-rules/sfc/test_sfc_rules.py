import unittest,random,os
from pathlib import Path
from sfc_rules import *
from routine_cpu import RoutineCPU

class RulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d=load_rom(os.environ.get('SFC_ROM',Path(__file__).with_name('source.sfc')))
    def test_header(self):
        h=self.d[0x7fc0:0x8000];self.assertEqual(U16(h,28)^U16(h,30),65535);self.assertEqual((sum(self.d)+sum(self.d[0x100000:]))&65535,U16(h,30));self.assertEqual(h[21:25],bytes((0x20,2,0xb,3)))
    def test_lorom(self):
        self.assertEqual(cpu_to_rom(0x048fc4),0x20fc4);self.assertEqual(cpu_to_rom(0x848fc4),0x20fc4)
        for addr in (0x7e8000,0x7f8000,0x040000):
            with self.assertRaises(ValueError):cpu_to_rom(addr)
    def test_upgrade_boundaries(self):
        b={'hp':64000,'en':250,'limit':254,'armor_raw':253}
        self.assertEqual(upgrade(b,0),b)
        self.assertEqual(upgrade(b,0xfff),dict(hp=65535,en=255,limit=255,armor_raw=255))
        self.assertEqual(upgrade(b,0xf000),b)
        self.assertEqual(upgrade(dict(hp=1000,en=100,limit=100,armor_raw=10),0xfff),dict(hp=3100,en=170,limit=170,armor_raw=45))
    def test_menu_caps_and_cost(self):
        b=dict(hp=9900,en=250,limit=255,armor_raw=30)
        self.assertIsNone(next_cost(self.d,b,0,0));self.assertEqual(next_cost(self.d,b,0,2),2000)
        # Pre-operation gate, not output clamp: legal next HP can exceed 9999.
        self.assertEqual(next_cost(self.d,b,0,3),5000);self.assertEqual(upgrade(b,1)['hp'],10200)
        self.assertIsNone(next_cost(self.d,dict(b,hp=9999),0,3))
        for i in range(4):self.assertIsNone(next_cost(self.d,b,7<<SHIFTS[i],i))
    def test_growth_nibble_order(self):
        # First sequence begins 11 11 11 21: high nibble is consumed first.
        self.assertEqual([pilot_growth(self.d,0,0,0,n) for n in (0,1,2,6,7,8)], [0,1,2,6,8,9])
        self.assertEqual(pilot_growth(self.d,255,0,0,1),255)
    def test_actual_upgrade_code(self):
        rng=random.Random(20261011)
        for uid in (1,2,3,31,32,0x8f,0xc8):
            b=unit_fields(self.d,uid)
            for packed in (0,1,7,0xfff,0xffff,*[rng.randrange(65536) for _ in range(16)]):
                c=RoutineCPU(self.d);c.a=uid;c.w(0x18,packed);c.run(0x00aa2a)
                got={key:c.r(addr) for key,addr in [('hp',8),('en',10),('limit',12),('armor_raw',14)]}
                self.assertEqual(got,upgrade(b,packed),(uid,packed))
    def test_actual_growth_code(self):
        for group in range(5):
            for pattern in range(8):
                for steps in (0,1,2,7,50,99,100):
                    for base in (0,70,250,255):
                        c=RoutineCPU(self.d);c.a=base;c.x=group*8;c.w(4,pattern);c.w(6,steps);c.run(0x00a669)
                        self.assertEqual(c.a,pilot_growth(self.d,base,group,pattern,steps),(group,pattern,steps,base))
    def test_actual_combat_core_code(self):
        rng=random.Random(516)
        for i in range(100):
            f=dict(pilot_attack_scaled=rng.randrange(0,256)*10, weapon_power=rng.randrange(0,256)*10,
                   weapon_terrain_percent=rng.choice([0,40,50,60,70,80,90,100]),
                   attack_terrain_percent=rng.randrange(30,101,5),attack_morale=rng.randrange(50,201),
                   defense_value=rng.randrange(0,3061), defense_terrain_percent=rng.randrange(30,101,5),
                   defense_morale=rng.randrange(50,201), tile_damage_percent=rng.choice([50,90,100]),
                   weapon_accuracy=rng.randrange(0,256),attacker_accuracy=rng.randrange(0,511),
                   defender_evasion=rng.randrange(0,766),size_percent=rng.choice([80,100,120,140]),
                   tile_hit_percent=rng.choice([50,80,90,100]))
            c=RoutineCPU(self.d);c.y=3
            for k,a in dict(pilot_attack_scaled=0xec0,weapon_power=0xee2,weapon_terrain_percent=0xedd,
                            attack_terrain_percent=0xec3,attack_morale=0xec2,defense_value=0xecc,
                            defense_terrain_percent=0xecf,defense_morale=0xece,tile_damage_percent=0xee6,
                            weapon_accuracy=0xee4,attacker_accuracy=0xec8,defender_evasion=0xed4,
                            size_percent=0xed8,tile_hit_percent=0xee5).items():
                c.w(a,f[k],1 if k in ('weapon_terrain_percent','attack_terrain_percent','defense_terrain_percent','tile_damage_percent','tile_hit_percent','attack_morale','defense_morale','weapon_accuracy') else 2)
            c.run(0x009d1e)
            self.assertEqual({'damage_core':c.r(0xee7),'hit_core':c.r(0xee9)},combat_core(**f),(i,f))
if __name__=='__main__':unittest.main(verbosity=2)
