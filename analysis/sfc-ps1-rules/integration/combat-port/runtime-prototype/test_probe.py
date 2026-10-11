# SPDX-License-Identifier: MIT
"""Host tests only; does not start an emulator or write any original input."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from build_probe import (HERE, SOURCE_SHA, build, make_cases, reference, reject_aliases, sha)
from verify_probe import verify

SOURCE=Path(os.environ.get('SRW3_PS1_EXE',str(HERE/'missing-owned.exe')))
HAVE_SOURCE=bool(os.environ.get('SRW3_PS1_EXE'))
PAIR=HERE.parent/'dependencies/paired-input.json'
RUN=Path(os.environ.get('SRW3_PORT_RUN',str(HERE/'missing-private-run')))
HAVE_RUN=HAVE_SOURCE and bool(os.environ.get('SRW3_PORT_RUN'))

class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def test_fixed_cases_and_independent_models(self):
        cases=make_cases(json.loads(PAIR.read_text()))
        self.assertEqual(len(cases),42);self.assertEqual(sum(c['independent_sfc_model'] is not None for c in cases),39)
        self.assertEqual((cases[0]['expected_core'],cases[0]['expected_tail']),(650,650))
    def test_invalid_domain(self):
        base=make_cases(json.loads(PAIR.read_text()))[0]
        for name,value in [('weapon',65536),('armor',-1),('pilot_byte',True),('half',2),('map_factor',256)]:
            with self.subTest(name=name),self.assertRaises(ValueError):reference(dict(base,**{name:value}))
    def test_wrong_source_rejected_before_output(self):
        wrong=self.root/'wrong.exe';wrong.write_bytes(b'not the original')
        with self.assertRaises(ValueError):build(wrong,PAIR,self.root/'new')
        self.assertFalse((self.root/'new').exists());self.assertEqual(wrong.read_bytes(),b'not the original')
    def test_output_alias_direct(self):
        with self.assertRaises(ValueError):reject_aliases([SOURCE],[SOURCE])
    def test_output_alias_symlink(self):
        link=self.root/'link';link.symlink_to(SOURCE)
        with self.assertRaises(ValueError):reject_aliases([SOURCE],[link])
    def test_output_alias_hardlink(self):
        src=self.root/'input';src.write_bytes(b'owned test sentinel');link=self.root/'link';os.link(src,link)
        with self.assertRaises(ValueError):reject_aliases([src],[link])
        self.assertEqual(src.read_bytes(),b'owned test sentinel')
    def test_outputs_alias_each_other(self):
        src=self.root/'one';src.write_bytes(b'output sentinel');link=self.root/'two';os.link(src,link)
        with self.assertRaises(ValueError):reject_aliases([],[src,link])
    def test_existing_directory_rejected(self):
        with self.assertRaises(ValueError):build(SOURCE,PAIR,self.root)
        self.assertEqual(list(self.root.iterdir()),[])
    @unittest.skipUnless(HAVE_RUN, "Set SRW3_PS1_EXE and SRW3_PORT_RUN for private capture tests")
    def test_build_reproduces_exact_fixture(self):
        made=self.root/'built';build(SOURCE,PAIR,made)
        self.assertEqual((made/'probe.exe').read_bytes(),(RUN/'probe.exe').read_bytes())
        self.assertEqual(json.loads((made/'probe-manifest.json').read_text()),json.loads((RUN/'probe-manifest.json').read_text()))
        self.assertEqual(sha(SOURCE.read_bytes()),SOURCE_SHA)
    @unittest.skipUnless(HAVE_RUN, "Set SRW3_PS1_EXE and SRW3_PORT_RUN for private capture tests")
    def test_verifier_reproduces_results(self):
        verify(SOURCE,PAIR,RUN,self.root/'verified')
        self.assertEqual(json.loads((self.root/'verified/runtime-results.json').read_text()),json.loads((HERE/'results/runtime-results.json').read_text()))
    @unittest.skipUnless(HAVE_RUN, "Set SRW3_PS1_EXE and SRW3_PORT_RUN for private capture tests")
    def test_tampered_observation_rejected(self):
        copied=self.root/'tampered';copied.mkdir()
        for name in ('probe.exe','probe-manifest.json','run.json'):shutil.copyfile(RUN/name,copied/name)
        obs=json.loads((RUN/'observed.json').read_text());obs['cores'][0]['core']=649
        (copied/'observed.json').write_text(json.dumps(obs))
        with self.assertRaises(ValueError):verify(SOURCE,PAIR,copied,self.root/'out')
        self.assertFalse((self.root/'out').exists())
    @unittest.skipUnless(HAVE_RUN, "Set SRW3_PS1_EXE and SRW3_PORT_RUN for private capture tests")
    def test_tampered_fixture_rejected(self):
        copied=self.root/'tampered';copied.mkdir()
        for name in ('probe-manifest.json','run.json','observed.json'):shutil.copyfile(RUN/name,copied/name)
        blob=bytearray((RUN/'probe.exe').read_bytes());blob[0x800]^=1;(copied/'probe.exe').write_bytes(blob)
        with self.assertRaises(ValueError):verify(SOURCE,PAIR,copied,self.root/'out')
        self.assertFalse((self.root/'out').exists())

if __name__=='__main__':unittest.main()
