# SPDX-License-Identifier: MIT
import copy
import unittest
from summarize_probe import validate_enum_source,validate_events,validate_manifest,validate_ram_difference


class NegativeControlTests(unittest.TestCase):
    def test_empty_event_stream_rejected(self):
        with self.assertRaises(ValueError):validate_events([],'no-input')
    def test_missing_event_enum_rejected(self):
        with self.assertRaises(ValueError):validate_events([{'seq':1,'frame':0}],'no-input')
    def test_missing_source_button_enum_rejected(self):
        with self.assertRaises(ValueError):validate_enum_source({})
    def test_partial_source_button_enum_rejected(self):
        with self.assertRaises(ValueError):validate_enum_source({'button_enum_source_verified':{'SQUARE':15}})
    def test_pc_mutation_rejected(self):
        e={'kind':'point','label':'prompt_input_return','pc':0x8006ae74,'frame':1,'seq':1}
        with self.assertRaises(ValueError):validate_events([e],'no-input')
    def test_manifest_controls(self):
        original={'snapshot':'original','card1':'card-a','card2':'card-b'}
        r={'returncode':0,'timed_out':False,'inputs_unchanged':True,'frames_bound':120,
           'snapshot_restore':True,'observer_sha256':'observer','actions':[],'input_sha256':original}
        validate_manifest(r,original,'observer',[])
        for field,value in [('observer_sha256','wrong'),('inputs_unchanged',False),
                            ('snapshot_restore',False),('frames_bound',121),('actions',[{}])]:
            changed=copy.deepcopy(r);changed[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                validate_manifest(changed,original,'observer',[])
        changed=copy.deepcopy(r);changed['input_sha256']['snapshot']='wrong'
        with self.assertRaises(ValueError):validate_manifest(changed,original,'observer',[])
    def test_repeat_counter_difference(self):
        a=bytearray(0x200000);b=bytearray(a)
        for i in [0x15d6e7,0x15d707]:a[i]=36;b[i]=30
        self.assertEqual(len(validate_ram_difference(a,b)),2)
        b[0x15d707]=31
        with self.assertRaises(ValueError):validate_ram_difference(a,b)
        b[0x15d707]=30;b[0]=1
        with self.assertRaises(ValueError):validate_ram_difference(a,b)
    def test_missing_second_counter_difference(self):
        a=bytearray(0x200000);b=bytearray(a);a[0x15d6e7]=36;b[0x15d6e7]=30
        with self.assertRaises(ValueError):validate_ram_difference(a,b)


if __name__=='__main__':unittest.main()
