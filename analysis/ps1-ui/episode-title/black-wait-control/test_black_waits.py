# SPDX-License-Identifier: MIT
import copy
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
from inspect_black_waits import inspect, need, u32

ROOT=Path(__file__).resolve().parents[3]
ORIGINAL_READ=Path.read_bytes

class BlackWaitTests(unittest.TestCase):
    def test_need_is_active(self):
        with self.assertRaises(ValueError):
            need(False,'expected')

    def test_u32_is_little_endian_and_bounded(self):
        self.assertEqual(u32(bytes([1,2,3,4]),0),0x04030201)
        for offset in (-1,1):
            with self.assertRaises(ValueError):
                u32(bytes(4),offset)

    def test_recorded_evidence_reproduces(self):
        expected=json.loads((Path(__file__).parent/'evidence.json').read_text())
        self.assertEqual(inspect(ROOT),expected)

    def test_observed_consumer_mutation_rejected(self):
        target=(ROOT/'episode-title/japanese-title-audio/private/av-01/loaded-exe.payload').resolve()
        def mutated(path):
            b=ORIGINAL_READ(path)
            if path.resolve()==target:
                b=bytearray(b); b[0x800862b4-0x80010000]^=1; return bytes(b)
            return b
        with patch.object(Path,'read_bytes',mutated):
            with self.assertRaisesRegex(ValueError,'Observed consumer differs'):
                inspect(ROOT)

    def test_changed_original_revision_rejected(self):
        target=(ROOT/'private/inputs/ps1-extracted/boot.exe').resolve()
        def mutated(path):
            b=ORIGINAL_READ(path)
            if path.resolve()==target:
                b=bytearray(b); b[0x800]^=1; return bytes(b)
            return b
        with patch.object(Path,'read_bytes',mutated):
            with self.assertRaisesRegex(ValueError,'Unestablished original EXE'):
                inspect(ROOT)

    def test_input_change_during_inspection_rejected(self):
        target=(ROOT/'episode-title/japanese-title-audio/private/av-01/events.jsonl').resolve()
        reads=0
        def mutated(path):
            nonlocal reads
            b=ORIGINAL_READ(path)
            if path.resolve()==target:
                reads+=1
                if reads>1:return b+b'\n'
            return b
        with patch.object(Path,'read_bytes',mutated):
            with self.assertRaisesRegex(ValueError,'Input changed during read'):
                inspect(ROOT)

if __name__=='__main__':unittest.main()
