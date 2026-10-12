# SPDX-License-Identifier: MIT
import copy,hashlib,tempfile,unittest
from pathlib import Path
from verify_saved import ROOT,facts,validate_facts,verify_manifest

class SavedControls(unittest.TestCase):
 def test_saved_facts(self):validate_facts(facts(ROOT))
 def test_missing_facts_rejected(self):
  with self.assertRaises(KeyError):validate_facts({})
 def test_empty_voice_cases_rejected(self):
  d=facts(ROOT);d['opening']['audio']['voice_clips']=[]
  with self.assertRaises(ValueError):validate_facts(d)
 def test_false_idle_rejected(self):
  d=facts(ROOT);d['title']['resume']['boundary_checks']['shared_idle_predicate']['cd_pending']=1
  with self.assertRaises(ValueError):validate_facts(d)
 def test_f_placement_rejected(self):
  d=facts(ROOT);d['f']['scenario']['roster_records_before_title']=0
  with self.assertRaises(ValueError):validate_facts(d)
 def test_frame_mismatch_rejected(self):
  d=facts(ROOT);d['frame']['existing_capture_validation']['frame_pixel_comparison']['mismatched_opaque_pixels']=1
  with self.assertRaises(ValueError):validate_facts(d)
 def test_square_extra_change_rejected(self):
  d=facts(ROOT);d['square']['full_ram_difference_bytes']=3
  with self.assertRaises(ValueError):validate_facts(d)
 def test_boolean_selector_rejected(self):
  d=facts(ROOT);d['f']['scenario']['selector']=True
  with self.assertRaises(ValueError):validate_facts(d)
 def test_manifest_guards(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);(r/'x').write_text('x');(r/'publication_manifest.json').write_text('{}');(r/'SHA256SUMS').write_text('')
   row={'path':'x','bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()};verify_manifest(r,[row])
   for rows in [[],[row,row],[dict(row,path='../x')],[dict(row,bytes=2)],[dict(row,sha256='0'*64)]]:
    with self.subTest(rows=rows),self.assertRaises(ValueError):verify_manifest(r,rows)
   (r/'extra').write_text('extra')
   with self.assertRaises(ValueError):verify_manifest(r,[row])

if __name__=='__main__':unittest.main()
