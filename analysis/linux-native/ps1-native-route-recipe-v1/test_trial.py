#!/usr/bin/env python3
"""Private authored harness regression tests. No new license grant."""
import unittest
from trial import audit_status
class AuditTests(unittest.TestCase):
 def test_image_without_commit_is_insufficient(self):
  self.assertEqual(audit_status("input_accept=1 confirmed=1 calculation=0 branch_accept=0 commit_complete=0 token_failure=none"),(None,False))
 def test_branch_without_commit_is_insufficient(self):
  self.assertEqual(audit_status("branch_accept=1 commit_complete=0 token_failure=none"),(None,False))
 def test_commit(self):
  self.assertEqual(audit_status("branch_accept=1 commit_complete=1 token_failure=none"),(None,True))
 def test_first_failure_is_retained(self):
  self.assertEqual(audit_status("token_failure=none\ntoken_failure=return_stack\ntoken_failure=none"),("return_stack",False))
if __name__=='__main__':unittest.main()
