# SPDX-License-Identifier: MIT
"""Static/model checks only. No emulation and no original game writes."""
from pathlib import Path
import importlib.util, unittest, json, os, sys, tempfile, subprocess
import audit_consumers as a
HERE=Path(__file__).resolve().parent
EXE=os.environ.get('SRW3_PS1_EXE')
ANALYSIS=HERE.parents[2]
PAIR=HERE.parent/'dependencies/paired-input.json'
DESIGN=HERE.parent/'connection-design/design_core.py'

class ConsumerAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=a.run(EXE,ANALYSIS,PAIR,DESIGN) if EXE else json.loads((HERE/'evidence.json').read_text())
        cls.image=a.load_image(EXE)[0] if EXE else None

    def test_five_direct_shared_consumers(self):
        self.assertEqual(self.result['direct_j_jal_calls'],[hex(x) for x in a.CALLS])
        self.assertEqual(len(self.result['direct_j_jal_calls']),5)

    def test_splice_not_directly_entered_from_elsewhere(self):
        self.assertEqual(self.result['outside_direct_entries_to_splice'],[])
        self.assertEqual(self.result['prefix_cfg']['exit_addresses'],[hex(a.SPLICE)])

    def test_counter_packed_prediction_width(self):
        for d in (0,10,325,650,65000):
            for old in (0,1,0xaaaaaaaa,0xffffffff):
                packed=(old&1)|(d<<1)
                self.assertLessEqual(packed,0xffffffff)
                self.assertEqual(packed>>1,d)
                self.assertEqual(packed&1,old&1)

    def test_paired_only_prepared_core(self):
        p=self.result['pair']
        self.assertEqual(p['prepared_core'],650)
        self.assertEqual(p['conditional_ordinary_tail_no_half'],650)
        self.assertEqual(p['conditional_ordinary_tail_half'],325)
        self.assertEqual(p['conditional_packed_no_half_words'],[1300,1301])

    @unittest.skipUnless(EXE, "Set SRW3_PS1_EXE for source opcode check")
    def test_zero_stub(self):
        self.assertEqual(a.word(self.image,0x800b3e88),0x03e00008)
        self.assertEqual(a.word(self.image,0x800b3e8c),0x00001021)

    def test_visible_forecast_not_direct_damage_caller(self):
        self.assertEqual(self.result['visible_forecast_direct_damage_calls'],[])

    def test_in_place_abi_capacity_contract(self):
        d=self.result['design_audit']
        self.assertEqual(d['span_bytes'],312)
        self.assertEqual(d['active_bytes'],208)
        self.assertEqual(d['memory_writes'],0)
        self.assertEqual(set(d['clobbered_gprs']),{'a0','s1','s2','t0','t1','v0','v1'})
        self.assertEqual(d['load_delay_audit'],'pass')
        self.assertEqual(d['mfhilo_two_instruction_audit'],'pass')

    def test_source_unchanged(self):
        self.assertEqual(self.result['source_sha256_after'],a.SHA)

    def test_bad_source_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'bad.exe';p.write_bytes(b'bad source')
            with self.assertRaises(ValueError):a.load_image(p)
            self.assertEqual(p.read_bytes(),b'bad source')

    def test_output_alias_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'input';p.write_bytes(b'unchanged')
            link=Path(td)/'link';link.symlink_to(p)
            hard=Path(td)/'hard';os.link(p,hard)
            for out in (p,link,hard,Path(td)):
                cmd=[sys.executable,'-B']+(['-O'] if sys.flags.optimize else [])
                result=subprocess.run(cmd+[str(HERE/'audit_consumers.py'),str(p),'--analysis-root',str(ANALYSIS),'--pair',str(PAIR),'--design',str(DESIGN),'--output',str(out)],capture_output=True)
                self.assertNotEqual(result.returncode,0)
                self.assertEqual(p.read_bytes(),b'unchanged')

if __name__=='__main__':unittest.main()
