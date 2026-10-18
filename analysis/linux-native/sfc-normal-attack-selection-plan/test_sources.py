#!/usr/bin/env python3
# Private prototype additions; no new license grant.
import unittest
from unittest.mock import patch
import verify_sources as source

class Checks(unittest.TestCase):
    def test_sources(self):
        r=source.verify()
        self.assertEqual(r['checks'],333)
        self.assertFalse(r['native_ready'])
        self.assertFalse(r['runtime_capture'])
    def test_changed_resource(self):
        def change(data):
            b=bytearray(data);b[0x3E]^=1;return bytes(b)
        with self.assertRaisesRegex(ValueError,'resource identity'):
            source.verify(map_override=change)
    def test_changed_boot(self):
        original=source.Path.read_bytes
        def changed(path):
            b=original(path)
            if str(path).endswith('disc/SLPS_025.30'):
                b=bytes([b[0]^1])+b[1:]
            return b
        with patch.object(source.Path,'read_bytes',changed):
            with self.assertRaisesRegex(ValueError,'source identity'):
                source.verify()

if __name__=='__main__':unittest.main()
