# SPDX-License-Identifier: MIT
"""Correlate existing public writer groups only; this does not run a game."""
import argparse
import json
from pathlib import Path
from inspect_selector1 import safe_output, sha

COMMIT='ba21c5f3e4dbc7838f7eacfd639a3c78d197323e'
ROOT='https://github.com/nabu1979/romhack-srw3-rebuild/blob/'+COMMIT+'/analysis/sfc-ps1-rules/ps1/phase-trace/evidence-runs/'
RANGES={'C7_consumer':(0x800b4f00,0x800b4f68),'C7_pair_builder':(0x800b7f88,0x800b80e8),
        'CA01':(0x800c6108,0x800c6288),'CA02':(0x800c6288,0x800c6418),
        'CA02_builder':(0x800c7250,0x800c73f0),'CA01_existing':(0x800c7524,0x800c763c)}

def inspect(directory):
    paths=sorted(Path(directory).glob('*.json'))
    if len(paths)!=18:raise ValueError('Expected 18 fixed evidence slices')
    matches=[];sources=[]
    for path in paths:
        raw=path.read_bytes();d=json.loads(raw)
        sources.append({'file':path.name,'sha256':sha(raw),'url':ROOT+path.name})
        for g in d['writer_groups']:
            if g.get('timing')!='pre-CPU-store':continue
            hit=[]
            for key in ('pc','ra'):
                value=g.get(key)
                if isinstance(value,int):
                    for name,(a,z) in RANGES.items():
                        if a<=value<z:hit.append(key+':'+name)
            if hit:
                matches.append({'source':path.name,'match':hit,'writer_pc':hex(g['pc']),
                    'sampled_ra':hex(g['ra']),'count':g['count'],'region':g['region'],
                    'first_frame':g['first_frame'],'last_frame':g['last_frame']})
    expectations={('04-dialogue-1.json','0x800b807c'):11,
                  ('04-dialogue-1.json','0x800b808c'):11,
                  ('05-map-arrival.json','0x800c73ac'):16,
                  ('05-map-arrival.json','0x800c61ec'):9,
                  ('05-map-arrival.json','0x800c6234'):1}
    for key,count in expectations.items():
        rows=[r for r in matches if (r['source'],r['writer_pc'])==key]
        if len(rows)!=1 or rows[0]['count']!=count:raise ValueError('Existing trace comparison changed')
    return {'source_commit':COMMIT,'sources':sources,'matched_writer_groups':matches,
            'stronger_evidence':'Writer PCs inside C7 pair-builder and CA01/CA02 builder spans establish routine reachability in these existing slices.',
            'count_comparison':{'C7_pair_builder_writes_each':11,'CA02_builder_writes':16,
                'CA01_writes':9,'CA01_mode_80_writes':1},
            'limits':['Only PC inside a routine is direct writer-routine evidence; sampled RA alone is not necessarily a direct caller',
                      'Write counts are not deduplicated command invocations or independent unit identities',
                      'No VM script PC or operands were retained per writer; no individual candidate C7 record or placement ID is proved executed',
                      'No new run, save or memory mutation']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence_directory');p.add_argument('--output',required=True)
    a=p.parse_args();paths=list(Path(a.evidence_directory).glob('*.json'))
    before={p:sha(p.read_bytes()) for p in paths};report=inspect(a.evidence_directory)
    if any(sha(p.read_bytes())!=h for p,h in before.items()):raise RuntimeError('Source changed')
    safe_output(a.output,paths,report);print('PASS: existing trace correlation, no new execution')

if __name__=='__main__':main()
