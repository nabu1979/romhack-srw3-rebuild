#!/usr/bin/env python3
# Private authored source tests; no new license grant.
import unittest
import verify_sources as v
class Tests(unittest.TestCase):
    def test_original(self):self.assertEqual(v.verify()['checks'],1377)
    def test_cursor_handler_mutation(self):
        def change(b):b=bytearray(b);b[0x80088838-v.BASE]^=1;return bytes(b)
        with self.assertRaises(ValueError):v.verify(mutate=change)
    def test_response_branch_mutation(self):
        def change(b):b=bytearray(b);b[0x80011d2d-v.BASE]^=1;return bytes(b)
        with self.assertRaises(ValueError):v.verify(mutate=change)
if __name__=='__main__':unittest.main()
