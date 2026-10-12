# SPDX-License-Identifier: MIT
"""Synthetic structural negatives. No ROM, snapshot, traces or prior outputs required."""
import struct,unittest
from unittest.mock import patch
from analyze import validate_flow,validate_draws,validate_visual,compare
P=lambda *v:struct.pack('<'+'I'*len(v),*v)
class FlowTests(unittest.TestCase):
 def rows(self):return [P(l,t,0x80160000+t,1)for l in (1,2)for t in range(16)]
 def test_valid(self):self.assertEqual(len(validate_flow(b''.join(self.rows()),2)),32)
 def test_empty(self):
  with self.assertRaises(ValueError):validate_flow(b'',2)
 def test_partial(self):
  with self.assertRaises(ValueError):validate_flow(b''.join(self.rows())+b'x',2)
 def test_missing_logical(self):
  with self.assertRaises(ValueError):validate_flow(b''.join(self.rows()[:16]),2)
 def test_missing_thread(self):
  with self.assertRaises(ValueError):validate_flow(b''.join(self.rows()[1:]),2)
 def test_thread_reorder(self):
  x=self.rows();x[0],x[1]=x[1],x[0]
  with self.assertRaises(ValueError):validate_flow(b''.join(x),2)
 def test_logical_reorder(self):
  x=self.rows()
  with self.assertRaises(ValueError):validate_flow(b''.join(x[16:]+x[:16]),2)
 def test_unknown_opcode(self):
  x=self.rows();x[0]=P(1,0,0x80160000,255)
  with self.assertRaises(ValueError):validate_flow(b''.join(x),2)
class DrawTests(unittest.TestCase):
 def fixture(self):
  b=bytearray(48);struct.pack_into('<H',b,22,3)
  hidden=bytearray(b);struct.pack_into('<I',hidden,0,0x8000)
  ev=[{'tick':1,'logical':2,'frame':3}];objects=[[bytes(b),bytes(hidden)]]*2
  return P(3,1,2,0)+bytes(b),ev,objects
 def test_valid(self):
  r,e,o=self.fixture();self.assertEqual(validate_draws(r,e,o),[(2,0,3)])
 def test_empty(self):
  r,e,o=self.fixture()
  with self.assertRaises(ValueError):validate_draws(b'',e,o)
 def test_partial(self):
  r,e,o=self.fixture()
  with self.assertRaises(ValueError):validate_draws(r+b'x',e,o)
 def test_duplicate(self):
  r,e,o=self.fixture()
  with self.assertRaises(ValueError):validate_draws(r+r,e,o)
 def test_hidden_drawn(self):
  r,e,o=self.fixture()
  with self.assertRaises(ValueError):validate_draws(r+P(3,1,2,1)+o[1][1],e,o)
 def test_wrong_callback(self):
  r,e,o=self.fixture();r=P(3,2,2,0)+r[16:]
  with self.assertRaises(ValueError):validate_draws(r,e,o)
 def test_wrong_logical(self):
  r,e,o=self.fixture();r=P(3,1,1,0)+r[16:]
  with self.assertRaises(ValueError):validate_draws(r,e,o)
 def test_wrong_shape(self):
  r,e,o=self.fixture();r=bytearray(r);r[16+22]^=1
  with self.assertRaises(ValueError):validate_draws(r,e,o)
 def test_renderer_cache_difference_allowed(self):
  r,e,o=self.fixture();r=bytearray(r);r[16+12:16+22]=bytes(range(10));self.assertEqual(validate_draws(r,e,o),[(2,0,3)])
class VisualTests(unittest.TestCase):
 def test_valid(self):validate_visual(P(1)+bytes(0xa2c)+P(2)+bytes(0xa2c),2)
 def test_empty(self):
  with self.assertRaises(ValueError):validate_visual(b'',2)
 def test_duplicate(self):
  with self.assertRaises(ValueError):validate_visual((P(1)+bytes(0xa2c))*2,2)
 def test_truncated(self):
  with self.assertRaises(ValueError):validate_visual((P(1)+bytes(0xa2c))[:-1],1)
class ComparisonTests(unittest.TestCase):
 def test_same_run_rejected_before_io(self):
  with self.assertRaises(ValueError):compare('a','a')
 def test_modes_rejected(self):
  for modes in [('baseline','baseline'),('candidate','baseline'),('candidate','candidate')]:
   with patch('analyze.read_run',side_effect=[{'summary':{'mode':m}}for m in modes]):
    with self.assertRaises(ValueError):compare('a','b')
if __name__=='__main__':unittest.main()
