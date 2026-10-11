#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only private capture audit; emit counts/hashes/scalars, never RAM or game bytes."""
import argparse
import collections
import json
import struct
from pathlib import Path
from verify_public_evidence import BASE, TARGETS, require, sha, physical, value, overlaps, load_evidence, verify

GPRS = 'r0 at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp s8 ra'.split()
SPANS = [
    (0x80095758, 0x80095760, '175032b9e08ca0e104a6fe01dffb5dbc9785cbf0876f6d5b3e24f085a17c7dce'),
    (0x8009598c, 0x800959ac, 'f40a574c6108eff060c8ada8a3f4d3e4efd4cfaa98158e0ba8e039dc43743172'),
    (0x80095a34, 0x80095a68, 'e3ac8e35c4aa172aa4496c40bc4ed676252d2443aec1c9f2624b27519004f7e0'),
    (0x800d0c50, 0x800d0ce8, '05dbabd1826d374ceacb99c506dadf30d37b81f8219a1b5390a646bc72a80008'),
    (0x800dbc5c, 0x800dbcf4, 'dcf23f1962c74cbf00fbba2d299bb68986d4debc2aa91330cd910161c4564f42'),
]


def state_bytes(state):
    fields = [(0x8013bd34, state['raw_pointer'], 4), (0x8013bd3c, state['state_pointer'], 4),
              (0x80157428, state['queue'], 2), (0x80151450, state['side_flag'], 4),
              (0x8015742e, state['queue_n'], 1), (0x80157431, state['queue_done'], 1)]
    for side in (0, 1):
        r = state[f'result{side}']
        fields += [(r['base'] + i * 2, r[k], 2) for i, k in enumerate(('flags', 'd2', 'd4', 'tail'))]
    for address, h in state['descriptor_hp'].items():
        fields += [(int(address, 16) + 14, h['hp'], 2), (int(address, 16) + 16, h['max_hp'], 2)]
    return {physical(a) + i: (v >> (8 * i)) & 255 for a, v, n in fields for i in range(n)}


def predicted_bytes(w):
    """Decode the actual store; handles conservative aligned SWL/SWR watch ranges."""
    word = w['instruction']
    op, rs, rt = word >> 26, (word >> 21) & 31, (word >> 16) & 31
    imm = word & 65535
    if imm & 32768:
        imm -= 65536
    ea = (w['gpr'][GPRS[rs]] + imm) & 0xffffffff
    source = w['gpr'][GPRS[rt]]
    actual = physical(ea)
    if op in (40, 41, 43):
        n = {40: 1, 41: 2, 43: 4}[op]
        require(w['width'] == n and physical(w['address']) == actual, 'CPU EA/width disagrees with instruction')
        return {actual + i: (source >> (i * 8)) & 255 for i in range(n)}
    require(op in (42, 46) and w['width'] == 4 and physical(w['address']) == actual & ~3, 'Unsupported store or partial-word EA')
    aligned, offset = actual & ~3, actual & 3
    if op == 42:
        return {aligned + i: (source >> (8 * (3 - offset + i))) & 255 for i in range(offset + 1)}
    return {aligned + i: (source >> (8 * (i - offset))) & 255 for i in range(offset, 4)}


