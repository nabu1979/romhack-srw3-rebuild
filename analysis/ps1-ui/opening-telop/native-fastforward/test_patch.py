# SPDX-License-Identifier: MIT
import unittest
from unittest.mock import patch
import patch_copy
class PatchTests(unittest.TestCase):
 def test_wrong_original(self):
  with self.assertRaisesRegex(ValueError,'EXE hash'):patch_copy.patch_bytes(bytes(4096),bytes(256))
 def test_placement_collision(self):
  with patch.object(patch_copy,'validate'),patch.object(patch_copy,'generate',return_value=(bytes(420),[],{})):
   with self.assertRaisesRegex(ValueError,'callback collision'):patch_copy.patch_bytes(b'',b'')
 def test_clear_region_collision(self):
  with patch.object(patch_copy,'validate'),patch.object(patch_copy,'START',0x8013be70),patch.object(patch_copy,'END',0x8013c010),patch.object(patch_copy,'generate',return_value=(bytes(416),[],{})):
   with self.assertRaisesRegex(ValueError,'startup clear'):patch_copy.patch_bytes(b'',b'')
 def test_unsafe_output(self):
  for label in ('','../original','x/y','x.y'):
   with self.assertRaisesRegex(ValueError,'Unsafe label'):patch_copy.run(label)
if __name__=='__main__':unittest.main()
