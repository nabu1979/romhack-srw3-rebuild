# SPDX-License-Identifier: MIT
"""Run frozen 28 synthetic tests in either recorded or repository layout.

No media is read or generated. Original builders remain byte-identical. The
harness only resolves a published source's flattened path (same pinned bytes)
and gives filesystem fixtures an isolated temporary directory.
"""
from pathlib import Path
import importlib.util
import sys
import tempfile
import unittest

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_reduced_media as b

def main():
    rel,digest=b.SOURCE_PINS['native_inspector']
    candidate=b.ROOT/rel
    if not candidate.exists():
        alternative=b.ROOT/'episode-title/index-cache-native-plan/inspect_native_plan.py'
        b.pinned_bytes(alternative,digest)
        b.SOURCE_PINS=dict(b.SOURCE_PINS,native_inspector=(alternative.relative_to(b.ROOT).as_posix(),digest))
    else:
        b.pinned_bytes(candidate,digest)
    spec=importlib.util.spec_from_file_location('synthetic_reduced_tests',HERE/'test_reduced_media.py')
    tests=importlib.util.module_from_spec(spec);spec.loader.exec_module(tests)
    with tempfile.TemporaryDirectory(prefix='srw3-media-source-tests-') as tmp:
        prior=b.MEDIA;b.MEDIA=Path(tmp);(b.MEDIA/'private').mkdir()
        try:
            suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(tests.old),
                unittest.defaultTestLoader.loadTestsFromTestCase(tests.ReducedTests)])
            if suite.countTestCases()!=28:raise ValueError("Exact frozen synthetic test count")
            result=unittest.TextTestRunner(verbosity=2).run(suite)
        finally:
            b.MEDIA=prior
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
