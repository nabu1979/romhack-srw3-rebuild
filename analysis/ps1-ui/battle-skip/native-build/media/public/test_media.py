# SPDX-License-Identifier: MIT
"""Synthetic-only media builder tests. No game instruction execution."""
import contextlib
import io
import os
from pathlib import Path
import struct
import tempfile
import types
import unittest
from unittest.mock import patch
import build_media as b


def dependency(name):
    rel,digest=b.SOURCE_PINS[name]
    data=b.pinned_bytes(b.ROOT/rel,digest)
    m=types.ModuleType(name);m.__file__=str(b.ROOT/rel)
    b.sys.modules[name]=m
    exec(compile(data,m.__file__,'exec'),m.__dict__)
    return m


P=dependency('patch_disc')
REF=dependency('test_patch_disc')


def fixture_root():
    rows=[REF.dir_record(b'\0',22,2048,2),REF.dir_record(b'\1',22,2048,2),
          REF.dir_record(b'FILE.BIN;1',100,4096),REF.dir_record(b'SLPS_025.30;1',110,4096),
          REF.dir_record(b'SYSTEM.CNF;1',232455,61),REF.dir_record(b'Z_LAST.BIN;1',120,4096)]
    # An opaque system-use tail is preserved, rather than regenerated.
    r=bytearray(rows[2]+b'TAILDATA');r[0]=len(r);rows[2]=bytes(r)
    return REF.directory(rows)


class DirectoryTests(unittest.TestCase):
    def test_new_record_size_geometry_and_padding(self):
        for name,(lba,size)in b.NEW_EXTENTS.items():
            r=b.new_record(name,lba,size,b'\x63\x01\x01\0\0\0\0')
            self.assertEqual(len(r),44)
            self.assertEqual(P.record(r),dict(id=(name+';1').encode(),lba=lba,size=size,directory=False))
            self.assertEqual(r[-1],0)

    def test_edit_preserves_original_order_bytes_and_system_only_length(self):
        old=fixture_root();new=b.edit_root(old,P.record,58)
        b.verify_root_preservation(old,new,P.record,58)
        rows=b.root_records(new,P.record)
        self.assertEqual(len(rows),8)
        self.assertEqual([r[33:33+r[32]]for r in rows[2:]],sorted(r[33:33+r[32]]for r in rows[2:]))
        self.assertIn(b'TAILDATA',new)
        self.assertEqual(sum(map(len,rows))-sum(map(len,b.root_records(old,P.record))),88)

    def test_original_record_change_rejected(self):
        old=fixture_root();new=bytearray(b.edit_root(old,P.record,58))
        new[18]^=1
        with self.assertRaises(ValueError):b.verify_root_preservation(old,bytes(new),P.record,58)

    def test_nonzero_root_tail_rejected(self):
        old=bytearray(fixture_root());old[-1]=1
        with self.assertRaises(ValueError):b.edit_root(bytes(old),P.record,58)

    def test_duplicate_new_name_rejected(self):
        rows=b.root_records(fixture_root(),P.record)
        rows.append(b.new_record('WRAP.EXE',100,2048,b'\0'*7));rows[2:]=sorted(rows[2:],key=lambda r:r[33:33+r[32]])
        with self.assertRaises(ValueError):b.edit_root(REF.directory(rows),P.record,58)

    def test_full_root_rejected(self):
        rows=b.root_records(fixture_root(),P.record)
        for i in range(30):rows.append(REF.dir_record(('X%03dLONGFILENAME.BIN;1'%i).encode(),1000+i,2048))
        rows[2:]=sorted(rows[2:],key=lambda r:r[33:33+r[32]])
        raw=b''.join(rows)
        self.assertLessEqual(len(raw),2048)
        if len(raw)<1970:
            row=bytearray(rows[-1]);row.extend(b'\0'*(1970-len(raw)));row[0]=len(row);rows[-1]=bytes(row)
        with self.assertRaises(ValueError):b.edit_root(REF.directory(rows),P.record,58)

    def test_unsorted_root_rejected(self):
        rows=b.root_records(fixture_root(),P.record);rows[2],rows[3]=rows[3],rows[2]
        with self.assertRaises(ValueError):b.edit_root(REF.directory(rows),P.record,58)

    def test_record_crossing_boundary_rejected(self):
        raw=bytearray(2048);raw[0]=255
        with self.assertRaises((ValueError,P.Rejected)):b.root_records(bytes(raw),P.record)


