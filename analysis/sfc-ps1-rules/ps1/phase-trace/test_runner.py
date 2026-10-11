# SPDX-License-Identifier: MIT
import os
from pathlib import Path
import tempfile
import unittest
from run_phase import fresh_output, sha256, validate_actions

class GuardTests(unittest.TestCase):
    def test_aliases_and_fresh(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            source = d / 'dummy.bin'
            source.write_bytes(b'dummy original')
            expected = sha256(source)
            symlink = d / 'symlink'
            symlink.symlink_to(source)
            hardlink = d / 'hardlink'
            os.link(source, hardlink)
            existing = d / 'existing'
            existing.mkdir()
            dangling = d / 'dangling'
            dangling.symlink_to(d / 'absent')
            for output in [source, symlink, hardlink, d, existing, dangling]:
                with self.subTest(output=output.name):
                    with self.assertRaises(ValueError):
                        fresh_output(output, [source])
                    self.assertEqual(sha256(source), expected)
            out = d / 'new-private'
            self.assertEqual(fresh_output(out, [source]), out)
            self.assertTrue(out.is_dir())
            self.assertEqual(sha256(source), expected)
    def test_actions(self):
        self.assertEqual(validate_actions([], 30), [])
        for a in [[{'frame': 0, 'button': 'START', 'down': True}],
                  [{'frame': 10, 'button': 'LUA_CODE', 'down': True}],
                  [{'frame': 10, 'button': 'START', 'down': 'true'}]]:
            with self.assertRaises(ValueError):
                validate_actions(a, 30)

class EvidenceTests(unittest.TestCase):
    def test_evidence_and_negatives(self):
        import copy
        import json
        from validate_evidence import validate, read_evidence
        root = Path(__file__).parent
        data, _ = read_evidence(root / 'evidence.json')
        observer = sha256(root / 'observe_phase.lua')
        self.assertTrue(validate(data, observer)['checks_passed'])
        wrong_snapshot = copy.deepcopy(data)
        wrong_snapshot['runs'][1]['run']['input_hashes'][3] = '0' * 64
        wrong_dma = copy.deepcopy(data)
        for g in wrong_dma['runs'][0]['writer_groups']:
            if g['region'] == 'main_pool' and g['cause'] == 'DMA channel 3 write':
                g['max_address'] = 0x194c1b
        for bad in [wrong_snapshot, wrong_dma]:
            with self.assertRaises(ValueError):
                validate(bad, observer)
        with self.assertRaises(ValueError):
            validate(data, '0' * 64)
    def test_atomic_json_input_aliases(self):
        from safe_output import write_json
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            source = d / 'input.json'
            source.write_text('{"original":true}\n')
            before = sha256(source)
            symlink = d / 'linked.json'
            symlink.symlink_to(source)
            hard = d / 'hard.json'
            os.link(source, hard)
            for output in [source, symlink, hard]:
                with self.assertRaises(ValueError):
                    write_json(output, {}, [source])
                self.assertEqual(sha256(source), before)
            write_json(d / 'new.json', {'ok': True}, [source])
            self.assertEqual(sha256(source), before)

if __name__ == '__main__':
    unittest.main()
