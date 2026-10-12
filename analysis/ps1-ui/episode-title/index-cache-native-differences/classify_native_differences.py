# SPDX-License-Identifier: MIT
"""Reclassify a completed native A/B from private source/range evidence.

Read-only inputs. Public output contains aggregate counts, checks and hashes.
Every changed byte, physical address, game value and event detail stays private.
Ownership and correlation do not establish harmlessness or full equivalence.
"""
import argparse
from collections import Counter, defaultdict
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


def read_json(path):
    return json.loads(Path(path).read_text())


def word(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def ranges(categories, length, exclusive=False):
    names = [c['name'] for c in categories]
    need(len(set(names)) == len(names), 'Duplicate category')
    spans = []
    for category in categories:
        for lo, hi in category['ranges']:
            need(type(lo) is type(hi) is int and 0 <= lo < hi <= length,
                 'Invalid bounded range')
            spans.append((lo, hi, category['name']))
    if exclusive:
        ordered = sorted(spans)
        need(all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:])),
             'Overlapping source owners')
    return spans


def physical_stack_interval(first, last_exclusive, length=RAM_BYTES):
    need(type(first) is type(last_exclusive) is int and 0 <= first < last_exclusive <= 1 << 32, 'Invalid recorded stack interval')
    need(type(length) is int and length > 0 and length & (length - 1) == 0, 'Power-of-two RAM length required')
    lo = first & (length - 1)
    hi = lo + last_exclusive - first
    need(0 <= lo < hi <= length, 'Recorded stack interval crosses physical RAM boundary')
    return [lo, hi]


def owner(address, spans, fallback):
    return next((name for lo, hi, name in spans if lo <= address < hi), fallback)


def classify(a, b, coarse, refined):
    need(len(a) == len(b), 'RAM lengths differ')
    coarse_spans = ranges(coarse, len(a))
    refined_spans = ranges(refined, len(a))
    original = {x['name']: 0 for x in coarse}
    original['other_unclassified'] = 0
    counts = {x['name']: 0 for x in refined}
    counts['other_owner_unclassified'] = 0
    matrix = defaultdict(Counter)
    changed = []
    for address, (before, after) in enumerate(zip(a, b)):
        if before == after:
            continue
        old = owner(address, coarse_spans, 'other_unclassified')
        new = owner(address, refined_spans, 'other_owner_unclassified')
        original[old] += 1
        counts[new] += 1
        matrix[old][new] += 1
        changed.append((address, before, after, old, new))
    n = len(changed)
    need(sum(original.values()) == sum(counts.values()) == n,
         'Whole-RAM accounting mismatch')
    need(sum(sum(row.values()) for row in matrix.values()) == n,
         'Transition accounting mismatch')
    return original, counts, {k: dict(v) for k, v in matrix.items()}, changed


def rotations(a, b):
    need(len(a) == len(b) and len(a) > 0, 'Invalid rotation shape')
    return [i for i in range(len(a)) if a[i:] + a[:i] == b]


def grouped(changed):
    result = []
    for address, _, _, old, new in changed:
        if result and result[-1]['end_exclusive'] == address and result[-1]['native_category'] == old and result[-1]['owner_category'] == new:
            result[-1]['end_exclusive'] += 1
        else:
            result.append({'start': address, 'end_exclusive': address + 1,
                           'native_category': old, 'owner_category': new})
    return result


