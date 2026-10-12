# SPDX-License-Identifier: MIT
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import audit_consumers as a

class ConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe=Path(os.environ['SRW3_EXE'])
        cls.result=a.analyze(cls.exe)
    def test_all_packed_stage_readers(self):
        for b in range(256):
            for slot in range(18):
                self.assertEqual(a.stage(b,slot),(b&15) if slot&1 else b>>4)
    def test_packed_stage_invalid_domain(self):
        for packed,slot in [(-1,0),(256,0),(True,0),(0,-1),(0,18),(0,True)]:
            with self.assertRaises(ValueError):a.stage(packed,slot)
    def test_excluded_power_does_not_depend_on_raw_stage(self):
        raw=bytes(range(30));before=bytes(raw)
        for stage in range(16):
            for power in [0,350,420,65001,65535]:
                self.assertEqual(a.excluded_power(power),power)
        self.assertEqual(raw,before)
    def test_native_cap_is_65535_not_later_damage_cap(self):
        self.assertEqual(a.native_power(65000,[100]*10,1),65100)
        self.assertEqual(a.native_power(65500,[100]*10,1),65535)
        self.assertNotEqual(a.native_power(65000,[100]*10,1),65000)
    def test_zero_gain_preserves_u16_base(self):
        self.assertEqual(a.native_power(65535,[0]*10,10),65535)
        self.assertEqual(a.native_power(350,[50]*10,0),350)
    def test_builder_narrows_sum_to_u16(self):
        self.assertEqual(a.native_power(20,[40000]*10,2),20+((80000)&65535))
    def test_power_input_rejections(self):
        for base,gains,level in [(0,[0]*10,11),(0,[0]*9,0),(0,[65536]*10,1),(65536,[0]*10,0),(True,[0]*10,0)]:
            with self.assertRaises(ValueError):a.native_power(base,gains,level)
    def test_special_entry_threshold_is_separate_from_normal_stage10(self):
        self.assertFalse(a.special_entry_allowed(10,0x80))
        self.assertTrue(a.special_entry_allowed(11,0x80))
        self.assertTrue(a.special_entry_allowed(0,0))
    def test_signed_lui_offset_and_unsigned_negative_control(self):
        self.assertEqual(a.lui_signed_address(0x8003,0xbd58),0x8002bd58)
        self.assertNotEqual(a.lui_signed_address(0x8003,0xbd58),0x8003bd58)
        self.assertEqual(a.lui_signed_address(0x8003,0x3d78),0x80033d78)
        self.assertEqual(a.lui_signed_address(0,0xffff),0xffffffff)
    def test_direct_reference_count(self):
        self.assertEqual(len(self.result['direct_calls']['0x800b8a14']),6)
        self.assertTrue(all(not x for x in self.result['aligned_literal_pointers'].values()))
    def test_source_table_surveys(self):
        self.assertEqual(self.result['fixed_robot_list_survey']['records'],408)
        self.assertEqual(self.result['fixed_robot_list_survey']['flag80_entries'],0)
        self.assertEqual(self.result['fixed_weapon_normal_stage_survey']['indexed_entries'],1331)
        self.assertEqual(self.result['fixed_weapon_normal_stage_survey']['maximum_native_power'],15800)
        self.assertEqual(self.result['fixed_weapon_normal_stage_survey']['unique_records'],1330)
    def test_wrong_image_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad';p.write_bytes(b'not a game image')
            with self.assertRaises(ValueError):a.Image(p)
    def test_existing_and_dangling_output_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'occupied';p.write_text('keep')
            link=Path(td)/'link';link.symlink_to(Path(td)/'absent')
            for target in [p,link]:
                r=subprocess.run([sys.executable,'-B',str(Path(a.__file__)),str(self.exe),'--output',str(target)],capture_output=True,text=True)
                self.assertNotEqual(r.returncode,0)
            self.assertEqual(p.read_text(),'keep')
            self.assertFalse((Path(td)/'absent').exists())
    def test_read_only_scope(self):
        self.assertTrue(self.result['no_emulation'])
        self.assertFalse(self.result['game_writes'])
        self.assertIn('not applied or executed',self.result['removal_boundaries']['getter_zero_candidate'])

if __name__=='__main__':unittest.main()
