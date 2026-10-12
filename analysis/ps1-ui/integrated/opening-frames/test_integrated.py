# SPDX-License-Identifier: MIT
import copy,json,struct,tempfile,unittest
from pathlib import Path
from build_integrated import merge,need,ROOT,PRIVATE,load,read_at,sha
import apply_patch as ap
import analyze_integrated as a

class IntegrationTests(unittest.TestCase):
 def test_disjoint_union(self):self.assertEqual(merge(b'0000',b'0100',b'0020')[0],b'0120')
 def test_conflict_refused(self):
  with self.assertRaises(ValueError):merge(b'0000',b'0100',b'0200')
 def test_matching_overlap_refused(self):
  with self.assertRaises(ValueError):merge(b'0000',b'0100',b'0100')
 def test_length_refused(self):
  with self.assertRaises(ValueError):merge(b'0000',b'010',b'0020')
 def test_missing_branch_refused(self):
  with self.assertRaises(ValueError):merge(b'0000',b'0000',b'0020')
 def test_actual_union_exact(self):
  r=ROOT;new,oc,fc=merge((r/'private/inputs/ps1-extracted/boot.exe').read_bytes(),(r/'opening-telop/native-fastforward/private/candidate-copy-v3/boot.exe').read_bytes(),(r/'frames/native-prototype/private/build-01/boot.exe').read_bytes());self.assertEqual(new,(PRIVATE/'build-01/boot.exe').read_bytes());self.assertEqual((len(oc),len(fc)),(323,69682))
 @classmethod
 def setUpClass(c):
  c.blob=(PRIVATE/'distribution-patch/integrated-byte-patch.json').read_bytes();c.doc=json.loads(c.blob)
  review=load(ROOT/'ui-review/title-frames/review_boundaries.py','negative_border_decoder');f=(ROOT/'private/f-ui-reference/extracted/boot.exe').read_bytes();fa,_=review.decode_lz(read_at(f,0x80036bb0,8192));fm,_=review.decode_lz(read_at(f,0x8004d8b8,8192));c.border=a.fn.border_pixels(fa,fm)
  p=PRIVATE/'integrated-01';names=sorted(p.glob('capture-*.json'));last=next(x for x in reversed(names) if json.loads(x.read_text())['state']['layers']['0']['active']);c.stem=last.stem;c.pixels=(p/(c.stem+'.pixels')).read_bytes();c.before=(ROOT/'frames/runtime-prototype/private/baseline-02'/(c.stem+'.pixels')).read_bytes();c.palette=(p/(c.stem+'.palette')).read_bytes();c.active={i:json.loads(last.read_text())['state']['layers'][str(i)]['active'] for i in (0,1)}
 def test_exact_patch_valid(self):self.assertEqual(len(ap.validate_patch_blob(self.blob)[1]),12147)
 def test_patch_hash_tamper(self):
  with self.assertRaises(ValueError):ap.validate_patch_blob(self.blob+b' ')
 def test_patch_overlap_refused(self):
  d=copy.deepcopy(self.doc);d['spans'][1]['offset']=d['spans'][0]['offset']
  with self.assertRaises(ValueError):ap.validate_document(d)
 def test_header_write_refused(self):
  d=copy.deepcopy(self.doc);d['spans'][0]['offset']=min(ap.CHANGED_LBAS)*2352
  with self.assertRaises(ValueError):ap.validate_document(d)
 def test_target_hash_refused(self):
  d=copy.deepcopy(self.doc);d['target']['sha256']='0'*64
  with self.assertRaises(ValueError):ap.validate_document(d)
 def test_border_final_active_negative(self):
  b=bytearray(self.pixels);x,y,color=self.border[-1];offset=((y+152)*320+x)*2;b[offset]^=1
  with self.assertRaises(ValueError):a.fn.check_border(bytes(b),self.border,152)
 def test_face_negative(self):
  b=bytearray(self.pixels);b[(164*320+8)*2]^=1
  with self.assertRaises(ValueError):a.fn.check_face_outside(self.before,bytes(b),self.active)
 def test_outside_negative(self):
  b=bytearray(self.pixels);b[(100*320+160)*2]^=1
  with self.assertRaises(ValueError):a.fn.check_face_outside(self.before,bytes(b),self.active)
 def test_text_negative(self):
  colors={v&32767 for v in struct.unpack_from('<16H',self.palette,0x1200+3*32)[1:] if v&32767};b=bytearray(self.pixels);index=None
  for l,y in ((0,152),(1,8)):
   if not self.active[l]:continue
   for yy in range(y+8,y+56):
    for x in range(56,312):
     i=(yy*320+x)*2
     if struct.unpack_from('<H',self.before,i)[0]&32767 in colors:index=i;break
    if index is not None:break
   if index is not None:break
  self.assertIsNotNone(index);b[index]^=1
  with self.assertRaises(ValueError):a.fn.check_text_colors(self.before,bytes(b),self.palette,self.active)

if __name__=='__main__':unittest.main()
