# SPDX-License-Identifier: MIT
import json,struct,tempfile,unittest
from pathlib import Path
from analyze_runtime import primitives,border
from run_runtime import fresh,need
class RuntimeTests(unittest.TestCase):
 def test_primitive_records(self):
  self.assertEqual(primitives(struct.pack('<4I',1,2,3,4)+b'abcd'),[(1,2,3,b'abcd')])
 def test_primitive_invalid(self):
  for b in [b'a',struct.pack('<4I',1,2,3,0),struct.pack('<4I',1,2,3,65)+b'a'*65,struct.pack('<4I',1,2,3,4)+b'abc']:
   with self.assertRaises(ValueError):primitives(b)
 def test_need_optimization_independent(self):
  with self.assertRaises(ValueError):need(False,'no')
 def test_fresh_refuses_existing(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'input';p.write_text('x')
   with self.assertRaises(ValueError):fresh(p,[p])
   self.assertEqual(p.read_text(),'x')
 def test_fresh_refuses_symlink(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'input';p.write_text('x');q=Path(d)/'link';q.symlink_to(p)
   with self.assertRaises(ValueError):fresh(q,[p])
 def test_fresh_creates(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'input';p.write_text('x');q=Path(d)/'out';self.assertEqual(fresh(q,[p]),q.resolve());self.assertTrue(q.is_dir())
 def test_border_shape_refusal(self):
  with self.assertRaises(ValueError):border(b'',b'',b'',8)
 def test_border_synthetic_opaque(self):
  a=bytearray(17252);struct.pack_into('>HH',a,0,176,512);struct.pack_into('>H',a,6,1234);a[868:]=bytes([0x11])*16384
  m=bytes(656);p=struct.pack('<H',1234)*(320*232)
  self.assertEqual(border(p,a,m,8),dict(matched=5888,mismatched=0,transparent_excluded=0))
 def test_border_synthetic_transparent(self):
  a=bytearray(17252);struct.pack_into('>HH',a,0,176,512)
  self.assertEqual(border(bytes(148480),a,bytes(656),152),dict(matched=0,mismatched=0,transparent_excluded=5888))
if __name__=='__main__':unittest.main()
