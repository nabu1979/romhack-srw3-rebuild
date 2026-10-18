import importlib.util,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('prep',HERE/'prepare_combined.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Preparation(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.g=m.ROOT/'private/project/generated';cls.boot=m.ROOT/'private/project/disc/SLPS_025.30'
  cls.out,cls.meta=m.prepare(cls.g,cls.boot)
  cls.o=m.load('test_owned',HERE.parent/'sfc-owned-trial/prepare_owned_source.py')
  cls.v=m.load('test_visual',HERE.parent/'visual-skip-game-admission-v3/prepare_game_admission.py')
  _,cls.owned=cls.o.verify(cls.boot,cls.g/cls.o.OUTPUT_SHARDS[0],cls.g/cls.o.OUTPUT_SHARDS[1],cls.g/'SLPS_025.30_dispatch.c')
  cls.visual,_=cls.v.prepare(cls.g,cls.boot)
  cls.orig=[(cls.g/n).read_text() for n in cls.o.OUTPUT_SHARDS]
 def test_exact_pinned_combination(self):
  self.assertEqual(m.sha(self.out[self.o.OUTPUT_SHARDS[1]]),m.EXPECTED_COMBINED)
  self.assertEqual(self.out[self.o.OUTPUT_SHARDS[0]].decode(),self.owned[0])
 def test_shared_owner_first(self):
  self.assertEqual([x['order'][0] for x in self.meta['shared_order']],['owned-declarations','owned-commit-enter','owned-commit-finish'])
  text=self.out[self.o.OUTPUT_SHARDS[1]].decode()
  self.assertLess(text.index(self.o.COMMIT_FINISH),text.index('    srw_visual_game_note(cpu, SRW_VISUAL_COMMIT_TAIL'))
  self.assertLess(text.index(self.o.COMMIT_ENTER),text.index('    srw_visual_game_note(cpu, SRW_VISUAL_COMMIT_ENTER'))
 def test_original_and_other_feature_restore(self):
  combined=self.out[self.o.OUTPUT_SHARDS[1]].decode()
  self.assertEqual(self.v.v6.strip_insertions(combined),self.owned[1])
  self.assertEqual(self.o.stores(combined),self.o.stores(self.orig[1]))
  self.assertEqual(self.meta['result_domain'],{'primary':3,'secondary':[0,2,6]})
 def test_bad_dependency_rejects(self):
  with patch.object(m,'sha',return_value='0'*64):
   with self.assertRaisesRegex(ValueError,'dependency mismatch'):m.check_pins()
 def test_missing_tail_rejects(self):
  bad=self.orig[1].replace(self.o.COMMIT_RETURN,'',1)
  with self.assertRaises(ValueError):m.compose(self.o,self.v.v6,self.orig[0],bad,self.owned,self.visual[self.o.OUTPUT_SHARDS[1]].decode())
 def test_duplicate_visual_tag_rejects(self):
  visual=self.visual[self.o.OUTPUT_SHARDS[1]].decode()
  marker='/* SRW_VISUAL_INSERT_BEGIN declarations */\n'
  bad=visual.replace(marker,marker+marker,1)
  with self.assertRaises(ValueError):m.compose(self.o,self.v.v6,*self.orig,self.owned,bad)
 def test_existing_destination_rejected(self):
  with self.assertRaisesRegex(ValueError,'absent output'):m.materialize(self.g,self.boot,self.g,m.ROOT/'private')
 def test_nonprivate_destination_rejected(self):
  with self.assertRaisesRegex(ValueError,'private output'):m.materialize(self.g,self.boot,m.ROOT/'public/nonexistent-combined-output',m.ROOT/'private')
if __name__=='__main__':unittest.main()
