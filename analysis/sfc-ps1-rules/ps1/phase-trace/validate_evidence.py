#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent hash-chain, observer-version and half-open interval checks."""
import argparse
import hashlib
import json
from pathlib import Path
from safe_output import reject_input_alias, write_json


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def read_evidence(path):
    path = Path(path)
    index = json.loads(path.read_text())
    if index.get('schema') == 1:
        return index, [path]
    checked(index.get('schema') == 2, 'Unsupported evidence schema')
    protected = [path]
    runs = []
    for item in index['runs']:
        piece = (path.parent / item['file']).resolve(strict=True)
        checked(piece.is_relative_to(path.parent.resolve()), 'Evidence piece escapes its directory')
        checked(digest(piece) == item['sha256'], 'Evidence piece hash mismatch')
        run = json.loads(piece.read_text())
        checked(run['label'] == item['label'], 'Evidence label mismatch')
        runs.append(run)
        protected.append(piece)
    return {'schema': 1, 'fixed_subslices': index['fixed_subslices'], 'runs': runs}, protected


def validate(data, observer_sha):
    runs = data['runs']
    checked(len(runs) == 18, 'Expected the bounded 18-slice trace')
    versions = []
    for run in runs:
        checked(run['run']['inputs_unchanged'] and run['run']['returncode'] == 0
                and not run['run']['timed_out'], 'A run is incomplete or changed inputs')
        if 'observer_sha256' in run['run']:
            checked(run['run']['observer_sha256'] == observer_sha, 'Observer source mismatch')
            versions.append(run['label'])
    links = []
    for previous, current in zip(runs, runs[1:]):
        old = previous['private_artifact_hashes']['final.snapshot']
        metadata = current['run']
        new = metadata['input_sha256']['snapshot'] if 'input_sha256' in metadata else metadata['input_hashes'][3]
        checked(old == new, 'Snapshot lineage mismatch')
        end = next(c for c in previous['captures'] if c['label'] == 'final')
        start = next(c for c in current['captures'] if c['label'] == 'initial')
        common = set(end['ranges']) & set(start['ranges'])
        checked(len(common) >= 6, 'Too few common boundary ranges')
        checked(all(end['ranges'][k] == start['ranges'][k] for k in common), 'Restored RAM differs')
        links.append({'previous': previous['label'], 'next': current['label'],
                      'snapshot_hash_matches': True, 'matching_named_range_hashes': len(common)})
    kinds = {}
    for r in runs:
        for e in r['events']:
            kinds[e['kind']] = kinds.get(e['kind'], 0) + 1
    for required in ['original_entry', 'main_entry', 'main_clear', 'scenario_read', 'save_pack', 'load_read', 'unpack']:
        checked(kinds.get(required, 0) > 0, 'Missing reachability: ' + required)
    natural = runs[0]
    dma = [g for g in natural['writer_groups'] if g['region'] == 'main_pool' and g['cause'] == 'DMA channel 3 write']
    checked(len(dma) == 1, 'Unexpected natural scenario DMA group shape')
    d = dma[0]
    checked((d['count'], d['width'], d['min_address'], d['max_address']) == (7, 2048, 0x19141c, 0x19441b), 'Natural DMA aggregate changed')
    checked(d['count'] * d['width'] == 14336 and d['max_address'] + 1 - d['min_address'] == 12288, 'DMA arithmetic')
    dialogue = runs[3]
    gpu = [g for g in dialogue['writer_groups'] if g['cause'] == 'DMA channel 2 write'
           and g['first_address'] == 0x1c0000 and g['width'] == 0xd400]
    checked(len(gpu) == 2 and {g['region'] for g in gpu} == {'save_input', 'save_output'}, 'Expected two subscriptions to one GPU transfer')
    checked(all(g['count'] == 1 and g['first_frame'] == 1076 and g['last_frame'] == 1076 for g in gpu), 'GPU callback identity mismatch')
    checked(len({(g['pc'], g['ra'], g['first_address'], g['width'], g['first_frame']) for g in gpu}) == 1, 'GPU callback identities differ')
    transfer = (0x1c0000, 0x1c0000 + 0xd400)
    gap = (0x1c1e80, 0x1c6000)
    intersection = max(0, min(transfer[1], gap[1]) - max(transfer[0], gap[0]))
    checked(intersection == 0x4180 == 16768, 'Gap intersection mismatch')
    checked((0x801c1e80 & 0x1fffff, 0xa01c6000 & 0x1fffff) == gap, 'RAM alias conversion')
    save = runs[11]
    checked(save['run']['input_sha256']['card1'] != save['private_artifact_hashes']['new-card1.mcd'], 'Disposable save card did not change')
    checked(save['run']['input_sha256']['card2'] == save['private_artifact_hashes']['new-card2.mcd'], 'Unexpected second-card change')
    load = runs[16]
    order = [e['kind'] for e in load['events'] if e['kind'] in ['load_read', 'unpack', 'scenario_read']]
    checked(order == ['load_read', 'unpack', 'scenario_read'], 'Load phase order')
    checked(all(e['selector'] == 1 for e in load['events'] if e['kind'] != 'observer_armed'), 'Load selector changed')
    save_final = next(c for c in save['captures'] if c['label'] == 'final')
    load_final = next(c for c in load['captures'] if c['label'] == 'final')
    compared = ['state_head_0x10c', 'state_rows_0x534']
    checked(all(save_final['fixed_subslice_sha256'][k] == load_final['fixed_subslice_sha256'][k] for k in compared), 'Saved/load state slices differ')
    result_writes = [(r['label'], g['region'], g['pc'], g['count']) for r in runs[1:]
                     for g in r['writer_groups'] if g['region'].startswith('result')]
    return {'checks_passed': True, 'successful_slices': len(runs), 'current_observer_hash_verified_slices': versions,
            'snapshot_links': links, 'boundary_range_hash_equalities': sum(x['matching_named_range_hashes'] for x in links),
            'phase_entry_counts': kinds, 'natural_scenario_dma': {'notifications': 7, 'width_each': 2048,
            'count_times_width': 14336, 'bounding_span': 12288, 'unique_covered_bytes': None},
            'gpu_transfer': {'deduplicated_notifications': 1, 'overlapping_subscriptions': 2,
            'physical_half_open': transfer, 'gap_overlap_bytes': intersection},
            'game_save_card1_changed': True, 'load_entry_order': order,
            'save_after_vs_load_after_matching_fixed_slices': compared,
            'result_field_write_groups_after_bootstrap': result_writes,
            'result_watch_coverage': {'monitored_slices': [r['label'] for r in runs if any('result_special' in c['ranges'] for c in r['captures'])],
            'not_monitored_slices': [r['label'] for r in runs if not any('result_special' in c['ranges'] for c in r['captures'])]},
            'negative_conclusions': ['No proof of unused RAM from missing callbacks.',
            'No distinct-scenario selector transition established.',
            'No result enqueue or exactly-once apply proof.']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence', type=Path, default=Path(__file__).with_name('evidence.json'))
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    observer = Path(__file__).with_name('observe_phase.lua')
    data, pieces = read_evidence(a.evidence)
    protected = pieces + [observer, Path(__file__)]
    reject_input_alias(a.output, protected)
    before = [digest(x) for x in protected]
    result = validate(data, digest(observer))
    checked(before == [digest(x) for x in protected], 'Input changed during validation')
    write_json(a.output, result, protected)
    print('validated', result['successful_slices'], 'slices;', result['boundary_range_hash_equalities'], 'boundary hash equalities')

if __name__ == '__main__':
    main()
