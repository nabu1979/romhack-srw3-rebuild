#!/usr/bin/env python3
"""Synthetic staging-only regression tests; no compiler, game or real build IO."""
# SPDX-License-Identifier: MIT
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('arm_builder',Path(__file__).with_name('build_arm_trial.py'))
builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)

class Staging(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='srw-arm-staging-',dir='/tmp')
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name);self.normal=root/'normal';self.out=root/'trial'
        self.normal.mkdir();self.out.mkdir()
    def populate(self):
        for name in ('assets','bios','psx_execution'):
            (self.normal/name).mkdir();(self.normal/name/'sample.txt').write_text(name)
        mods=self.normal/'mods/bundled';mods.mkdir(parents=True)
        (mods/'manifest.toml').write_text('id = "synthetic-fixture"\n')
        (self.normal/'mods/selection.json').write_text('{"enabled": []}\n')
        for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):
            (self.normal/name).write_text('synthetic fixture\n')
    def snapshot(self):
        return {str(p.relative_to(self.normal)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in self.normal.rglob('*') if p.is_file()}
    def test_mods_is_real_independent_directory(self):
        self.populate();before=self.snapshot()
        report=builder.stage_runtime_inputs(self.normal,self.out)
        self.assertTrue((self.out/'mods').is_dir());self.assertFalse((self.out/'mods').is_symlink())
        source=self.normal/'mods/bundled/manifest.toml';copy=self.out/'mods/bundled/manifest.toml'
        self.assertEqual(source.read_bytes(),copy.read_bytes())
        self.assertNotEqual(source.stat().st_ino,copy.stat().st_ino)
        self.assertEqual(report['mods'],'independent directory copy')
        copy.write_text('trial-only edit\n')
        self.assertEqual(before,self.snapshot())
    def test_other_assets_keep_verified_symlink_behavior(self):
        self.populate();builder.stage_runtime_inputs(self.normal,self.out)
        for name in ('assets','bios','psx_execution'):
            self.assertTrue((self.out/name).is_symlink())
            self.assertEqual((self.out/name).resolve(),self.normal/name)
    def test_metadata_files_are_independent_copies(self):
        self.populate();builder.stage_runtime_inputs(self.normal,self.out)
        for name in ('game.toml','input.ini','SRW3_UI_Native_Prototype.execution.json'):
            self.assertFalse((self.out/name).is_symlink())
            self.assertEqual((self.out/name).read_bytes(),(self.normal/name).read_bytes())
            self.assertNotEqual((self.out/name).stat().st_ino,(self.normal/name).stat().st_ino)
    def test_absent_optional_inputs_do_not_create_links(self):
        self.assertEqual(builder.stage_runtime_inputs(self.normal,self.out),{})
        self.assertEqual(list(self.out.iterdir()),[])
    def test_existing_mods_is_not_overwritten(self):
        (self.normal/'mods').mkdir();(self.normal/'mods/new.txt').write_text('source')
        (self.out/'mods').mkdir();(self.out/'mods/existing.txt').write_text('keep')
        before=self.snapshot()
        with self.assertRaises(FileExistsError):builder.stage_runtime_inputs(self.normal,self.out)
        self.assertEqual((self.out/'mods/existing.txt').read_text(),'keep')
        self.assertFalse((self.out/'mods/new.txt').exists());self.assertEqual(before,self.snapshot())

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Staging)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report={'scope':'synthetic staging only; no real baseline, compiler or game changes',
        'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),
        'passed':result.wasSuccessful(),
        'helper_sha256':hashlib.sha256(Path(builder.__file__).read_bytes()).hexdigest()}
    Path(__file__).with_name('arm-staging-tests.json').write_text(json.dumps(report,indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful() else 1)
