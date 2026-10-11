# SPDX-License-Identifier: MIT
"""Run CLI collision guards against dummy files only; never use a game input."""
from pathlib import Path
import subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=['ps1/memory-layout/inspect_memory_layout.py','ps1/memory-layout/validate_memory_layout.py','ps1/save-boundary/inspect_save_boundary.py']
def command(script,source,target):
    args=[sys.executable,str(ROOT/script),str(source)]
    if 'memory-layout' in script:args += [str(source)]*3
    if 'validate_memory_layout' in script:args += ['--evidence',str(source)]
    return args+['--output',str(target)]
class ReadOnlyOutputs(unittest.TestCase):
    def run_case(self,kind):
        with tempfile.TemporaryDirectory()as d:
            source=Path(d)/'dummy-input';source.write_bytes(b'not a game; do not overwrite')
            target=source if kind=='same' else Path(d)/'alias'
            if kind=='symlink':target.symlink_to(source)
            if kind=='hardlink':target.hardlink_to(source)
            original=source.read_bytes()
            for script in SCRIPTS:
                with self.subTest(script=script):
                    p=subprocess.run(command(script,source,target),capture_output=True,text=True)
                    self.assertNotEqual(p.returncode,0);self.assertIn('Refusing to overwrite an input file',p.stderr);self.assertEqual(source.read_bytes(),original)
    def test_same_path(self):self.run_case('same')
    def test_symlink_alias(self):self.run_case('symlink')
    def test_hardlink_alias(self):self.run_case('hardlink')
    def test_distinct_output_reaches_input_validation(self):
        with tempfile.TemporaryDirectory()as d:
            source=Path(d)/'dummy-input';source.write_bytes(b'not a game');target=Path(d)/'output'
            for script in SCRIPTS:
                with self.subTest(script=script):
                    p=subprocess.run(command(script,source,target),capture_output=True,text=True)
                    self.assertNotEqual(p.returncode,0);self.assertNotIn('Refusing to overwrite',p.stderr);self.assertFalse(target.exists());self.assertEqual(source.read_bytes(),b'not a game')
if __name__=='__main__':unittest.main()
