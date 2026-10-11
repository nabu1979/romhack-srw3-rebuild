# SPDX-License-Identifier: MIT
"""Recompute public evidence from exact local inputs, with no game execution."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from inspect_selector1 import inspect_bytes, safe_output, sha
from inspect_scene import inspect as inspect_scene
from inspect_map_header import inspect as inspect_map
from correlate_trace import inspect as inspect_trace

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe');p.add_argument('scenario');p.add_argument('map');p.add_argument('phase_directory')
    p.add_argument('--output',required=True);a=p.parse_args();root=Path(__file__).parent
    paths=[Path(a.exe),Path(a.scenario),Path(a.map)];data=[p.read_bytes() for p in paths]
    outputs={'structure-evidence.json':inspect_bytes(data[0],data[1]),
             'scene-evidence.json':inspect_scene(data[0],data[1]),
             'map-header-evidence.json':inspect_map(data[0],data[2]),
             'trace-correlation.json':inspect_trace(a.phase_directory)}
    for name,actual in outputs.items():
        if json.loads((root/name).read_text())!=actual:raise ValueError('Public evidence mismatch: '+name)
    rejected=[]
    for index,label in enumerate(['exe','scenario','map']):
        altered=bytearray(data[index]);altered[-1]^=1
        try:
            if index==2:inspect_map(data[0],bytes(altered))
            elif index==1:inspect_scene(data[0],bytes(altered))
            else:inspect_scene(bytes(altered),data[1])
        except ValueError:rejected.append(label)
        else:raise ValueError('Altered input was accepted')
    tests=[]
    for optimized in (False,True):
        cmd=[sys.executable,'-B']+(['-O'] if optimized else [])+['-m','unittest','discover','-s',str(root),'-p','test_*.py']
        r=subprocess.run(cmd,capture_output=True,text=True)
        if r.returncode:raise ValueError('Unit tests failed: '+r.stderr)
        if 'Ran 17 tests' not in r.stderr:raise ValueError('Unexpected test count')
        tests.append({'optimized':optimized,'methods':17,'passed':True})
    if any(sha(p.read_bytes())!=sha(b) for p,b in zip(paths,data)):raise RuntimeError('Input changed')
    report={'schema_version':1,'evidence_recomputed':list(outputs),'tests':tests,
            'in_memory_revision_mutations_rejected':rejected,
            'inputs_unchanged':True,'new_emulator_runs':0,
            'source_sha256':{p.name:sha(p.read_bytes()) for p in sorted(root.glob('*.py'))},
            'evidence_sha256':{name:sha((root/name).read_bytes()) for name in outputs},
            'public_policy':'Source, numeric/hash evidence and report only; no raw image, save, payload or full script'}
    safe_output(a.output,paths+list(root.glob('*.py'))+[root/n for n in outputs],report)
    print('PASS: four evidence recomputations; 17 tests in normal and -O; inputs unchanged')

if __name__=='__main__':main()
