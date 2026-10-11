#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Export hashes, addresses, counts and reachability metadata; never RAM/pixel/card bytes."""
import argparse
import hashlib
import json
import os
import re
from safe_output import reject_input_alias, write_json
from pathlib import Path
import tempfile

SLICES = {'scenario_prefix_4096': (0, 4096),
          'unit_initial_0x4a0': (0x8019a218 - 0x8019141c, 0x4a0),
          'state_head_0x10c': (0x8019b9c0 - 0x8019141c, 0x10c),
          'state_rows_0x534': (0x8019baca - 0x8019141c, 0x534)}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def summarize(label, directory):
    d = Path(directory)
    result = {'label': label, 'run': json.loads((d / 'run.json').read_text())}
    result['private_artifact_hashes'] = {f.name: digest(f.read_bytes()) for f in d.iterdir() if f.name in ['final.snapshot', 'new-card1.mcd', 'new-card2.mcd']}
    result['events'] = [json.loads(x) for x in (d / 'events.jsonl').read_text().splitlines()]
    result['writer_groups'] = []
    if (d / 'writers.jsonl').exists():
        for line in (d / 'writers.jsonl').read_text().splitlines():
            group = json.loads(line)
            group.pop('first_sample_u32', None)
            group.pop('last_sample_u32', None)
            group['timing'] = 'post-transfer' if group['cause'].startswith('DMA ') else 'pre-CPU-store'
            group['pc_ra_semantics'] = 'current CPU position, not DMA writer/caller' if group['cause'].startswith('DMA ') else 'writer PC and sampled RA; RA is not necessarily direct caller'
            result['writer_groups'].append(group)
    result['writer_groups'].sort(key=lambda x: (x['region'], x['pc'], x.get('ra', -1), x['width']))
    result['vm'] = json.loads((d / 'vm-summary.json').read_text()) if (d / 'vm-summary.json').exists() else None
    result['captures'] = []
    for meta in sorted(d.glob('*.json')):
        if not meta.with_suffix('.pixels').exists():
            continue
        capture = {'label': meta.stem, **json.loads(meta.read_text())}
        capture['pixels_sha256'] = digest(meta.with_suffix('.pixels').read_bytes())
        capture['ranges'] = {f.name[len(meta.stem) + 1:-6]: digest(f.read_bytes())
                             for f in sorted(d.glob(meta.stem + '-*.range'))}
        pool = d / (meta.stem + '-main_pool.range')
        if pool.exists():
            data = pool.read_bytes()
            capture['fixed_subslice_sha256'] = {k: digest(data[off:off + size])
                                                for k, (off, size) in SLICES.items()}
        result['captures'].append(capture)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', action='append', required=True, help='public-label=private-directory')
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    pairs = [x.split('=', 1) for x in a.run]
    protected = [f for _, d in pairs for f in Path(d).iterdir() if f.is_file()]
    output = a.output
    def guard():
        for source in protected:
            if output.resolve() == source.resolve() or (output.exists() and os.path.samefile(output, source)):
                raise ValueError('Output aliases an input')
    guard()
    before = {f: digest(f.read_bytes()) for f in protected}
    result = {'schema': 1, 'fixed_subslices': {k: {'base': 0x8019141c + off, 'length': size}
                                             for k, (off, size) in SLICES.items()},
              'runs': [summarize(label, d) for label, d in pairs]}
    if before != {f: digest(f.read_bytes()) for f in protected}:
        raise RuntimeError('Input changed during export')
    guard()
    pieces_dir = output.with_name(output.stem + '-runs')
    if pieces_dir.is_symlink():
        raise ValueError('Split output directory cannot be a symlink')
    pieces = []
    for run in result['runs']:
        label = run['label']
        if not re.fullmatch(r'[A-Za-z0-9_-]+', label):
            raise ValueError('Unsafe public run label')
        piece = pieces_dir / (label + '.json')
        reject_input_alias(piece, protected)
        pieces.append((piece, run))
    pieces_dir.mkdir(exist_ok=True)
    index = {'schema': 2, 'fixed_subslices': result['fixed_subslices'], 'runs': []}
    for piece, run in pieces:
        write_json(piece, run, protected)
        index['runs'].append({'label': run['label'], 'file': pieces_dir.name + '/' + piece.name,
                              'sha256': digest(piece.read_bytes())})
    write_json(output, index, protected)

if __name__ == '__main__':
    main()
