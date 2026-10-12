"""Synthetic-only tests. No game images or payload bytes are embedded here."""
import contextlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import patch_disc as p


def polynomial_product(a, b):
    # Independent schoolbook polynomial multiplication then reduction.
    value = 0
    for k in range(8):
        if (b >> k) & 1:
            value ^= a << k
    for k in range(14, 7, -1):
        if (value >> k) & 1:
            value ^= 0x11d << (k - 8)
    return value


def long_division_pair(values):
    # Generator (x+1)(x+alpha) = x^2 + 3*x + 2.
    work = list(values) + [0, 0]
    for i in range(len(values)):
        feedback = work[i]
        work[i] ^= feedback
        work[i + 1] ^= polynomial_product(feedback, 3)
        work[i + 2] ^= polynomial_product(feedback, 2)
    return work[-2:]


def reference_crc(data):
    value = 0
    for byte in data:
        value ^= byte
        for _ in range(8):
            carry = value & 1
            value >>= 1
            if carry:
                value ^= 0xd8018001
    return struct.pack('<I', value)


def reference_sector(lba, payload, submode=8):
    s = bytearray(p.RAW)
    s[:12] = p.SYNC
    n = lba + 150
    for i, v in enumerate((n // 4500, n // 75 % 60, n % 75)):
        s[12 + i] = (v // 10 << 4) | (v % 10)
    s[15] = 2
    s[16:24] = bytes([0, 0, submode, 0]) * 2
    s[24:2072] = payload
    s[2072:2076] = reference_crc(s[16:2072])
    s[12:16] = b'\0' * 4
    # Direct Annex A word matrix, independent of production interleave function.
    for byte_lane in range(2):
        for col in range(43):
            values = [s[12 + 2 * (row * 43 + col) + byte_lane] for row in range(24)]
            first, second = long_division_pair(values)
            s[2076 + col * 2 + byte_lane] = first
            s[2162 + col * 2 + byte_lane] = second
        for diagonal in range(26):
            values = [s[12 + 2 * ((44 * row + 43 * diagonal) % 1118) + byte_lane] for row in range(43)]
            first, second = long_division_pair(values)
            s[2248 + diagonal * 2 + byte_lane] = first
            s[2300 + diagonal * 2 + byte_lane] = second
    s[12:15] = p.address(lba)
    s[15] = 2
    return bytes(s)


def number(n, width):
    return n.to_bytes(width, 'little') + n.to_bytes(width, 'big')


def dir_record(name, lba, size, flags=0):
    r = bytearray(33 + len(name) + (not len(name) % 2))
    r[0] = len(r)
    r[2:10] = number(lba, 4)
    r[10:18] = number(size, 4)
    r[25] = flags
    r[28:32] = number(1, 2)
    r[32] = len(name)
    r[33:33 + len(name)] = name
    return bytes(r)


def directory(rows):
    b = b''.join(rows)
    return b + b'\0' * (p.DATA - len(b))


class SectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = bytes((i * 47 + i // 13) % 256 for i in range(p.DATA))
        cls.sector = reference_sector(230042, cls.payload)

    def test_all_field_multiplications(self):
        for a in range(256):
            for b in (0, 1, 2, 3, 7, 29, 128, 255):
                self.assertEqual(p.gf_mul(a, b), polynomial_product(a, b))

    def test_edc_bitwise_reference(self):
        for blob in (b'', b'123456789', bytes(range(256)), self.payload):
            self.assertEqual(p.edc(blob), reference_crc(blob))

    def test_rs_equations_and_independent_long_division(self):
        for n in (24, 43):
            for seed in range(32):
                values = [(seed * 37 + i * 19) % 256 for i in range(n)]
                pair = list(p.rs_pair(values))
                self.assertEqual(pair, long_division_pair(values))
                total = weighted = 0
                for value in values + pair:
                    total ^= value
                    weighted = polynomial_product(weighted, 2) ^ value
                self.assertEqual((total, weighted), (0, 0))

    def test_reference_sector_and_nonzero_header(self):
        for lba in (0, 16, 230042, 232093):
            for mode in (8, 9, 0x89):
                s = reference_sector(lba, self.payload, mode)
                self.assertEqual(p.regenerated(s), s)
                self.assertEqual(p.validate_sector(s, lba), self.payload)

    def test_corruption_each_edc_p_q_byte_rejected(self):
        # Every one of 4 EDC + 172 P + 104 Q bytes, not only a sample.
        for offset in range(2072, 2352):
            with self.subTest(offset=offset):
                s = bytearray(self.sector); s[offset] ^= 1
                with self.assertRaises(p.Rejected):
                    p.validate_sector(s, 230042)

    def test_both_halves_of_subheader_and_other_header_fail_closed(self):
        for offset in range(24):
            with self.subTest(offset=offset):
                s = bytearray(self.sector); s[offset] ^= 1
                with self.assertRaises(p.Rejected):
                    p.validate_sector(s, 230042)
        for sub in (0x28, 0x00, 0x0c, 0x88):
            s = bytearray(self.sector); s[18] = s[22] = sub
            s = p.regenerated(s)
            with self.assertRaises(p.Rejected):
                p.validate_sector(s, 230042)
        with self.assertRaises(p.Rejected):
            p.validate_sector(self.sector[:-1], 230042)

    def test_payload_corruption_and_repair(self):
        for offset in (24, 42, 2071):
            s = bytearray(self.sector); s[offset] ^= 0x80
            with self.assertRaises(p.Rejected):
                p.validate_sector(s, 230042)
            fixed = p.regenerated(s)
            self.assertEqual(fixed[:24], self.sector[:24])
            p.validate_sector(fixed, 230042)

    def test_mode2_header_not_protected_by_ecc_but_address_is_gated(self):
        s = bytearray(self.sector); s[12] ^= 1
        self.assertEqual(p.regenerated(s)[2072:], self.sector[2072:])
        with self.assertRaises(p.Rejected):
            p.validate_sector(s, 230042)


class DirectoryTests(unittest.TestCase):
    def test_good_record(self):
        self.assertEqual(p.record(dir_record(b'FILE.BIN;1', 24, 4101))['size'], 4101)

    def test_bad_record_modes(self):
        for field, value in ((1, 1), (25, 0x80), (25, 4), (26, 1), (27, 1), (32, 250), (6, 1), (14, 1), (30, 2)):
            b = bytearray(dir_record(b'FILE.BIN;1', 24, 4101)); b[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(p.Rejected):
                    p.record(b)

    def test_sector_crossing_and_nonzero_tail(self):
        b = bytearray(p.DATA); b[2000] = 60
        with self.assertRaises(p.Rejected):
            p.directory_records(b)
        r = dir_record(b'FILE.BIN;1', 24, 4101)
        b = r * (p.DATA // len(r)) + r
        with self.assertRaises(p.Rejected):
            p.directory_records(b)


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='synthetic-test-', dir=p.HOME)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.exe = bytes((i * 11 + 7) % 256 for i in range(4101))
        self.sce = bytes((i * 37 + 9) % 256 for i in range(2055))
        self.targets = {'SLPS_025.30': (24, len(self.exe), p.sha(self.exe)),
                        'THIRD/3_SCE.BIN': (30, len(self.sce), p.sha(self.sce))}
        self.image = bytearray(b''.join(reference_sector(i, bytes([i]) * p.DATA) for i in range(36)))
        self.image += bytes((i * 13 + 17) % 256 for i in range(4 * p.RAW))  # Audio-like tail.
        pvd = bytearray(p.DATA); pvd[:7] = b'\1CD001\1'
        pvd[8:40] = b'PLAYSTATION'.ljust(32); pvd[40:72] = b'SLPS_02530'.ljust(32)
        pvd[80:88] = number(40, 4); pvd[128:132] = number(p.DATA, 2)
        root_rec = dir_record(b'\0', 22, p.DATA, 2); pvd[156:156 + len(root_rec)] = root_rec
        self.set_sector(16, pvd)
        term = bytearray(p.DATA); term[:7] = b'\xffCD001\1'; self.set_sector(17, term)
        self.root_rows = [root_rec, dir_record(b'\1', 22, p.DATA, 2),
                          dir_record(b'SLPS_025.30;1', 24, len(self.exe)), dir_record(b'THIRD', 28, p.DATA, 2)]
        self.set_sector(22, directory(self.root_rows))
        self.set_sector(28, directory([dir_record(b'\0', 28, p.DATA, 2), dir_record(b'\1', 22, p.DATA, 2),
                                      dir_record(b'3_SCE.BIN;1', 30, len(self.sce))]))
        for lba, data in ((24, self.exe), (30, self.sce)):
            for off in range(0, len(data), p.DATA):
                self.set_sector(lba + off // p.DATA, data[off:off + p.DATA].ljust(p.DATA, b'\x5a'))
        self.cue = b'synthetic-only cue fixture\n'
        self.source = self.root / 'original.bin'; self.source.write_bytes(self.image)
        self.extracted = {}
        for name, data in zip(self.targets, (self.exe, self.sce)):
            path = self.root / name.replace('/', '_'); path.write_bytes(data); self.extracted[name] = path
        a, b = bytearray(self.exe), bytearray(self.sce)
        a[7] ^= 1; a[2050] ^= 2; a[-1] ^= 4; b[-1] ^= 8
        self.approved = {
            'SLPS_025.30': {'sha256': p.sha(a), 'allowed_spans': ((7, 8), (2050, 2051), (4100, 4101)), 'changed_bytes': 3},
            'THIRD/3_SCE.BIN': {'sha256': p.sha(b), 'allowed_spans': ((2054, 2055),), 'changed_bytes': 1},
        }
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        for name, value in {'CANDIDATE_APPLY_APPROVED': True, 'APPROVED_REPLACEMENTS': self.approved, 'TARGETS': self.targets, 'IMAGE_SIZE': len(self.image), 'IMAGE_HASH': p.sha(self.image),
                            'CUE_HASH': p.sha(self.cue), 'TRACK1_END': 36, 'AUDIO_START': 38}.items():
            self.stack.enter_context(patch.object(p, name, value))

    def set_sector(self, lba, data):
        self.image[lba * p.RAW:(lba + 1) * p.RAW] = reference_sector(lba, data)

    def inspect(self):
        with self.source.open('rb') as f:
            return p.inspect_source(f, self.cue, self.extracted)

    def make_plan(self):
        originals, manifest = self.inspect()
        a, b = bytearray(self.exe), bytearray(self.sce)
        a[7] ^= 1; a[2050] ^= 2; a[-1] ^= 4; b[-1] ^= 8
        replacements = dict(zip(self.targets, (bytes(a), bytes(b))))
        with self.source.open('rb') as f:
            patches, detail = p.plan_patch(f, originals, replacements)
        return patches, dict(manifest, **detail)

    def test_end_to_end_fixture_preserves_undeclared_sectors_and_audio(self):
        patches, manifest = self.make_plan()
        self.assertEqual(set(patches), {24, 25, 26, 31})
        self.assertEqual(manifest['changed_sector_count'], 4)
        with self.source.open('rb') as f:
            result = p.apply_fresh(f, self.cue, patches, self.root / 'new-output', manifest)
        self.assertTrue(result['complete'])
        self.assertEqual(self.source.read_bytes(), self.image)
        output = (self.root / 'new-output/srw3.bin').read_bytes()
        self.assertEqual(output[36 * p.RAW:], self.image[36 * p.RAW:])
        self.assertEqual((self.root / 'new-output/srw3.cue').read_bytes(), self.cue)
        self.assertEqual(json.loads((self.root / 'new-output/patch-manifest.json').read_text()), result)
        # Partial final-sector bytes outside the file remain exactly the old bytes.
        for lba, size in ((26, 5), (31, 7)):
            a = lba * p.RAW
            self.assertEqual(output[a + 24 + size:a + 2072], self.image[a + 24 + size:a + 2072])
        with self.source.open('rb') as f:
            with self.assertRaises(p.Rejected):
                p.apply_fresh(f, self.cue, patches, self.root / 'new-output', manifest)

    def test_apply_helper_does_not_trust_injected_patch_map(self):
        patches, manifest = self.make_plan()
        unlisted = dict(patches)
        unlisted[23] = reference_sector(23, b'x' * p.DATA)
        missing = dict(patches); missing.pop(24)
        padding = dict(patches)
        broken = bytearray(padding[26]); broken[24 + 5] ^= 1
        padding[26] = p.regenerated(broken)
        for bad in (unlisted, missing, padding):
            with self.source.open('rb') as f:
                with self.assertRaises(p.Rejected):
                    p.apply_fresh(f, self.cue, bad, self.root / 'must-not-exist', manifest)
            self.assertFalse((self.root / 'must-not-exist').exists())

    def test_rejected_candidate_cannot_create_disc(self):
        patches, manifest = self.make_plan()
        with patch.object(p, 'CANDIDATE_APPLY_APPROVED', False):
            with self.source.open('rb') as f:
                with self.assertRaisesRegex(p.Rejected, 'not approved'):
                    p.apply_fresh(f, self.cue, patches, self.root / 'must-not-exist', manifest)
        self.assertFalse((self.root / 'must-not-exist').exists())

    def test_wrong_original_hash_length_cue_and_extracted_refused(self):
        for mutate in ('hash', 'length', 'cue', 'extracted'):
            with self.subTest(mutate=mutate):
                self.source.write_bytes(self.image)
                self.extracted['SLPS_025.30'].write_bytes(self.exe)
                cue = self.cue
                if mutate == 'hash':
                    data = bytearray(self.image); data[-1] ^= 1; self.source.write_bytes(data)
                elif mutate == 'length':
                    self.source.write_bytes(self.image[:-1])
                elif mutate == 'cue':
                    cue += b'x'
                else:
                    self.extracted['SLPS_025.30'].write_bytes(b'x' * len(self.exe))
                with self.source.open('rb') as f:
                    with self.assertRaises(p.Rejected):
                        p.inspect_source(f, cue, self.extracted)

    def test_wrong_replacement_lengths_and_noop_and_missing_refused(self):
        originals, _ = self.inspect()
        for replacements in ({}, originals, dict(originals, **{'SLPS_025.30': self.exe + b'x'}),
                             dict(originals, **{'SLPS_025.30': self.exe[:-1]})):
            with self.source.open('rb') as f:
                with self.assertRaises(p.Rejected):
                    p.plan_patch(f, originals, replacements)

    def test_same_length_wrong_candidate_and_unapproved_span_refused(self):
        originals, _ = self.inspect()
        a, b = bytearray(self.exe), bytearray(self.sce)
        a[7] ^= 1; a[2050] ^= 2; a[-1] ^= 4; b[-1] ^= 8
        replacements = dict(zip(self.targets, (bytes(a), bytes(b))))
        for offset in (7, 8):
            broken = bytearray(a); broken[offset] ^= 2
            bad = dict(replacements, **{'SLPS_025.30': bytes(broken)})
            with self.source.open('rb') as f:
                with self.assertRaisesRegex(p.Rejected, 'pinned native candidate'):
                    p.plan_patch(f, originals, bad)
        # Even an inadvertently approved new hash may not broaden the allowed spans.
        a[7] ^= 1; a[8] ^= 1
        bad = dict(replacements, **{'SLPS_025.30': bytes(a)})
        restricted = dict(self.approved)
        restricted['SLPS_025.30'] = dict(self.approved['SLPS_025.30'], sha256=p.sha(a))
        with patch.object(p, 'APPROVED_REPLACEMENTS', restricted):
            with self.source.open('rb') as f:
                with self.assertRaisesRegex(p.Rejected, 'outside approved native spans'):
                    p.plan_patch(f, originals, bad)

    def test_dir_duplicates_extent_alias_multiple_extent_wrong_lba(self):
        for kind in ('duplicate', 'alias', 'multi', 'wrong-lba'):
            with self.subTest(kind=kind):
                rows = self.root_rows.copy()
                if kind == 'duplicate':
                    rows.append(rows[2])
                elif kind == 'alias':
                    rows.append(dir_record(b'ALIAS.BIN;1', 25, 100))
                elif kind == 'multi':
                    rows[2] = dir_record(b'SLPS_025.30;1', 24, len(self.exe), 0x80)
                else:
                    rows[2] = dir_record(b'SLPS_025.30;1', 25, len(self.exe))
                self.set_sector(22, directory(rows))
                with self.assertRaises(p.Rejected):
                    p.iso_entries(io.BytesIO(self.image), set())

    def test_copy_verifier_rejects_unlisted_sector_and_header_and_extra_byte(self):
        patches, _ = self.make_plan()
        output = bytearray(self.image)
        for lba, sector in patches.items():
            output[lba * p.RAW:(lba + 1) * p.RAW] = sector
        for offset in (0, 24 * p.RAW, 39 * p.RAW, 24 * p.RAW + 120):
            broken = bytearray(output); broken[offset] ^= 1
            with self.subTest(offset=offset):
                with self.assertRaises(p.Rejected):
                    p.verify_streams(io.BytesIO(self.image), io.BytesIO(broken), patches)
        for broken in (output[:-1], output + b'x'):
            with self.assertRaises(p.Rejected):
                p.verify_streams(io.BytesIO(self.image), io.BytesIO(broken), patches)

    def test_output_input_and_symlink_alias_refused(self):
        for path in (self.source, p.HOME, self.root / '..', '/tmp/should-not-exist-srw3'):
            with self.assertRaises(p.Rejected):
                p.fresh_path(path)
        link = self.root / 'link'; link.symlink_to(self.source)
        with self.assertRaises(p.Rejected):
            p.fresh_path(link)
        with self.assertRaises(p.Rejected):
            p.read_regular(link)
        directory_link = self.root / 'linked-dir'; directory_link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(p.Rejected):
            p.fresh_path(directory_link / 'new-output')
        hardlink = self.root / 'hardlink'; hardlink.hardlink_to(self.source)
        with self.assertRaises(p.Rejected):
            p.fresh_path(hardlink)


if __name__ == '__main__':
    unittest.main(verbosity=2)
