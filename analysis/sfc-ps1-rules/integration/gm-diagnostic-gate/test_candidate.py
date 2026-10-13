# SPDX-License-Identifier: MIT
import copy, json, random, unittest, os
import generate_candidate as gen
import host_model as host
class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get('PHASE65_PRIVATE') or not os.environ.get('PHASE65_REPO'):raise unittest.SkipTest('Supply PHASE65_PRIVATE and PHASE65_REPO; input-backed candidate tests were not run')
    def test_static_added(self):self.assertEqual(host.audit_added()['load_delay'],'pass')
    def test_both_actual(self):
        for side,expected in [(0,325),(1,357)]:
            g,r,mem,m,end=host.run_case(side)
            self.assertEqual(end,g['labels']['tail']);self.assertEqual(m.r[17],expected);self.assertEqual(m.r[18],0x51eb851f)
            self.assertEqual(m.mem.overrides,mem)
            for i in [16,19,20,21,22,23,28,29,30,31]:self.assertEqual(m.r[i],r[i])
    def test_unsafe_caller_never_reads_locals_or_result(self):
        for pc in [0x8007c69c,0x8008d5a8,0x80093f0c,0x80094034,0x87654320]:
            for side in [0,1]:
                def mutate(r,m):m.put(r[29]+0x404,pc,4);m.put(r[29]+0x3ec,0xdeadbeef,4)
                g,r,mem,m,end=host.run_case(side,mutate)
                self.assertEqual(end,g['labels']['fallback']);self.assertEqual(m.mem.reads,[(r[29]+0x404,4)])
    def test_saved_result_checked_before_deref(self):
        for ptr in [0,0xdeadbeef,0x8013c108]:
            g,r,mem,m,end=host.run_case(0,lambda r,m:m.put(r[29]+0x3ec,ptr,4))
            self.assertEqual(end,g['labels']['fallback']);self.assertNotIn((ptr,2),m.mem.reads)
    def test_flags_reject_unknown_and_critical(self):
        for side in [0,1]:
            for flags in [0,1,4,6,7,0x22,0x23,0xffff,2 if side==0 else 3]:
                g,r,mem,m,end=host.run_case(side,lambda r,m:m.put(0x8013c110 if side==0 else 0x8013c108,flags,2))
                self.assertEqual(end,g['labels']['fallback'])
    def test_pair_and_slot_reject(self):
        for reg,value in [('fp',8),('s5',9),('s4',7)]:
            g,r,mem,m,end=host.run_case(0,lambda r,m:r.__setitem__(gen.R[reg],value));self.assertEqual(end,g['labels']['fallback'])
    def test_observer_accepts_only_fixed_profile(self):
        import observer_contract as observer
        for side in [0,1]:
            r,m=host.fixture(side);self.assertTrue(observer.before_arithmetic(r,m)['accepted'])
        for addr,width,value in [(0x8019a7c0,2,323),(0x8019a7c2,1,5),(0x8019aebc+18,1,1),(0x8019ad36+4,1,1),(0x8019a600,4,0x10000),(0x80150391,1,0),(0x8019bb49,1,7)]:
            r,m=host.fixture();m.put(addr,value,width);self.assertFalse(observer.before_arithmetic(r,m)['accepted'])
        for off,value in [(0x3d8,128),(0x5d0,0),(0x379,99),(0x3a9,99)]:
            r,m=host.fixture();m.put(r[29]+off,value,1);self.assertFalse(observer.before_arithmetic(r,m)['accepted'])
    def test_profile_observer_is_not_a_native_guard_claim(self):
        import observer_contract as observer
        g,r,mem,m,end=host.run_case(0,lambda r,m:m.put(0x8019a7c2,5,1))
        self.assertEqual(end,g['labels']['tail']);self.assertFalse(observer.before_arithmetic(r,m.mem)['accepted'])
    def test_observer_pilot_pointer_short_circuit(self):
        import observer_contract as observer
        r,m=host.fixture();m.put(0x8019aebc+16,1,1)
        self.assertFalse(observer.before_arithmetic(r,m)['accepted'])
        self.assertNotIn((0x8019a7c0,4),m.reads)
    def test_observer_dependency_short_circuit(self):
        import observer_contract as observer
        r,m=host.fixture();m.put(0x8019a5f8,0,4)
        self.assertFalse(observer.before_arithmetic(r,m)['accepted']);self.assertNotIn((0x8019aebc,2),m.reads)
        r,m=host.fixture();r[19]=0xdeadbeef
        self.assertFalse(observer.before_arithmetic(r,m)['accepted']);self.assertNotIn((0xdeadbeef+44,2),m.reads)
    def test_guard_does_not_own_hp_en_ammo(self):
        for addr,width in [(0x8019aebc+22,2),(0x8019ad36+22,2),(0x8019aebc+24,2),(0x8019ad36+24,2),(0x8019bb49,1)]:
            g,r,mem,m,end=host.run_case(0,lambda r,m:m.put(addr,1,width));self.assertEqual(end,g['labels']['tail']);self.assertEqual(m.mem.overrides,mem)
    def test_fallback_register_invariance_all_rejections(self):
        for side in [0,1]:
            for off,v,width in [(0x404,0,4),(0x3ec,0,4)]:
                g,r,mem,m,end=host.run_case(side,lambda r,m:m.put(r[29]+off,v,width));self.assertEqual(end,g['labels']['fallback'])
                for i in list(range(16,24))+[28,29,30,31]:self.assertEqual(m.r[i],r[i])
                self.assertEqual(m.mem.overrides,mem)
    def test_profile_core_is_real_runtime_arithmetic(self):
        g=gen.generate();rng=random.Random(65)
        for side in [0,1]:
            acoef,dcoef=(49400,16830) if side==0 else (52200,16435)
            # Direct self-core checks do not widen the runtime guard's morale=100 domain.
            for ma,md in [(0,255),(255,0),(100,100),(0,0)]+[(rng.randrange(256),rng.randrange(256)) for unused in range(200)]:
                r,mem=host.fixture(side);r[6]=acoef;r[7]=dcoef;mem.put(r[29]+0x379,ma,1);mem.put(r[29]+0x3a9,md,1)
                m=host.Machine(g['asm'].rows,g['labels'],r,mem,g['labels']['sfc']);self.assertEqual(m.run(),g['labels']['tail']);self.assertEqual(m.r[17],max(0,acoef*ma-dcoef*md)//10000)
    def test_fixed_footprint_capacity(self):
        s=gen.summary();self.assertEqual(s['complete_candidate_bytes'],1652);self.assertEqual(s['active_candidate_bytes'],1644);self.assertEqual(s['padding_bytes'],8);self.assertTrue(s['candidate_fits']);self.assertFalse(s['installable_candidate_emitted'])
    def test_same_input_original_core_and_candidate_fallback(self):
        import importlib.util
        path=gen.repo_file('analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/live_adapter.py')
        spec=importlib.util.spec_from_file_location('native_scalar',path);model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
        rng=random.Random(0x6500)
        for i in range(500):
            c=dict(weapon_power=rng.randrange(65536),weapon_percent=rng.choice([0,40,70,100]),pilot_attack=rng.randrange(256),attack_morale=rng.randrange(256),attack_percent=rng.randrange(256),armor=rng.randrange(65536),defense_morale=rng.randrange(256),defense_percent=rng.randrange(256),tile_percent=rng.randrange(256),selector=i%2)
            core,candidate=host.compare_fallback(c,side=i%2)
            expected=model.native_damage(c)['ordinary_return']
            self.assertEqual(core,candidate);self.assertEqual(min(65000,max(10,core)),expected)
    def test_same_saved_input_ps1_and_sfc_comparison(self):
        source=json.loads(gen.repo_file('analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/evidence.json').read_text())
        for side,row in enumerate(source['native_static_reconstruction']):
            core,candidate=host.compare_fallback(row['inputs'],side)
            g,r,mem,m,end=host.run_case(side)
            self.assertEqual(core,row['model']['core_before_native_clamp']);self.assertEqual(candidate,core)
            self.assertEqual(m.r[17],[325,357][side]);self.assertEqual([core,m.r[17]],[[336,325],[326,357]][side])
    def test_no_source_mutation(self):
        p=gen.private_file('inputs/ps1-original.exe');self.assertEqual(gen.sha(p.read_bytes()),gen.EXE_SHA)
if __name__=='__main__':unittest.main()
