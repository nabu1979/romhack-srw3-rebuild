# SPDX-License-Identifier: MIT
import unittest
from policy import extra_update as extra
class TestPolicy(unittest.TestCase):
 def test_default_normal(self): self.assertFalse(extra('candidate',1,0,0,0,False))
 def test_held_doubles(self): self.assertTrue(extra('candidate',1,8,0,0,False))
 def test_pressed_alone_does_not_latch(self): self.assertFalse(extra('candidate',1,0,8,0,False))
 def test_release_returns_normal(self):
  self.assertEqual([extra('candidate',1,v,0,0,False) for v in (0,8,8,0,0)], [False,True,True,False,False])
 def test_second_update_cannot_recur(self): self.assertFalse(extra('candidate',2,8,0,0,False))
 def test_every_signal_blocks(self):
  for signal in range(1,8): self.assertFalse(extra('candidate',1,8,0,signal,False))
 def test_start_and_circle_win(self):
  for bit in (0x800,0x20,0x820):
   self.assertFalse(extra('candidate',1,8|bit,0,0,False))
   self.assertFalse(extra('candidate',1,8,bit,0,False))
 def test_skip_latch_stays_normal(self): self.assertFalse(extra('candidate',1,8,0,0,True))
 def test_baseline_never_accelerates(self): self.assertFalse(extra('baseline',1,8,0,0,False))
 def test_reject_invalid(self):
  for args in [('x',1,8,0,0,False),('candidate',0,8,0,0,False),('candidate',3,8,0,0,False),('candidate',1,-1,0,0,False)]:
   with self.assertRaises(ValueError):extra(*args)
if __name__=='__main__':unittest.main()
