# SPDX-License-Identifier: MIT
"""Read-only/in-memory selftests; never creates EXE, BIN, CUE or temporary files."""
import contextlib
import hashlib
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import prepare_media as m


class SparseStream:
    """Synthetic full-length sector stream without allocating or writing a BIN."""
    def __init__(self, length, rows):
        self.length, self.rows, self.pos = length, rows, 0
        self.default = b'\xa5' * m.RAW

    def seek(self, offset):
        self.pos = offset

    def read(self, size):
        if self.pos >= self.length:
            return b''
        size = min(size, self.length - self.pos)
        out = bytearray()
        while size:
            lba, off = divmod(self.pos, m.RAW)
            amount = min(size, m.RAW - off)
            out.extend(self.rows.get(lba, self.default)[off:off + amount])
            self.pos += amount
            size -= amount
        return bytes(out)


class MediaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p, cls.ref = m.encoders(m.HERE / 'pinned/patch_disc.py', m.HERE / 'pinned/test_patch_disc.py')
        cls.original, cls.patches = {}, {}
        for lba in sorted(m.LBAS):
            old = cls.ref.reference_sector(lba, bytes((i * 47 + 13) % 256 for i in range(2048)))
            new = bytearray(old)
            low, high = m.payload_bounds(lba)
            new[low] ^= 1
            new[high - 1] ^= 2
            cls.original[lba] = old
            cls.patches[lba] = cls.p.regenerated(new)
        cls.length = (max(m.LBAS) + 2) * m.RAW
        source = SparseStream(cls.length, cls.original)
        h = hashlib.sha256()
        while chunk := source.read(1024 * 1024):
            h.update(chunk)
        cls.source_hash = h.hexdigest()

    def check(self, rows=None, length=None, expected_hash=None):
        return m.full_stream_check(
            SparseStream(self.length, self.original),
            SparseStream(self.length if length is None else length, self.patches if rows is None else rows),
            self.patches, self.p, self.ref, expected_size=self.length,
            expected_original_hash=self.source_hash if expected_hash is None else expected_hash)

    def test_01_default_has_no_generation(self):
        args = m.parser().parse_args(['--exe', 'e', '--bin', 'b', '--cue', 'c', '--phase65-root', 'p'])
        self.assertFalse(args.generate)
        self.assertIsNone(args.output)

    def test_02_exact_payload_bounds(self):
        self.assertEqual(m.payload_bounds(230257), (1456, 2072))
        self.assertEqual(m.payload_bounds(230258), (24, 1060))
        with self.assertRaises(ValueError):
            m.payload_bounds(230259)

    def test_03_both_independent_encoders_match(self):
        for lba, sector in self.original.items():
            self.assertEqual(self.p.regenerated(sector), sector)
            self.assertEqual(self.ref.reference_sector(lba, sector[24:2072], sector[18]), sector)

    def test_04_admitted_first_last_payload_bytes(self):
        for lba in m.LBAS:
            row = m.validate_changed_sector(self.original[lba], self.patches[lba], lba, self.p, self.ref)
            self.assertEqual(row['changed_bytes']['payload'], 2)

    def test_05_exterior_payload_mutation_rejected(self):
        for lba, outside in ((230257, 1455), (230258, 1060)):
            new = bytearray(self.patches[lba]); new[outside] ^= 1
            with self.assertRaisesRegex(ValueError, 'outside function'):
                m.validate_changed_sector(self.original[lba], self.p.regenerated(new), lba, self.p, self.ref)

    def test_06_header_mutation_rejected(self):
        lba = 230257
        for offset in (0, 12, 15, 16, 18, 22, 23):
            new = bytearray(self.patches[lba]); new[offset] ^= 1
            with self.assertRaisesRegex(ValueError, 'header'):
                m.validate_changed_sector(self.original[lba], bytes(new), lba, self.p, self.ref)

    def test_07_each_checksum_byte_corruption_rejected(self):
        lba = 230257
        for offset in range(2072, 2352):
            new = bytearray(self.patches[lba]); new[offset] ^= 1
            with self.assertRaises(ValueError):
                m.validate_changed_sector(self.original[lba], bytes(new), lba, self.p, self.ref)

    def test_08_full_stream_exact_positive(self):
        report = self.check()
        self.assertTrue(report['all_undeclared_bytes_identical'])
        self.assertEqual([r['lba'] for r in report['changed_sectors']], sorted(m.LBAS))

    def test_09_full_stream_undeclared_change_rejected(self):
        rows = dict(self.patches, **{})
        rows[12] = b'\xa4' * m.RAW
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            self.check(rows=rows)

    def test_10_full_stream_truncation_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Short BIN'):
            self.check(length=self.length - 1)

    def test_11_full_stream_appended_data_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Trailing BIN'):
            self.check(length=self.length + 1)

    def test_12_full_stream_missing_patch_rejected(self):
        rows = dict(self.patches)
        rows[230257] = self.original[230257]
        with self.assertRaisesRegex(ValueError, 'Undeclared'):
            self.check(rows=rows)

    def test_13_full_stream_wrong_source_hash_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Original BIN changed'):
            self.check(expected_hash='0' * 64)

    def test_14_existing_output_rejected_without_changes(self):
        with self.assertRaisesRegex(ValueError, 'already exist'):
            m.fresh_output(m.HERE, [])

    def test_15_missing_parent_rejected_without_creation(self):
        root = m.HERE / 'missing-parent-for-readonly-test'
        self.assertFalse(os.path.lexists(root))
        with self.assertRaisesRegex(ValueError, 'parent'):
            m.fresh_output(root / 'unused', [])
        self.assertFalse(os.path.lexists(root))

    def test_16_changed_input_identity_rejected(self):
        with patch.object(m, 'identity', return_value={'sha256': 'changed'}):
            with self.assertRaisesRegex(ValueError, 'Protected source changed'):
                m.unchanged({'source': Path('unused')}, {'source': {'sha256': 'original'}})

    def test_17_wrong_exe_identity_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Original EXE identity'):
            m.bounded_exe(bytes(m.EXE_BYTES), bytes(1652))

    def test_18_wrong_encoder_pin_rejected(self):
        with patch.object(m, 'digest', return_value='0' * 64):
            with self.assertRaisesRegex(ValueError, 'Sector source identity'):
                m.encoders('unused', 'unused')

    def test_19_noop_and_short_sector_rejected(self):
        lba = 230257
        for new in (self.original[lba], self.patches[lba][:-1]):
            with self.assertRaises(ValueError):
                m.validate_changed_sector(self.original[lba], new, lba, self.p, self.ref)

    def test_20_incomplete_patchset_rejected(self):
        with self.assertRaisesRegex(ValueError, 'two-sector'):
            m.full_stream_check(io.BytesIO(), io.BytesIO(), {230257: self.patches[230257]}, self.p, self.ref)

    def test_21_generate_without_output_rejected_before_inputs(self):
        args = ['--exe', 'e', '--bin', 'b', '--cue', 'c', '--phase65-root', 'p', '--generate']
        with contextlib.redirect_stderr(io.StringIO()), patch.object(m, 'plan') as plan:
            with self.assertRaises(SystemExit) as error:
                m.main(args)
            self.assertEqual(error.exception.code, 2)
            plan.assert_not_called()

    def test_22_output_without_generate_rejected_before_inputs(self):
        args = ['--exe', 'e', '--bin', 'b', '--cue', 'c', '--phase65-root', 'p', '--output', 'unused']
        with contextlib.redirect_stderr(io.StringIO()), patch.object(m, 'plan') as plan:
            with self.assertRaises(SystemExit) as error:
                m.main(args)
            self.assertEqual(error.exception.code, 2)
            plan.assert_not_called()

    def test_23_readonly_main_never_calls_writer(self):
        args = ['--exe', 'e', '--bin', 'b', '--cue', 'c', '--phase65-root', 'p']
        with patch.object(m, 'plan', return_value={'report': {'media_generated': False}}), \
             patch.object(m, 'generate_copy') as generate, \
             patch.object(m, 'write_exclusive') as write, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(args), 0)
            generate.assert_not_called()
            write.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
