#!/usr/bin/env python3
# Private prototype additions; no new license grant.
"""Source-checker negative tests; edits occur only in returned host bytes."""
from pathlib import Path
import unittest
import verify_sources as source


class ReadOnlyMutatedPath:
    def __init__(self, root, name, changed):
        self.root, self.name, self.changed = root, name, changed

    def __truediv__(self, name):
        return ReadOnlyMutatedPath(self.root, name, self.changed)

    def read_bytes(self):
        data = (self.root / self.name).read_bytes()
        if self.name == self.changed:
            data = bytes([data[0] ^ 1]) + data[1:]
        return data


class Checks(unittest.TestCase):
    def test_authenticated_inputs(self):
        result = source.verify()
        self.assertEqual(result['checks'], 300)
        self.assertFalse(result['native_enabled'])
        self.assertFalse(result['guest_execution'])
        self.assertFalse(result['state_or_card_read'])

    def test_changed_boot_rejected(self):
        path = ReadOnlyMutatedPath(source.ROOT, '', 'private/project/disc/SLPS_025.30')
        with self.assertRaisesRegex(ValueError, 'source identity'):
            source.verify(path)

    def test_changed_vm_source_rejected(self):
        path = ReadOnlyMutatedPath(source.ROOT, '',
                                  'private/project/generated/SLPS_025.30_full_122.c')
        with self.assertRaisesRegex(ValueError, 'source identity'):
            source.verify(path)


if __name__ == '__main__':
    unittest.main()