def checkpoint_conditions(a, b, ma, mb, spec):
    gpu = spec['gpu_queue']
    cursors = [[word(r, p) for p in gpu['cursors']] for r in (a, b)]
    callbacks = [[word(r, gpu['base'] + gpu['stride'] * i)
                  for i in range(gpu['slots'])] for r in (a, b)]
    empty = all(0 <= v[0] < gpu['slots'] and v[0] == v[1] for v in cursors)
    known = all(set(v) <= set(gpu['allowed_callbacks']) for v in callbacks)
    frame_delta = ma['frame'] - mb['frame']
    vblank_delta = word(a, spec['vblank_counter']) - word(b, spec['vblank_counter'])
    correlated = all(word(r, spec['correlated_kernel_word']) == word(r, spec['vblank_counter']) for r in (a, b))
    stack = all(word(r, spec['interrupt_stack']['saved_sp_slot']) == spec['interrupt_stack']['top'] for r in (a, b))
    palette = []
    for offset, count in spec['palette_groups']:
        x, y = [list(struct.unpack_from('<' + str(count) + 'H', r, offset)) for r in (a, b)]
        palette.append(rotations(x, y))
    derived_palette = []
    for offset, count in spec.get('derived_palette_groups', []):
        x, y = [list(struct.unpack_from('<' + str(count) + 'H', r, offset)) for r in (a, b)]
        derived_palette.append(rotations(x, y))
    public = {'gpu_software_queue_empty_in_both': empty,
              'gpu_residue_callbacks_are_source_identified': known,
              'frame_delta': frame_delta, 'vblank_delta': vblank_delta,
              'frame_delta_equals_vblank_delta': frame_delta == vblank_delta,
              'frame_delta_minus_vblank_delta': frame_delta - vblank_delta,
              'low_ram_word_equals_vblank_in_both': correlated,
              'registered_interrupt_stack_top_unchanged': stack,
              'palette_group_lengths': [n for _, n in spec['palette_groups']],
              'palette_groups_are_exact_cyclic_permutations': all(palette),
              'derived_palette_groups_are_exact_cyclic_permutations': bool(derived_palette) and all(derived_palette),
              'metadata_different_state_field_names': [k for k in sorted(set(ma.get('state', {})) | set(mb.get('state', {}))) if ma.get('state', {}).get(k) != mb.get('state', {}).get(k)]}
    detail = {'gpu_cursors': cursors, 'gpu_callback_values': callbacks,
              'palette_rotation_offsets': palette, 'derived_palette_rotation_offsets': derived_palette}
    return public, detail


