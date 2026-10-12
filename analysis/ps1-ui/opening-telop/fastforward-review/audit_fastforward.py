#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Independent read-only audit of the bounded opening fast-forward experiment.

Reads pre-existing private records. Never starts a game or modifies any input.
Only own numerical/hash reports may be written; no game payload is exported.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
P = HERE.parent / 'fastforward-prototype'
LABELS = ('baseline-r1-held', 'candidate-r1-held', 'candidate-natural',
          'candidate-r1-toggle', 'baseline-start-conflict', 'candidate-start-conflict',
          'baseline-circle-conflict', 'candidate-circle-conflict')
BASE = 0x8018F060
ORIGINAL_VISUAL_SEQUENCE = 'd277e712d9ebf61acf18e99863f588e846c773361f6656ac1400a67bd994a2fb'
INTRO_DIALOG = '65df98376ed8e825ab788ffad1d15b24594a2bdd97ba92d1b899fb4db70449ce'
NATURAL_SIGNALS = [(119, 1), (1559, 2), (2399, 3), (3059, 4), (4319, 5), (5495, 7)]
SOURCE_NAMES = {'observer': 'observe.lua', 'runner': 'run_probe.py', 'contract': 'contract.py'}


def need(value, description):
    if not value:
        raise ValueError(description)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def mask_cache(record):
    return record[:12] + bytes(10) + record[22:]


