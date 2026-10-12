# SPDX-License-Identifier: MIT
"""Read-only independent audit of ten paired opening runs and one bootstrap.

Never launches an emulator, calls the producer writer, or writes input assets.
Only this directory may receive numeric/hash output. Raw observations remain private.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
P = HERE.parent / 'prototype-minimal'
BASE, BEGIN, END = 0x8018F060, 0x3251, 0x32B8
SUFFIXES = ('natural', 'start-early', 'circle-middle', 'circle-held', 'start-late')


def need(ok, description):
    if not ok:
        raise ValueError(description)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, P / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pair_fields(events, kind, fields):
    return [tuple(e[k] for k in fields) for e in events if e['kind'] == kind]


def analyzer_negatives():
    """Mutate only in-memory reads; no replay folders or original files are copied.

    Semantic tests deliberately refresh the in-memory manifest after mutation so
    they exercise deeper completeness gates rather than merely a hash mismatch.
    """
    analyzer = load_module('producer_analyzer_audited', 'analyze.py')
    need(analyzer.compare('original-natural', 'candidate-natural')['passed'], 'positive analyzer control')
    read_bytes, read_text = Path.read_bytes, Path.read_text
    names = ('hash_mismatch', 'empty_visual', 'partial_visual', 'missing_frame',
        'duplicate_clear', 'missing_returns', 'conflicting_BGM_tick', 'missing_manifest_key')
    outcomes = {}
    for name in names:
        replacements = {}
        for mode in ('original', 'candidate'):
            folder = P / 'private' / (mode + '-natural')
            run = json.loads(read_text(folder / 'run.json'))
            events = [json.loads(s) for s in read_text(folder / 'events.jsonl').splitlines()]
            visual = read_bytes(folder / 'visual.bin')
            changed_events = False
            if name == 'hash_mismatch':
                visual = bytes((visual[0] ^ 1,)) + visual[1:]
            elif name == 'empty_visual':
                visual = b''
            elif name == 'partial_visual':
                visual = visual[:-1]
            elif name == 'missing_frame':
                events = [e for e in events if not (e['kind'] == 'frame_state' and e['frame'] == 50)]
                size = 4 + 0xA2C
                visual = visual[:49 * size] + visual[50 * size:]
                changed_events = True
            elif name == 'duplicate_clear':
                index = next(i for i, e in enumerate(events) if e['kind'] == 'task15_registration' and e['callback'] == 0)
                events.insert(index, copy.deepcopy(events[index]))
                changed_events = True
            elif name == 'missing_returns':
                events = [e for e in events if e['kind'] != 'case_return']
                changed_events = True
            elif name == 'conflicting_BGM_tick' and mode == 'original':
                next(e for e in events if e['kind'] == 'frame_state' and e['frame'] == 120)['bgm']['left'] ^= 1
                changed_events = True
            elif name == 'missing_manifest_key':
                del run['output_sha256']['visual.bin']
            if visual != read_bytes(folder / 'visual.bin'):
                replacements[folder / 'visual.bin'] = visual
                if name != 'hash_mismatch':
                    run['output_sha256']['visual.bin'] = sha(visual)
            if changed_events:
                for index, event in enumerate(events, 1):
                    event['seq'] = index
                encoded = ('\n'.join(json.dumps(e) for e in events) + '\n').encode()
                replacements[folder / 'events.jsonl'] = encoded
                run['output_sha256']['events.jsonl'] = sha(encoded)
            replacements[folder / 'run.json'] = json.dumps(run).encode()

        def fake_bytes(path):
            return replacements[path] if path in replacements else read_bytes(path)

        def fake_text(path, *args, **kwargs):
            return replacements[path].decode() if path in replacements else read_text(path, *args, **kwargs)

        with patch.object(Path, 'read_bytes', fake_bytes), patch.object(Path, 'read_text', fake_text):
            try:
                rejected = not analyzer.compare('original-natural', 'candidate-natural')['passed']
            except (ValueError, KeyError, IndexError):
                rejected = True
        outcomes[name] = rejected
    need(all(outcomes.values()), 'analyzer negative accepted: ' + ', '.join(k for k, v in outcomes.items() if not v))
    return outcomes


def audit_run(label, scene, sources, input_hashes):
    folder = P / 'private' / label
    run = json.loads((folder / 'run.json').read_text())
    need(run['returncode'] == 0 and not run['timed_out'] and run['inputs_unchanged'], 'run completion')
    hashes = run['output_sha256']
    needed = {'events.jsonl', 'visual.bin', 'initial.pixels', 'initial.json', 'final.pixels', 'final.json', 'final.ram', 'card1.mcd', 'card2.mcd'}
    need(needed <= set(hashes), 'output manifest coverage')
    for name, expected in hashes.items():
        need(Path(name).name == name and name not in ('.', '..'), 'output name')
        need(file_sha(folder / name) == expected, 'output integrity')
    for key, expected in input_hashes.items():
        need(run['input_sha256'][key] == expected, 'fixed input hash')
    for key in ('observer', 'runner'):
        need(run['input_sha256'][key] in sources, 'preserved source version missing')
    need(run['input_sha256']['contract'] == file_sha(P / 'contract.py'), 'contract version')
    events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()]
    need([e['seq'] for e in events] == list(range(1, len(events) + 1)), 'event sequence')
    need(all(a['frame'] <= b['frame'] and a['tick'] <= b['tick'] for a, b in zip(events, events[1:])), 'event monotonicity')
    need(not any(e['kind'] == 'observer_error' for e in events), 'observer error')
    done = [e for e in events if e['kind'] == 'complete']
    need(len(done) == 1 and done[0] is events[-1], 'terminal event')
    done = done[0]
    need(done['reason'] == 'task15 cleared and 600 frames of episode introduction', 'terminal reason')
    clears = [e for e in events if e['kind'] == 'task15_registration' and e['callback'] == 0]
    need(len(clears) == 1, 'opening clear count')
    clear = clears[0]
    need(clear['ra'] == 0x800EF84C and clear['vm_argument'] == BASE + 0x32B7 and clear['vm_depth'] == 2, 'cleanup origin')
    need(done['frame'] - clear['frame'] == 600, 'post-cleanup observation span')
    need((done['vm_argument'], done['vm_opcode'], done['vm_depth'], done['task15']) == (0x80016507, 0xD0, 4, 0x800E6080), 'episode waiting boundary')
    need(done['pad_pressed'] == done['pad_held'] == 0 and done['bgm']['bank'] == 53, 'episode input/BGM')
    frames = [e for e in events if e['kind'] == 'frame_state']
    need([e['frame'] for e in frames] == list(range(1, done['frame'] + 1)), 'complete frame stream')
    lifetime = [e for e in events if e['seq'] <= clear['seq']]
    body = [e for e in frames if e['frame'] <= clear['frame']]
    need(body[0]['tick'] == 1 and body[-1]['tick'] == clear['tick'], 'logical tick endpoints')
    need(all(b['tick'] - a['tick'] in (0, 1) for a, b in zip(body, body[1:])), 'logical tick gaps')
    data = (folder / 'visual.bin').read_bytes()
    size = 4 + 0xA2C
    need(len(data) == len(body) * size, 'visual stream size')
    visuals, bgms = {}, {}
    for i, state in enumerate(body):
        offset = i * size
        need(struct.unpack_from('<I', data, offset)[0] == state['frame'], 'visual/frame alignment')
        tick = state['tick']
        digest = sha(data[offset + 4:offset + size])
        need(tick not in visuals or visuals[tick] == digest, 'duplicate visual tick conflict')
        need(tick not in bgms or bgms[tick] == state['bgm'], 'duplicate BGM tick conflict')
        visuals[tick], bgms[tick] = digest, state['bgm']
    need(sorted(visuals) == list(range(1, clear['tick'] + 1)), 'visual logical tick completeness')
    writes = pair_fields(lifetime, 'signal_write', ('tick', 'signal'))
    reads = pair_fields(lifetime, 'signal_read', ('tick', 'signal'))
    need(writes == reads and [s for _, s in writes].count(7) == 1 and writes[-1][1] == 7, 'signal write/read contract')
    signals = [s for _, s in reads if 1 <= s <= 6]
    returns = [e for e in lifetime if e['kind'] == 'case_return']
    need([e['clip'] for e in returns] == signals, 'case return completeness')
    for e in returns:
        need(e['branch_argument'] == BASE + 0x328A + 8 * (e['clip'] - 1) and e['vm_depth'] == 2, 'case return boundary')
    voice = [e['command'] for e in lifetime if e['kind'] == 'sound_enqueue' and e['command'] >> 24 == 13]
    candidate = run['mode'] == 'candidate'
    need(run['mode'] in ('candidate', 'original') and label.startswith(run['mode'] + '-'), 'run mode')
    need(voice == ([] if candidate else [0x0D017A00 + s for s in signals]), 'exact voice command sequence')
    need(done['voice_requests'] == len(voice), 'complete voice count')
    need(sum(e['kind'] == 'voice_handler' for e in lifetime) == len(voice), 'voice handler count')
    need(all(e['queue_count'] < 63 for e in events if e['kind'] == 'sound_enqueue'), 'enqueue was not full')
    stops = [e for e in lifetime if e['kind'] == 'voice_stop_handler']
    stop_commands = [e for e in lifetime if e['kind'] == 'sound_enqueue' and e['command'] == 0x0E000000]
    need(len(stops) == len(stop_commands) == 1 and stops[0]['seq'] < stop_commands[0]['seq'] < clear['seq'], 'stop then cleanup ordering')
    patch_events = [e for e in events if e['kind'] == 'patch_applied']
    need(len(patch_events) == int(candidate) and done['patched'] is candidate, 'patch mode/count')
    if candidate:
        need(patch_events[0]['frame'] == 0 and patch_events[0]['changed_bytes'] == 6, 'patch bounds')
    expected = bytearray(scene[BEGIN:END])
    if candidate:
        for i in range(6):
            expected[0x3276 + 2 * i - BEGIN] += 5
    ram = (folder / 'final.ram').read_bytes()
    need(len(ram) == 0x200000 and ram[(BASE & 0x1FFFFF) + BEGIN:(BASE & 0x1FFFFF) + END] == expected, 'final scene window')
    for n in (1, 2):
        need(hashes[f'card{n}.mcd'] == input_hashes[f'card{n}'], 'disposable card changed')
    meta = json.loads((folder / 'final.json').read_text())
    need(meta == {'bpp': 0, 'frame': done['frame'], 'height': 232, 'tick': done['tick'], 'width': 320}, 'final capture metadata')
    need((folder / 'final.pixels').stat().st_size == 320 * 232 * 2, 'final pixels length')
    controllers = [e for e in events if e['kind'] == 'controller']
    need(len(controllers) == len(run['actions']), 'controller count')
    for action, event in zip(run['actions'], controllers):
        basis = run.get('action_basis', 'frame')
        need((event[basis], event['button'], event['down']) == (action['frame'], action['button'], action['down']), 'input schedule')
    hits = [e for e in lifetime if e['kind'] == 'input_match']
    need(len(hits) == int(bool(controllers)) == done['input_hits'], 'single existing skip input')
    if controllers:
        expected_button = 0x800 if controllers[0]['button'] == 'START' else 0x20
        need(hits[0]['effective_input'] == expected_button and hits[0]['mask'] == 0x820, 'single-button input mapping')
        need(controllers[-1]['down'] is False, 'input released')
        if not label.endswith('circle-held'):
            need(controllers[-1]['frame'] < clear['frame'], 'release before cleanup')
    carried = sum(e['pad_pressed'] != 0 or e['pad_held'] != 0 for e in frames if e['frame'] > clear['frame'])
    need((carried > 0) if label.endswith('circle-held') else (carried == 0), 'bounded input carryover observation')
    need('TELOP ERROR' not in (folder / 'runtime.log').read_text() and 'TELOP FINISH ERROR' not in (folder / 'runtime.log').read_text(), 'runtime error log')
    return {'run': run, 'events': events, 'visuals': visuals, 'bgms': bgms, 'summary': {
        'label': label, 'event_count': len(events), 'output_hashes_verified': len(hashes),
        'cleanup_frame': clear['frame'], 'cleanup_tick': clear['tick'], 'final_frame': done['frame'],
        'signal_sequence': [s for _, s in reads], 'voice_requests': len(voice),
        'case_return_count': len(returns), 'input_match_count': len(hits),
        'post_cleanup_nonzero_pad_frames': carried,
        'final_pixel_sha256': hashes['final.pixels'], 'event_sha256': hashes['events.jsonl'],
        'visual_sha256': hashes['visual.bin'], 'observer_sha256': run['input_sha256']['observer'],
        'runner_sha256': run['input_sha256']['runner']}}


def audit():
    need(file_sha(P / 'publication_manifest.json') == 'a3a7c178336afdfa4464e304a2db83a43b3acf89bff33d89e8a6c2b10e80eb7e', 'frozen producer manifest identity')
    publication = json.loads((P / 'publication_manifest.json').read_text())
    sums = json.loads((P / 'SHA256SUMS.json').read_text())
    need(publication['status'] == 'frozen_public_allowlist' and len(publication['files']) == 15, 'publication coverage')
    allowed = set()
    for item in publication['files']:
        relative = Path(item['path'])
        need(not relative.is_absolute() and '..' not in relative.parts and 'private' not in relative.parts, 'public path scope')
        path = P / relative
        need(not path.is_symlink() and path.is_file() and path.suffix in ('.md','.py','.lua','.json','.txt'), 'public text/source file')
        need(path.stat().st_size == item['bytes'] and file_sha(path) == item['sha256'] == sums[str(relative)], 'publication file hash')
        content = path.read_text()
        need(not any(prefix in content for prefix in ('/workspace/', '/home/agent/', '/tmp/', 'data:image/', 'base64,')), 'private absolute path or encoded payload')
        allowed.add(str(relative))
    need(len(allowed) == 15 and set(sums) == allowed | {'publication_manifest.json'}, 'publication exact membership')
    need(sums['publication_manifest.json'] == file_sha(P / 'publication_manifest.json'), 'publication self anchor')
    source_files = sorted(p for p in P.rglob('*') if p.is_file() and 'private' not in p.relative_to(P).parts)
    before = {str(p.relative_to(P)): file_sha(p) for p in source_files}
    paths = {'exe': ROOT / 'private/inputs/ps1-extracted/boot.exe', 'sce': ROOT / 'private/inputs/ps1-extracted/3_SCE.BIN',
        'disc': ROOT / 'private/inputs/disc/srw3.bin', 'cue': ROOT / 'private/inputs/disc/srw3.cue',
        'bios': ROOT / 'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin',
        'app': ROOT / 'private/tools/redux/squashfs-root/AppRun',
        'card1': ROOT / 'battle-handoff/private/replay/run01/new-card1.mcd',
        'card2': ROOT / 'battle-handoff/private/replay/run01/new-card2.mcd',
        'snapshot': P / 'private/bootstrap/entry.snapshot'}
    hashes = {k: file_sha(v) for k, v in paths.items()}
    sys.path.insert(0, str(P))
    contract = load_module('independent_contract_import', 'contract.py')
    for key in ('exe', 'sce', 'disc', 'bios', 'app'):
        need(hashes[key] == getattr(contract, key.upper() + '_SHA'), 'established original hash')
    exe, scene = paths['exe'].read_bytes(), paths['sce'].read_bytes()
    need(exe[:8] == b'PS-X EXE' and struct.unpack_from('<I', exe, 0x18)[0] == 0x80010000, 'EXE base/header')
    # Independently decode signed operand-relative branches, not producer.model_case.
    targets = []
    for i in range(1, 7):
        slot = 0x3274 + 2 * i
        old = struct.unpack_from('<h', scene, slot)[0]
        target = slot + old
        need(scene[target:target + 5] == bytes((0x62, 0, 0x7A, 1, i)), 'voice request boundary')
        need(scene[target + 5] == 3, 'original branch opcode')
        arg = target + 6
        need(arg + struct.unpack_from('<h', scene, arg)[0] == 0x3268, 'signed branch target')
        need(slot + old + 5 == target + 5 and old + 5 < 128, 'one-byte redirect')
        targets.append(target + 5)
    need(scene[0x3268:0x326B] == bytes((10, 1, 0)) and scene[0x32B4:0x32B8] == bytes((0x62, 4, 0xA2, 4)), 'wait/cleanup boundary')
    # Hook words and data addresses independently resolved from the original EXE.
    words = {0x80069D60:0x3C048014, 0x80069D64:0x8C84BF78, 0x80069D8C:0xAC24BF78,
        0x80069D90:0x03E00008, 0x80069D94:0x3402F000,
        0x8006975C:0x2442BD30, 0x80069760:0x00042080, 0x8006976C:0xAC850000,
        0x800EF860:0x8C63C064, 0x800EF868:0x8C620A28, 0x800EAEE4:0xAC620A28,
        0x800EA770:0x944257E2, 0x800EA778:0x00441024, 0x800EA77C:0x14400003,
        0x80055418:0x90A30149, 0x8005541C:0x2402003F, 0x80055420:0x14620003,
        0x80055438:0xAC440000, 0x80055DC0:0xA6050144, 0x80055DC8:0xA6060146}
    for address, expected in words.items():
        need(struct.unpack_from('<I', exe, address - 0x8000F800)[0] == expected, 'independent hook instruction')
    source_candidates = [P / name for name in ('observe.lua', 'run_probe.py')]
    source_candidates += [P / 'source-versions' / name for name in
        ('observe-v0-bootstrap.lua', 'observe-v1-natural.lua', 'run-v1-natural.py')]
    sources = {file_sha(p): p.name for p in source_candidates}
    bootstrap_folder = P / 'private/bootstrap'
    bootstrap = json.loads((bootstrap_folder / 'run.json').read_text())
    need(bootstrap['mode'] == 'bootstrap' and bootstrap['returncode'] == 0 and not bootstrap['timed_out'] and bootstrap['inputs_unchanged'], 'bootstrap completion')
    need(bootstrap['input_sha256']['observer'] in sources and bootstrap['input_sha256']['runner'] in sources, 'bootstrap source preservation')
    for key, digest in hashes.items():
        if key != 'snapshot':
            need(bootstrap['input_sha256'][key] == digest, 'bootstrap input identity')
    for name, digest in bootstrap['output_sha256'].items():
        need(Path(name).name == name and file_sha(bootstrap_folder / name) == digest, 'bootstrap output integrity')
    entry_events = [json.loads(line) for line in (bootstrap_folder / 'events.jsonl').read_text().splitlines()]
    need([e['seq'] for e in entry_events] == list(range(1, len(entry_events) + 1)), 'bootstrap event sequence')
    entry = [e for e in entry_events if e['kind'] == 'entry_snapshot']
    need(len(entry) == 1 and entry[0]['tick'] == 2 and entry[0]['voice_requests'] == 0 and entry[0]['task15'] == 0x800E97AC, 'pre-first-voice snapshot boundary')
    need(entry[0]['pad_pressed'] == entry[0]['pad_held'] == 0 and entry[0]['bgm']['bank'] == 51, 'entry neutral state')
    need(entry_events[-1]['kind'] == 'complete' and entry_events[-1]['reason'] == 'pre-first-voice entry captured', 'bootstrap terminal event')
    results, pairs = [], []
    for suffix in SUFFIXES:
        a, b = (audit_run(mode + '-' + suffix, scene, sources, hashes) for mode in ('original', 'candidate'))
        need(a['run']['input_sha256'] == b['run']['input_sha256'] and a['run']['actions'] == b['run']['actions'], 'paired inputs/source versions')
        need(a['visuals'] == b['visuals'] and a['bgms'] == b['bgms'], 'paired logical visual/BGM equality')
        for kind, fields in [('case_return', ('tick','clip','branch_argument','vm_depth','sp','ra')), ('input_match', ('tick','effective_input','mask','pad_pressed','pad_held'))]:
            need(pair_fields(a['events'], kind, fields) == pair_fields(b['events'], kind, fields), 'paired event boundary')
        for kind, fields in [('sequence_play', ('a0','a1','a2')), ('sequence_volume', ('a0','a1','a2','a3'))]:
            need(pair_fields(a['events'], kind, fields) == pair_fields(b['events'], kind, fields), 'paired BGM API arguments')
        other = lambda r: [(e['command'], e['ra']) for e in r['events'] if e['kind'] == 'sound_enqueue' and e['command'] >> 24 != 13]
        need(other(a) == other(b), 'paired non-voice commands through final observation')
        need(a['summary']['final_pixel_sha256'] == b['summary']['final_pixel_sha256'], 'paired final image')
        results.extend([a['summary'], b['summary']])
        pairs.append({'case': suffix, 'logical_tick_count': len(a['visuals']), 'logical_visual_sha256': sha(json.dumps(a['visuals'], sort_keys=True).encode()),
            'vsync_difference': a['summary']['cleanup_frame'] - b['summary']['cleanup_frame']})
    negatives = analyzer_negatives()
    finalized = load_module('producer_finalize_audited', 'finalize.py').collect()
    need(json.loads(json.dumps(finalized)) == json.loads((P / 'results/runtime-validation.json').read_text()), 'final validation regeneration')
    need(before == {str(p.relative_to(P)): file_sha(p) for p in source_files}, 'producer changed during review')
    need(hashes == {k: file_sha(v) for k, v in paths.items()}, 'protected inputs changed during review')
    return {'status':'PASS_WITH_LIMITS', 'new_game_runs':0, 'external_writes':0,
        'producer_public_files_sha256':{k:v for k,v in before.items() if k in allowed | {'publication_manifest.json','SHA256SUMS.json'}},
        'producer_files_unchanged_during_review':True, 'protected_input_sha256':hashes,
        'recorded_runs_verified':11,
        'public_allowlist_members':15, 'public_files_including_manifests':17,
        'producer_final_validation_regeneration_equal':True,
        'independent_hook_instruction_gates':len(words), 'redirect_targets':targets,
        'bootstrap_output_hashes_verified':len(bootstrap['output_sha256']),
        'runs':results, 'pairs':pairs, 'in_memory_negative_rejections':negatives,
        'limits':['Visual equality is the complete 0xA2C-byte visual-state record per logical task tick, not every rendered pixel.',
            'Case-return stack evidence is VM depth and CPU SP/RA, not full VM stack contents.',
            'BGM evidence is separate command flow and six state fields, not PCM equality or an audition of XA music content.',
            'Natural flow exercises voices 1 through 5 only; voice 6 is checked statically and by the host contract.',
            'The two-Vsync difference correlates with CD activity; causality is an inference.',
            'Skip coverage is the recorded early START, middle CIRCLE, held CIRCLE, and late START cases only.',
            'Held CIRCLE intentionally remains nonzero after cleanup; the final neutral pad and first-dialogue image do not prove every hold duration safe.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='audit-normal.json')
    args = parser.parse_args()
    destination = HERE / args.output
    need(destination.parent.resolve() == HERE and destination.suffix == '.json' and not destination.is_symlink(), 'review output bound')
    result = audit()
    destination.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status':result['status'], 'pairs':result['pairs'], 'runs':len(result['runs'])}, indent=2))
