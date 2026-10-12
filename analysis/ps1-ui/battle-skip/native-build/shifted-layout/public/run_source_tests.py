# SPDX-License-Identifier: MIT
"""Run unchanged shifted synthetic suites in working or published source layout.

Only the pinned native-inspector location and disposable filesystem-fixture root
are adapted. No private game input is searched, no media is generated, and the
frozen loader/builder/verifiers are not changed. Loader integrated cases remain
explicitly skipped because this adapter never supplies private-base.
"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_shifted_media as b


def load(name,filename):
    spec=importlib.util.spec_from_file_location(name,HERE/filename)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def main():
    rel,digest=b.SOURCE_PINS['native_inspector']
    candidate=b.ROOT/rel
    if not candidate.exists():
        candidate=b.ROOT/'episode-title/index-cache-native-plan/inspect_native_plan.py'
        b.pinned_bytes(candidate,digest)
        b.SOURCE_PINS=dict(b.SOURCE_PINS,native_inspector=(candidate.relative_to(b.ROOT).as_posix(),digest))
    else:
        b.pinned_bytes(candidate,digest)
    resolved=candidate.relative_to(b.ROOT).as_posix()
    with tempfile.TemporaryDirectory(prefix='srw3-shifted-source-tests-') as tmp:
        original=b.MEDIA;b.MEDIA=Path(tmp);(b.MEDIA/'private').mkdir()
        try:
            media=load('shifted_media_source_tests','verify_shifted_media.py')
            output=io.StringIO()
            with contextlib.redirect_stdout(output):media.main()
            media_result=json.loads(output.getvalue())
            b.need(media_result['passed'] and media_result['test_methods']==28,'Exact shifted media test count')
        finally:
            b.MEDIA=original
    loader=load('shifted_loader_source_tests','verify_shifted_loader.py')
    loader_result=loader.verify(None)
    b.need(loader_result['passed'] and loader_result['synthetic_test_methods']==19,'Exact shifted loader test count')
    b.need(loader_result['integrated'].get('skipped') is True,'Private integrated cases must not run')
    result=dict(schema='srw3-square-shifted-source-only-validation-v1',passed=True,
        media_test_methods=28,loader_test_methods=19,
        loader_full_case_count=len(loader_result['synthetic_full_cases']),
        loader_reduced_case_count=len(loader_result['synthetic_reduced_cases']),
        integrated_private_cases=loader_result['integrated'],
        native_inspector_relative_path=resolved,native_inspector_sha256=digest,
        adapter_source_sha256=b.sha(Path(__file__).read_bytes()),
        unchanged_suite_source_sha256={name:b.sha((HERE/name).read_bytes())for name in
            ('loader.py','build_shifted_media.py','verify_shifted_media.py','verify_shifted_loader.py')},
        game_inputs_read=False,new_game_runs=0,media_outputs=0,
        filesystem_fixtures_in_temporary_directory=True)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