def inspect_run(label):
    need(label in LABELS, 'Unestablished case')
    folder = P / 'private' / label
    run = json.loads((folder / 'run.json').read_text())
    mode, case = label.split('-', 1)
    need(run['label'] == label and run['mode'] == mode and run['case'] == case, 'Run identity')
    need(run['returncode'] == 0 and not run['timed_out'] and run['inputs_unchanged'], 'Completed unchanged inputs')
    for role, name in SOURCE_NAMES.items():
        need(run['input_sha256'][role] == file_sha(P / name), 'Observed source identity')
    needed = {'logical.bin', 'objects.bin', 'draws.bin', 'flow.bin', 'events.jsonl',
              'visual.bin', 'initial.pixels', 'initial.json', 'final.pixels', 'final.json',
              'final.ram', 'card1.mcd', 'card2.mcd'}
    need(needed <= set(run['output_sha256']), 'Private evidence coverage')
    for name, digest in run['output_sha256'].items():
        need(Path(name).name == name and name not in ('.', '..'), 'Output name')
        need(file_sha(folder / name) == digest, 'Evidence integrity')
    for n in (1, 2):
        need(run['output_sha256'][f'card{n}.mcd'] == run['input_sha256'][f'card{n}'], 'Disposable card unchanged')
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    need([e['seq'] for e in events] == list(range(1, len(events) + 1)), 'Event sequence')
    for key in ('frame', 'tick', 'logical'):
        need(all(a[key] <= b[key] for a, b in zip(events, events[1:])), 'Monotone event ' + key)
    need(not any(e['kind'] == 'observer_error' for e in events), 'Observer errors')
    select = lambda k: [e for e in events if e['kind'] == k]

    def one(kind, pred=lambda e: True):
        rows = [e for e in select(kind) if pred(e)]
        need(len(rows) == 1, 'Unique ' + kind)
        return rows[0]

    done = one('complete')
    need(done is events[-1] and done['reason'] == 'task15 cleared and 600 frames of episode introduction', 'Terminal completion')
    clear = one('task15_registration', lambda e: e['callback'] == 0)
    need((clear['ra'], clear['vm_argument'], clear['vm_depth']) == (0x800EF84C, BASE + 0x32B7, 2), 'Cleanup origin/VM stack')
    final_vm = (done['vm_argument'], done['vm_opcode'], done['vm_depth'], done['task15'])
    need(final_vm == (0x80016507, 0xD0, 4, 0x800E6080), 'Episode waiting boundary')
    need(done['frame'] >= clear['frame'] + 600 and done['pad_held'] == done['pad_pressed'] == 0, 'Observation and release')
    patch_event = one('patch_applied')
    need(patch_event['frame'] == 0 and patch_event['changed_bytes'] == 6 and done['patched'], 'Six byte RAM patch')
    steps, draw, frames = select('logical_step'), select('renderer_call'), select('frame_state')
    need([e['logical'] for e in steps] == list(range(1, len(steps) + 1)), 'Logical coverage')
    need([e['tick'] for e in draw] == list(range(1, clear['tick'] + 1)), 'One renderer per callback')
    need(len({e['frame'] for e in draw}) == len(draw), 'At most one renderer per Vsync')
    need([e['frame'] for e in frames] == list(range(1, done['frame'] + 1)), 'Frame coverage')
    groups = collections.defaultdict(list)
    for e in steps:
        need(e['cpu_pc'] == 0x800E9890, 'Endpoint PC')
        expected = (mode == 'candidate' and e['inner'] == 1 and e['pad_held'] & 8 != 0
                    and e['signal'] == 0 and not e['skip_active']
                    and (e['pad_held'] | e['pad_pressed']) & 0x820 == 0)
        need(type(e['skip_active']) is bool and e['extra_update'] is expected, 'Independent decision policy')
        groups[e['tick']].append(e)
    need(list(groups) == list(range(1, clear['tick'] + 1)), 'Logical and renderer callback sets')
    for event in draw:
        group = groups[event['tick']]
        need(1 <= len(group) <= 2 and [x['inner'] for x in group] == list(range(1, len(group) + 1)), 'Two-update bound')
        need(group[0]['extra_update'] == (len(group) == 2) and not group[-1]['extra_update'], 'Reentry count')
        need(event['logical'] == group[-1]['logical'] and group[-1]['seq'] < event['seq'], 'Endpoint then renderer')
        need(len({e['sp'] for e in group + [event]}) == 1, 'Same live stack frame')
        need(all(e['task15'] == 0x800E97AC for e in group + [event]), 'Opening callback identity')
    need(len({e['sp'] for e in steps}) == 1, 'Callback stack drift')
    need(done['draw_calls'] == len(draw) and done['logical_steps'] == len(steps), 'Final counters')
    logical_raw = (folder / 'logical.bin').read_bytes()
    width = 16 + 0xA2C
    need(len(logical_raw) == len(steps) * width, 'Logical byte coverage')
    states = []
    state_bytes = []
    for i, e in enumerate(steps):
        offset = i * width
        need(struct.unpack_from('<4I', logical_raw, offset) == tuple(e[k] for k in ('frame', 'tick', 'logical', 'inner')), 'Logical metadata')
        data = logical_raw[offset + 16:offset + width]
        need(struct.unpack_from('<I', data, 0xA28)[0] == e['signal'], 'Captured signal matches endpoint')
        need(struct.unpack_from('<h', data)[0] == 16, 'Established subVM thread count')
        states.append(sha(data)); state_bytes.append(data)
    raw = (folder / 'objects.bin').read_bytes()
    offset = 0; object_rows = []; objects = []; headers = []
    while offset < len(raw):
        need(offset + 8 <= len(raw), 'Partial object header')
        logical, count = struct.unpack_from('<II', raw, offset); offset += 8
        need(logical == len(objects) + 1 and count <= 256, 'Object row identity')
        need(offset + 128 + count * 48 <= len(raw), 'Truncated objects')
        header = raw[offset:offset + 128]; offset += 128
        rows = [raw[offset + i * 48:offset + (i + 1) * 48] for i in range(count)]
        offset += count * 48
        need(count == steps[logical - 1]['object_count'], 'Object event count')
        headers.append(header); object_rows.append(rows)
        objects.append(sha(header + b''.join(mask_cache(x) for x in rows)))
    need(len(objects) == len(steps), 'Object logical coverage')
    flow_raw = (folder / 'flow.bin').read_bytes()
    need(flow_raw and len(flow_raw) % 16 == 0, 'Flow record alignment')
    flow = list(struct.iter_unpack('<4I', flow_raw))
    fg = collections.defaultdict(list)
    for logical, thread, pointer, opcode in flow:
        need(1 <= logical <= len(steps) and 0 <= thread < 16 and opcode <= 0x19, 'Flow field bounds')
        fg[logical].append(thread)
    need(list(fg) == list(range(1, len(steps) + 1)), 'SubVM logical coverage')
    need(all(v == sorted(v) and set(v) == set(range(16)) for v in fg.values()), 'SubVM thread coverage/order')
    raw = (folder / 'draws.bin').read_bytes()
    need(raw and len(raw) % 64 == 0, 'Draw record alignment')
    dg = collections.defaultdict(list); draw_order = []; last_tick = 0
    shape_changes = {}; last_shape = {}
    for off in range(0, len(raw), 64):
        frame, tick, logical, index = struct.unpack_from('<4I', raw, off)
        record = raw[off + 16:off + 64]
        need(tick >= last_tick, 'Draw global order'); last_tick = tick
        dg[tick].append((frame, logical, index, record))
        shape = struct.unpack_from('<H', record, 22)[0]
        if last_shape.get(index) != shape:
            shape_changes.setdefault(index, []).append(shape); last_shape[index] = shape
    need(set(dg) <= set(groups), 'Draw callback bounds')
    for e in draw:
        rows = object_rows[e['logical'] - 1]
        expected = [i for i, record in enumerate(rows) if struct.unpack_from('<I', record)[0] & 0x8000 == 0]
        actual = dg[e['tick']]
        need([r[2] for r in actual] == expected, 'Draw active-object coverage/order')
        for frame, logical, index, record in actual:
            need(logical == e['logical'] and e['frame'] <= frame <= e['frame'] + 1, 'Draw logical/frame bounds')
            need(mask_cache(record) == mask_cache(rows[index]), 'Draw object state')
    raw = (folder / 'visual.bin').read_bytes(); width = 4 + 0xA2C
    need(len(raw) == clear['frame'] * width, 'Vsync visual coverage')
    need([struct.unpack_from('<I', raw, off)[0] for off in range(0, len(raw), width)] == list(range(1, clear['frame'] + 1)), 'Vsync visual order')
    writers, readers = select('signal_write'), select('signal_read')
    signals = [(e['logical'] + 1, e['signal']) for e in writers]
    need(signals == [(e['logical'], e['signal']) for e in readers], 'Signal preservation')
    need(sum(s == 7 for _, s in signals) == 1 and signals[-1] == (len(steps), 7), 'Final signal seven')
    for write, read in zip(writers, readers):
        endpoint = steps[write['logical']]
        need(write['seq'] < endpoint['seq'] < read['seq'] and not endpoint['extra_update'], 'Yield on signal')
    returns = select('case_return')
    need([e['clip'] for e in returns] == [s for _, s in signals if s in range(1, 7)], 'Main VM branch return coverage')
    for e in returns:
        need(e['branch_argument'] == BASE + 0x328A + 8 * (e['clip'] - 1) and e['vm_depth'] == 2, 'Main VM branch origin/depth')
    stop = one('voice_stop_handler'); stop_command = one('sound_enqueue', lambda e: e['command'] == 0x0E000000)
    next_callback = one('post_task15_registration', lambda e: e['callback'] == 0x800E6080)
    chain = (writers[-1], readers[-1], stop, stop_command, clear, next_callback, done)
    need(all(a['seq'] < b['seq'] for a, b in zip(chain, chain[1:])), 'Single ordered cleanup chain')
    need(not select('voice_handler') and done['voice_requests'] == 0, 'No narration handler')
    need(not any(e['command'] >> 24 == 13 for e in select('sound_enqueue') if e['seq'] < clear['seq']), 'No narration commands')
    hits = select('input_match'); controls = select('controller')
    need(len(controls) == len(run['actions']) and run['action_basis'] == 'frame', 'Controller coverage')
    for a, e in zip(run['actions'], controls):
        need((a['frame'], a['button'], a['down']) == (e['frame'], e['button'], e['down']), 'Controller schedule')
    need(done['input_hits'] == len(hits) == int(case.endswith('conflict')), 'Existing skip only')
    if hits:
        hit = hits[0]; expected_button = 0x800 if case.startswith('start') else 0x20
        need(hit['effective_input'] == expected_button and hit['mask'] == 0x820, 'Skip mapping')
        need(signals[-1][0] - (hit['logical'] + 1) == 64, 'Unaccelerated skip completion')
        need(all(e['skip_active'] and not e['extra_update'] for e in steps if e['seq'] > hit['seq']), 'Persistent skip priority')
    else:
        need(signals == NATURAL_SIGNALS and len(steps) == 5495, 'Natural signal sequence')
    extras = sum(e['extra_update'] for e in steps)
    need(extras == (len(steps) - len(draw)), 'Extra update arithmetic')
    if mode == 'candidate' and case != 'natural': need(extras > 0, 'Candidate really accelerated')
    else: need(extras == 0, 'Normal mode remains normal')
    need(set(done['input_consumers']) == {'6:15:2080:pressed'}, 'Established input-consumer scope')
    bgm = {'bank': 51, 'left': 88, 'right': 88, 'sequence': 0, 'soundbank': 1, 'state': 129}
    need(all(e['bgm'] == bgm for e in steps), 'Opening BGM controls')
    pixels = (folder / 'final.pixels').read_bytes()
    meta = json.loads((folder / 'final.json').read_text())
    need(meta == dict(bpp=0, frame=done['frame'], tick=done['tick'], width=320, height=232), 'Final capture metadata')
    need(len(pixels) == 320 * 232 * 2 and sha(pixels[:320 * 72 * 2]) == INTRO_DIALOG, 'Final dialog boundary')
    ram = (folder / 'final.ram').read_bytes()
    need(len(ram) == 0x200000, 'Final RAM size')
    scene = (ROOT / 'private/inputs/ps1-extracted/3_SCE.BIN').read_bytes()
    need(sha(scene) == '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95', 'Original scenario identity')
    expected_window = bytearray(scene[0x3251:0x32B8])
    for i in range(6): expected_window[0x3276 + 2 * i - 0x3251] += 5
    need(ram[(BASE & 0x1FFFFF) + 0x3251:(BASE & 0x1FFFFF) + 0x32B8] == expected_window, 'Final six-byte window')
    return dict(run=run, events=events, steps=steps, signals=signals, states=states,
                objects=objects, object_rows=object_rows, headers=headers, flow=flow,
                shape_changes=shape_changes, hits=hits, summary=dict(label=label,
                callbacks=len(draw), logical_updates=len(steps), extra_updates=extras,
                cleanup_frame=clear['frame'], final_frame=done['frame'], signal_positions=signals,
                input_hits=len(hits), subvm_invocations=len(flow), visible_object_records=sum(map(len, dg.values())),
                logical_sha256=sha(''.join(states).encode()), object_sha256=sha(''.join(objects).encode()),
                flow_sha256=sha(flow_raw), event_sha256=run['output_sha256']['events.jsonl'],
                final_pixel_sha256=sha(pixels), final_dialog_sha256=INTRO_DIALOG,
                bgm_control_verified=True, original_inputs_unchanged=True))


