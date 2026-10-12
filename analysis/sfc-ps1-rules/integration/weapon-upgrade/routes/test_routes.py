# SPDX-License-Identifier: MIT
"""Source-free model tests; optionally verify original-input anchors read-only."""
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from inspect_routes import (Image, ANCHORS, inspect, stage, replace_stage, pay24, lui_addiu, signed16, validate_output_path, write_evidence, main)


class Models(unittest.TestCase):
    def test_signed_low_half_is_not_unsigned(self):
        self.assertEqual(lui_addiu(0x800b,0xe944),0x800ae944)
        self.assertNotEqual(lui_addiu(0x800b,0xe944),0x800be944)
        self.assertEqual(lui_addiu(0x8016,0xc640),0x8015c640)
        self.assertEqual(lui_addiu(0x8014,0xbd34),0x8013bd34)
        self.assertEqual(signed16(0x8000),-32768)
        self.assertEqual(signed16(0x7fff),32767)

    def test_every_slot_preserves_machine_and_neighbour(self):
        count=0
        for slot in range(18):
            for packed in range(256):
                row=bytearray(range(30));index=7+slot//2;row[index]=packed
                for new_stage in [0,3,10,11,15]:
                    changed=replace_stage(row,slot,new_stage)
                    self.assertEqual(stage(changed[index],slot),new_stage)
                    self.assertEqual(stage(changed[index],slot^1),stage(packed,slot^1))
                    self.assertEqual(changed[:7],row[:7])
                    self.assertEqual(changed[16:],row[16:])
                    for offset in range(30):
                        if offset != index:self.assertEqual(changed[offset],row[offset])
                    count+=1
        self.assertEqual(count,23040)

    def test_invalid_slots_or_stages_fail_closed(self):
        for slot in [-1,18]:
            with self.assertRaises(ValueError): stage(0,slot)
            with self.assertRaises(ValueError): replace_stage(bytes(30),slot,0)
        for level in [-1,16]:
            with self.assertRaises(ValueError):replace_stage(bytes(30),0,level)

    def test_currency_is_24bit_and_other_bytes_are_preserved(self):
        for money,cost in [(0,0),(10000,4000),(4000,4000),(3999,4000),(0xffffff,90000)]:
            state=bytearray(range(32));state[22:25]=money.to_bytes(3,'little')
            out=pay24(state,cost)
            self.assertEqual(int.from_bytes(out[22:25],'little'),(money-cost)&0xffffff)
            self.assertEqual(out[:22],state[:22]);self.assertEqual(out[25:],state[25:])
        # This is deliberately native wrap, not the target policy or a proposed fix.
        self.assertEqual(int.from_bytes(pay24(bytes(32),1)[22:25],'little'),0xffffff)

    def test_whole_row_zeroing_is_bad_negative_control(self):
        row=bytes(range(30));safe=replace_stage(row,1,0)
        self.assertEqual(safe[2:7],row[2:7])
        self.assertNotEqual(bytes(30)[2:7],row[2:7])

    def test_hash_gate_rejects_synthetic_exe(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'synthetic.bin';path.write_bytes(b'PS-X EXE'+bytes(2040))
            with self.assertRaisesRegex(ValueError,'input hash mismatch'):Image(path)

    def test_anchor_failure_is_not_python_assert(self):
        image=object.__new__(Image);image.u32=lambda address:0
        with self.assertRaisesRegex(ValueError,'anchor mismatch'): image.check(0x800a9b4c,ANCHORS[0x800a9b4c])


class OutputSafety(unittest.TestCase):
    def test_existing_and_same_input_refused_before_read(self):
        with tempfile.TemporaryDirectory() as folder:
            sentinel=Path(folder)/'sentinel.bin';sentinel.write_bytes(b'synthetic sentinel')
            for inputs in [(),(sentinel,)]:
                with self.assertRaises(FileExistsError):write_evidence(sentinel,{'value':1},inputs)
                self.assertEqual(sentinel.read_bytes(),b'synthetic sentinel')
            with mock.patch('sys.argv',['inspect_routes.py','--exe',str(sentinel),'--out',str(sentinel)]):
                with mock.patch('inspect_routes.Image',side_effect=AssertionError('input read must not happen')):
                    with self.assertRaises(FileExistsError):main()
            self.assertEqual(sentinel.read_bytes(),b'synthetic sentinel')

    def test_regular_and_dangling_symlinks_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);sentinel=root/'sentinel';sentinel.write_bytes(b'synthetic sentinel')
            link=root/'link';link.symlink_to(sentinel)
            missing=root/'absent';dangling=root/'dangling';dangling.symlink_to(missing)
            for output in [link,dangling]:
                with self.assertRaises(FileExistsError):write_evidence(output,{'value':1})
                self.assertTrue(output.is_symlink())
            self.assertEqual(sentinel.read_bytes(),b'synthetic sentinel')
            self.assertFalse(missing.exists())

    def test_exclusive_create_prevents_race_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'new.json'
            original=validate_output_path
            def race(path,inputs=()):
                path=original(path,inputs)
                path.write_bytes(b'race sentinel')
                return path
            with mock.patch('inspect_routes.validate_output_path',side_effect=race):
                with self.assertRaises(FileExistsError):write_evidence(output,{'value':1})
            self.assertEqual(output.read_bytes(),b'race sentinel')

    def test_new_output_created_and_input_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'source';source.write_bytes(b'synthetic sentinel')
            output=Path(folder)/'new.json'
            write_evidence(output,{'value':1},(source,))
            self.assertIn('"value": 1',output.read_text())
            self.assertEqual(source.read_bytes(),b'synthetic sentinel')


@unittest.skipUnless(os.environ.get('PS1_EXE'),'PS1_EXE not supplied: source-free tests only')
class OriginalInput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.image=Image(os.environ['PS1_EXE'])
    def test_exact_inspection(self):
        e=inspect(self.image)
        self.assertEqual(e['cost_rule']['stride_bytes'],22)
        self.assertEqual(e['cost_rule']['type1_selected_costs'],{'0':4000,'3':8000,'9':60000,'10':90000})
        self.assertEqual(e['branches']['0x800142ae'][0]['target'],'0x800142c7')
        self.assertEqual(e['branches']['0x80014348'][0]['target'],'0x8001434e')
        x=e['non_purchase_exit']
        self.assertEqual(x['commit_normal_return'],'0x6001')
        self.assertEqual(x['choices'][0]['target'],'0x800142ae')
        self.assertEqual(x['choices'][1]['target'],'0x800142ea')
        self.assertEqual(x['input_mask_0x40']['target'],'0x8001428c')
        self.assertEqual(x['cleanup_entry'],'0x800142f3')
        self.assertEqual(x['existing_return_opcode'],'0x800142ff')
    def test_all_selected_anchor_mutations_are_rejected(self):
        original=self.image.u32
        for address in ANCHORS:
            with self.subTest(address=hex(address)):
                self.image.u32=lambda a, bad=address:original(a) ^ (1 if a==bad else 0)
                try:
                    with self.assertRaisesRegex(ValueError,'anchor mismatch'):inspect(self.image)
                finally:self.image.u32=original
    def test_wrong_cost_stride_negative_control(self):
        p=self.image.u32(0x80033d7c)
        self.assertEqual(self.image.u16(p+22)*10,4000)
        self.assertEqual(self.image.u16(p+20)*10,90000)
        self.assertNotEqual(self.image.u16(p+22),self.image.u16(p+20))

if __name__=='__main__':unittest.main()
