# SPDX-License-Identifier: MIT
"""Read existing evidence and prepare metadata only. Never launches an emulator.

The old controller chain is provenance, not proof that those absolute timings
remain valid with the integrated title/cache executable. Outputs stay private.
"""
from pathlib import Path
import hashlib
import json
import re
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE.parent / 'private'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def lua(value):
    if value is None:
        return 'nil'
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=True)
    if isinstance(value, list):
        return '{' + ','.join(map(lua, value)) + '}'
    return '{' + ','.join('[' + lua(k) + ']=' + lua(v) for k, v in value.items()) + '}'


def fingerprint(data):
    need(len(data) == 0x200000, 'Expected a complete existing RAM capture')
    def u(a, n=4):
        p = a & 0x1fffff
        return int.from_bytes(data[p:p+n], 'little')
    depth = u(0x8013bf98)
    need(depth <= 16, 'Bounded VM return-stack depth')
    menu = u(0x8013c12c, 1)
    row = u(0x80156168 + menu, 1)
    state = u(0x8013bd3c)
    return dict(parameter=u(0x8013bf78), opcode=u(0x8013bf7c), depth=depth,
                prefix=[u(0x80150d08 + 4*i) for i in range(depth)],
                menu=menu, row=row, choice=u(0x80152660 + row, 1),
                state_pointer=state, selector=u(state + 0x12, 1),
                map=u(state + 0x10, 1), raw_pointer=u(0x8013bd34),
                continuation=u(0x80156488))


def writes_sp(w):
    op, rs, rt, rd, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 63
    if op == 0:
        return rd == 29 and fn in (0, 2, 3, 4, 6, 7, 9, 16, 18, 32, 33,
                                  34, 35, 36, 37, 38, 39, 42, 43)
    return rt == 29 and (8 <= op <= 15 or 32 <= op <= 38 or
                         op in (16, 17, 18, 19) and rs in (0, 2))


def scan_sp(data, base):
    return [base + off for off in range(0, len(data)-3, 4)
            if writes_sp(struct.unpack_from('<I', data, off)[0])]


