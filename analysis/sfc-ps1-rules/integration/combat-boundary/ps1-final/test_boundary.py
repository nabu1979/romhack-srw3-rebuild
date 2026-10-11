# SPDX-License-Identifier: MIT
import copy, json, os, struct, tempfile, unittest
from pathlib import Path
import model as m
import sfc_candidate as s
from build_fixture import audit, build, cases, reject_aliases
from verify_fixture import verify_observations, verify_public_report, validate_sfc_report, SFC_SOURCE_SHA, SFC_FIELDS, SFC_SPAN_HASHES
from run_fixture import run
from build_fixture import sha

class BoundaryTests(unittest.TestCase):
    def test_tail_minimum(self):
        self.assertEqual([m.tail(v) for v in (0,1,9,10,11)],[10,10,10,10,11])
    def test_prediction_half_before_min_cap(self):
        self.assertEqual([m.tail(v,128) for v in (19,21,651,130001)],[10,10,325,65000])
    def test_tail_zero_gate(self):
        self.assertEqual(m.tail(0,weapon_type=2,defense_flags=128),0)
        self.assertEqual(m.tail(651,weapon_type=1,defense_flags=128),651)
        self.assertEqual(m.tail(651,weapon_type=2),651)
    def test_tail_gap_before_min(self):
        for hp in (1491,1500,1501):
            self.assertEqual(m.tail(651,weapon_bit9=1,defense_flags=32,current_hp=hp,maximum_hp=1500),10)
    def test_tail_signed_add_overflow_rejected(self):
        with self.assertRaises(ValueError):
            m.tail(0x7fffffff,weapon_bit9=1,defense_flags=32,current_hp=1,maximum_hp=2)
        self.assertEqual(m.tail(0x7fffffff),65000)
        self.assertEqual(m.tail(0x7fffffff,prediction_half=1,weapon_bit9=1,defense_flags=32,current_hp=1,maximum_hp=2),10)
    def test_native_spirit_order(self):
        self.assertEqual(m.ordinary_postcore(651,m.SOUL|m.HOT_BLOOD,0x26)['stored_primary'],1464)
        self.assertEqual(m.ordinary_postcore(651,m.HOT_BLOOD,0x26)['stored_primary'],976)
    def test_native_defend_gate_exact(self):
        self.assertEqual(m.ordinary_postcore(651,result_flags=0x22)['stored_primary'],325)
        self.assertEqual(m.ordinary_postcore(651,result_flags=0x32)['stored_primary'],651)
    def test_positive_min_zero_preserved(self):
        self.assertEqual([m.ordinary_postcore(v)['stored_primary'] for v in (0,1,9,10)],[0,10,10,10])
    def test_native_outer_cap(self):
        self.assertEqual(m.ordinary_postcore(65000,m.HOT_BLOOD)['stored_primary'],65535)
    def test_mercy_threshold(self):
        self.assertEqual(m.ordinary_postcore(651,m.MERCY,hp=650,attacker_skill=101,defender_skill=100)['stored_primary'],640)
        self.assertEqual(m.ordinary_postcore(651,m.MERCY,hp=650,attacker_skill=100,defender_skill=100)['stored_primary'],650)
    def test_absorption_explicit(self):
        with self.assertRaises(ValueError):m.ordinary_postcore(651,weapon_bit9=1,defense_flags=32)
    def test_bad_domain(self):
        for v in (-1,0x80000000,True,1.5):
            with self.assertRaises(ValueError):m.tail(v)
        for v in (-1,65001,True):
            with self.assertRaises(ValueError):m.ordinary_postcore(v)
    def test_sfc_nonstacking(self):
        self.assertEqual(s.reference(651,65535,1,0,1,1)['damage'],1302)
    def test_sfc_half_order(self):
        self.assertEqual(s.reference(651,65535,1,1,1,0)['damage'],650)
        self.assertEqual(s.reference(3,65535,1,1,1,0)['damage'],2)
    def test_sfc_min_and_miss(self):
        self.assertEqual(s.reference(0,65535,1,0,0,0)['damage'],1)
        self.assertEqual(s.reference(0,0,0,0,0,0),{'damage':0,'kill_flag':0})
        self.assertEqual(s.reference(0,0,1,0,0,0),{'damage':0,'kill_flag':32768})
    def test_sfc_cap_only_doubled(self):
        self.assertEqual(s.reference(10200,65535,1,0,0,0)['damage'],10200)
        self.assertEqual(s.reference(10200,65535,1,0,1,0)['damage'],9999)
        self.assertEqual(s.reference(65535,65535,1,0,1,0)['damage'],9999)
    def test_candidate_static(self):
        code=s.generate();self.assertEqual(len(code),116)
        words=struct.unpack('<'+'I'*(len(code)//4),code)
        self.assertFalse(any(w>>26 in (40,41,42,43,46,3) for w in words))
        self.assertEqual(words[-2:],(0x03e00008,0))
    def test_sfc_invalid_input(self):
        for v in (-1,65536,True):
            with self.assertRaises(ValueError):s.reference(v,1500,1,0,0,0)
        with self.assertRaises(ValueError):s.reference(651,1500,1,0,2,0)
    def test_unique_cases(self):
        for cc in (cases(),s.make_cases()):self.assertEqual(len(cc),len({c['name'] for c in cc}))
        cc=s.make_cases();self.assertEqual(len(cc),len({tuple(c[k] for k in ('core','hp','hit','defend','critical','heat')) for c in cc}))
    def test_aliases(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'in';p.write_text('input');sy=Path(t)/'sym';sy.symlink_to(p);hard=Path(t)/'hard';os.link(p,hard)
            for out in (p,sy,hard):
                with self.assertRaises(ValueError):reject_aliases([p],[out])
            self.assertEqual(p.read_text(),'input')
    def test_wrong_source_and_existing_output(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'input';p.write_text('wrong');out=Path(t)/'out'
            with self.assertRaises(ValueError):build(p,out)
            self.assertFalse(out.exists());out.mkdir()
            with self.assertRaises(ValueError):build(p,out)
    def test_verifier_rejects_numeric_tamper(self):
        cc=cases();sc=s.make_cases();manifest={'cases':cc,'sfc_candidate':{'cases':sc}}
        observed={'native_hp_unchanged':True,'native_result_guard_unchanged':True,'native_postcore_finishes':len(cc),'runtime_code_identity_verified':True,'identity_checks':len(cc)+1,
          'sfc_candidate_registers_preserved':True,'sfc_candidate_starts':len(sc),
          'neutral_adapter_calls':{'barrier_neutral':len(cc),'half_special_neutral':sum(c['result_flags']&48!=32 for c in cc),'evasion_special_neutral':sum(c['result_flags']&48!=16 for c in cc)},
          'cases':[dict(c['expected'],tail_return=c['expected_tail'],index=i) for i,c in enumerate(cc)],
          'sfc_cases':[dict(c['expected'],index=i) for i,c in enumerate(sc)]}
        verify_observations(manifest,observed)
        for key in ('stored_primary','after_spirit','tail_return'):
            altered=copy.deepcopy(observed);altered['cases'][0][key]+=1
            with self.assertRaises(ValueError):verify_observations(manifest,altered)
        altered=copy.deepcopy(observed);altered['sfc_cases'][0]['damage']+=1
        with self.assertRaises(ValueError):verify_observations(manifest,altered)

    def test_runner_rejects_dangling_outputs(self):
        for name in ('observed.json','run.json','runtime.log','runtime'):
            with tempfile.TemporaryDirectory() as t:
                root=Path(t);(root/'probe.exe').write_bytes(b'fixture')
                (root/'probe-manifest.json').write_text(json.dumps({'fixture_sha256':sha(b'fixture')}))
                (root/'probe-cases.lua').write_text('return {}')
                dst=root/'uncreated-target';(root/name).symlink_to(dst)
                with self.assertRaises(ValueError):run(root,root/'no-redux')
                self.assertFalse(dst.exists())
    def test_sfc_report_identity_and_schema(self):
        source=dict(source_sha256=SFC_SOURCE_SHA,source_unchanged_after_run=True,output_fields=list(SFC_FIELDS),passed=1,case_count=1,
           spans={k:dict(source_sha256=v,fixture_sha256=v,unchanged=True) for k,v in SFC_SPAN_HASHES.items()},
           cases=[dict(expected=[0]*6,actual_bsnes=[0]*6,passed=True)])
        validate_sfc_report(source)
        mutations=[]
        wrong=copy.deepcopy(source);wrong['source_sha256']='0'*64;mutations.append(wrong)
        wrong=copy.deepcopy(source);wrong['output_fields'][0]='wrong';mutations.append(wrong)
        for field,value in [('unchanged',False),('source_sha256','0'*64),('fixture_sha256','0'*64)]:
            wrong=copy.deepcopy(source);wrong['spans']['prepared_core'][field]=value;mutations.append(wrong)
        for values in ([0]*5,[0]*7,[True]+[0]*5):
            wrong=copy.deepcopy(source);wrong['cases'][0]['actual_bsnes']=values;mutations.append(wrong)
        for wrong in mutations:
            with self.assertRaises(ValueError):validate_sfc_report(wrong)

    def test_public_numeric_projection(self):
        report=json.loads(Path(__file__).with_name('final-runtime-results.json').read_text())
        result=verify_public_report(report)
        self.assertEqual(result['ps1_passed'],94)
        self.assertEqual(result['sfc_candidate_passed'],183)
        altered=copy.deepcopy(report);altered['ps1_cases'][0]['observed']['stored_primary']+=1
        with self.assertRaises(ValueError):verify_public_report(altered)
        altered=copy.deepcopy(report);altered['candidate']['sha256']='0'*64
        with self.assertRaises(ValueError):verify_public_report(altered)

if __name__=='__main__':unittest.main()
