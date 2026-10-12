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
  original=HERE.parents[2]/'loader/public/loader.py';spec=importlib.util.spec_from_file_location('frozen_full_loader',original);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  c=self.f['generated']['contract']
  for name in ['TARGET.EXE;1','SLPS_025.30;1']:
   full=generate(c,target_name=name);old=module.generate(c,target_name=name)
   for key in ['exe','rows','labels','contract','code_data_bytes','frame','stages','target_name']:self.assertEqual(full[key],old[key])
 def test_v1_delta_is_early_gate_and_fail_closed_regate(self):
  path=HERE.parent/'loader.py';spec=importlib.util.spec_from_file_location('frozen_v1_loader',path);v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
  old=v1.generate(self.f['generated']['contract'],guard_mode='reduced');new=self.f['generated'];begin=new['labels']['target_preimage_begin'];end=new['labels']['target_valid']
  old_asm=[r['asm']for r in old['rows']];new_asm=[r['asm'].replace('b5 t1,t2,target_stop','b5 t1,t2,handoff')for r in new['rows']if not begin<=r['pc']<end]
  self.assertEqual(old_asm,new_asm);self.assertEqual(new['code_data_bytes']-old['code_data_bytes'],end-begin);self.assertNotIn('body',new['stages']);self.assertEqual(set(new['stages']),{'header','aux'});self.assertFalse(new['runtime_body_crc']);self.assertEqual(new['labels']['publication_store'],new['labels']['publish']+16)
 def test_last_preimage_mismatch_no_partial_publish(self):
  r=LoaderMachine(self.f,fault=('preimage',0)).execute();r['case']='late_last_preimage_mismatch';self.results.append(r);self.assertFalse(r['target_entered']);self.assertFalse(r['success']);self.assertEqual(r['patch_stores'],0)
 def test_reduced_preimage_media_corruption_all_or_none(self):
  for aux_case in ('success','missing_aux','short_aux','corrupt_aux'):
   with self.subTest(aux=aux_case):
    m=LoaderMachine(self.f,aux_case);key='cdrom:\\TARGET.EXE;1';bad=bytearray(m.files[key]);p=self.f['generated']['contract']['patches'][-1];struct.pack_into('<I',bad,2048+p[0]-TARGET,0x00badbad);m.files[key]=bytes(bad);r=m.execute();self.results.append(dict(r,case='on_media_last_preimage_mismatch_'+aux_case));self.assertFalse(r['target_entered']);self.assertFalse(r['success']);self.assertEqual(r['patch_stores'],0);self.assertEqual(r['flushes'],0);self.assertFalse(any(e.get('name')=='cdrom:\\SKIP.BIN;1'for e in r['io']))

if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(ReducedTests);result=unittest.TextTestRunner(verbosity=2).run(suite)
 if result.wasSuccessful():(PRIVATE/'reduced-model-results.json').write_text(json.dumps(dict(passed=True,results=ReducedTests.results),indent=2)+'\n')
 raise SystemExit(not result.wasSuccessful())
