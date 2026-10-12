# SPDX-License-Identifier: MIT
"""Synthetic reduced-mode tests; no original executable/media required."""
import difflib,importlib.util,json,unittest
from pathlib import Path
from fixture import *
from test_loader import LoaderMachine,Tests as FullTests

class ReducedTests(FullTests):
 @classmethod
 def setUpClass(cls):cls.f=fixtures('reduced');cls.results=[]
 def test_media_failure_matrix(self):
  for name in CASES:
   with self.subTest(name=name):
    r=LoaderMachine(self.f,name).execute();r['case']=name;self.results.append(r)
    self.assertEqual(r['success'],name in ('success','corrupt_target'))
    self.assertEqual(r['target_entered'],name in ('success','corrupt_target','missing_aux','short_aux','corrupt_aux'))
 def test_bounded_filename_api(self):
  c=self.f['generated']['contract'];g=generate(c,target_name='SLPS_025.30;1',guard_mode='reduced');m=LoaderMachine(dict(self.f,generated=g));m.files['cdrom:\\SLPS_025.30;1']=m.files.pop('cdrom:\\TARGET.EXE;1');r=m.execute();self.results.append(dict(r,case='bounded_original_boot_filename'));self.assertTrue(r['success']);self.assertLessEqual(g['code_data_bytes'],2048)
  for mode in ['',None,True,'fast','REDUCED']:
   with self.assertRaises(ValueError):generate(c,guard_mode=mode)
  for bad in ['../TARGET.EXE;1','TARGET.EXE;2','cdrom:TARGET.EXE;1','TARGET.EXE;1\0','Ａ.EXE;1','target.exe;1','TOO_LONG9.EXE;1','TARGET.TOOLONG;1','WRAP.EXE;1','SKIP.BIN;1','SYSTEM.CNF;1',None]:
   with self.assertRaises(ValueError):generate(c,target_name=bad,guard_mode='reduced')
 def test_default_full_byte_parity(self):
  original=HERE.parents[1]/'loader/public/loader.py';spec=importlib.util.spec_from_file_location('frozen_full_loader',original);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  c=self.f['generated']['contract']
  for name in ['TARGET.EXE;1','SLPS_025.30;1']:
   full=generate(c,target_name=name);old=module.generate(c,target_name=name)
   for key in ['exe','rows','labels','contract','code_data_bytes','frame','stages','target_name']:self.assertEqual(full[key],old[key])
 def test_only_body_crc_is_removed(self):
  c=self.f['generated']['contract'];full=generate(c);reduced=self.f['generated'];begin=full['labels']['body_crc_begin'];end=full['labels']['target_valid']
  removed=[r for r in full['rows']if begin<=r['pc']<end];old=[r['asm']for r in full['rows']if not begin<=r['pc']<end];new=[r['asm']for r in reduced['rows']]
  self.assertEqual(old,new);self.assertEqual(full['code_data_bytes']-reduced['code_data_bytes'],len(removed)*4);self.assertNotIn('body',reduced['stages']);self.assertNotIn('body_crc_begin',reduced['labels']);self.assertEqual(set(reduced['stages']),{'header','aux'});self.assertFalse(reduced['runtime_body_crc']);self.assertTrue(full['runtime_body_crc']);self.assertEqual(reduced['labels']['publication_store'],reduced['labels']['publish']+16);self.assertEqual(next(r['word']>>26 for r in reduced['rows']if r['pc']==reduced['labels']['publication_store']),43)
 def test_reduced_preimage_media_corruption_all_or_none(self):
  m=LoaderMachine(self.f);key='cdrom:\\TARGET.EXE;1';bad=bytearray(m.files[key]);p=self.f['generated']['contract']['patches'][-1];struct.pack_into('<I',bad,2048+p[0]-TARGET,0x00badbad);m.files[key]=bytes(bad);r=m.execute();self.results.append(dict(r,case='on_media_last_preimage_mismatch'));self.assertTrue(r['target_entered']);self.assertFalse(r['success']);self.assertEqual(r['patch_stores'],0)

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(ReducedTests);result=unittest.TextTestRunner(verbosity=2).run(suite)
 if result.wasSuccessful():(HERE.parent/'private/reduced-model-results.json').write_text(json.dumps(dict(passed=True,results=ReducedTests.results),indent=2)+'\n')
 raise SystemExit(not result.wasSuccessful())
