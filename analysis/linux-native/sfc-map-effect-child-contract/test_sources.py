#!/usr/bin/env python3
# Private authored tests; no new license grant.
import unittest
from verify_sources import verify
class SourceTests(unittest.TestCase):
 def test_original(self):
  r=verify();self.assertEqual(len(r['children']),5);self.assertFalse(r['game_execution'])
 def test_child_edit_rejected(self):
  def edit(b):
   x=bytearray(b);x[0x1499]^=1;return bytes(x)
  with self.assertRaisesRegex(ValueError,'resource identity'):verify(mutate=edit)
 def test_resource_truncated_rejected(self):
  with self.assertRaisesRegex(ValueError,'resource identity'):verify(mutate=lambda b:b[:-1])
if __name__=='__main__':unittest.main()
