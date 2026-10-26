# SPDX-License-Identifier: MIT
"""Synthetic directory/BOOT-name tests. No disc input required."""
import struct
import unittest
import build_media as b
import build_component as c


def row(name,lba=100,size=30):
    name=name.encode();x=bytearray(33)+name
    if len(x)%2:x.append(0)
    x[0]=len(x);x[32]=len(name)
    x[2:10]=struct.pack('<I',lba)+struct.pack('>I',lba)
    x[10:18]=struct.pack('<I',size)+struct.pack('>I',size)
    x[28:32]=b'\1\0\0\1'
    return bytes(x)


class Tests(unittest.TestCase):
    def test_system_only_name_changes(self):
        old=b'BOOT=cdrom:\\WRAP.EXE;1\r\nTCB=4\r\nEVENT=10\r\nSTACK=801fff00\r\n\x1a'
        new=b.edit_system(old)
        self.assertEqual(new,old.replace(b'WRAP.EXE',b'SRW3MOD.EXE'))
    def test_system_unknown_or_duplicate_refused(self):
        for value in (b'BOOT=WRAP.EXE;1',b'BOOT=cdrom:\\OTHER.EXE;1\r\n',
                      b'BOOT=cdrom:\\WRAP.EXE;1\r\nBOOT=cdrom:\\WRAP.EXE;1'):
            with self.assertRaises(ValueError):b.edit_system(value)
    def test_root_only_identifier_and_system_size_change(self):
        p,_=b.dependencies();old=(row('WRAP.EXE;1')+row('SYSTEM.CNF;1',200,55)+row('OTHER.BIN;1',300,40)).ljust(2048,b'\0')
        new=b.edit_root(old,58,p);items=p.directory_records(new)
        self.assertEqual(items,[dict(p.record(row('WRAP.EXE;1')),id=b'SRW3MOD.EXE;1'),
                               p.record(row('SYSTEM.CNF;1',200,58)),p.record(row('OTHER.BIN;1',300,40))])
        self.assertNotIn(b'WRAP.EXE',new);self.assertIn(b'SRW3MOD.EXE;1',new)
    def test_missing_or_duplicate_root_name_refused(self):
        p,_=b.dependencies()
        for records in [row('OTHER.EXE;1')+row('SYSTEM.CNF;1'),row('WRAP.EXE;1')*2+row('SYSTEM.CNF;1')]:
            with self.assertRaises(ValueError):b.edit_root(records.ljust(2048,b'\0'),58,p)
    def test_wrapper_cannot_target_own_new_boot_name(self):
        for name in ('WRAP.EXE;1','SRW3MOD.EXE;1'):
            with self.assertRaisesRegex(ValueError,'Target must differ'):
                c.loader().generate({},target_name=name)
    def test_output_name_is_user_requested(self):self.assertEqual(c.CHD_NAME,'SRW3_MOD_v1.1.chd')

if __name__=='__main__':unittest.main(verbosity=2)
