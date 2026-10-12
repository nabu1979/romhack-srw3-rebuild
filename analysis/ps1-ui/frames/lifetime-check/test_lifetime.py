# SPDX-License-Identifier: MIT
import tempfile
import unittest
from pathlib import Path
import struct
import inspect_lifetime as target
import run_lifetime as runner
import inspect_sharing as sharing

class LifetimeTests(unittest.TestCase):
    def test_bounded_decoder_literal(self):
        data=b'\xff12345678\x40\0\0\0'
        self.assertEqual(sharing.decompress(data),(b'12345678',13))
    def test_bounded_decoder_rejects_malformed_or_unbounded(self):
        for data in (b'',b'\xff',b'\x40\0\0',b'\0\xff'):
            with self.assertRaises(ValueError):sharing.decompress(data)
        data=b'\xff12345678\x40\0\0\0'
        with self.assertRaises(ValueError):sharing.decompress(data,max_output=4)
        with self.assertRaises(ValueError):sharing.decompress(data,max_input=2)
    def test_sharing_rejects_unverified_exes(self):
        with self.assertRaises(ValueError):sharing.inspect(b'',b'')
    def test_identity_is_fail_closed(self):
        b=b'original';target.identity(b,len(b),target.sha(b))
        with self.assertRaises(ValueError):target.identity(b+b'!',len(b),target.sha(b))
        with self.assertRaises(ValueError):target.identity(b,len(b),'0'*64)
    def test_geometry_is_layer_and_buffer_specific(self):
        b=bytearray(0x2100)
        for layer in (0,1):
            for db in (0,1):
                p=layer*0xed4+0x5ec+db*20
                struct.pack_into('<hh',b,p+8,8,164 if layer==0 else 20)
                struct.pack_into('<H',b,p+14,0x7a80+layer*0x40)
                struct.pack_into('<HH',b,p+16,40,40)
                self.assertEqual(target.portrait(b,layer,db)['xy'],[8,164 if layer==0 else 20])
        with self.assertRaises(ValueError):target.portrait(b,2,0)
        with self.assertRaises(ValueError):target.portrait(b[:-1],0,0)
    def test_new_output_rejects_alias_and_existing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input';p.write_bytes(b'x')
            with self.assertRaises(ValueError):target.write_new(p,[p],{})
            alias=Path(d)/'link';alias.symlink_to(p)
            with self.assertRaises(ValueError):target.write_new(alias,[p],{})
            q=Path(d)/'output';target.write_new(q,[p],{'ok':True})
            with self.assertRaises(FileExistsError):target.write_new(q,[p],{})
            self.assertEqual(p.read_bytes(),b'x')
    def test_runner_fresh_output_guard(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'source';source.write_bytes(b'x')
            with self.assertRaises(ValueError):runner.fresh_output(source,[source])
            q=Path(d)/'new';runner.fresh_output(q,[source])
            with self.assertRaises(ValueError):runner.fresh_output(q,[source])
    def test_action_bounds(self):
        runner.validate_actions([{'frame':1,'button':'CIRCLE','down':True}],10)
        with self.assertRaises(ValueError):runner.validate_actions([{'frame':0,'button':'CIRCLE','down':True}],10)
        with self.assertRaises(ValueError):runner.validate_actions([{'frame':1,'button':'INVALID','down':True}],10)
    def test_observer_does_not_install_or_edit_cpu(self):
        s=Path(__file__).with_name('observe_lifetime.lua').read_text()
        for forbidden in ['mem:write','regs.pc =','regs.GPR.n.','ffi.copy','-loadexe']:
            self.assertNotIn(forbidden,s)
        self.assertIn('PCSX.loadSaveState',s)
        self.assertIn('PCSX.addBreakpoint',s)
        self.assertIn("'Write',0x600",s)
        self.assertIn('closeframe+120',s)

if __name__=='__main__':unittest.main()