class SystemTests(unittest.TestCase):
    OLD=b'BOOT=cdrom:\\SLPS_025.30;1\r\nTCB=4\r\nEVENT=10\r\nSTACK=801fff00\r\n\x1a'
    def test_filename_only_exact_change(self):
        new=b.edit_system(self.OLD)
        self.assertEqual(new,self.OLD.replace(b'SLPS_025.30',b'WRAP.EXE'))
        self.assertEqual((len(self.OLD),len(new)),(61,58))
    def test_duplicate_boot_rejected(self):
        with self.assertRaises(ValueError):b.edit_system(self.OLD+self.OLD)
    def test_wrong_target_version_case_and_eol_rejected(self):
        for old in [self.OLD.replace(b'SLPS_025.30',b'TARGET.EXE'),self.OLD.replace(b';1',b';2'),self.OLD.replace(b'BOOT',b'boot'),self.OLD.replace(b'\r\n',b'\n')]:
            with self.subTest(old=old):
                with self.assertRaises(ValueError):b.edit_system(old)
    def test_no_boot_rejected(self):
        with self.assertRaises(ValueError):b.edit_system(b'STACK=801fff00\r\n')


class OwnershipTests(unittest.TestCase):
    def test_exact_adjacent_extent_allowed(self):
        entries={'SYSTEM.CNF':dict(lba=232455,size=61,directory=False),'FOLLOWING':dict(lba=232461,size=2048,directory=False)}
        self.assertEqual(len(b.no_allocation_overlap(entries)),3)
    def test_partial_sector_rounding_rejects_overlap(self):
        for size in (2049,4096):
            with self.assertRaises(ValueError):b.no_allocation_overlap({'A':dict(lba=232455,size=size,directory=False)})
    def test_every_new_sector_collision_rejected(self):
        for lba in range(232456,232461):
            with self.assertRaises(ValueError):b.no_allocation_overlap({'OWNER':dict(lba=lba,size=1,directory=False)})
    def test_directory_and_metadata_are_owners(self):
        with self.assertRaises(ValueError):b.no_allocation_overlap({'DIR':dict(lba=232458,size=2048,directory=True)})
        with self.assertRaises(ValueError):b.no_allocation_overlap({},22,23)
    def test_data_track_boundary_rejected(self):
        with self.assertRaises(ValueError):b.no_allocation_overlap({},232604,232606)
    def test_integer_bounds(self):
        for value in (-1,1<<32):
            with self.assertRaises(ValueError):b.both(value)


class FileTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='synthetic-',dir=b.MEDIA/'private')
        self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_regular_file_hash_gate(self):
        p=self.root/'input';p.write_bytes(b'abc')
        self.assertEqual(b.pinned_bytes(p,b.sha(b'abc')),b'abc')
        with self.assertRaises(ValueError):b.pinned_bytes(p,'0'*64)
    def test_symlink_file_and_parent_rejected(self):
        p=self.root/'input';p.write_bytes(b'abc');q=self.root/'alias';q.symlink_to(p)
        with self.assertRaises(ValueError):b.read_regular(q)
        parent=self.root/'aliasdir';parent.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError):b.read_regular(parent/'input')
    def test_existing_output_and_alias_rejected(self):
        with self.assertRaises(ValueError):b.fresh_output(self.root)
        with self.assertRaises(ValueError):b.fresh_output(self.root/'nested')
        with self.assertRaises(ValueError):b.fresh_output(b.MEDIA/'public'/'bad')
    def test_missing_execute_or_output_rejected_before_read(self):
        with patch.object(b,'sources',side_effect=AssertionError('Must reject before reading sources')):
            with self.assertRaises(ValueError):b.run(False,self.root/'unapproved')
            with self.assertRaises(ValueError):b.run(True,None)
    def test_raw_extent_and_payload_projection(self):
        sectors=[REF.reference_sector(i,bytes([i])*2048)for i in range(3)]
        f=io.BytesIO(b''.join(sectors));row=dict(lba=1,size=2051)
        h=b.file_hashes(f,row)
        self.assertEqual(h['raw_extent_sha256'],b.sha(sectors[1]+sectors[2]))
        self.assertEqual(h['sector_payload_2048_projection_sha256'],b.sha(bytes([1])*2048+bytes([2])*3))
        self.assertTrue(h['all_mode2_form1'])
    def test_independent_sector_parity_and_header(self):
        for lba in (22,232455,232456,232460):
            for mode in (8,0x89):
                raw=REF.reference_sector(lba,bytes((i*13+7)%256 for i in range(2048)),mode)
                self.assertEqual(P.regenerated(raw),raw)
                self.assertEqual(P.validate_sector(raw,lba),raw[24:2072])


if __name__=='__main__':
    unittest.main(verbosity=2)
