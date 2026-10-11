#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independently verify the bounded published battle evidence, without game files.

This validates numeric observations and declared hashes. It cannot independently
recreate private RAM, establish emulator completeness, or prove global exactly-once.
Output is stdout by default; --output must be a new, non-overlapping file.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path

BASE = 0x8019AC28
TARGETS = (0x8019AD4C, 0x8019AED2)
SPECS = (
    dict(side=0, result=0x8013C110, damage=336, flags=3, descriptor=0x8015D948,
         hp=900, row=9, enqueue_pc=0x80064650),
    dict(side=1, result=0x8013C108, damage=326, flags=2, descriptor=0x8015A428,
         hp=800, row=22, enqueue_pc=0x800645FC),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def physical(address):
    return address & 0x1FFFFF


def overlaps(event, address, width=2):
    a, b = physical(event['address']), physical(address)
    return a < b + width and b < a + event['width']


def value(event):
    b = event['bytes']
    require(set(b) == {str(i) for i in range(event['width'])}, 'Incomplete small field sample')
    require(all(type(v) is int and 0 <= v <= 255 for v in b.values()), 'Invalid byte value')
    return sum(b[str(i)] << (8 * i) for i in range(event['width']))


def ref(event):
    return dict(run=event['_run'], seq=event['seq'], frame=event['frame'], pc=hex(event['pc']))


def position(event):
    return event['_number'], event['seq']


def only(events, message):
    require(len(events) == 1, message + ': expected exactly one observation')
    return events[0]


def load_evidence(root):
    root = Path(root).resolve(strict=True)
    data = json.loads((root / 'runtime-manifest.json').read_text())
    observations = {}
    for row in data['runs']:
        p = (root / row['selected_events_file']).resolve(strict=True)
        require(root in p.parents, 'Evidence file escapes evidence directory')
        raw = p.read_bytes()
        require(sha(raw) == row['selected_events_sha256'], 'Selected event digest mismatch')
        observations[row['label']] = json.loads(raw)
    return data, observations


def verify(manifest, observations):
    runs = manifest['runs']
    require(len(runs) == 31, 'Expected 31 bounded slices')
    require(len(manifest['snapshot_links']) == len(manifest['full_ram_links']) == 30, 'Boundary count')
    all_events, writes, pairs = [], [], {}
    for number, row in enumerate(runs, 1):
        name = row['label']
        require(name.startswith(f'battle{number:02d}-'), 'Slice numbering/order')
        require(row['returncode'] == 0 and row['timed_out'] is False and row['inputs_unchanged'] is True, 'Unsuccessful run')
        require(row['ram_bytes'] == 0x200000, 'RAM sample extent')
        require(row['observer_sha256'] == runs[0]['observer_sha256'], 'Changed observer')
        require(row['app_sha256'] == runs[0]['app_sha256'], 'Changed emulator')
        for key in ('cue', 'bin', 'bios', 'card1', 'card2'):
            require(row['input_sha256'][key] == runs[0]['input_sha256'][key], 'Changed protected input digest')
        for key in ('card1', 'card2'):
            require(row['card_outputs_sha256'][key] == row['input_sha256'][key], 'Changed card output')
        if number > 1:
            prev = runs[number - 2]
            require(prev['final_snapshot_sha256'] == row['input_sha256']['snapshot'], 'Snapshot connection')
            require(prev['final_ram_sha256'] == row['initial_ram_sha256'], 'RAM connection')
            for links, key in ((manifest['snapshot_links'], 'final_snapshot_sha256'), (manifest['full_ram_links'], 'final_ram_sha256')):
                link = links[number - 2]
                require(link['from'] == prev['label'] and link['to'] == name and link['sha256'] == prev[key], 'Connection metadata')
        observed = observations[name]
        require(observed['label'] == name and observed['private_events_sha256'] == row['private_events_sha256'], 'Source digest identity')
        events = observed['events']
        require(len(events) == row['selected_event_count'], 'Selected event count')
        seq = [e['seq'] for e in events]
        require(seq == sorted(set(seq)), 'Selected sequence is not strictly increasing')
        local_writes = {}
        previous_cycles = -1
        for original in events:
            e = dict(original, _run=name, _number=number)
            require(0 <= e['frame'] <= row['frames'], 'Frame outside slice')
            require(e['cycles'] >= previous_cycles, 'Cycles move backwards')
            previous_cycles = e['cycles']
            require(e['state']['raw_pointer'] == BASE, 'Changed raw table pointer')
            all_events.append(e)
            if e['kind'] == 'write':
                require(e['cause'] == 'Lua Breakpoint' and e['timing'] == 'pre-CPU-store', 'Unexpected selected writer cause')
                value(e)
                local_writes[e['seq']] = e
                writes.append(e)
            elif e['kind'] == 'post_store':
                require(e['write_seq'] in local_writes, 'After without preceding selected write')
                w = local_writes[e['write_seq']]
                key = (number, w['seq'])
                require(key not in pairs, 'Duplicate after observation')
                require((e['address'], e['width']) == (w['address'], w['width']), 'After field differs')
                require(e['frame'] == w['frame'], 'After crossed a frame boundary')
                successor = 0x800D0CE8 if w['pc'] == 0x800D0CE0 else w['pc'] + 4
                require(e['pc'] == successor, 'Wrong immediate successor, including CE0 delay-slot rule')
                value(e)
                pairs[key] = e
        for w in local_writes.values():
            require((number, w['seq']) in pairs, 'Selected semantic writer lacks immediate after')
        expected_initial = {hex(TARGETS[0]): 900, hex(TARGETS[1]): 800}
        expected_final = expected_initial if number < 31 else {hex(TARGETS[0]): 564, hex(TARGETS[1]): 474}
        require(row['initial_target_hp'] == expected_initial and row['final_target_hp'] == expected_final, 'Target HP boundary changed')

    def after(w):
        return pairs[(w['_number'], w['seq'])]

    def matching(pc=None, address=None, start=24):
        return [w for w in writes if w['_number'] >= start and (pc is None or w['pc'] == pc)
                and (address is None or overlaps(w, address))]

    points = [e for e in all_events if e['kind'] == 'point']
    require(sum(r['point_counts'].get('calculation_store', 0) for r in runs) == 2, 'More/less than two damage productions')
    require(sum(r['point_counts'].get('raw_hp_store', 0) for r in runs) == 2, 'Raw commit entry count')
    require(not any(r['point_counts'].get('calculation_store', 0) for r in runs[:23]), 'Earlier battle production')
    require(not any(e['label'] == 'kill_hp_zero' for e in points), 'Kill path observed')
    require(not any(0x800DBC5C <= w['pc'] < 0x800DBCF4 for w in writes), 'Absorption leaf wrote selected fields')
    require(not matching(0x800D0CBC) and not matching(0x800D0CC4) and not matching(0x800D0CE4), 'Absorption/floor display path')
    require(len(matching(0x80064668)) == 2, 'Normal queue-add writer count')
    require(len(matching(0x800D0C84)) == len(matching(0x800D0CE0)) == 42, 'Expected 42 paired display steps')
    require(len([e for e in points if e['label'] == 'normal_enqueue_entry']) == 2, 'Normal enqueue entry count')
    require(len([e for e in points if e['label'] == 'absorption_enqueue']) == 2, 'Absorption entry count')
    results = []
    for spec in SPECS:
        side, d, result = spec['side'], spec['damage'], spec['result']
        record = f'result{side}'
        target = BASE + spec['row'] * 30 + 22
        field = spec['descriptor'] + 14
        initial = only(matching(0x80094E14, field), 'Initial descriptor HP')
        require(value(initial) == 0 and value(after(initial)) == spec['hp'], 'Initial HP copy')
        source = only([e for e in points if e['label'] == 'descriptor_initial_hp_copy'
                       and e['gpr']['s2'] == spec['descriptor']], 'Initial copy source')
        require(source['calculation_source_hp'] == spec['hp'], 'Initial source HP')
        producers = [only(matching(pc, result + offset), 'Damage producer')
                     for pc, offset in ((0x80095758, 4), (0x8009575C, 2))]
        for w in producers:
            require(w['_number'] == 24 and w['frame'] == 32 and value(w) == 0 and value(after(w)) == d, 'Producer value/time')
            require(w['gpr']['s2'] == d and w['gpr']['s3'] == result, 'Producer registers')
            require(w['state'][record]['flags'] == spec['flags'], 'Producer flags')
        require(position(after(producers[0])) < position(producers[1]), '+4 then +2 producer order')
        dec = only(matching(spec['enqueue_pc'], result + 4), 'Regular remainder decrease')
        require(value(dec) == d and value(after(dec)) == 0, 'Remainder decrease')
        entries = [e for e in points if e['label'] == 'normal_enqueue_entry'
                   and (1 if e['state']['side_flag'] & 2 else 0) == side]
        entry = only(entries, 'Chosen normal entry')
        count = (entry['state']['queue_done'] - entry['state']['queue_n']) & 255
        require(entry['state']['queue_n'] == 0 and count == 1, 'Observed single installment')
        require(position(after(producers[1])) < position(entry) < position(dec), 'Producer/enqueue order')
        add = only([w for w in matching(0x80064668) if w['_number'] == dec['_number']], 'Queue addition')
        require(value(add) == 0 and value(after(add)) == d and add['gpr']['a2'] == d, 'Queue transfer')
        require(position(after(dec)) < position(add), 'Remainder precedes queue transfer')
        drains = [w for w in matching(0x800D0C84) if w['gpr']['a2'] == result]
        hp_writes = matching(0x800D0CE0, field)
        require(len(drains) == len(hp_writes) == 21, 'Per-side display step count')
        remaining, hp = d, spec['hp']
        previous = after(add)
        for q, h in zip(drains, hp_writes):
            step = max(remaining >> 2, 1)
            require(position(previous) < position(q) < position(after(q)) < position(h) < position(after(h)), 'Display ownership ordering')
            require(q['gpr']['a1'] == spec['descriptor'] and q['gpr']['v1'] == step, 'Selected descriptor/step')
            require(value(q) == remaining and value(after(q)) == remaining - step, 'Drain recurrence')
            require(value(h) == hp and value(after(h)) == hp - step, 'Display HP recurrence')
            require(h['gpr']['v0'] == hp - step and h['possible_delay_slot'] is True, 'Display delayed store value')
            require(after(h)['pc'] == 0x800D0CE8, 'CE0 must continue at CE8, never CE4')
            require(q['state'][record]['d2'] == d and q['state'][record]['d4'] == 0, 'Display uses independent result ownership')
            remaining, hp, previous = remaining - step, hp - step, after(h)
        require(remaining == 0 and hp == spec['hp'] - d, 'Display did not drain exactly')
        raw = only(matching(address=target), 'Battle target writer')
        require(raw['pc'] == 0x80095A64 and raw['_number'] == 31 and raw['frame'] == 185, 'Commit writer/time')
        require(value(raw) == spec['hp'] and value(after(raw)) == hp, 'Raw HP delta')
        require(raw['gpr']['v1'] == BASE + spec['row'] * 30 and raw['gpr']['v0'] == hp, 'Raw row address/value')
        require(raw['gpr']['s0'] == ((-d) & 0xFFFFFFFF), 'Raw commit signed damage')
        require(position(previous) < position(raw), 'Display must finish before raw commit')
        read = only([e for e in points if e['label'] == 'commit_damage_read' and e['gpr']['v1'] == result], 'Commit result read')
        index = only([e for e in points if e['label'] == 'raw_index_read' and e['raw_index_byte'] == spec['row']], 'Commit raw index')
        require(read['state'][record]['d2'] == d and read['state'][record]['d4'] == 0, 'Raw commit preserves +2')
        require(position(previous) < position(read) < position(index) < position(raw), 'Commit target resolution order')
        require(index['raw_index_address'] == index['gpr']['sp'] + index['gpr']['s3'] + 0x1D0, 'Raw index EA')
        for e in all_events:
            if position(producers[1]) <= position(e) <= position(after(raw)):
                require(e['state'][record]['flags'] == spec['flags'], 'Result flags changed after production')
        pre = [w for w in writes if w['_number'] < 24 and overlaps(w, target)]
        require(len(pre) == 1 and pre[0]['_number'] == 12 and value(pre[0]) == value(after(pre[0])) == spec['hp'], 'Earlier same-value store classification')
        results.append(dict(result=side, damage=d, flags=spec['flags'], target_row=spec['row'],
                            raw_hp_address=hex(target), descriptor=hex(spec['descriptor']), initial_hp=spec['hp'], final_hp=hp,
                            display_steps=21, normal_enqueue=ref(add), display_first=ref(hp_writes[0]),
                            display_last=ref(hp_writes[-1]), raw_commit=ref(raw),
                            hp_changing_commits_in_battle=1, preceding_same_value_stores=1))
    abs_entries = [e for e in points if e['label'] == 'absorption_enqueue']
    for e in abs_entries:
        side = 1 if e['state']['side_flag'] & 2 else 0
        require(e['state'][f'result{side}']['flags'] & 0x400 == 0, 'Absorption flag unexpectedly set')
    require(runs[-1]['final_state']['queue'] == 0, 'Outstanding display residual')
    return dict(status='PASS', scope='One observed ordinary action/counteraction, battle24 through battle31',
                slices=31, declared_snapshot_and_ram_links=30, selected_cpu_writes=len(writes), selected_after_pairs=len(pairs),
                normal_enqueues=2, display_queue_steps=42, display_hp_steps=42, raw_hp_changing_commits=2,
                absorption_entry_calls=2, absorption_selected_field_writes=0, results=results,
                limits=['Published hash chains are declarations; private-byte verification is a separate audit.',
                        'No global exactly-once claim; no exhaustive proof of all emulator CPU/DMA/host write paths.',
                        'No unpaired control-byte or beyond-allocation writes were included in this selected evidence.',
                        'Map UI identity is not established by this numeric-only validator.'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('evidence_directory', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    manifest, observations = load_evidence(a.evidence_directory)
    result = verify(manifest, observations)
    text = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
    if a.output:
        out = a.output.resolve()
        root = a.evidence_directory.resolve()
        require(root != out and root not in out.parents and not a.output.exists() and not a.output.is_symlink(), 'Output must be new and outside evidence')
        with a.output.open('x') as f:
            f.write(text)
    else:
        print(text, end='')


if __name__ == '__main__':
    main()
