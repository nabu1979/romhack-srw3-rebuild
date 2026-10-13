# SPDX-License-Identifier: MIT
"""Bounded positive/negative tests; immutable reads and RAM-only mutations."""
import io,unittest
import build_standalone_media as b
import verify_standalone_media as v

class ExeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g,boot,_,_,_=b.dependencies();x=g.generate();s=boot.generate()
        cls.old=b.INPUTS['exe'].read_bytes()
        cls.new,cls.carrier=b.emit_exe(cls.old,x['spans'][0]['payload'],x['spans'][1]['payload'],s['payload'])
    def test_observer_metadata_matches_five_table_loads(self):
        g,boot,_,_,_=b.dependencies();x=g.generate();shim=boot.generate()
        m=b.observer_manifest(x,shim,self.carrier)
        self.assertEqual([(r['pc'],r['width']) for r in m['table_read_sites']],[(0x8007b8b4,1),(0x8007b8b8,1),(0x8007b8c8,2),(0x8007b8cc,2),(0x8007b8d4,1)])
        self.assertEqual(len(m['code_words']),580)
        self.assertEqual(m['original_to_relocated_pc'][b.START],b.START)
        self.assertEqual(m['bootstrap_labels']['copy_begin'],0x8013c01c)
        self.assertEqual(m['bootstrap_labels']['flush_return'],0x8013c03c)
    def test_fixed_exe_positive(self):
        self.assertTrue(v.verify_exe(self.old,self.new)['passed']);self.assertEqual(len(self.carrier),2048)
    def mutation_checks(self,offsets):
        for offset in offsets:
            x=bytearray(self.new);x[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):v.verify_exe(self.old,bytes(x))
    def test_header_entry_load_size_negative(self):self.mutation_checks((0x10,0x18,0x1c))
    def test_heap_signed_lower_and_delay_negative(self):self.mutation_checks(tuple(a-b.LOAD+2048 for a in (0x800542c8,0x80054304,0x80054308)))
    def test_main_source_bootstrap_padding_negative(self):self.mutation_checks((b.START-b.LOAD+2048,)+tuple(b.OLD_SIZE+o for o in (0,76,128,960,2047)))
    def test_unapproved_prefix_suffix_short_long_negative(self):
        self.mutation_checks((100,0x80058dfc-b.LOAD+2048,b.END-b.LOAD+2048,b.OLD_SIZE-1))
        for x in (self.new[:-1],self.new+b'\0'):
            with self.assertRaises(ValueError):v.verify_exe(self.old,x)
    def test_input_identity_negative(self):
        x=bytearray(self.old);x[-1]^=1
        with self.assertRaises(ValueError):v.verify_exe(bytes(x),self.new)

class CueAndDirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d,cls.r=v.helpers()
    def test_cue_only_filename_positive(self):
        old=b.INPUTS['cue'].read_bytes();new=b.cue_alias(old)
        self.assertTrue(v.verify_cue(old,new)['tracks_indices_pregap_text_identical'])
    def test_cue_track_environment_name_negative(self):
        old=b.INPUTS['cue'].read_bytes();new=b.cue_alias(old)
        for x in (new.replace(b'51:41:30',b'51:41:31'),new.replace(b'srw3-standalone-adapter.bin',b'/tmp/local.bin'),new+b'\n'):
            with self.assertRaises(ValueError):v.verify_cue(old,x)
    def root_pair(self):
        old=self.r.directory([self.r.dir_record(b'SLPS_025.30;1',v.BOOT,v.OLD_SIZE),self.r.dir_record(b'SYSTEM.CNF;1',v.OLD_SYSTEM,61)])
        new=self.r.directory([self.r.dir_record(b'SLPS_025.30;1',v.BOOT,v.NEW_SIZE),self.r.dir_record(b'SYSTEM.CNF;1',v.NEW_SYSTEM,61)])
        return old,new
    def test_root_exact_fields_positive(self):
        old,new=self.root_pair();self.assertEqual(set(v.verify_root(old,new)),{'boot_size','system_lba'})
    def test_root_wrong_endian_other_byte_negative(self):
        old,new=self.root_pair()
        for offset in (10,14,2,len(self.r.dir_record(b'SLPS_025.30;1',v.BOOT,v.OLD_SIZE))+10,2047):
            x=bytearray(new);x[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):v.verify_root(old,bytes(x))

class RawTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d,cls.r=v.helpers()
    def test_padding_reference_positive_validator_unchanged(self):
        raw=self.r.reference_sector(232455,bytes(2048),0)
        self.assertEqual(v.sha(raw),'55b489fdeb5ccf8016adc5d94e01f53e899fc321b9e4273bbae41b2a2834b880')
        with self.assertRaises(self.d.Rejected):self.d.validate_sector(raw,232455)
    def streams(self):
        old=b''.join(self.r.reference_sector(i,bytes(2048),8) for i in range(4));data=bytes((i*13)%256 for i in range(2048))
        new=old[:2352]+self.r.reference_sector(1,data,0x89)+old[4704:]
        return old,new,{1:(data,0x89)}
    def test_full_stream_positive(self):
        old,new,expected=self.streams();self.assertEqual(v.compare_streams(io.BytesIO(old),io.BytesIO(new),expected,self.r,4)['changed_sectors'],[1])
    def test_unlisted_header_parities_negative(self):
        old,new,expected=self.streams()
        for offset in (0,3*2352+24,2352+12,2352+18,2352+22,2352+24,2352+2072,2352+2076,2352+2248):
            x=bytearray(new);x[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):v.compare_streams(io.BytesIO(old),io.BytesIO(x),expected,self.r,4)
    def test_wrong_eof_repaired_parity_negative(self):
        old,new,expected=self.streams();wrong=new[:2352]+self.r.reference_sector(1,expected[1][0],8)+new[4704:]
        with self.assertRaises(ValueError):v.compare_streams(io.BytesIO(old),io.BytesIO(wrong),expected,self.r,4)
    def test_missing_trailing_unchanged_negative(self):
        old,new,expected=self.streams()
        for x in (new[:-1],new+b'\0',old):
            with self.assertRaises(ValueError):v.compare_streams(io.BytesIO(old),io.BytesIO(x),expected,self.r,4)
    def test_fresh_path_existing_input_escape_negative(self):
        for path in (b.INPUTS['exe'],b.HERE,b.HERE.parent/'outside',b.HERE/'build_standalone_media.py'):
            with self.subTest(path=path),self.assertRaises(ValueError):b.fresh(path)

if __name__=='__main__':unittest.main(verbosity=2)
