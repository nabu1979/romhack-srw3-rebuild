# SPDX-License-Identifier: MIT
"""Negative controls use dummy bytes and never a game image."""
import argparse
import json
import tempfile
from pathlib import Path
from build_probe import build
from safe_outputs import reject_output_aliases


def run():
    passed=[]
    for name in ('probe.exe','probe-manifest.json','probe-cases.lua'):
        for mode in ('same_path','symlink','hardlink'):
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory); out=root/'output'; out.mkdir()
                src=out/name if mode=='same_path' else root/'source.bin'
                original=b'owned dummy input; not executable'; src.write_bytes(original)
                if mode=='symlink': (out/name).symlink_to(src)
                if mode=='hardlink': (out/name).hardlink_to(src)
                try: build(src,out)
                except ValueError as exc: assert 'aliases an input' in str(exc)
                else: raise AssertionError('Output alias was accepted')
                assert src.read_bytes()==original
                passed.append(name+':'+mode)
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory); a=root/'a'; b=root/'b'; a.write_bytes(b'dummy'); b.hardlink_to(a)
        try: reject_output_aliases([], [a,b])
        except ValueError: pass
        else: raise AssertionError('Output/output hardlink accepted')
        passed.append('output_output_hardlink')
    return dict(all_passed=True,negative_guard_checks=len(passed),checks=passed,dummy_only=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);a=p.parse_args()
    text=json.dumps(run(),indent=2)+'\n'
    if a.output:a.output.write_text(text)
    else: print(text,end='')
