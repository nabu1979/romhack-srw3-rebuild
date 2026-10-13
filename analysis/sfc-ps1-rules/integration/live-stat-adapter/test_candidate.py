# SPDX-License-Identifier: MIT
import copy, json, struct, unittest
from unittest.mock import patch
import generate_candidate as gen
import host_validation as host

class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.g=gen.generate()
    def test_all_finite_arithmetic_and_negative_guards(self):
        result=host.arithmetic_and_rejections(self.g)
        self.assertEqual((result['arithmetic_cases'],result['negative_cases']),(224,61))
        self.assertEqual([x['core'] for x in result['representative']],[325,357])
    def test_all_five_caller_fallbacks(self):
        self.assertEqual(host.fallback_comparison(self.g)['cases'],500)
    def test_whole_function_with_opaque_helpers(self):
        r=host.whole_comparison(self.g);self.assertEqual((r['cases'],r['sfc_cases'],r['fallback_cases']),(81,32,49))
    def test_static_full_code_separate_from_data(self):
        self.assertEqual(host.static_audit(self.g)['load_branch_hilo_delays'],'pass')
    def test_size_and_data_location(self):
        g=self.g
        self.assertEqual((g['code_bytes'],len(g['table_bytes']),g['active_bytes']),(2296,40,2336))
        self.assertEqual(g['table_address'],gen.START+g['code_bytes'])
        self.assertEqual(g['payload'][g['code_bytes']:],g['table_bytes'])
        self.assertEqual(gen.summary()['excess_bytes'],684)
    def test_table_before_final_padding_if_future_layout_shrinks(self):
        fake=copy.deepcopy(self.g)
        fake.update(code_bytes=1600,active_bytes=1600,padding_bytes=52,payload=bytes(1652))
        fake['asm'].table_address=gen.START+1600
        with patch.object(gen.base,'generate',return_value=fake):g=gen.generate()
        self.assertEqual(g['active_bytes'],1640);self.assertEqual(g['padding_bytes'],12)
        self.assertEqual(len(g['payload']),1652)
        self.assertEqual(g['payload'][1600:1640],g['table_bytes'])
    def test_bad_result_pointer_is_not_read(self):
        for pointer in [0,0xdeadbeef,0x8013c108]:
            _,r,m,end=host.run(mutate=lambda r,m:m.put(r[29]+0x3ec,pointer,4),g=self.g)
            self.assertEqual(end,self.g['labels']['fallback']);self.assertNotIn((pointer,2),m.mem.reads)
    def test_profile_dependency_rejection_before_next_row(self):
        tests=[(0x8019a5f8,4,0,0x8019aebc,4),
               (0x8019aebc+16,2,0xff01,0x8019a7c0,2),
               (0x8019a7c0+2,1,5,self.g['table_address']+32,2)]
        for addr,width,value,forbidden,fw in tests:
            _,r,m,end=host.run(mutate=lambda r,m:m.put(addr,value,width),g=self.g)
            self.assertEqual(end,self.g['labels']['fallback']);self.assertNotIn((forbidden,fw),m.mem.reads)
    def test_product_width_and_coefficient_specialization(self):
        rows=[row for actor in self.g['source_bundle']['actors'] for row in actor['rows']]
        packed=[]
        for row in rows:
            weapon=row['weapon_base_power']*row['weapon_percent']//100
            attack=(10*row['attack_byte']+weapon)*row['joint_percent']
            defense=row['defense_value']*row['joint_percent']
            self.assertLess(attack,65536);self.assertLess(defense,65536)
            self.assertLess(attack*200,1<<32);self.assertLess(defense*200,1<<32)
            packed.append(struct.pack('<HH',attack,defense))
        self.assertEqual(len(b''.join(packed)),32)
        # This is an algebraic design check, not a generated LUT variant.
        for side in [0,1]:
            for gl in range(1,5):
                for el in range(1,5):
                    gmr,er=rows[gl-1],rows[4+el-1]
                    at,de=(er,gmr) if side==0 else (gmr,er)
                    aa=(10*at['attack_byte']+at['weapon_base_power'])*at['joint_percent']
                    dd=de['defense_value']*de['joint_percent']
                    for ma,md in [(0,0),(0,200),(200,0),(100,100),(137,119)]:
                        self.assertEqual(max(0,aa*ma-dd*md)//10000,host.expected(self.g,side,gl,el,ma,md))

if __name__=='__main__':unittest.main()
