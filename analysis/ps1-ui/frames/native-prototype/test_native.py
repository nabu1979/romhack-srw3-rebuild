# SPDX-License-Identifier: MIT
"""Synthetic fail-closed tests; no game bytes are bundled or required."""
import copy,json,os,struct,tempfile,unittest
from pathlib import Path
import build_native as b
import analyze_native as a
class NativeTests(unittest.TestCase):
 def test_owner_exact(self):self.assertEqual(b.check_owned(bytes(4),b'\0\1\2\0',[(1,3)]),2)
 def test_owner_one_byte_outside(self):
  with self.assertRaisesRegex(ValueError,'Unowned'):b.check_owned(bytes(4),b'\1\0\0\0',[(1,3)])
 def test_length(self):
  with self.assertRaises(ValueError):b.check_owned(bytes(4),bytes(5),[(0,5)])
 def test_wrong_exe_identity(self):
  with self.assertRaises(ValueError):b.apply_recipe(bytes(2048),b'',{})
 def test_out_of_range_read(self):
  with self.assertRaises(ValueError):b.read_at(bytes(4),b.DELTA+2,4)
 def test_fresh_existing(self):
  with tempfile.TemporaryDirectory(dir=b.PRIVATE) as d:
   with self.assertRaises(ValueError):b.fresh(Path(d))
 def test_fresh_outside(self):
  with self.assertRaises(ValueError):b.fresh(Path('/tmp/unapproved-native-output'))
 def test_normalization_named_only(self):
  self.assertEqual(a.normalize({'font':0x80038148,'record':10,'vm_argument':10},{10:20}),{'font':0x80037fa4,'record':20,'vm_argument':10})
 def test_controller_pc_disclosed(self):
  old={'kind':'controller','frame':7,'pc':1,'down':True,'vm_opcode':5};new={**old,'pc':2};self.assertEqual(a.compare_event_paths([old],[new]),[{'frame':7,'old_pc':'0x1','new_pc':'0x2'}])
 def test_vm_drift_not_normalized(self):
  old={'kind':'controller','frame':7,'pc':1,'down':True,'vm_opcode':5};new={**old,'vm_opcode':6}
  with self.assertRaises(ValueError):a.compare_event_paths([old],[new])
 def test_synchronous_pc_not_normalized(self):
  old={'kind':'vm_return','frame':7,'pc':1};new={**old,'pc':2}
  with self.assertRaises(ValueError):a.compare_event_paths([old],[new])
 def test_missing_event(self):
  with self.assertRaises(ValueError):a.compare_event_paths([{'kind':'controller'}],[])
 def test_border_late_single_corruption(self):
  expected=[(0,0,1),(319,63,2)];pixels=bytearray(148480)
  for x,y,c in expected:struct.pack_into('<H',pixels,((y+8)*320+x)*2,c)
  self.assertEqual(a.check_border(pixels,expected,8),2);pixels[((63+8)*320+319)*2]^=1
  with self.assertRaises(ValueError):a.check_border(pixels,expected,8)
 def test_face_single_corruption(self):
  x=bytes(148480);y=bytearray(x);y[(20*320+8)*2]=1
  with self.assertRaisesRegex(ValueError,'Face'):a.check_face_outside(x,y,{0:False,1:True})
 def test_outside_single_corruption(self):
  x=bytes(148480);y=bytearray(x);y[0]=1
  with self.assertRaisesRegex(ValueError,'Outside'):a.check_face_outside(x,y,{0:False,1:True})
 def test_text_single_corruption(self):
  pal=bytearray(16384);struct.pack_into('<H',pal,0x1200+3*32+2,31);x=bytearray(148480);i=(20*320+64)*2;struct.pack_into('<H',x,i,31);y=bytearray(x)
  self.assertEqual(a.check_text_colors(x,y,pal,{0:False,1:True}),1);y[i]=0
  with self.assertRaisesRegex(ValueError,'text pixel'):a.check_text_colors(x,y,pal,{0:False,1:True})
 def test_new_extra_text_single_corruption(self):
  pal=bytearray(16384);struct.pack_into('<H',pal,0x1200+3*32+2,31);x=bytearray(148480);y=bytearray(x);struct.pack_into('<H',y,(20*320+64)*2,31)
  with self.assertRaises(ValueError):a.check_text_colors(x,y,pal,{0:False,1:True})
 def test_raster_single_corruption(self):
  with self.assertRaises(ValueError):a.pixels_equal(bytes(8192),bytes(8191)+b'\1','Font raster')
if __name__=='__main__':unittest.main()