def collapse(rows):
    out = []
    for row in rows:
        if not out or out[-1] != row:
            out.append(row)
    return out


def active_configurations(record):
    by_logical = [tuple((i, struct.unpack_from('<H', row, 22)[0])
                      for i, row in enumerate(rows) if struct.unpack_from('<I', row)[0] & 0x8000 == 0)
                  for rows in record['object_rows']]
    indices = [e['logical'] - 1 for e in record['events'] if e['kind'] == 'renderer_call']
    return collapse([by_logical[i] for i in indices])


def compare_records(baseline, candidate):
    need(baseline['run']['mode'] == 'baseline' and candidate['run']['mode'] == 'candidate', 'Paired modes')
    need(baseline['run']['label'] != candidate['run']['label'], 'Independent run identities')
    need(baseline['run']['input_sha256'] == candidate['run']['input_sha256'], 'Same input hashes')
    checks = {}
    for kind in ('sequence_play', 'sequence_volume', 'sound_enqueue'):
        fields = ('kind', 'command', 'a0', 'a1', 'a2', 'a3')
        seq = lambda r: [{k: e[k] for k in fields if k in e} for e in r['events'] if e['kind'] == kind]
        checks[kind + '_order'] = seq(baseline) == seq(candidate)
    checks['final_bgm'] = baseline['events'][-1]['bgm'] == candidate['events'][-1]['bgm']
    if not baseline['hits'] and not candidate['hits']:
        for key in ('states', 'objects', 'flow', 'signals', 'shape_changes'):
            checks[key] = baseline[key] == candidate[key]
        checks['active_object_configuration_order'] = active_configurations(baseline) == active_configurations(candidate)
        need(baseline['summary']['logical_sha256'] == ORIGINAL_VISUAL_SEQUENCE, 'Frozen narration-free reference bridge')
        differences = collections.Counter()
        for arows, brows in zip(baseline['object_rows'], candidate['object_rows']):
            need(len(arows) == len(brows), 'Raw object counts')
            for a, b in zip(arows, brows):
                for offset, (x, y) in enumerate(zip(a, b)):
                    if x != y: differences[offset] += 1
        need(set(differences) <= set(range(12, 22)), 'Differences confined to overwritten shape cache')
        info = dict(raw_cache_byte_difference_counts={str(k): v for k, v in sorted(differences.items())},
                    visible_configuration_changes=len(active_configurations(candidate)))
    else:
        need(len(baseline['hits']) == len(candidate['hits']) == 1, 'Paired skip events')
        prefix = min(baseline['hits'][0]['logical'], candidate['hits'][0]['logical'])
        checks['common_pre_skip_states'] = baseline['states'][:prefix] == candidate['states'][:prefix]
        checks['common_pre_skip_objects'] = baseline['objects'][:prefix] == candidate['objects'][:prefix]
        checks['common_pre_skip_flow'] = ([r for r in baseline['flow'] if r[0] <= prefix] ==
                                          [r for r in candidate['flow'] if r[0] <= prefix])
        info = dict(common_pre_skip_logical_updates=prefix)
    need(all(checks.values()), 'Paired equality failed: ' + ', '.join(k for k, v in checks.items() if not v))
    return dict(baseline=baseline['run']['label'], candidate=candidate['run']['label'], checks=checks, **info)


