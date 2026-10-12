# SPDX-License-Identifier: MIT
"""Read-only reclassification of one recorded cache A/B, standard library only.

Address ranges, source slices, values and event rows belong in the private spec
and private output. Public output contains aggregates/hashes only. A named owner
is NOT a safety mask; all changed bytes remain counted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

CHECKPOINTS = ('background-entry', 'before-title', 'title-return', 'event-call',
               'event-return', 'loop-setup', 'final')
RAM_BYTES = 2 * 1024 * 1024

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load_json(path):
    return json.loads(path.read_text())

def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]

def check_ranges(categories, length):
    ownership = {}
    for category in categories:
        need(category['name'] not in ownership, 'Duplicate category')
        ownership[category['name']] = []
    spans = []
    for category in categories:
        for lo, hi in category['ranges']:
            need(isinstance(lo, int) and isinstance(hi, int) and 0 <= lo < hi <= length,
                 'Invalid bounded range')
            spans.append((lo, hi, category['name']))
    spans.sort()
    need(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), 'Overlapping categories')
    return spans

def classify(a, b, categories):
    need(len(a) == len(b), 'RAM lengths differ')
    spans = check_ranges(categories, len(a))
    counts = {c['name']: 0 for c in categories}
    counts['unclassified'] = 0
    changes = []
    for address, (before, after) in enumerate(zip(a, b)):
        if before == after:
            continue
        category = next((name for lo, hi, name in spans if lo <= address < hi), 'unclassified')
        counts[category] += 1
        changes.append((address, before, after, category))
    need(sum(counts.values()) == len(changes), 'Difference accounting failed')
    return counts, changes

def grouped_ranges(changes):
    rows = []
    for address, before, after, category in changes:
        if rows and rows[-1]['end_exclusive'] == address and rows[-1]['category'] == category:
            rows[-1]['end_exclusive'] += 1
        else:
            rows.append({'start': address, 'end_exclusive': address + 1, 'category': category})
    return rows

def rotations(a, b):
    need(len(a) == len(b) and len(a) > 0, 'Rotation shape')
    return [n for n in range(len(a)) if a[n:] + a[:n] == b]

def analyze(exe_path, control, candidate, spec_path, prior_path):
    spec_bytes = spec_path.read_bytes()
    spec = json.loads(spec_bytes)
    exe = exe_path.read_bytes()
    need(sha(exe) == spec['exe_sha256'], 'Original source revision mismatch')
    need(exe[:8] == b'PS-X EXE', 'Original EXE header')
    base, length = struct.unpack_from('<II', exe, 24)
    need(len(exe) == length + 2048, 'Original EXE length')
    source_witnesses = []
    for source in spec['source_spans']:
        lo, hi = source['start'] - base + 2048, source['end'] - base + 2048
        need(2048 <= lo < hi <= len(exe), 'Source span bounds')
        need(sha(exe[lo:hi]) == source['sha256'], 'Source span mismatch')
        source_witnesses.append({'name': source['name'], 'sha256': source['sha256']})
    prior = load_json(prior_path)
    prior_counts = {r['boundary']: r['different_bytes'] for r in
                    prior['equivalence']['full_ram_difference_classifications']}
    public, private = [], []
    hashes = []
    for stem in CHECKPOINTS:
        a, b = [(d / (stem + '.ram')).read_bytes() for d in (control, candidate)]
        need(len(a) == len(b) == RAM_BYTES, 'Complete RAM checkpoint required')
        for name, data in [('control', a), ('candidate', b)]:
            need(sha(data) == spec['checkpoint_sha256'][stem][name], 'Checkpoint identity mismatch')
        ma, mb = [load_json(d / (stem + '.json')) for d in (control, candidate)]
        counts, changes = classify(a, b, spec['categories'])
        need(len(changes) == prior_counts[stem], 'Prior whole-RAM count changed')
        cursors = [[u32(r, off) for off in spec['gpu_queue']['cursors']] for r in (a, b)]
        need(all(0 <= x[0] < 64 and x[0] == x[1] for x in cursors), 'Software GPU queue not empty')
        callbacks = [[u32(r, spec['gpu_queue']['base'] + 96 * i) for i in range(64)] for r in (a, b)]
        need(all(set(c) <= set(spec['gpu_queue']['allowed_callbacks']) for c in callbacks),
             'Unexpected queued callback residue')
        need(all(u32(r, spec['interrupt_stack']['saved_sp_slot']) == spec['interrupt_stack']['top']
                 for r in (a, b)), 'Registered alternate-stack top changed')
        delta = ma['frame'] - mb['frame']
        clock_delta = u32(a, spec['vblank_counter']) - u32(b, spec['vblank_counter'])
        need(delta == clock_delta, 'Checkpoint frame/counter offset mismatch')
        kernel_match = all(u32(r, spec['correlated_kernel_word']) == u32(r, spec['vblank_counter'])
                           for r in (a, b))
        need(kernel_match, 'Low-RAM correlation changed')
        palette_rotations = []
        for offset, count in spec['palette_groups']:
            x, y = [list(struct.unpack_from('<' + str(count) + 'H', r, offset)) for r in (a, b)]
            options = rotations(x, y)
            need(options, 'Palette group is not a cyclic permutation')
            palette_rotations.append(options)
        public.append({'checkpoint': stem, 'different_bytes': len(changes), 'counts': counts,
                       'gpu_software_queue_empty_in_both': True,
                       'only_two_source_identified_gpu_callback_types': True,
                       'frame_and_vblank_delta': delta,
                       'three_palette_groups_are_cyclic_permutations': True,
                       'palette_group_lengths': [count for _, count in spec['palette_groups']]})
        hashes.append({'checkpoint': stem, 'control': sha(a), 'candidate': sha(b)})
        private.append({'checkpoint': stem, 'ranges': grouped_ranges(changes),
                        'changed_bytes': [{'address': p, 'control': x, 'candidate': y, 'category': c}
                                          for p, x, y, c in changes],
                        'gpu_cursors': cursors, 'gpu_callback_values': callbacks,
                        'palette_rotation_offsets': palette_rotations})
    report = {'schema': 'srw3-index-cache-difference-classification-v1',
              'verdict': 'OWNERSHIP_PARTLY_RESOLVED; NO_BLANKET_RAM_SAFETY_OR_FULL_EQUIVALENCE_CLAIM',
              'emulator_launches': 0, 'input_mutations': 0,
              'classification_is_not_a_safety_mask': True,
              'checkpoints': public, 'source_witnesses': source_witnesses,
              'checkpoint_sha256': hashes, 'private_spec_sha256': sha(spec_bytes),
              'original_exe_sha256': sha(exe), 'prior_evidence_sha256': sha(prior_path.read_bytes()),
              'limitations': spec['public_limitations']}
    return report, {'schema': report['schema'], 'checkpoints': private,
                    'classification_spec': spec}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('exe', 'control', 'candidate', 'spec', 'prior', 'output', 'private-output'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    need(not args.output.exists() and not args.private_output.exists(), 'Fresh outputs required')
    result, detail = analyze(args.exe, args.control, args.candidate, args.spec, args.prior)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    args.private_output.write_text(json.dumps(detail, indent=2) + '\n')
    print(result['verdict'])
