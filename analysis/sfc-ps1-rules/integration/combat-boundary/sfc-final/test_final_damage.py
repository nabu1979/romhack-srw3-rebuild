"""Host tests for bounded model, exact owned-source extractor, and saved CPU evidence."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,unittest
from final_damage import ordinary_final,critical_outcome,vectors
from inspect_final import load_rom,extract,ROM_SHA256,write_new_json
from run_final import build
HERE=Path(__file__).resolve().parent
class FinalTests(unittest.TestCase):
 def test_order_odd_defend_before_double(self):
  d=ordinary_final(core_damage=3,current_hp=100,hit=True,defend=True,critical=True)
  self.assertEqual((d['after_defend'],d['after_critical'],d['damage_result']),(1,2,2))
 def test_minimum_is_hit_only_and_before_hp_cap(self):
  for core in [0,1]:
   d=ordinary_final(core_damage=core,current_hp=100,hit=True,defend=True,critical=True)
   self.assertEqual(d['damage_result'],1)
  self.assertEqual(ordinary_final(core_damage=0,current_hp=100,hit=False)['damage_result'],0)
  for hit in [True,False]:
   d=ordinary_final(core_damage=0,current_hp=0,hit=hit)
   self.assertEqual(d['damage_result'],0);self.assertEqual(d['lethal_flag'],hit)
 def test_cap_only_in_critical_branch(self):
  self.assertEqual(ordinary_final(core_damage=10200,current_hp=65535,hit=True)['damage_result'],10200)
  for core,expected in [(4999,9998),(5000,9999),(32768,9999),(65535,9999)]:
   self.assertEqual(ordinary_final(core_damage=core,current_hp=65535,hit=True,critical=True,raw_u16_boundary=True)['damage_result'],expected)
 def test_current_hp_equality_is_kill(self):
  for hp,damage,kill in [(649,649,True),(650,650,True),(651,650,False)]:
   d=ordinary_final(core_damage=650,current_hp=hp,hit=True)
   self.assertEqual((d['damage_result'],d['lethal_flag']),(damage,kill))
 def test_critical_low_byte_strict_comparison(self):
  kwargs=dict(attacker_reaction=73,attacker_limit=145,defender_reaction=73,defender_limit=145)
  self.assertTrue(critical_outcome(**kwargs,rng_word=256)['critical'])
  self.assertFalse(critical_outcome(**kwargs,rng_word=1)['critical'])
  self.assertTrue(critical_outcome(**kwargs,rng_word=0)['critical'])
 def test_heat_and_wrap_skip_critical_draw(self):
  for heat,ar,dr in [(True,73,73),(False,255,0)]:
   d=critical_outcome(attacker_reaction=ar,attacker_limit=255,defender_reaction=dr,defender_limit=255,heat=heat)
   self.assertTrue(d['critical']);self.assertEqual(d['rng_draws'],0)
 def test_delta_halving_flag_and_limit(self):
  kwargs=dict(attacker_reaction=255,attacker_limit=255,defender_reaction=0,defender_limit=255,attacker_flag_0100=True)
  self.assertTrue(critical_outcome(**kwargs,rng_word=127)['critical'])
  self.assertFalse(critical_outcome(**kwargs,rng_word=128)['critical'])
  self.assertEqual(critical_outcome(attacker_reaction=200,attacker_limit=100,defender_reaction=50,defender_limit=50,rng_word=0)['threshold'],51)
 def test_input_domain_rejections(self):
  base=dict(core_damage=650,current_hp=1500,hit=True)
  for k,v in [('core_damage',-1),('core_damage',10201),('core_damage',True),('current_hp',65536),('hit',1),('defend','yes'),('critical',None)]:
   with self.assertRaises(ValueError):ordinary_final(**{**base,k:v})
  with self.assertRaises(ValueError):critical_outcome(attacker_reaction=0,attacker_limit=0,defender_reaction=0,defender_limit=0)
 def test_saved_cpu_evidence_all_cases(self):
  d=json.loads((HERE/'final-runtime-results.json').read_text())
  self.assertEqual((d['case_count'],d['passed'],len(d['cases'])),(77,77,77))
  self.assertTrue(d['source_unchanged_after_run']);self.assertEqual(d['source_sha256'],ROM_SHA256)
  self.assertTrue(d['frontend_runtime']['done']);self.assertLessEqual(d['frontend_runtime']['frames'],20)
  self.assertTrue(d['frontend_runtime']['configuration_readback_verified']);self.assertFalse(d['frontend_runtime']['sa1_present']);self.assertFalse(d['frontend_runtime']['research_enabled'])
  self.assertTrue(all(x['unchanged'] and x['source_sha256']==x['fixture_sha256'] for x in d['spans'].values()))
  for c in d['cases']:
   self.assertTrue(c['passed']);self.assertEqual(c['expected'],c['actual_bsnes'])
   f={k:c['input'][k] for k in ['core_damage','current_hp','hit','defend','critical','raw_u16_boundary'] if k in c['input']}
   self.assertEqual(ordinary_final(**f),c['stage_model'])
  paired=[c for c in d['cases'] if 'prepared_core' in c['input']]
  self.assertEqual(len(paired),4);self.assertEqual([c['actual_bsnes'][0] for c in paired],[650,325,1300,650])
  self.assertTrue(all(c['actual_bsnes'][4:]==[650,57] for c in paired))
 def test_saved_source_span_and_anchor_consistency(self):
  e=json.loads((HERE/'final-evidence.json').read_text());r=json.loads((HERE/'final-runtime-results.json').read_text())
  self.assertEqual(e['source_sha256'],r['source_sha256'])
  for k,v in e['spans'].items():self.assertEqual(v['sha256'],r['spans'][k]['source_sha256'])
  self.assertEqual(e['heat']['name'],'熱血');self.assertEqual(e['heat']['status_word_bit'],'0x4000')
 def test_fresh_output_guards(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'one.json';write_new_json(p,{'a':1})
   with self.assertRaises(FileExistsError):write_new_json(p,{'a':2})
   link=Path(td)/'link.json';link.symlink_to(p)
   with self.assertRaises(FileExistsError):write_new_json(link,{})
   hard=Path(td)/'hard.json';os.link(p,hard)
   with self.assertRaises(FileExistsError):write_new_json(hard,{})
   cmd=[sys.executable,'-B',str(HERE/'run_final.py'),'--rom',str(p),'--frontend',sys.executable,'--work-dir',td,'--results',str(Path(td)/'out.json')]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
   self.assertNotEqual(r.returncode,0);self.assertIn('Work directory must be new',r.stderr)
   self.assertEqual(json.loads(p.read_text()),{'a':1})
 def test_exact_owned_rom_optional(self):
  rom=os.environ.get('SFC_ROM')
  if not rom:self.skipTest('SFC_ROM not supplied; saved evidence tests still run')
  d=load_rom(rom);self.assertEqual(extract(d),json.loads((HERE/'final-evidence.json').read_text()))
  patched,cases,spans,_=build(d)
  saved=json.loads((HERE/'final-runtime-results.json').read_text())
  self.assertEqual(hashlib.sha256(patched).hexdigest(),saved['fixture_sha256'])
  self.assertEqual(len(cases),77);self.assertTrue(all(x['unchanged'] for x in spans.values()))
  with self.assertRaises(ValueError):extract(d[:-1]+bytes([d[-1]^1]))
if __name__=='__main__':unittest.main()
