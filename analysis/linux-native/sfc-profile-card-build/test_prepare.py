import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('build',Path(__file__).with_name('build_o2.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Recipe(unittest.TestCase):
 def test_flags(self):
  self.assertEqual(m.clean(['cc','-Iabc','-O0','-g','-MD','-MT','a','-MF','b','-c','old.c','-o','old.o','-ffp-contract=off']),['cc','-Iabc','-g','-ffp-contract=off'])
 def test_identity(self):
  self.assertEqual(m.sha(m.BASE/'SRW3_UI_Native_Prototype'),m.BASE_SHA)
 def test_composition(self):
  import json
  p=m.ROOT/'private/sfc-profile-card-native-o2-v1';v=json.loads((p/'build-validation.json').read_text());self.assertEqual((v['compiled'],v['linked'],v['reused']),(3,470,467));self.assertTrue(v['inputs_unchanged'])
  rows=json.loads((p/'object-map.json').read_text());self.assertEqual(sum(Path(r['source']).name=='profile_session.cpp' for r in rows),1);self.assertEqual(sum(Path(r['source']).name=='main.cpp' and r['action']=='reuse' for r in rows),1)
if __name__=='__main__':unittest.main()
