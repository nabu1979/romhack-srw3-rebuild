# SPDX-License-Identifier: MIT
"""Independent read-only audit of frozen bounded-prototype evidence.

No emulator, builder, or game code is executed. Only source text, binary hashes,
instruction structure, and numeric evidence are inspected. Output is numeric
audit data only and stays beside this script. No ROM/BIOS bytes are exported.
"""
import collections
import argparse
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE.parents[2]
PROTOTYPE = HERE.parent / 'runtime-prototype'
PAIR = HERE.parent / 'dependencies/paired-input.json'
SOURCE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
CANDIDATE_SHA = '37b1eed12f7b0a7a138acb3cd7c5047c4c7052e60b92e6c578da7242e7cbd1df'
BASE, START, RESUME = 0x80010000, 0x8007b994, 0x8007bacc
FRAME, OUT, FLOW = 0x801fe800, 0x801e0000, 0x801e1000
RAW, RESULT, DISPLAY, QUEUE = 0x801d0000, 0x8013c110, 0x8015d948, 0x80157428
GUARD = 0xa55aa55a


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def word(op, rt, rs, n):
    return op << 26 | rs << 21 | rt << 16 | (n & 65535)


def address(register, value):
    return [word(15, register, 0, value >> 16), word(13, register, register, value)]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',required=True,type=Path);parser.add_argument('--run',required=True,type=Path);parser.add_argument('--reproduction',type=Path);args=parser.parse_args()
    SOURCE=args.source
    source, paired = SOURCE.read_bytes(), PAIR.read_bytes()
    require(sha(source) == SOURCE_SHA, 'Source hash mismatch')
    work = args.run
    fixture = (work / 'probe.exe').read_bytes()
    manifest = read_json(work / 'probe-manifest.json')
    observed = read_json(work / 'observed.json')
    public = read_json(PROTOTYPE / 'results/runtime-results.json')
    slices_public = read_json(PROTOTYPE / 'results/slice-evidence.json')
    execution = read_json(work / 'run.json')
    before = {'source': sha(source), 'paired_input': sha(paired)}
    require(before['source'] == manifest['source_sha256'] == public['source_sha256'], 'Source identities differ')
    require(before['paired_input'] == manifest['paired_input_sha256'] == public['paired_input_sha256'], 'Pair identities differ')
    require(sha(fixture) == manifest['fixture_sha256'] == public['fixture_sha256'], 'Fixture identity mismatch')
    for field, path in [
        ('design_source_sha256', HERE.parent / 'connection-design/design_core.py'),
        ('sfc_model_source_sha256', RULES / 'sfc/sfc_rules.py'),
    ]:
        require(sha(path.read_bytes()) == manifest[field], field + ' mismatch')
    require(fixture[:8] == b'PS-X EXE', 'Bad fixture signature')
    entry, _, base, length = struct.unpack_from('<IIII', fixture, 0x10)
    require(entry == int(manifest['entry'], 16) and base == BASE and len(fixture) == length + 2048, 'Bad fixture layout')

    def code(lo, hi):
        return fixture[lo - BASE + 2048:hi - BASE + 2048]

    candidate = code(START, RESUME)
    require(len(candidate) == 312 and sha(candidate) == CANDIDATE_SHA == manifest['candidate_sha256'], 'Candidate identity mismatch')
    require(public['candidate_sha256'] == CANDIDATE_SHA, 'Public candidate identity mismatch')
    require(candidate[208:] == bytes(104), 'Candidate padding changed')
    gpr_writes = set()
    for (instruction,) in struct.iter_unpack('<I', candidate):
        op, rs, rt, rd, fn = instruction >> 26, instruction >> 21 & 31, instruction >> 16 & 31, instruction >> 11 & 31, instruction & 63
        require(op not in (40, 41, 42, 43, 46, 56, 57, 58, 61, 62, 63), 'Candidate contains a memory store')
        if op == 0:
            if fn in (0, 2, 18, 33, 35, 43):
                if rd:
                    gpr_writes.add(rd)
            else:
                require(fn in (25, 27), 'Unreviewed candidate R instruction')
        elif op in (9, 12, 13, 15, 36, 37):
            gpr_writes.add(rt)
        else:
            require(op in (2, 4, 5), 'Unreviewed candidate instruction')
    require(gpr_writes == {2, 3, 4, 8, 9, 17, 18}, 'Candidate register write set differs')

    slices = []
    for declared, published in zip(manifest['slices'], slices_public['slices']):
        lo, hi = int(declared['start'], 16), int(declared['end_exclusive'], 16)
        original = source[lo - BASE + 2048:hi - BASE + 2048]
        require(code(lo, hi) == original, 'Original slice bytes differ: ' + declared['name'])
        require(sha(original) == declared['sha256'] == published['sha256'], 'Slice hash mismatch')
        require(hi - lo == declared['bytes'] == published['bytes'], 'Slice size mismatch')
        if declared['own_return_outside']:
            require(int(declared['own_return_outside'], 16) == hi, 'Return overlaps source slice')
            require(code(hi, hi + 8) == struct.pack('<II', 0x03e00008, 0), 'Outside return mismatch')
        slices.append({'name': declared['name'], 'bytes': hi - lo, 'sha256': sha(original), 'byte_identical': True})
    require(len(slices) == len(manifest['slices']) == len(slices_public['slices']) == 6, 'Slice count mismatch')
    require(sum(s['bytes'] for s in slices) == 572 == manifest['source_bytes_copied'] == public['source_bytes_copied'], 'Slice total mismatch')

    bootstrap = code(entry, entry + manifest['bootstrap_bytes'])
    require(sha(bootstrap) == manifest['bootstrap_sha256'], 'Bootstrap hash mismatch')
    words = [w[0] for w in struct.iter_unpack('<I', bootstrap)]
    done = int(manifest['done'], 16)
    require(observed['pc'] == done and observed['starts'] == 42, 'Completion boundary mismatch')
    require(observed['runtime_code_identity_verified'] is True and observed['identity_checks'] == 85, 'Identity observer incomplete')
    require(execution['returncode'] == 0 and execution['timed_out'] is False and execution['interpreter'] is True, 'Execution incomplete')
    require(public['execution'] == execution, 'Public results do not match supplied run')
    cases = manifest['cases']
    require(len(cases) == len(observed['cores']) == len(observed['tail_returns']) == len(public['cases']) == 42, 'Case count mismatch')
    require(len({c['name'] for c in cases}) == 42, 'Duplicate case name')
    in_domain, selected = 0, []
    for i, (c, actual, returned, exported) in enumerate(zip(cases, observed['cores'], observed['tail_returns'], public['cases'])):
        attack = (c['weapon'] * c['weapon_factor'] // 100 + 10 * c['pilot_byte']) * c['attack_morale'] * c['attack_factor']
        defense = c['armor'] * c['defense_morale'] * c['defense_factor']
        core = max(0, attack - defense) // 10000
        core = core * c['map_factor'] // 100
        tail = max(10, min(65000, core // (2 if c['half'] else 1)))
        domain = c['weapon'] <= 2550 and c['attack_morale'] <= 200 and c['attack_factor'] <= 100 and c['armor'] <= 3060 and c['defense_morale'] <= 200 and c['defense_factor'] <= 100 and c['map_factor'] <= 100
        require(actual['index'] == i, 'Observed index differs')
        require(core == actual['core'] == c['expected_core'] == exported['observed_core'], 'Independent arithmetic/core mismatch')
        require(tail == returned == c['expected_tail'] == exported['observed_tail'], 'Independent retained-tail mismatch')
        require(c['independent_sfc_model'] == (core if domain else None), 'SFC model domain/value mismatch')
        require(actual['s2'] == 0x51eb851f and actual['frame_unchanged'] is True and actual['preserved_register_changes'] == [], 'Reported preservation mismatch')
        require(exported['input'] == c and exported['sfc_model_match'] is domain and exported['passed'] is True, 'Public row mismatch')
        in_domain += domain
        if i < 18:
            selected.append({'case': c['name'], 'observed_core': core, 'observed_tail': tail, 'within_stated_sfc_model_domain': domain})
        ret = int(manifest['return_pcs'][i], 16)
        require(code(ret - 20, ret) == struct.pack('<5I', *(address(31, ret) + [word(43, 31, 29, 0x404), 2 << 26 | ((START >> 2) & 0x3ffffff), 0])), 'Candidate entry/return link differs')
        require(code(ret, ret + 12) == struct.pack('<3I', *(address(8, OUT + i * 4) + [word(43, 2, 8, 0)])), 'Tail result not captured from actual v0')
        if i == 0:
            require(code(ret + 12, ret + 24) == struct.pack('<3I', *(address(8, FLOW) + [word(43, 2, 8, 0)])), 'Flow not seeded with actual first returned v0')
    require(in_domain == 39 == public['sfc_model_case_count'] and public['representation_stress_case_count'] == 3, 'Domain counts differ')

    calls = []
    for n, instruction in enumerate(words):
        if instruction >> 26 == 3:
            pc = entry + 4 * n
            calls.append(((pc + 4) & 0xf0000000) | ((instruction & 0x3ffffff) << 2))
    require(calls == [0x80095758] + [0x800d0c50] * 41 + [0x8009598c, 0x80095a34] + [0x800d0c50] * 4, 'Downstream original-slice call order differs')
    route_input = address(8, FLOW) + [word(35, 18, 8, 0)] + address(19, RESULT) + [3 << 26 | ((0x80095758 >> 2) & 0x3ffffff), 0]
    require(bootstrap.count(struct.pack('<7I', *route_input)) == 1, 'Original paired stores are not fed by actual returned result')
    captures = {
        'produced_primary': (RESULT + 2, 37), 'produced_secondary': (RESULT + 4, 37),
        'raw_before_display': (RAW + 0x16, 37), 'queued_damage': (QUEUE, 37),
        'secondary_after_route': (RESULT + 4, 37), 'display_after_first_step': (DISPLAY + 0xe, 37),
        'pending_after_first_step': (QUEUE, 37), 'raw_after_first_step': (RAW + 0x16, 37),
        'display_after_drain': (DISPLAY + 0xe, 37), 'pending_after_drain': (QUEUE, 37),
        'raw_before_commit': (RAW + 0x16, 37), 'raw_after_commit': (RAW + 0x16, 37),
        'primary_after_commit': (RESULT + 2, 37), 'secondary_after_commit': (RESULT + 4, 37),
        'display_after_extra_steps': (DISPLAY + 0xe, 37), 'raw_after_extra_steps': (RAW + 0x16, 37),
        'pending_after_extra_steps': (QUEUE, 37), 'raw_guard_before': (RAW + 0x10, 35),
        'raw_guard_after': (RAW + 0x18, 35), 'display_guard': (DISPLAY, 35),
        'result_guard': (RESULT + 6, 37), 'queue_guard_before': (QUEUE - 4, 35), 'queue_guard_after': (QUEUE + 4, 35),
    }
    for field, (source_address, opcode) in captures.items():
        seq = address(8, source_address) + [word(opcode, 9, 8, 0), 0] + address(8, FLOW + 4 * manifest['flow_fields'].index(field)) + [word(43, 9, 8, 0)]
        require(bootstrap.count(struct.pack('<7I', *seq)) == 1, 'Flow field not captured directly from runtime memory: ' + field)
    route = address(8, RESULT + 4) + [word(37, 9, 8, 0)] + address(10, QUEUE) + [word(41, 9, 10, 0), word(41, 0, 8, 0)]
    require(bootstrap.count(struct.pack('<7I', *route)) == 1, 'Self-authored queue transfer/clear differs')
    expected_flow = {
        'returned_damage': 650, 'produced_primary': 650, 'produced_secondary': 650,
        'raw_before_display': 1500, 'queued_damage': 650, 'secondary_after_route': 0,
        'display_after_first_step': 1338, 'pending_after_first_step': 488, 'raw_after_first_step': 1500,
        'display_after_drain': 850, 'pending_after_drain': 0, 'raw_before_commit': 1500,
        'raw_after_commit': 850, 'primary_after_commit': 650, 'secondary_after_commit': 0,
        'display_after_extra_steps': 850, 'raw_after_extra_steps': 850, 'pending_after_extra_steps': 0,
        'raw_guard_before': GUARD, 'raw_guard_after': GUARD, 'display_guard': GUARD,
        'result_guard': GUARD & 65535, 'queue_guard_before': GUARD, 'queue_guard_after': GUARD,
    }
    require(observed['flow'] == public['flow'] == expected_flow, 'Flow numbers differ')
    pending, hp, steps = 650, 1500, 0
    while pending:
        decrement = max(pending // 4, 1)
        hp -= decrement
        pending -= decrement
        steps += 1
    require((hp, pending, steps) == (850, 0, 23) and public['presentation_steps_to_drain'] == 23, 'Presentation drain model differs')

    reproducible = {}
    if args.reproduction:
        for name in ('probe.exe','probe-manifest.json','probe-cases.lua','observed.json'):
            reproducible[name]=(work/name).read_bytes()==(args.reproduction/name).read_bytes()
        require(all(reproducible.values()), 'Same-source reproduction differs')
    require({'source': sha(SOURCE.read_bytes()), 'paired_input': sha(PAIR.read_bytes())} == before, 'Inputs changed during audit')
    result = {
        'audit_passed': True,
        'scope': 'Read-only arithmetic, byte identities, static fixture dataflow, and frozen observer evidence; no new emulator execution',
        'authoritative_run': 'caller-supplied private run', 'exact_reproduction': reproducible,
        'case_count': 42, 'sfc_model_domain_cases': 39, 'representation_stress_cases': 3,
        'source_sha256': before['source'], 'paired_input_sha256': before['paired_input'],
        'candidate_sha256': sha(candidate), 'fixture_sha256': sha(fixture),
        'source_inputs_unchanged_during_audit': True, 'original_slice_total_bytes': 572, 'slices': slices,
        'candidate_bytes': 312, 'active_bytes': 208, 'padding_bytes': 104,
        'candidate_gpr_writes': ['v0', 'v1', 'a0', 't0', 't1', 's1', 's2'],
        'candidate_also_clobbers': ['HI', 'LO'], 'candidate_memory_store_instructions': 0,
        'runtime_code_identity_checks': 85, 'candidate_frame_bytes_compared_by_observer': 1032,
        'candidate_promised_gprs_compared_by_observer': 25,
        'preservation_limit': 'Entry-to-resume candidate boundary only, on a synthetic prepared frame; full snapshots were not retained for an independent replay comparison',
        'selected_cases': selected,
        'static_flow_call_counts': {hex(k): v for k, v in collections.Counter(calls).items()},
        'flow': expected_flow, 'presentation_model_steps_to_drain': steps,
        'actual_not_expected_substitution': 'All 42 returned values are stored from v0; first returned v0 feeds original paired stores through s2; 23 other fields are direct runtime memory loads; observer reads core from s1 and never loads expected outputs',
        'historical_first_run': 'See historical audit: observer failed at entry on unknown zero GPR name; it is not counted as a pass or reverified by this supplied-run audit',
        'limitations': [
            'No natural battle, original state builders, permanent patch, retail entry, or live adapter was executed by this audit or this isolated fixture.',
            '650 is a synthetic prepared damage-core value; 57 hit chance, RNG and hit/miss are outside this prototype.',
            'Retained native half/minimum/maximum semantics are not full SFC final-damage semantics.',
            'Queue transfer and secondary clearing are self-authored; original natural enqueue chain remains untested.',
            'Exactly one raw-HP commit applies to this constructed nonlethal flow, not every natural battle.',
            'Frame and promised-register checks are candidate-boundary checks; retained-tail epilogue restoration is not the same invariant.',
            '23 drain steps is an independent numeric model result; the fixture samples after 1 and 41 calls and does not capture each intermediate step.',
            'Existing save/card immutability outside source/pair hashes is not independently established by this result audit; runner uses a new private portable directory and fresh blank cards may be created.',
            'No additional emulator, timing, dynarec, real-console, save/load, lethal/special-path, or all-SFC-rule validation was performed.',
        ],
    }
    print(json.dumps(result,indent=2)+'\n',end='')



if __name__ == '__main__':
    main()
