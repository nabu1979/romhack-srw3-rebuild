# SPDX-License-Identifier: MIT
"""Independent read-only audit of the one naturally booted copied-disc run."""
import collections
import importlib.util
import json
from pathlib import Path
import struct
from audit_runtime import native_envelope, need, sha, file_sha, mask_cache, NATURAL_SIGNALS, INTRO_DIALOG
from audit_callback import source, ROOT, START, END, EXE_SHA

HERE = Path(__file__).resolve().parent
P = HERE.parent / 'native-fastforward'
LABEL = 'native-cold-boot-v1'
FIXED_DISC = '9e0205243a6fc54beafe5a08969b74739d1bd82ee8b484de7b566532a2151a1d'
FIXED_SCENE = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'


def inspect():
    folder = P / 'private' / LABEL
    run = json.loads((folder / 'run.json').read_text())
    need(run['label'] == LABEL and run['case'] == 'cold-boot-r1' and run['mode'] == 'candidate', 'Cold run identity')
    need(run['returncode'] == 0 and not run['timed_out'] and run['inputs_unchanged'], 'Cold run completed with unchanged inputs')
    need(run['start_method'] == 'natural_disc_boot', 'Natural start method')
    for role, name in {'runner': 'run_boot.py', 'observer': 'observe_boot.lua', 'builder': 'build_hook.py',
                       'contract': 'contract.py', 'runner_helpers': 'run_probe.py'}.items():
        need(run['input_sha256'][role] == file_sha(P / name), 'Cold execution source ' + role)
    required = {'events.jsonl', 'logical.bin', 'objects.bin', 'flow.bin', 'draws.bin', 'visual.bin',
                'loaded-exe.payload', 'loaded-scene-block.bin', 'final.pixels', 'final.json', 'final.ram', 'card1.mcd', 'card2.mcd'}
    need(required <= set(run['output_sha256']), 'Cold evidence coverage')
    for name, digest in run['output_sha256'].items():
        need(Path(name).name == name and name not in ('.', '..') and file_sha(folder / name) == digest, 'Cold raw integrity: ' + name)
    for i in (1, 2): need(run['input_sha256'][f'card{i}'] == run['output_sha256'][f'card{i}.mcd'], 'Cold card unchanged')
    original = (ROOT / 'private/inputs/ps1-extracted/boot.exe').read_bytes()
    scene = (ROOT / 'private/inputs/ps1-extracted/3_SCE.BIN').read_bytes()
    need(sha(original) == EXE_SHA == run['input_sha256']['original_exe'] and sha(scene) == FIXED_SCENE == run['input_sha256']['original_sce'], 'Cold original identities')
    _, native, labels = source()
    expected_exe = bytearray(original); expected_exe[START - 0x8000f800:END - 0x8000f800] = native
    expected_scene = bytearray(scene)
    for i in range(6): expected_scene[0x3276 + 2 * i] += 5
    copied = P / 'private/candidate-copy-v3'
    need((copied / 'boot.exe').read_bytes() == expected_exe and (copied / '3_SCE.BIN').read_bytes() == expected_scene, 'Exact independent EXE/scenario copy recipe')
    need(run['input_sha256']['copied_exe'] == sha(expected_exe) and run['input_sha256']['copied_sce'] == sha(expected_scene), 'Launched copy identities')
    disc = HERE.parent / 'native-disc-patch/private/disc-copy-v3'
    need(run['input_sha256']['copied_disc'] == FIXED_DISC == file_sha(disc / 'srw3.bin'), 'Actual copied disc identity')
    need(run['input_sha256']['cue'] == file_sha(disc / 'srw3.cue'), 'Actual copied CUE identity')
    need((folder / 'loaded-exe.payload').read_bytes() == bytes(expected_exe[0x800:]), 'Entire naturally loaded EXE payload')
    need((folder / 'loaded-scene-block.bin').read_bytes() == bytes(expected_scene[0x23bc:0x4e3c]), 'Entire naturally loaded selector1 block')
    need(run['expected_loaded_exe_payload_sha256'] == sha(expected_exe[0x800:])
         and run['expected_loaded_scene_block_sha256'] == sha(expected_scene[0x23bc:0x4e3c]), 'Loaded hash declarations independent of manifest')
    args = run['launch_arguments']
    # Archived absolute launch paths may move during offline evidence relocation.
    # Bind the input by its verified hash and complete loaded bytes, not by the
    # former host's directory spelling.
    need(args.count('-iso') == 1 and Path(args[args.index('-iso') + 1]).name == 'srw3.cue', 'Launch uses copied-disc CUE')
    need('-loadexe' not in args and '-pcdrv' not in args and '-no-fastboot' in args and '-interpreter' in args, 'No external executable startup')
    need(args.count('-exec') == 1, 'One audited observer script')
    script_arg = args[args.index('-exec') + 1]
    need(script_arg.startswith('dofile(') and script_arg.endswith(')'), 'Observer launch expression')
    need(Path(json.loads(script_arg[7:-1])).name == 'observe_boot.lua', 'Audited observer script name')
    ev = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    need([e['seq'] for e in ev] == list(range(1, len(ev) + 1)), 'Cold event coverage')
    for k in ('frame', 'tick', 'logical'): need(all(a[k] <= b[k] for a, b in zip(ev, ev[1:])), 'Cold monotone ' + k)
    select = lambda kind: [e for e in ev if e['kind'] == kind]
    def one(kind, predicate=lambda e: True):
        rows = [e for e in select(kind) if predicate(e)]; need(len(rows) == 1, 'Cold unique ' + kind); return rows[0]
    need(not select('observer_error') and ev[0]['kind'] == 'observer_armed' and ev[0]['cpu_pc'] == 0xbfc00000, 'BIOS start and no observer error')
    loaded, verified, opening = one('executable_load_observed'), one('boot_image_verified'), one('opening_entry')
    need(loaded['cpu_pc'] == loaded['entry'] == 0x80054274 and loaded['payload_bytes'] == len(expected_exe) - 0x800, 'Actual original EXE entry capture')
    need(verified['code_bytes'] == 416 and verified['scene_block_bytes'] == 0x2a80
         and verified['cpu_register_writes'] == verified['ram_writes'] == 0, 'Read-only natural image checks')
    registered = one('task15_registration', lambda e: e['callback'] == START)
    clear = one('task15_registration', lambda e: e['callback'] == 0)
    done = one('complete')
    need(done is ev[-1] and done['reason'] == 'task15 cleared and 600 frames of episode introduction', 'Cold terminal completion')
    need(loaded['seq'] < verified['seq'] < opening['seq'] < registered['seq'] < clear['seq'], 'Disc load, scenario entry, callback registration order')
    native_envelope(run, ev, folder)
    steps, renders, frames = select('logical_step'), select('renderer_call'), select('frame_state')
    need(len(steps) == 5497 and [e['logical'] for e in steps] == list(range(1, 5498)), 'Cold complete 5497-update stream')
    need([e['tick'] for e in renders] == list(range(1, clear['tick'] + 1)), 'Cold renderer coverage')
    need([e['frame'] for e in frames] == list(range(opening['frame'] + 1, done['frame'] + 1)), 'Cold scoped Vsync coverage')
    groups = collections.defaultdict(list)
    for e in steps:
        groups[e['tick']].append(e)
        expected = e['inner'] == 1 and bool(e['pad_held'] & 8) and e['signal'] == 0 and not e['skip_active'] and not (e['pad_held'] | e['pad_pressed']) & 0x820
        need(e['extra_update'] is expected and not e['skip_active'], 'Cold independent acceleration policy')
        need(e['bgm'] == dict(bank=51, left=88, right=88, sequence=0, soundbank=1, state=129), 'Cold BGM controls')
    for render in renders:
        rows = groups[render['tick']]
        need([e['inner'] for e in rows] == list(range(1, len(rows) + 1)) and rows[0]['extra_update'] == (len(rows) == 2)
             and not rows[-1]['extra_update'] and render['logical'] == rows[-1]['logical'], 'Cold actual reentry policy and rendered endpoint')
    signals = [(e['logical'] + 1, e['signal']) for e in select('signal_write')]
    need(signals == [(e['logical'], e['signal']) for e in select('signal_read')]
         == [(logical + 2, signal) for logical, signal in NATURAL_SIGNALS], 'Cold natural signal positions and reads')
    need(not select('input_match') and done['input_hits'] == 0 and not select('voice_handler') and done['voice_requests'] == 0, 'Cold no skip or narration handler')
    need(not any(e['command'] >> 24 == 13 for e in select('sound_enqueue') if e['seq'] < clear['seq']), 'Cold narration enqueue absent')
    need([e['clip'] for e in select('case_return')] == [1, 2, 3, 4, 5], 'Cold signal branch return coverage')
    chain = [one('signal_write', lambda e: e['signal'] == 7), one('signal_read', lambda e: e['signal'] == 7), one('voice_stop_handler'),
             one('sound_enqueue', lambda e: e['command'] == 0x0e000000), clear, one('post_task15_registration', lambda e: e['callback'] == 0x800e6080), done]
    need(all(a['seq'] < b['seq'] for a, b in zip(chain, chain[1:])), 'Cold one ordered cleanup chain')
    need((clear['ra'], clear['vm_argument'], clear['vm_depth']) == (0x800ef84c, 0x80192317, 2), 'Cold original cleanup origin')
    need((done['vm_argument'], done['vm_opcode'], done['vm_depth'], done['task15']) == (0x80016507, 0xd0, 4, 0x800e6080)
         and done['frame'] >= clear['frame'] + 600 and done['pad_held'] == done['pad_pressed'] == 0, 'Cold episode introduction and release')
    controls = select('controller'); need(len(controls) == 8, 'Cold exact control schedule')
    need([(e['frame'], e['button'], e['down']) for e in controls[:6]] == [(a['frame'], a['button'], a['down']) for a in run['actions']], 'Cold startup controls')
    need(controls[6]['button'] == controls[7]['button'] == 'R1' and controls[6]['down'] is True and controls[7]['down'] is False
         and controls[6]['tick'] == 30 and controls[7]['frame'] == clear['frame'] + 1, 'Cold R1 start and release')
    raw = (folder / 'logical.bin').read_bytes(); width = 16 + 0xa2c
    need(len(raw) == len(steps) * width, 'Cold logical byte coverage'); states = []
    for i, e in enumerate(steps):
        off = i * width; need(struct.unpack_from('<4I', raw, off) == tuple(e[k] for k in ('frame', 'tick', 'logical', 'inner')), 'Cold logical metadata')
        state = raw[off + 16:off + width]
        need(struct.unpack_from('<h', state)[0] == 16 and struct.unpack_from('<I', state, 0xf4)[0] == e['thread15_pc']
             and struct.unpack_from('<I', state, 0xa28)[0] == e['signal'], 'Cold state/event correspondence')
        states.append(sha(state))
    raw = (folder / 'objects.bin').read_bytes(); off = 0; objects, object_rows = [], []
    while off < len(raw):
        need(off + 136 <= len(raw), 'Cold object header'); logical, count = struct.unpack_from('<II', raw, off); off += 8
        need(logical == len(objects) + 1 and count == steps[logical - 1]['object_count'] and count <= 256, 'Cold object row identity')
        need(off + 128 + count * 48 <= len(raw), 'Cold object completeness')
        header = raw[off:off + 128]; off += 128
        rows = [raw[off + i * 48:off + (i + 1) * 48] for i in range(count)]; off += count * 48
        object_rows.append(rows); objects.append(sha(header + b''.join(mask_cache(r) for r in rows)))
    need(len(objects) == len(steps), 'Cold object logical coverage')
    raw = (folder / 'flow.bin').read_bytes(); need(raw and len(raw) % 16 == 0, 'Cold nonempty flow alignment')
    flow = list(struct.iter_unpack('<4I', raw)); fg = collections.defaultdict(list)
    for logical, thread, pc, opcode in flow:
        need(1 <= logical <= len(steps) and 0 <= thread < 16 and 0 <= opcode <= 25, 'Cold flow bounds'); fg[logical].append(thread)
    need(list(fg) == list(range(1, len(steps) + 1)) and all(v == sorted(v) and set(v) == set(range(16)) for v in fg.values()), 'Cold all logical/thread flow coverage')
    raw = (folder / 'draws.bin').read_bytes(); need(raw and len(raw) % 64 == 0, 'Cold nonempty draw alignment'); dg = collections.defaultdict(list)
    for off in range(0, len(raw), 64):
        frame, tick, logical, index = struct.unpack_from('<4I', raw, off); dg[tick].append((frame, logical, index, raw[off + 16:off + 64]))
    need(set(dg) <= set(groups), 'Cold draw callback bounds')
    for e in renders:
        rows = object_rows[e['logical'] - 1]; drawn = dg[e['tick']]
        need([r[2] for r in drawn] == [i for i, r in enumerate(rows) if not struct.unpack_from('<I', r)[0] & 0x8000], 'Cold active-object draw coverage/order')
        for frame, logical, index, data in drawn:
            need(e['frame'] <= frame <= e['frame'] + 1 and logical == e['logical'] and mask_cache(data) == mask_cache(rows[index]), 'Cold draw-state correspondence')
    raw = (folder / 'visual.bin').read_bytes(); width = 4 + 0xa2c
    need(len(raw) % width == 0 and [struct.unpack_from('<I', raw, off)[0] for off in range(0, len(raw), width)] == list(range(registered['frame'] + 1, clear['frame'] + 1)), 'Cold active Vsync visual coverage')
    pixels = (folder / 'final.pixels').read_bytes(); meta = json.loads((folder / 'final.json').read_text())
    need(len(pixels) == 320 * 232 * 2 and sha(pixels[:320 * 72 * 2]) == INTRO_DIALOG
         and meta == dict(bpp=0, frame=done['frame'], tick=done['tick'], width=320, height=232), 'Cold complete introduction capture')
    spec = importlib.util.spec_from_file_location('frozen_boot_reference', HERE.parent / 'fastforward-review/audit_fastforward.py')
    old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old); baseline = old.inspect_run('baseline-r1-held')
    need(states[2:] == baseline['states'] and objects[2:] == baseline['objects'], 'Entire 5495-update visual/object suffix')
    suffix_flow = [(logical - 2, thread, pc, opcode) for logical, thread, pc, opcode in flow if logical > 2]
    need(suffix_flow == baseline['flow'], 'Entire 135388-invocation common suffix')
    return {'status': 'PASS_WITH_LIMITS', 'audit_source_sha256': sha(Path(__file__).read_bytes()),
            'native_envelope_source_sha256': sha((HERE / 'audit_runtime.py').read_bytes()),
            'new_game_runs_by_reviewer': 0, 'start_method': 'natural_disc_boot',
            'observer_pc_gpr_ram_writes': 0, 'snapshot_or_external_exe_loaded': False,
            'loaded_entire_exe_payload_sha256': sha(expected_exe[0x800:]), 'loaded_entire_selector1_block_sha256': sha(expected_scene[0x23bc:0x4e3c]),
            'copied_disc_sha256': FIXED_DISC, 'callbacks': len(renders), 'logical_updates': len(steps),
            'startup_prefix_updates': 2, 'exact_visual_object_suffix_updates': len(states) - 2,
            'exact_suffix_subvm_invocations': len(suffix_flow), 'extra_updates': len(steps) - len(renders),
            'first_callback_vsync': select('native_entry')[0]['frame'], 'cleanup_vsync': clear['frame'], 'final_vsync': done['frame'],
            'single_cleanup_chain': True, 'no_narration_enqueue': True, 'bgm_controls_preserved': True,
            'source_sha256': {name: file_sha(P / name) for name in ('run_boot.py', 'observe_boot.lua', 'build_hook.py', 'run_probe.py', 'contract.py')},
            'scope': 'one fixed copied-disc natural boot; two startup updates are separate from the frozen 5495-update suffix; no all-input/all-scene/hardware or acoustic claim'}


if __name__ == '__main__': print(json.dumps(inspect(), indent=2))
