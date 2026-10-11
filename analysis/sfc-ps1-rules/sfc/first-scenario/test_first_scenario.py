"""Synthetic decoder tests and optional exact-input static regression checks."""
import os, tempfile, unittest
from pathlib import Path
from inspect_first_scenario import EXPECTED, atomic_json, cpu_to_rom, decompress, inspect, write_evidence

class DecoderTests(unittest.TestCase):
    def test_literals_and_terminator(self):
        d=bytes([0xe8,1,2,3,0,0,0])
        self.assertEqual(decompress(d,0,len(d)),(bytes([1,2,3]),7))
    def test_short_overlap(self):
        d=bytes([0xc9,65,66,0xfe,0,0,0])
        self.assertEqual(decompress(d,0,len(d)),(b'ABABAB',7))
    def test_long_overlap(self):
        d=bytes([0xd4,65,66,0xff,0xf2,0,0,0])
        self.assertEqual(decompress(d,0,len(d)),(b'ABABAB',8))
    def test_extended_long_overlap(self):
        d=bytes([0xd4,65,66,0xff,0xf0,4,0,0,0])
        self.assertEqual(decompress(d,0,len(d)),(b'ABABABA',9))
    def test_control_refill(self):
        d=bytes([0xff])+bytes(range(8))+bytes([0x40,0,0,0])
        self.assertEqual(decompress(d,0,len(d)),(bytes(range(8)),13))
    def test_output_limit(self):
        with self.assertRaisesRegex(ValueError,'Output limit'):
            decompress(bytes([0xe8,1,2,3,0,0,0]),0,7,maximum=2)
    def test_source_limit(self):
        with self.assertRaisesRegex(ValueError,'source overrun'):
            decompress(bytes([0xe8,1]),0,2)
    def test_invalid_back_reference(self):
        with self.assertRaisesRegex(ValueError,'Reference outside'):
            decompress(bytes([0,0xff]),0,2)
    def test_mapping_guard(self):
        self.assertEqual(cpu_to_rom(0x068260),0x30260)
        for a in (0x7e8000,0x7f8000,0x001000):
            with self.assertRaises(ValueError):cpu_to_rom(a)
    def test_revision_guard(self):
        with self.assertRaisesRegex(ValueError,'revision'):inspect(bytes(16))

class OutputGuardTests(unittest.TestCase):
    def test_aliases_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/'dummy.sfc';src.write_bytes(b'dummy unchanged input')
            hard=root/'hard';os.link(src,hard)
            sym=root/'symbolic';sym.symlink_to(src)
            for dest in [src,root/'.'/'dummy.sfc',hard,sym]:
                with self.subTest(dest=dest):
                    # Invalid ROM would produce a revision error if content was
                    # read/inspected before the alias guard.
                    with self.assertRaisesRegex(ValueError,'aliases input'):
                        write_evidence(src,dest)
                    self.assertEqual(src.read_bytes(),b'dummy unchanged input')
    def test_final_atomic_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/'dummy';src.write_bytes(b'original')
            alias=root/'alias';os.link(src,alias)
            with self.assertRaisesRegex(ValueError,'aliases input'):
                atomic_json(src,alias,{'safe':True})
            self.assertEqual(src.read_bytes(),b'original')
    def test_atomic_result(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);src=root/'dummy';src.write_bytes(b'original')
            out=root/'result.json';out.write_text('old result')
            atomic_json(src,out,{'safe':True})
            self.assertEqual(src.read_bytes(),b'original')
            self.assertEqual(out.read_text(),'{\n  "safe": true\n}\n')
            self.assertFalse(list(root.glob('.sfc-evidence-*')))

@unittest.skipUnless(os.environ.get('SFC_ROM'),'No owned exact ROM supplied')
class ExactInputTests(unittest.TestCase):
    def test_selected_scene(self):
        p=Path(os.environ['SFC_ROM']);before=p.read_bytes();x=inspect(before)
        self.assertEqual(p.read_bytes(),before)
        self.assertEqual(x['source']['sha256'],EXPECTED)
        self.assertEqual((x['map']['width_tiles'],x['map']['height_tiles']),(24,24))
        dep=x['deployment']
        self.assertEqual((dep['enemy_count'],dep['neutral_count'],dep['roster_added_count'],dep['explicit_friendly_placement_count']),(16,0,11,8))
        self.assertEqual(x['identity_connection']['placement']['x'],5)
        self.assertEqual(x['identity_connection']['placement']['y'],17)
        self.assertEqual(x['identity_connection']['roster']['level_raw'],8)
        self.assertEqual(x['event']['dialogue_refs'][2]['pilot_reference'],3)
        self.assertEqual(x['event']['dialogue_refs'][2]['text_key'],'0x2b7')
        self.assertEqual(x['event']['yield_file'],'0x39940')

if __name__=='__main__':unittest.main()