def generate():
    OUT.mkdir(exist_ok=True)
    bh = ROOT / 'battle-handoff/private'
    old = json.loads((bh / 'replay-plan.json').read_text())
    frames = 0
    historical = []
    for p in old:
        historical.append(dict(label=p['label'], historical_start=frames,
            frames=p['frames'], actions=p['actions'],
            source=str(Path(p['source']).relative_to(ROOT))))
        frames += p['frames']
    need(frames == 26100, 'Pinned eighteen-slice route duration')
    battle = []
    for p in sorted(bh.glob('battle*/run.json')):
        number = int(p.parent.name[6:8])
        if number > 23:
            continue
        run = json.loads(p.read_text())
        text = (p.parent / 'config.lua').read_text()
        duration = int(re.search(r'frames=(\d+)', text)[1])
        initial, final = (p.parent / 'initial.ram').read_bytes(), (p.parent / 'final.ram').read_bytes()
        item = dict(label=p.parent.name, frames=duration, actions=run['actions'],
                    initial=fingerprint(initial), final=fingerprint(final),
                    initial_sha256=sha(initial), final_sha256=sha(final),
                    source=str(p.relative_to(ROOT)))
        battle.append(item)
        historical.append(dict(item, historical_start=frames))
        frames += duration
    need(len(battle) == 23 and frames == 34500, 'Forty-one-slice historical prompt route')
    need(all(previous['final']==current['initial']for previous,current in zip(battle,battle[1:])),
         'Recorded battle intervals have continuous structural endpoint identity')
    target = battle[-1]['final']
    need(target['parameter'] == 0x80011d56 and target['opcode'] == 0x51 and
         target['depth'] == 6 and target['prefix'][-1] == 0x800173b1 and
         target['menu'] == 11 and target['row'] == target['choice'] == 0,
         'Known final counter prompt identity')
    integrated = ROOT / 'episode-title/native-title-cache-integration/private/candidate-02'
    map_ram = (integrated / 'loop-setup.ram').read_bytes()
    fixed = [(3900,'START',True),(3930,'START',False),(4500,'START',True),(4530,'START',False),
             (5400,'CIRCLE',True),(5430,'CIRCLE',False),(6200,'R1',True),(6260,'R1',False),
             (8400,'R1',True),(8450,'R1',False),(8430,'START',True),(8445,'START',False)]
    recipe = dict(schema='native-square-finite-route-preparation-v1', game_run=False,
        validated_native_skip_route=False,
        target=target,
        integrated_prelude=dict(source='episode-title/native-title-cache-integration/private/observer-draft-04/observe_native.lua',
            actions=[dict(frame=f, button=b, down=d) for f,b,d in sorted(fixed)],
            circle_pulses=dict(begin=8700, period=80, down_remainder=30, up_remainder=40),
            stop=dict(pc=0x8008881c, parameter=0x80010d03, selector=1, map=1, depth=0),
            observed_existing_frame=12203, proposed_frame_budget=18000,
            fingerprint=fingerprint(map_ram), ram_sha256=sha(map_ram)),
        proposed_bridge=dict(status='unexecuted hypothesis; stop on signature mismatch',
            actions=[dict(frame=30,button='CIRCLE',down=True),dict(frame=40,button='CIRCLE',down=False)],
            budget=600, target=battle[0]['initial'],
            reason='Original eighteen-slice last input opens Move/Spirit/Ability; fresh-map equivalence is unproven.'),
        battle=battle,
        finite_budgets=dict(first_map=18000, bridge=600, recorded_battle_route=8400,
            per_stage_extension=600, total_to_prompt=42000, prompt_to_outer_return=3600),
        stop_policy='At target prompt, release all overrides, require two neutral input invocations, capture; do not press battle input in reachability pass.',
        historical_original_route=historical,
        historical_prompt_frame=frames,
        old_snapshot_restore_used_by_source=True,
        old_snapshot_import_allowed_for_candidate=False,
        note='Inputs and semantic fingerprints only. Neither a snapshot nor game memory is written by this generator.')
    (OUT / 'replay-plan.json').write_text(json.dumps(recipe, indent=2)+'\n')
    (OUT / 'replay-plan.lua').write_text('return '+lua(recipe)+'\n')
    boot_path = ROOT / 'episode-title/native-title-cache-integration/private/build-01/boot.exe'
    bios_path = ROOT / 'private/tools/redux/squashfs-root/usr/share/pcsx-redux/resources/openbios.bin'
    boot, bios = boot_path.read_bytes(), bios_path.read_bytes()
    core = json.loads((HERE.parent.parent / 'core/candidate-manifest.json').read_text())
    need(sha(boot) == core['expected_base_boot_sha256'], 'Integrated BOOT SHA gate')
    need(sha(bios) == '23993a04308bc8ac2ce990b4309ce0a2c403b2aac378508c6acfe6c5f9d4ae0f', 'Fixed BIOS SHA gate')
    probes = dict(boot_sha256=sha(boot), bios_sha256=sha(bios),
        boot_sp_writer_candidates=scan_sp(boot[2048:],0x80010000),
        bios_sp_writer_candidates=scan_sp(bios,0xbfc00000),
        instruction_words_published=False,
        provisional=True,
        requirements=['Scan the actually loaded RAM BIOS code and actual media wrapper/core, not only ROM.',
                      'Instrument changed words in executable domains before they can execute.',
                      'Reject unregistered execution domains; load-delay and callback-order probe required.',
                      'Static candidate counts are not observed high-water evidence.'])
    (OUT / 'sp-probe-plan.json').write_text(json.dumps(probes, indent=2)+'\n')
    summary=dict(preparation_only=True, historical_slices=len(historical), historical_prompt_vsync=frames,
        battle_slices=len(battle), battle_vsync=8400, proposed_bridge_validated=False,
        boot_sp_candidates=len(probes['boot_sp_writer_candidates']),
        bios_sp_candidates=len(probes['bios_sp_writer_candidates']),
        runtime_executed=False, media_modified=False)
    (OUT / 'preparation-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


if __name__ == '__main__':
    print(json.dumps(generate(), indent=2))
