# SPDX-License-Identifier: MIT
"""In-memory verifier corruption controls; no fixture copies or CPU execution."""
import hashlib
import argparse
import json
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROTOTYPE = HERE.parent / 'runtime-prototype'
sys.path.insert(0, str(PROTOTYPE))
from verify_probe import verify


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',required=True,type=Path);parser.add_argument('--run',required=True,type=Path);args=parser.parse_args()
    run,source=args.run,args.source
    paired = HERE.parent / 'dependencies/paired-input.json'
    original_text, original_bytes = Path.read_text, Path.read_bytes
    source_before = hashlib.sha256(source.read_bytes()).hexdigest()
    cases = [
        ('core_actual_differs', 'observed.json', lambda d: d['cores'][0].update(core=649)),
        ('tail_actual_differs', 'observed.json', lambda d: d['tail_returns'].__setitem__(0, 649)),
        ('frame_changed', 'observed.json', lambda d: d['cores'][0].update(frame_unchanged=False)),
        ('promised_register_changed', 'observed.json', lambda d: d['cores'][0].update(preserved_register_changes=['s3'])),
        ('reciprocal_register_changed', 'observed.json', lambda d: d['cores'][0].update(s2=0)),
        ('flow_actual_differs', 'observed.json', lambda d: d['flow'].update(raw_after_commit=851)),
        ('identity_count_incomplete', 'observed.json', lambda d: d.update(identity_checks=84)),
        ('completion_pc_differs', 'observed.json', lambda d: d.update(pc=d['pc'] + 4)),
        ('expected_manifest_changed', 'probe-manifest.json', lambda d: d['cases'][0].update(expected_core=649)),
        ('unsuccessful_run', 'run.json', lambda d: d.update(returncode=3)),
    ]
    rejected = []
    for name, filename, mutation in cases:
        def read_text(path, *args, **kwargs):
            value = original_text(path, *args, **kwargs)
            if path == run / filename:
                data = json.loads(value)
                mutation(data)
                return json.dumps(data)
            return value
        output = HERE / ('must_not_exist_' + name)
        if output.exists():
            raise ValueError('Unexpected pre-existing test output')
        with patch.object(Path, 'read_text', read_text):
            try:
                verify(source, paired, run, output)
            except ValueError as error:
                rejected.append({'control': name, 'rejected': True, 'message': str(error)})
            else:
                raise ValueError('Verifier accepted corruption: ' + name)
        if output.exists():
            raise ValueError('Verifier wrote output despite corruption: ' + name)

    def altered_fixture(path):
        value = original_bytes(path)
        if path == run / 'probe.exe':
            altered = bytearray(value)
            altered[0x800] ^= 1
            return bytes(altered)
        return value

    output = HERE / 'must_not_exist_fixture_change'
    if output.exists():
        raise ValueError('Unexpected pre-existing test output')
    with patch.object(Path, 'read_bytes', altered_fixture):
        try:
            verify(source, paired, run, output)
        except ValueError as error:
            rejected.append({'control': 'fixture_bytes_changed', 'rejected': True, 'message': str(error)})
        else:
            raise ValueError('Verifier accepted altered fixture')
    if output.exists():
        raise ValueError('Verifier wrote output despite altered fixture')
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_before:
        raise ValueError('Source changed')
    result = {'all_rejected_without_output': True, 'controls': rejected,
              'scope': 'Eleven in-memory fail-closed verifier controls; no new emulator cases, original writes, fixture copies, or subprocesses'}
    print(json.dumps(result,indent=2)+'\n',end='')



if __name__ == '__main__':
    main()
