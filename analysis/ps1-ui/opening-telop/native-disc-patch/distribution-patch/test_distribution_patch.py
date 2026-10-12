"""Synthetic-only safety tests for the pinned byte patch format and applier."""
import contextlib
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import apply_patch as a
import make_patch as m

HOME = Path(__file__).resolve().parent


def encode(doc):
    return (json.dumps(doc, indent=2, sort_keys=True) + '\n').encode()


class ProductionScope(unittest.TestCase):
    def test_only_reviewed_payload_and_edc_ecc_positions_allowed(self):
        accepted = [230477 * a.RAW + 24 + 0x7ac, 230478 * a.RAW + 24,
                    232099 * a.RAW + 24 + 630,
                    230477 * a.RAW + 2072, 232099 * a.RAW + 2351]
        for offset in accepted:
            self.assertTrue(a.allowed_raw_offset(offset), offset)
        refused = [0, 230477 * a.RAW + 23, 230477 * a.RAW + 24,
                   230478 * a.RAW + 24 + 332, 232099 * a.RAW + 24 + 631,
                   232100 * a.RAW + 2072, 232755 * a.RAW + 2072]
        for offset in refused:
            self.assertFalse(a.allowed_raw_offset(offset), offset)


class PatchFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='synthetic-', dir=HOME)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.original = bytes((i * 19 + 5) % 256 for i in range(4 * a.RAW))
        target = bytearray(self.original)
        self.ranges = ((a.RAW + 24, 3), (a.RAW + 40, 2), (2 * a.RAW + 2073, 2))
        for start, size in self.ranges:
            for offset in range(start, start + size):
                target[offset] ^= 0x55
        self.target = bytes(target)
        self.cue = b'FILE "srw3.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
        cue_spec = dict(a.CUE_SPEC, sha256=a.sha(self.cue), track1_frames=3, audio_index00=3, audio_index01=3)
        self.doc = {'schema': a.SCHEMA, 'source': {'sha256': a.sha(self.original), 'size': len(self.original)},
                    'target': {'sha256': a.sha(self.target), 'size': len(self.target)}, 'cue': cue_spec,
                    'spans': [{'offset': start, 'new_hex': self.target[start:start + size].hex()} for start, size in self.ranges]}
        self.blob = encode(self.doc)
        self.source = self.root / 'original.bin'; self.source.write_bytes(self.original)
        self.target_path = self.root / 'accepted.bin'; self.target_path.write_bytes(self.target)
        self.cue_path = self.root / 'original.cue'; self.cue_path.write_bytes(self.cue)
        self.patch_path = self.root / 'patch.json'; self.patch_path.write_bytes(self.blob)
        self.out = self.root / 'fresh-copy'
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        changes = {'SOURCE_HASH': a.sha(self.original), 'TARGET_HASH': a.sha(self.target),
                   'PATCH_HASH': a.sha(self.blob), 'IMAGE_SIZE': len(self.original), 'CUE_SPEC': cue_spec,
                   'CHANGED_LBAS': frozenset((1, 2)), 'SPAN_COUNT': 3, 'NEW_BYTE_COUNT': 7,
                   'allowed_raw_offset': lambda x: any(lo <= x < lo + size for lo, size in self.ranges)}
        for name, value in changes.items():
            self.stack.enter_context(patch.object(a, name, value))

    def apply(self):
        return a.apply(self.source, self.cue_path, self.patch_path, self.out)

    def test_generate_apply_bit_exact_and_preserve_original_cue(self):
        rebuilt = m.build(self.source, self.target_path)
        self.assertEqual(rebuilt, self.blob)
        report = self.apply()
        self.assertTrue(report['complete'])
        self.assertEqual((self.out / 'srw3.bin').read_bytes(), self.target)
        self.assertEqual((self.out / 'srw3.cue').read_bytes(), self.cue)
        self.assertEqual(self.source.read_bytes(), self.original)
        self.assertEqual(json.loads((self.out / 'application-receipt.json').read_text()), report)
        self.assertEqual((self.out / 'srw3.bin').read_bytes()[3 * a.RAW:], self.original[3 * a.RAW:])

    def test_reverse_source_and_target_rejected(self):
        with self.assertRaises(a.Rejected):
            m.build(self.target_path, self.source)
        with self.assertRaises(a.Rejected):
            a.apply(self.target_path, self.cue_path, self.patch_path, self.out)
        self.assertFalse(self.out.exists())
        reverse = copy.deepcopy(self.doc)
        reverse['source'], reverse['target'] = reverse['target'], reverse['source']
        with self.assertRaises(a.Rejected):
            a.validate_patch_blob(encode(reverse))

    def test_bad_original_hash_and_size_rejected_before_output(self):
        for broken in (b'x' + self.original[1:], self.original[:-1], self.original + b'x'):
            self.source.write_bytes(broken)
            with self.assertRaises(a.Rejected):
                self.apply()
            self.assertFalse(self.out.exists())

    def test_bad_target_generator_hash_and_size_rejected(self):
        for broken in (b'x' + self.target[1:], self.target[:-1], self.target + b'x'):
            self.target_path.write_bytes(broken)
            with self.assertRaises(a.Rejected):
                m.build(self.source, self.target_path)

    def test_bad_cue_rejected(self):
        self.cue_path.write_bytes(self.cue.replace(b'00:00:00', b'00:00:01'))
        with self.assertRaises(a.Rejected):
            self.apply()
        self.assertFalse(self.out.exists())

    def test_existing_output_file_directory_aliases_refused(self):
        for out in (self.source, self.root, self.target_path):
            with self.assertRaises(a.Rejected):
                a.apply(self.source, self.cue_path, self.patch_path, out)
        hard = self.root / 'hard'; hard.hardlink_to(self.source)
        with self.assertRaises(a.Rejected):
            a.apply(self.source, self.cue_path, self.patch_path, hard)
        symlink = self.root / 'sym'; symlink.symlink_to(self.source)
        with self.assertRaises(a.Rejected):
            a.apply(self.source, self.cue_path, self.patch_path, symlink)
        with self.assertRaises(a.Rejected):
            a.apply(symlink, self.cue_path, self.patch_path, self.out)
        folder = self.root / 'folder'; folder.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(a.Rejected):
            a.apply(self.source, self.cue_path, self.patch_path, folder / 'new')
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_existing_generated_output_never_overwritten(self):
        self.apply()
        before = (self.out / 'srw3.bin').read_bytes()
        with self.assertRaises(a.Rejected):
            self.apply()
        self.assertEqual((self.out / 'srw3.bin').read_bytes(), before)

    def test_malformed_spans_rejected(self):
        variants = []
        for key, value in (('offset', -1), ('offset', len(self.original)), ('offset', True), ('offset', 12.0),
                           ('offset', 0), ('new_hex', ''), ('new_hex', '0'), ('new_hex', 'zz'), ('new_hex', 'AF')):
            doc = copy.deepcopy(self.doc); doc['spans'][0][key] = value; variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'].reverse(); variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'][1]['offset'] = doc['spans'][0]['offset']; variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'][1]['offset'] = doc['spans'][0]['offset'] + 1; variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'][0]['old_hex'] = '00'; variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'].pop(); variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'][0]['new_hex'] += '00'; variants.append(doc)
        doc = copy.deepcopy(self.doc); doc['spans'][0]['new_hex'] = '00' * len(self.original); variants.append(doc)
        for doc in variants:
            with self.subTest(doc=doc):
                with self.assertRaises(a.Rejected):
                    a.validate_document(doc)

    def test_wrong_schema_geometry_or_hash_contract_rejected(self):
        for mutate in ('schema', 'sourcehash', 'targethash', 'sourcesize', 'targetsize', 'cueindex', 'extra', 'boolean'):
            doc = copy.deepcopy(self.doc)
            if mutate == 'schema': doc['schema'] = 'other'
            if mutate == 'sourcehash': doc['source']['sha256'] = '0' * 64
            if mutate == 'targethash': doc['target']['sha256'] = '0' * 64
            if mutate == 'sourcesize': doc['source']['size'] -= 1
            if mutate == 'targetsize': doc['target']['size'] += 1
            if mutate == 'cueindex': doc['cue']['audio_index01'] += 1
            if mutate == 'extra': doc['old_image'] = 'unwanted'
            if mutate == 'boolean': doc['cue']['audio_index01'] = True
            with self.subTest(mutate=mutate):
                with self.assertRaises(a.Rejected):
                    a.validate_document(doc)

    def test_corrupt_json_encoding_duplicates_nonfinite_and_pin(self):
        corrupt = copy.deepcopy(self.doc); corrupt['spans'][0]['new_hex'] = '01' + corrupt['spans'][0]['new_hex'][2:]
        for blob in (b'\xff', b'{', b'', b' ' * (a.MAX_PATCH_SIZE + 1),
                     self.blob.replace(b'"schema":', b'"schema":"duplicate", "schema":'),
                     self.blob.replace(b'"offset": 2376', b'"offset": NaN'), encode(corrupt), self.blob + b' '):
            with self.subTest(length=len(blob)):
                with self.assertRaises(a.Rejected):
                    a.validate_patch_blob(blob)
        self.patch_path.write_bytes(encode(corrupt))
        with self.assertRaises(a.Rejected):
            self.apply()
        self.assertFalse(self.out.exists())

    def test_target_hash_failures_never_emit_success_receipt(self):
        corrupt = copy.deepcopy(self.doc)
        original_value = int(corrupt['spans'][0]['new_hex'][:2], 16)
        corrupt['spans'][0]['new_hex'] = f'{original_value ^ 1:02x}' + corrupt['spans'][0]['new_hex'][2:]
        blob = encode(corrupt); self.patch_path.write_bytes(blob)
        with patch.object(a, 'PATCH_HASH', a.sha(blob)):
            with self.assertRaisesRegex(a.Rejected, 'target hash mismatch'):
                self.apply()
        self.assertFalse((self.out / 'application-receipt.json').exists())
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_noop_bytes_in_span_rejected(self):
        doc = copy.deepcopy(self.doc); off = doc['spans'][0]['offset']
        doc['spans'][0]['new_hex'] = self.original[off:off + 1].hex() + doc['spans'][0]['new_hex'][2:]
        blob = encode(doc); self.patch_path.write_bytes(blob)
        with patch.object(a, 'PATCH_HASH', a.sha(blob)):
            with self.assertRaisesRegex(a.Rejected, 'unchanged bytes'):
                self.apply()
        self.assertFalse((self.out / 'application-receipt.json').exists())
        self.assertEqual(self.source.read_bytes(), self.original)


if __name__ == '__main__':
    unittest.main(verbosity=2)