def static_contract():
    exe = (ROOT / 'private/inputs/ps1-extracted/boot.exe').read_bytes()
    need(sha(exe) == 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7', 'Original executable identity')
    word = lambda address: struct.unpack_from('<I', exe, address - 0x8000F800)[0]
    gates = {
        0x800E97B8: 0x27BDFFE0, 0x800E97BC: 0xAFBF0018,
        0x800E97C0: 0xAFB10014, 0x800E97C4: 0xAFB00010,
        0x800E97FC: 0x8F840374, 0x800E9800: 0x3C028015,
        0x800E9804: 0xAC800A28, 0x800E9808: 0x944257E4,
        0x800E980C: 0x2403090F, 0x800E9810: 0x3042090F,
        0x800E9814: 0x14430006, 0x800E9818: 0,
        0x800E9830: 0x84820000, 0x800E9834: 0,
        0x800E9838: 0x1840000F, 0x800E983C: 0x00008021,
        0x800E9840: 0x24110004, 0x800E9878: 0x0C03A74B,
        0x800E987C: 0, 0x800E9880: 0x0C03A6B4,
        0x800E9884: 0, 0x800E9888: 0x0C03A793,
        0x800E988C: 0, 0x800E9890: 0x8F830374,
        0x800E9904: 0x0C03B88D, 0x800E9908: 0,
        0x800E9934: 0x8FBF0018, 0x800E9938: 0x8FB10014,
        0x800E993C: 0x8FB00010, 0x800E9940: 0x27BD0020,
        0x800E9944: 0x03E00008, 0x800E9948: 0,
        0x800E9F08: 0x8FBF0028, 0x800E9F18: 0x8FB00018,
        0x800E9F1C: 0x27BD0030, 0x800E9F20: 0x03E00008, 0x800E9F24: 0,
        0x800EE318: 0x86020016, 0x800EE31C: 0x8E630028,
        0x800EE328: 0x88430003, 0x800EE32C: 0x98430000,
        0x800EE330: 0x88440007, 0x800EE334: 0x98440004,
        0x800EE338: 0x84450008, 0x800EE33C: 0xAA03000F,
        0x800EE340: 0xBA03000C, 0x800EE344: 0xAA040013,
        0x800EE348: 0xBA040010, 0x800EE34C: 0xA6050014,
        0x800E9B30: 0x84630016, 0x800E9B34: 0x8C820028,
        0x800E9B38: 0x00031900, 0x800E9B3C: 0x00621821,
        0x800E9B40: 0x8462000C, 0x800E9B44: 0x9463000E,
        0x800EE350: 0x86020010, 0x800EE358: 0x28420101,
        0x800EE37C: 0x30420F00, 0x800EE380: 0x1440001C,
        0x800EE3E4: 0x0C03BAB3, 0x800EEB50: 0xAC820000,
        0x800EEB60: 0xAC620000, 0x800EECFC: 0xA4650016,
        0x800EED48: 0xA862000F, 0x800EED4C: 0xB862000C,
        0x800EED50: 0xA8640013, 0x800EED54: 0xB8640010,
        0x800EED58: 0xA4660014,
    }
    need(all(word(a) == v for a, v in gates.items()), 'Reentry/cache instruction contract')
    intervals = [(0x800E97AC, 0x800E994C), (0x800E9AD0, 0x800E9D2C),
                 (0x800E9E4C, 0x800E9F28), (0x800EE234, 0x800EE8FC),
                 (0x800EEACC, 0x800EEBD8), (0x800EECD4, 0x800EED80)]
    return dict(executable_sha256=sha(exe), gate_count=len(gates),
                interval_sha256={f'{a:08x}-{b:08x}': sha(exe[a-0x8000F800:b-0x8000F800]) for a, b in intervals},
                outer_stack_bytes=32, saved_return_offset=24,
                redirect_start=0x800E97FC, redirect_end=0x800E9890,
                renderer_callsite=0x800E9904, renderer_entry=0x800EE234,
                excluded_object_cache_offsets=[12, 22],
                runtime_register_evidence='SP plus logical/control outcomes; RA and all GPRs were not sampled',
                static_register_evidence='Entry reloads its volatile inputs and loop registers; prologue/epilogue are not reentered; final callee returns with restored SP and a no-op branch delay slot')



def body_geometry():
    """Five already captured body blocks; numerical results only.

    The fixed captures were independently viewed in the review. This does not
    imply a visual inspection of every accelerated frame or every game scene.
    """
    examined = {
        53: (591, '4a11018c87cde8063663a8d446c7c8f93d99ad157ad9606e71f891a812f68032'),
        54: (1311, 'bd02f0e23d5d77dec8ad12bdacb3d708df57e1120c6e5a0759610fc09f51022e'),
        55: (1791, 'edaa868be35ee68703318902f9f8760ba717ca8fbc63de7f1b68edaa1112a4db'),
        56: (2031, 'cce64da0e544968b3af32c39e59ebc710d958d54b98563a200eb231ccd376a40'),
        57: (2631, '5ed12d16ee279436f6ec8746951c5d2916f8968e25afdbe60d2490efd915d057'),
    }
    dimensions = {53: (224, 63), 54: (192, 80), 55: (192, 64), 56: (256, 112), 57: (208, 48)}
    out = {}
    for label in ('baseline-r1-held', 'candidate-r1-held'):
        folder = P / 'private' / label
        raw = (folder / 'draws.bin').read_bytes()
        groups = collections.defaultdict(list)
        for off in range(0, len(raw), 64):
            frame, tick, logical, index = struct.unpack_from('<4I', raw, off)
            record = raw[off + 16:off + 64]
            shape = struct.unpack_from('<H', record, 22)[0]
            if shape not in examined: continue
            flags = struct.unpack_from('<I', record)[0]
            x, y = struct.unpack_from('<hh', record, 8)
            width, height = struct.unpack_from('<hh', record, 16)
            need(flags == 0 and x == 32 and (width, height) == dimensions[shape], 'Body direct-sprite geometry')
            need(struct.unpack_from('<II', record, 36) == (4096, 4096), 'Body unit scale')
            groups[shape].append(dict(frame=frame, tick=tick, logical=logical, object_index=index,
                                     rectangle=[x, y, width, height]))
        need(list(groups) == list(range(53, 58)), 'All five body blocks in order')
        facts = []
        for shape, rows in groups.items():
            inside = [r for r in rows if r['rectangle'][1] >= 0 and r['rectangle'][1] + r['rectangle'][3] <= 232
                      and r['rectangle'][0] >= 0 and r['rectangle'][0] + r['rectangle'][2] <= 320]
            need(inside, 'Body block never fully entered framebuffer')
            inset = [r for r in inside if r['rectangle'][0] >= 32 and r['rectangle'][0] + r['rectangle'][2] <= 288
                     and r['rectangle'][1] >= 44 and r['rectangle'][1] + r['rectangle'][3] <= 196]
            need(inset, 'Body block never fully entered conservative central rectangle')
            fact = dict(shape=shape, object_index=rows[0]['object_index'], dimensions=list(dimensions[shape]),
                        candidate_draw_records=len(rows), fully_inside_records=len(inside),
                        conservative_central_rectangle=[32, 44, 256, 152], conservative_central_records=len(inset),
                        first_fully_inside=inside[0], last_fully_inside=inside[-1])
            if label == 'candidate-r1-held':
                frame, digest = examined[shape]
                name = f'frame-{frame:05d}'
                meta = json.loads((folder / (name + '.json')).read_text())
                need(file_sha(folder / (name + '.pixels')) == digest, 'Reviewed image identity')
                matching = [r for r in inset if r['tick'] == meta['tick']]
                need(len(matching) == 1 and matching[0]['frame'] == frame - 1, 'Reviewed frame/geometry correspondence')
                fact['reviewed_capture'] = dict(capture_frame=frame, capture_tick=meta['tick'],
                                                logical=matching[0]['logical'], rectangle=matching[0]['rectangle'],
                                                pixel_sha256=digest, independently_visually_confirmed=True)
            facts.append(fact)
        out[label] = facts
    return dict(cases=out, primitive_path='Zero flags and width at most 256 select direct sprite assembly and the unconditional call at 0x800EE3E4 to 0x800EEACC; OT links are written at 0x800EEB50 and 0x800EEB60.',
                coverage='All five body-block representatives are visible in the pre-existing held-candidate captures; this is not exhaustive GPU-output or every-frame readability coverage.',
                exported_game_payload=False)


def negative_suite():
    """Deliberate in-memory evidence damage, with updated in-memory hashes.

    No original inputs or record files are edited. This challenges semantic
    completeness rather than testing only the outer SHA-256 integrity gate.
    """
    read_bytes, read_text = Path.read_bytes, Path.read_text
    label = 'candidate-r1-held'
    folder = P / 'private' / label
    mutations = ('empty_flow', 'missing_flow_thread', 'empty_draws', 'missing_draw',
                 'wrong_draw_logical', 'empty_visual', 'partial_visual',
                 'missing_frame', 'missing_logical', 'missing_signal_and_return',
                 'duplicate_clear', 'wrong_cleanup_ra', 'stack_drift',
                 'missing_renderer', 'mutated_body_object', 'final_image_truncated')
    outcomes = {}
    for mutation in mutations:
        replacements = {}
        run = json.loads(read_text(folder / 'run.json'))
        events = [json.loads(line) for line in read_text(folder / 'events.jsonl').splitlines()]
        changed_events = False
        if mutation in ('empty_flow', 'missing_flow_thread'):
            data = read_bytes(folder / 'flow.bin')
            replacements[folder / 'flow.bin'] = b'' if mutation == 'empty_flow' else data[16:]
        elif mutation in ('empty_draws', 'missing_draw', 'wrong_draw_logical'):
            data = read_bytes(folder / 'draws.bin')
            if mutation == 'empty_draws': data = b''
            elif mutation == 'missing_draw': data = data[64:]
            else:
                data = bytearray(data); struct.pack_into('<I', data, 8, 3); data = bytes(data)
            replacements[folder / 'draws.bin'] = data
        elif mutation in ('empty_visual', 'partial_visual'):
            data = read_bytes(folder / 'visual.bin')
            replacements[folder / 'visual.bin'] = b'' if mutation == 'empty_visual' else data[:-1]
        elif mutation == 'mutated_body_object':
            data = bytearray(read_bytes(folder / 'objects.bin'))
            data[8 + 128 + 16 * 48 + 22] ^= 1
            replacements[folder / 'objects.bin'] = bytes(data)
        elif mutation == 'final_image_truncated':
            replacements[folder / 'final.pixels'] = read_bytes(folder / 'final.pixels')[:320 * 72 * 2]
        else:
            changed_events = True
            if mutation == 'missing_frame':
                events = [e for e in events if not (e['kind'] == 'frame_state' and e['frame'] == 50)]
            elif mutation == 'missing_logical':
                events = [e for e in events if not (e['kind'] == 'logical_step' and e['logical'] == 50)]
            elif mutation == 'missing_signal_and_return':
                events = [e for e in events if not ((e['kind'] in ('signal_write', 'signal_read') and e['signal'] == 1)
                          or (e['kind'] == 'case_return' and e['clip'] == 1))]
            elif mutation == 'duplicate_clear':
                pos = next(i for i, e in enumerate(events) if e['kind'] == 'task15_registration' and e['callback'] == 0)
                events.insert(pos, dict(events[pos]))
            elif mutation == 'wrong_cleanup_ra':
                next(e for e in events if e['kind'] == 'task15_registration' and e['callback'] == 0)['ra'] ^= 4
            elif mutation == 'stack_drift':
                next(e for e in events if e['kind'] == 'logical_step' and e['inner'] == 2)['sp'] -= 4
            elif mutation == 'missing_renderer':
                events = [e for e in events if not (e['kind'] == 'renderer_call' and e['tick'] == 50)]
        if changed_events:
            for i, e in enumerate(events, 1): e['seq'] = i
            replacements[folder / 'events.jsonl'] = ('\n'.join(json.dumps(e) for e in events) + '\n').encode()
        for path, data in replacements.items(): run['output_sha256'][path.name] = sha(data)
        replacements[folder / 'run.json'] = json.dumps(run).encode()

        def fake_bytes(path):
            return replacements[path] if path in replacements else read_bytes(path)

        def fake_text(path, *args, **kwargs):
            return replacements[path].decode() if path in replacements else read_text(path, *args, **kwargs)

        def fake_sha(path):
            return sha(fake_bytes(path))

        with patch.object(Path, 'read_bytes', fake_bytes), patch.object(Path, 'read_text', fake_text), patch(__name__ + '.file_sha', fake_sha):
            try:
                inspect_run(label)
                rejected = False
            except (ValueError, KeyError, IndexError, struct.error):
                rejected = True
        outcomes[mutation] = rejected
    need(all(outcomes.values()), 'Damaged evidence accepted: ' + ', '.join(k for k, v in outcomes.items() if not v))
    return outcomes


def audit(available=False):
    labels = [label for label in LABELS if (P / 'private' / label / 'run.json').exists()]
    need(available or labels == list(LABELS), 'All final representative cases required')
    records = {label: inspect_run(label) for label in labels}
    baseline = records['baseline-r1-held']
    pairs = []
    for label in ('candidate-r1-held', 'candidate-natural', 'candidate-r1-toggle'):
        if label in records: pairs.append(compare_records(baseline, records[label]))
    for case in ('start-conflict', 'circle-conflict'):
        if all(mode + '-' + case in records for mode in ('baseline', 'candidate')):
            pairs.append(compare_records(records['baseline-' + case], records['candidate-' + case]))
    return dict(status='IN_PROGRESS' if available else 'PASS_WITH_LIMITS',
                runtime_executed_by_auditor=False, static_contract=static_contract(), body_geometry=body_geometry(),
                semantic_negative_tests=negative_suite() if not available else {},
                producer_source_sha256={name: file_sha(P / name) for name in ('observe.lua', 'run_probe.py', 'contract.py', 'policy.py', 'analyze.py', 'finalize.py', 'verify_saved.py')},
                audit_source_sha256=file_sha(Path(__file__)),
                cases=[records[label]['summary'] for label in labels], comparisons=pairs,
                limits=['Debugger PC redirection, not a persistent console patch.',
                        'Two updates per display callback is not a guarantee of twice real-time playback.',
                        'BGM control/API equivalence does not establish identical audio phase or duration.',
                        'Renderer candidate shape/configuration coverage does not by itself prove every final GPU primitive or body-text readability.',
                        'Final dialog region matches; the animated background is not required to be pixel identical.',
                        'Only the listed fixed-input opening cases and original revision are covered.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--available', action='store_true', help='Inspect only complete existing runs; cannot produce final PASS')
    parser.add_argument('--output', help='Fresh JSON basename in this review directory')
    args = parser.parse_args()
    result = audit(args.available)
    if args.output:
        name = Path(args.output)
        need(name.name == str(name) and name.suffix == '.json', 'Output basename')
        target = HERE / name
        need(not target.exists() and not target.is_symlink(), 'Fresh audit output')
        target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