def audit(private_root, evidence_root, observer):
    root = Path(private_root)
    dirs = sorted(root.glob('battle[0-9][0-9]-*'))
    require(len(dirs) == 31, 'Expected 31 slices')
    manifest, public = load_evidence(evidence_root)
    public_result = verify(manifest, public)
    inspected = [Path(observer)]
    for d in dirs:
        inspected += [d / n for n in ('events.jsonl', 'run.json', 'initial.ram', 'final.ram',
                                     'initial.snapshot', 'final.snapshot', 'initial.json', 'final.json',
                                     'new-card1.mcd', 'new-card2.mcd')]
    before = {p: sha(p.read_bytes()) for p in inspected}
    causes, rawclass, unpaired, labels = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    rows, total, paired, states_checked, span_checks = [], 0, 0, 0, 0
    previous = None
    for number, d in enumerate(dirs, 1):
        pub = manifest['runs'][number - 1]
        run = json.loads((d / 'run.json').read_text())
        es = [json.loads(s) for s in (d / 'events.jsonl').read_bytes().splitlines()]
        initial, final = (d / 'initial.ram').read_bytes(), (d / 'final.ram').read_bytes()
        require(len(initial) == len(final) == 0x200000, 'RAM extent')
        require(run['observer_sha256'] == before[Path(observer)], 'Current observer differs from recorded runtime observer')
        require(run['returncode'] == 0 and run['timed_out'] is False and run['inputs_unchanged'] is True, 'Runner failure')
        require([e['seq'] for e in es] == list(range(1, len(es) + 1)), 'Full event sequence gap')
        require(es[1]['kind'] == 'snapshot_restored' and es[-1]['kind'] == 'slice_complete', 'Lifecycle boundaries')
        require(es[-1]['frame'] == run['frames_bound'] and es[-1]['pending_after'] == {}, 'Incomplete slice')
        require(not any(e['kind'] == 'observation_limit' for e in es), 'Write cap reached')
        require(all(n <= 20000 for n in es[-1]['point_counts'].values()), 'Point cap reached')
        require(es[-1]['point_counts'] == dict(collections.Counter(e['label'] for e in es if e['kind'] == 'point')), 'Point count saturation/mismatch')
        require(pub['private_events_sha256'] == before[d / 'events.jsonl'], 'Public source hash')
        require(pub['initial_ram_sha256'] == before[d / 'initial.ram'] and pub['final_ram_sha256'] == before[d / 'final.ram'], 'Public RAM digest')
        require(pub['final_snapshot_sha256'] == before[d / 'final.snapshot'], 'Public snapshot digest')
        require(pub['event_count'] == len(es), 'Public event count')
        require(pub['input_sha256'] == run['input_sha256'], 'Public input digests')
        for card in (1, 2):
            require(before[d / f'new-card{card}.mcd'] == run['input_sha256'][f'card{card}'], 'Card output changed')
        if previous:
            require(previous[0] == run['input_sha256']['snapshot'], 'Actual snapshot hash chain')
            require(previous[1] == initial, 'Actual full RAM boundary identity')
        previous = before[d / 'final.snapshot'], final
        for ram in (initial, final):
            for a, b, digest in SPANS:
                require(sha(ram[physical(a):physical(b)]) == digest, 'Runtime code span differs from existing static evidence')
                span_checks += 1
        # Absorption mask and exit branch, independently decoded from resident code.
        w = struct.unpack_from('<I', initial, physical(0x800dbc88))[0]
        require((w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 65535) == (12, 2, 2, 0x400), 'Absorption guard mask')
        w = struct.unpack_from('<I', initial, physical(0x800dbc8c))[0]
        require((w >> 26, (w >> 21) & 31, (w >> 16) & 31) == (4, 2, 0) and 0x800dbc90 + 4 * (w & 65535) == 0x800dbcec, 'Absorption early-return guard')
        full = {e['seq']: e for e in es}
        posts = {e['write_seq']: e for e in es if e['kind'] == 'post_store'}
        require(len(posts) == sum(e['kind'] == 'post_store' for e in es), 'Duplicate after')
        selected = public[d.name]['events']
        for e in selected:
            require(all(full[e['seq']].get(k) == v if k != 'gpr' else all(full[e['seq']]['gpr'][r] == rv for r, rv in v.items()) for k, v in e.items()), 'Public selected value differs from original')
        selected_writes = {e['seq'] for e in selected if e['kind'] == 'write'}
        essential = [(0x8013c108, 16), (0x80157428, 2), (0x8015742e, 1), (0x80157431, 1)]
        essential += [(a + 14, 4) for a in (0x8015a428, 0x801557c0, 0x8015d948, 0x80156278)]
        essential += [(a, 2) for a in TARGETS]
        expected_selection = {e['seq'] for e in es if e['kind'] == 'write' and any(overlaps(e, a, n) for a, n in essential)}
        require(selected_writes == expected_selection, 'Public selected writer omission')
        model = state_bytes(es[1]['state'])
        require(all(initial[a] == v for a, v in model.items()), 'Initial state versus actual RAM')
        raw_model = {physical(BASE) + i * 30 + 22 + j: initial[physical(BASE) + i * 30 + 22 + j] for i in range(116) for j in (0, 1)}
        run_counts = collections.Counter()
        for e in es[1:]:
            if 'state' in e:
                require(state_bytes(e['state']) == model, f'Sampled field changed without reconstructed CPU write in {d.name} seq {e["seq"]}')
                states_checked += 1
            if e['kind'] != 'write':
                continue
            total += 1
            run_counts['writes'] += 1
            causes[e['cause']] += 1
            labels[e['label']] += 1
            if e['label'] == 'raw_hp_candidate':
                overlap_rows = [i for i in range(256) if overlaps(e, BASE + i * 30 + 22)]
                require(overlap_rows, 'False raw-candidate range classification')
                inside = [i for i in overlap_rows if i < 116]
                classification = 'within_116_row_extent' if inside else 'outside_116_row_extent'
                rawclass[classification] += 1
                run_counts[classification] += 1
                if number >= 24 and inside:
                    require(number == 31 and inside in ([9], [22]), 'Other in-range battle raw HP notification')
                if inside:
                    require(e['seq'] in posts, 'In-range raw HP write lacks after')
            prediction = predicted_bytes(e) if 'instruction' in e else {}
            if e['seq'] in posts:
                p = posts[e['seq']]
                require(p['seq'] > e['seq'] and p['address'] == e['address'] and p['width'] == e['width'], 'After identity')
                successor = 0x800d0ce8 if e['pc'] == 0x800d0ce0 else e['pc'] + 4
                require(p['pc'] == successor and p['frame'] == e['frame'], 'After timing/successor')
                require(e['cause'] == 'Lua Breakpoint' and prediction, 'Non-CPU after inference')
                old = {physical(e['address']) + i: e['bytes'][str(i)] for i in range(e['width'])}
                old.update(prediction)
                require(all(p['bytes'][str(i)] == old[physical(e['address']) + i] for i in range(e['width'])), 'After disagrees with decoded CPU store')
                paired += 1
                run_counts['after_pairs'] += 1
            else:
                key = (e['label'], hex(e['pc']), hex(e['address']) if e['label'] != 'raw_hp_candidate' else 'outside_116_row_extent')
                unpaired[key] += 1
                if e['label'] == 'raw_hp_candidate':
                    require(not any(overlaps(e, BASE + i * 30 + 22) for i in range(116)), 'Unpaired actual raw HP')
                else:
                    require((e['pc'], e['address']) in ((0x80094be0, 0x80151450), (0x800d7574, 0x80157433), (0x800d7c0c, 0x80157430)), 'Unexpected unpaired semantic field')
            for a, v in prediction.items():
                if a in model:
                    model[a] = v
                if a in raw_model:
                    require(e['seq'] in posts, 'Raw reconstruction needs actual after')
                    raw_model[a] = v
        require(all(final[a] == v for a, v in model.items()), 'Final state versus RAM')
        require(all(final[a] == v for a, v in raw_model.items()), 'Unexplained persistent raw HP change in 116-row extent')
        for name, ram in (('initial', initial), ('final', final)):
            s = json.loads((d / (name + '.json')).read_text())['state']
            require(all(ram[a] == v for a, v in state_bytes(s).items()), 'Screenshot metadata state versus RAM')
        require(run_counts['writes'] == es[-1]['writes'], 'Write counter mismatch')
        rows.append(dict(run=d.name, **run_counts))
    require(all(sha(p.read_bytes()) == h for p, h in before.items()), 'Audit input changed during read-only verification')
    return dict(status='PASS', scope='Read-only verification of existing 31-slice capture; no game execution',
                audited_files=len(before), audited_files_unchanged=True, run_reported_original_inputs_unchanged=True,
                actual_snapshot_links=30, actual_full_2mib_ram_links=30, state_samples_reconstructed=states_checked,
                private_public_projection_matches=True, code_span_hash_matches=span_checks,
                cpu_write_notifications=total, causes=dict(causes), immediate_after_pairs=paired,
                unpaired_notifications=total-paired, raw_candidate_classification=dict(rawclass),
                unpaired_groups=[dict(label=k[0], pc=k[1], address_or_class=k[2], count=v) for k,v in sorted(unpaired.items())],
                per_run=rows, public_verification=public_result,
                limitations=['Original media/BIOS/user-save unchanged is reported by run.json; this audit independently checks its own inspected input hashes and fresh card outputs.',
                             'No observed DMA notification, not proof every DMA/host mutation path is instrumented.',
                             'After evidence covers 548 of 802 notifications; 254 lack immediate after and are explicitly classified.',
                             'The 116-row boundary comes from exact-build static extent evidence, not the 256-candidate watch.',
                             'No global exactly-once guarantee and no proof against transient mutations on uninstrumented paths.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('private_directory', type=Path)
    p.add_argument('evidence_directory', type=Path)
    p.add_argument('--observer', required=True, type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    result = audit(a.private_directory, a.evidence_directory, a.observer)
    text = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    if a.output:
        out = a.output.resolve()
        require(all(x.resolve() != out and x.resolve() not in out.parents for x in (a.private_directory, a.evidence_directory)), 'Output overlaps evidence')
        require(not a.output.exists() and not a.output.is_symlink(), 'Output must be new')
        with a.output.open('x') as f:
            f.write(text)
    else:
        print(text, end='')


if __name__ == '__main__':
    main()
