# SPDX-License-Identifier: MIT
import os
from pathlib import Path
import tempfile
import unittest
from run_resources import fresh_output, sha256, validate_actions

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




class GateTests(unittest.TestCase):
    def test_exact_and_corrupt(self):
        import hashlib
        import struct
        from prepare_gates import make_gates
        d=bytearray(0x808);d[:8]=b'PS-X EXE';struct.pack_into('<I',d,0x18,0x80010000)
        d[0x800:]=b'abcdefgh'
        a={'source_exe_sha256':hashlib.sha256(d).hexdigest(),'anchors':[{'address':0x80010000,'sha256_le_u32':hashlib.sha256(b'abcd').hexdigest()}]}
        self.assertEqual(make_gates(d,a),[{'address':0x80010000,'word':int.from_bytes(b'abcd','little')}])
        for mode in ['source','anchor','bounds','unaligned']:
            import copy
            bad=copy.deepcopy(a)
            if mode=='source':bad['source_exe_sha256']='0'*64
            elif mode=='anchor':bad['anchors'][0]['sha256_le_u32']='0'*64
            elif mode=='bounds':bad['anchors'][0]['address']=0x80020000
            else:bad['anchors'][0]['address']+=1
            with self.assertRaises(ValueError):make_gates(d,bad)



class CueTests(unittest.TestCase):
    def test_all_file_lines_are_validated(self):
        from run_resources import validate_cue
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); cue=root/'x.cue'; binary=root/'x.bin'
            binary.write_bytes(b'synthetic')
            cue.write_text('FILE "x.bin" BINARY\nTRACK 01 MODE2/2352\n')
            validate_cue(cue,binary)
            for text in ['FILE "x.bin" BINARY\nFILE "untracked.wav" WAVE\n', 'FILE x.bin BINARY\n', 'FILE "other.bin" BINARY\n', 'TRACK 01 MODE2/2352\n']:
                cue.write_text(text)
                with self.assertRaises(ValueError):validate_cue(cue,binary)

if __name__ == "__main__": unittest.main()