def analyze(exe_path, control, candidate, spec_path, prior_path, build_path):
    paths = [Path(x) for x in (exe_path, control, candidate, spec_path, prior_path, build_path)]
    exe_path, control, candidate, spec_path, prior_path, build_path = paths
    spec_bytes, prior_bytes, build_bytes = [p.read_bytes() for p in (spec_path, prior_path, build_path)]
    spec, prior, build = [json.loads(x) for x in (spec_bytes, prior_bytes, build_bytes)]
    need(sha(prior_bytes) == spec['native_comparison_sha256'], 'Native comparison identity mismatch')
    need(sha(build_bytes) == spec['native_build_sha256'], 'Native build identity mismatch')
    need(prior['schema'] == 'srw3-native-index-ab-comparison-v1', 'Native comparison schema')
    need(prior['verdict'].startswith('PASS'), 'Native observation comparison not accepted')
    for mode, directory in [('control', control), ('candidate', candidate)]:
        need(sha((directory / 'events.jsonl').read_bytes()) == spec['trace_sha256'][mode] == prior['trace_sha256'][mode], 'Native source trace identity mismatch')
    exe = exe_path.read_bytes()
    need(sha(exe) == spec['exe_sha256'], 'Original source revision mismatch')
    need(exe[:8] == b'PS-X EXE', 'Original EXE header')
    base, length = struct.unpack_from('<II', exe, 24)
    need(len(exe) == length + 2048, 'Original EXE length')
    ranges(spec['source_categories'], RAM_BYTES, exclusive=True)
    need(spec['source_categories'] == [x for x in spec['refined_categories'] if x['name'] in {c['name'] for c in spec['source_categories']}], 'All source owner ranges retained unchanged')
    witnesses = []
    for span in spec['source_spans']:
        lo, hi = span['start'] - base + 2048, span['end'] - base + 2048
        need(2048 <= lo < hi <= len(exe), 'Source span bounds')
        need(sha(exe[lo:hi]) == span['sha256'], 'Original source span mismatch')
        witnesses.append({'name': span['name'], 'sha256': span['sha256']})
    original_exe = Path(build['control']['exe']).read_bytes()
    candidate_exe = Path(build['candidate']['exe']).read_bytes()
    for mode, data in [('control', original_exe), ('candidate', candidate_exe)]:
        need(sha(data) == build[mode]['sha256']['exe'], 'Built executable identity mismatch')
        image_base = word(data, 24)
        for span in spec['source_spans']:
            start = span['start'] - image_base + 2048
            need(sha(data[start:start + span['end'] - span['start']]) == span['sha256'], 'Native built executable changed source witness')
    for basis in spec.get('additional_owner_evidence', []):
        need(sha(Path(basis['path']).read_bytes()) == basis['sha256'], 'Additional owner evidence identity mismatch')
    native = spec['native']
    need([physical_stack_interval(*row) for row in native['raw_native_stack_ranges']] == native['corrected_native_stack_ranges'], 'Recorded stack exclusive end mismatch')
    need(native['reserved_bytes'] == 2048 and native['metadata_bytes'] == native['tail_bytes'] == 64, 'Native reserved owner structure')
    need(native['helper_bytes'] == build['helper']['bytes'] and native['copy_bytes'] == build['helper']['copy_bytes'], 'Native helper structure mismatch')
    need(native['metadata_bytes'] + native['copy_bytes'] + native['tail_bytes'] == native['reserved_bytes'], 'Reserved owner byte total')
    need(native['helper_bytes'] + native['padding_bytes'] == native['copy_bytes'], 'Code/padding byte total')
    need(native['hook_word_slots'] * 4 == native['hook_word_storage_bytes'], 'Hook word extent')
    need(native['candidate_heap_base'] - native['control_heap_base'] == native['control_heap_size'] - native['candidate_heap_size'] == native['reserved_bytes'], 'Native bounded heap shift')
    prior_rows = {x['boundary']: x for x in prior['equivalence']['full_ram_differences']}
    need(set(prior_rows) == set(CHECKPOINTS), 'Exactly seven native comparison checkpoints')
    public_rows, private_rows, hashes = [], [], []
    for stem in CHECKPOINTS:
        a, b = [(d / (stem + '.ram')).read_bytes() for d in (control, candidate)]
        need(len(a) == len(b) == RAM_BYTES, 'Complete RAM checkpoint required')
        meta_bytes = [(d / (stem + '.json')).read_bytes() for d in (control, candidate)]
        ma, mb = [json.loads(x) for x in meta_bytes]
        for mode, data, meta in [('control', a, meta_bytes[0]), ('candidate', b, meta_bytes[1])]:
            need(sha(data) == spec['checkpoint_sha256'][stem][mode], 'Checkpoint identity mismatch')
            need(sha(meta) == spec['metadata_sha256'][stem][mode], 'Metadata identity mismatch')
            need(sha(data) == prior_rows[stem][mode + '_sha256'], 'Native comparison checkpoint mismatch')
            for span in spec['source_spans']:
                lo = span['start'] & (RAM_BYTES - 1)
                need(sha(data[lo:lo + span['end'] - span['start']]) == span['sha256'], 'Runtime changed ownership source witness')
        actual_hook_changes = 0
        for slot in native['hook_words']:
            need(word(a, slot['offset']) == slot['control'] and word(b, slot['offset']) == slot['candidate'], 'Native hook word mismatch')
            actual_hook_changes += sum(x != y for x, y in zip(a[slot['offset']:slot['offset']+4], b[slot['offset']:slot['offset']+4]))
        need(actual_hook_changes == native['expected_hook_changed_bytes'], 'Native actual hook-byte count')
        helper_lo = native['helper_offset']
        need(sha(b[helper_lo:helper_lo + native['helper_bytes']]) == build['helper']['sha256'], 'Native runtime helper identity')
        need(not any(b[helper_lo + native['helper_bytes']:helper_lo + native['copy_bytes']]), 'Native padding changed')
        need(not any(b[native['tail_offset']:native['tail_offset'] + native['tail_bytes']]), 'Native tail guard changed')
        old, counts, transition, changed = classify(a, b, spec['native_categories'], spec['refined_categories'])
        need(old == prior_rows[stem]['category_counts'], 'Native original category counts changed')
        need(len(changed) == prior_rows[stem]['different_bytes'], 'Whole-RAM difference count changed')
        checks, condition_details = checkpoint_conditions(a, b, ma, mb, spec)
        public_rows.append({'checkpoint': stem, 'different_bytes': len(changed),
                            'native_category_counts': old, 'owner_category_counts': counts,
                            'native_to_owner_counts': transition, 'source_witnesses_unchanged_in_both_ram': True,
                            'native_hook_actual_changed_bytes': actual_hook_changes, **checks})
        private_rows.append({'checkpoint': stem, 'ranges': grouped(changed),
                             'changed_bytes': [{'address': p, 'control': x, 'candidate': y, 'native_category': old, 'owner_category': new} for p, x, y, old, new in changed], **condition_details})
        hashes.append({'checkpoint': stem, 'control': sha(a), 'candidate': sha(b)})
    summary = {key: native[key] for key in ('reserved_bytes', 'metadata_bytes', 'helper_bytes', 'padding_bytes', 'tail_bytes', 'hook_word_slots', 'hook_word_storage_bytes', 'expected_hook_changed_bytes', 'exe_header_changed_bytes', 'exe_pre_append_changed_bytes', 'legacy_native_stack_empty_range_count')}
    summary.update({'heap_base_increase_bytes': native['candidate_heap_base'] - native['control_heap_base'], 'heap_size_decrease_bytes': native['control_heap_size'] - native['candidate_heap_size'], 'heap_end_unchanged': native['control_heap_base'] + native['control_heap_size'] == native['candidate_heap_base'] + native['candidate_heap_size']})
    clock_offsets = sorted({row['frame_delta_minus_vblank_delta'] for row in public_rows})
    result = {'schema': 'srw3-native-index-owner-classification-v1',
              'verdict': 'ALL_DIFFERENCES_RETAINED; SOURCE_OWNERSHIP_PARTLY_RESOLVED; NO_FULL_EQUIVALENCE',
              'emulator_launches': 0, 'input_mutations': 0,
              'classification_is_not_a_safety_mask': True,
              'checkpoints': public_rows, 'native_storage_summary': summary,
              'frame_vblank_relation': {'observed_delta_offsets': clock_offsets,
                                        'same_offset_at_all_seven_checkpoints': len(clock_offsets) == 1,
                                        'initialization_epoch_causation_proven': False,
                                        'values_normalized_or_differences_removed': False},
              'source_witnesses': witnesses, 'checkpoint_sha256': hashes,
              'original_exe_sha256': sha(exe), 'private_spec_sha256': sha(spec_bytes),
              'native_comparison_sha256': sha(prior_bytes), 'native_build_sha256': sha(build_bytes),
              'prior_owner_spec_sha256': spec['prior_owner_spec_sha256'],
              'additional_owner_evidence': [{'name': x['name'], 'sha256': x['sha256']} for x in spec.get('additional_owner_evidence', [])],
              'trace_sha256': spec['trace_sha256'],
              'limitations': spec['public_limitations']}
    return result, {'schema': result['schema'], 'checkpoints': private_rows, 'classification_spec': spec}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('exe', 'control', 'candidate', 'spec', 'prior', 'build', 'output', 'private-output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    need(not args.output.exists() and not args.private_output.exists(), 'Fresh outputs required')
    need(args.private_output.parent.name == 'private', 'Private detail output required')
    result, detail = analyze(args.exe, args.control, args.candidate, args.spec, args.prior, args.build)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    args.private_output.write_text(json.dumps(detail, indent=2) + '\n')
    print(result['verdict'])


if __name__ == '__main__':
    main()
