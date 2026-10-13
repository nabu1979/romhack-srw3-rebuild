# SPDX-License-Identifier: MIT
"""Read-only run46 scalar diagnostic. Never a native-ready combat profile.

Uses existing extraction primitives, growth models and semantic contracts.
Does not run game code, patch memory, change eligibility, or write originals.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIXED = [(4, 2, 30, 2, 85, 6, 0, 120), (63, 21, 224, 21, 320, 4, 1, 825)]


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    out = importlib.util.module_from_spec(spec)
    sys.modules[name] = out
    spec.loader.exec_module(out)
    return out


def checked_sources(repo, private):
    pins = json.loads((HERE / 'source-pins.json').read_text())['sources']
    paths = {k: (Path(repo) if v['scope'] == 'repository' else Path(private)) / v['relative_path']
             for k, v in pins.items()}
    data = {k: p.read_bytes() for k, p in paths.items()}
    for k, value in data.items():
        require(sha(value) == pins[k]['sha256'], 'Source revision mismatch: ' + k)
    return paths, data, {k: sha(v) for k, v in data.items()}


def numeric_actor(live, exe, ram, fixed):
    """Narrow adaptation of extract_actor: identical known numeric fields only.

    Existing extract_actor's skill60-only guard cannot accept Koji skill78.
    Both selected IDs must dispatch to the already checked no-base-bonus target.
    Their other battle effects remain unresolved, not erased from the profile.
    """
    slot, raw_slot, rid, pilot_slot, pid, level, wslot, wid = fixed
    u = ram.u32(0x8013BD28) + 16 * slot
    r = ram.u32(0x8013BD34) + 30 * ram.u8(u + 2)
    p = ram.u32(0x8013BD38) + 12 * ram.u8(r + 16)
    actual = (slot, ram.u8(u + 2), ram.u16(r), ram.u8(r + 16),
              ram.u16(p), ram.u8(p + 2), wslot)
    require(actual == fixed[:7], 'Changed live identity, row, level or selected slot')
    rr = exe.record('robot', rid)
    selected_id, _, wp = live.ps1_selected_weapon(exe, rr, wslot)
    require(selected_id == wid, 'Changed selected weapon identity')
    stages = live.upgrade_stages(ram.u16(r + 2), ram.u16(r + 4), ram.u16(r + 6))
    require(not any(stages.values()), 'Machine upgrades unsupported')
    require((ram.u16(r + 2) >> 9) & 15 == 0, 'Variant override unsupported')
    require([ram.u8(r + 18 + i) for i in range(4)] == [0] * 4, 'Parts unsupported')
    require(ram.u32(u + 8) >> 16 == 0, 'Nonneutral upper unit status')
    require(exe.u32(0x80052B6C) == 0x800B701C, 'Item0 handler changed')
    pilot = live.ps1_pilot(exe, pid, level)
    specials = [78] if pid == 85 else [60]
    require(pilot['active_special_ids'] == specials, 'Unestablished pilot specials')
    for sid in specials:
        require(exe.u32(0x80052A80 + 4 * (sid - 33)) == 0x800B4604,
                'Selected special adds unmodeled base stats')
    stage = live.weapon_stage(ram.u8(r + 7 + wslot // 2), wslot)
    require(stage == (0 if slot == 4 else 3), 'Changed weapon stage')
    upgrade_type = exe.u8(wp + 8) & 15
    table = exe.u32(0x80033D78) + 20 * upgrade_type
    gain = sum(exe.u16(table + 2 * i) for i in range(stage))
    require(exe.u8(wp + 16) == 0, 'Weapon qualified bonus unsupported')
    x, y = ram.u8(u), ram.u8(u + 1)
    require(x < 64 and y < 64, 'Coordinates outside checked domain')
    tile = ram.u8(ram.u32(0x80150CF0) + 64 * y + x)
    tile_class = exe.u8(exe.rel(exe.u32(0x80050E00), 3) + tile)
    move = (ram.u32(u) >> 27) & 3
    mode = ram.u8(0x80150391) & 15
    pair = exe.u32(0x80050E08) + 2 * tile
    ranks = [(exe.u8(rr + 27) >> 4) & 7, exe.u8(rr + 27) & 7,
             (exe.u8(rr + 26) >> 4) & 7, exe.u8(rr + 26) & 7]
    return dict(map_slot=slot, robot_slot=raw_slot, robot_id=rid,
        pilot_slot=pilot_slot, pilot_id=pid, level=level, morale=ram.u8(p + 9),
        hp_current=ram.u16(r + 22), en_current=ram.u16(r + 24),
        machine_upgrade_stages=stages, upper_status_bits=0,
        status_word=ram.u32(u + 8), pilot=pilot,
        special_stat_dispatch=[dict(id=sid, target='0x800b4604',
                                   scope='base-stat no-op only; final effects unresolved') for sid in specials],
        robot=dict(hp_max=exe.u16(rr + 36), en_max=exe.u16(rr + 34),
                   armor=exe.u16(rr + 28), limit=exe.u16(rr + 32), terrain_ranks=ranks,
                   shield_eligible=bool(exe.u8(rr + 9) & 0x10)),
        weapon=dict(id=wid, slot=wslot, stage=stage, base_power=exe.u16(wp + 5),
                    upgrade_gain=gain, effective_power=exe.u16(wp + 5) + gain,
                    pilot_attack_selector=(exe.u8(wp + 1) >> 4) & 1,
                    environment_source_class=exe.u8(wp) >> 6,
                    terrain_ranks=[(exe.u8(wp + 11) >> shift) & 3 for shift in (6, 4, 2, 0)]),
        terrain=dict(global_mode=mode, movement_state=move, x=x, y=y, tile=tile,
                     tile_class=tile_class, selected_native_slot=live.native_slot(move, mode, tile_class),
                     native_tile_damage=exe.u8(pair), native_tile_hit=exe.u8(pair + 1)))


def sfc_actor(live, rules, rom, actor, pilot_ids, rid, wid, wslot, space):
    records = {live.sfc_record(rom, 'pilot', pid) for pid in pilot_ids}
    require(len(records) == 1, 'Pilot aliases have nonidentical stat records')
    p, r, w = next(iter(records)), live.sfc_record(rom, 'robot', rid), live.sfc_record(rom, 'weapon', wid)
    mounted = live.sfc_weapon_ids(rom, rid)
    require(mounted[wslot] == wid, 'SFC equipment order mismatch')
    growth = rules.pilot_sample(rom, pilot_ids[0], (actor['level'],))
    values = {int(row['record_offset'], 16): row['at_steps'][str(actor['level'])] for row in growth['fields']}
    stats = dict(piloting=values[13], accuracy=values[14], attack=values[15],
                 reaction=values[16], sp=values[17], intuition=rom[p + 10],
                 hp_max=live.u16(rom, r + 20), en_max=rom[r + 19], limit=rom[r + 18],
                 armor_raw=rom[r + 17], weapon_base_power=rom[w + 5] * 10,
                 weapon_accuracy_unsigned=rom[w + 6],
                 size_percent=live.u16(rom, 0x1C5E + ((live.u16(rom, r + 4) & 0x30) >> 3)))
    rank = {key: [(live.u16(rom, pos) >> (3 * i)) & 7 for i in range(5)]
            for key, pos in [('pilot', p + 7), ('robot', r + 8), ('weapon', w + 10)]}
    lim = stats['limit']
    defense = stats['armor_raw'] * 10 + min(stats['piloting'], lim) + min(stats['reaction'], lim)
    return dict(source_ps1_map_slot=actor['map_slot'], robot_id=rid, pilot_candidate_ids=pilot_ids,
        pilot_record_alias_warning=len(pilot_ids) > 1, weapon_id=wid, weapon_slot=wslot,
        stat_record_offsets=dict(pilot=hex(p), robot=hex(r), weapon=hex(w)),
        level_evaluated=actor['level'], growth_terms=actor['level'],
        level_policy='Observed PS1 current-level diagnostic only; no campaign initial-level policy',
        growth_evidence=growth, morale=actor['morale'], stats=stats,
        derived=dict(attack_byte=stats['attack'], attack_scaled=10 * stats['attack'],
                     defense_value=defense, accuracy_value=min(stats['accuracy'], lim) + stats['intuition'],
                     evasion_value=defense - stats['armor_raw'] * 10 + stats['intuition']),
        terrain_rank_vectors=rank,
        terrain_translation=dict(joint_percent=live.sfc_joint(rank['robot'][1], rank['pilot'][1]),
            weapon_percent=[0, 40, 50, 60, 70, 80, 90, 100][rank['weapon'][1]], **space),
        weapon_power_for_sfc_core=stats['weapon_base_power'],
        weapon_upgrade_policy='exclude_on_both_sides', weapon_upgrade_contribution=0)


def space_category_evidence(rom, trace, selection, first_scene=None):
    """Connect two already-established consumers of the SAME SFC $1307 field.

    Not a new PS1/SFC raw-category equivalence, and no simulated game movement.
    """
    probes = [e for e in trace if e['kind'] == 'candidate_probe']
    require(len(probes) == 64, 'Expected saved 64-candidate selection scan')
    selected = []
    for e in probes:
        c = e['candidate']
        typed = selection.Candidate(c['unit_byte_index'], c['word1586'], c['word1306'], c['word1506'])
        natural = selection.candidate_gate(typed, source_word_1487=e['source_word1487'],
            source_position_1506=e['source_word1506'], map_selector_0e9b=e['selector_0e9b'])
        if natural['gate'] != 'distance':
            continue
        require(e['weapon_id'] == 34 and e['cache']['record1011'] == 0x01C4 and
                e['selector_0e9b'] == 2 and c['word1306'] == 0x0740, 'Changed saved category context')
        state = (c['word1306'] >> 8) & 255
        y = 7 - ((state >> 1) & 7)
        combat_slot = y - 3
        offset = state & 14
        mask = live_u16(rom, 0x1A40 + offset)
        require((combat_slot, offset, mask, mask & 0x01C4) == (1, 6, 0x0038, 0),
                'Saved space/selection category connection changed')
        selected.append(dict(unit_byte_index=c['unit_byte_index'], flags_word_1306=c['word1306'],
            natural_first_rejection='distance', natural_target_mask_executed=False,
            selector_0e9b=2, combat_decoded_slot=1, target_mask_offset=6,
            target_mask=mask, weapon_mask=0x01C4, intersection=0))
    require(len(selected) == 16, 'Expected exactly 16 relation-compatible saved targets')
    paired = []
    if first_scene is not None:
        for idx in (72, 74):
            raw = next(e['candidate'] for e in probes if e['candidate']['unit_byte_index'] == idx)
            xy = (raw['word1506'] & 255, raw['word1506'] >> 8)
            matches = [row for row in first_scene['deployment']['enemy_rows']
                       if (row['x'], row['y']) == xy]
            require(len(matches) == 1 and matches[0]['unit_id'] == 135 and
                    matches[0]['pilot_id'] == 161 and matches[0]['level_raw'] == 4,
                    'Selected first-scene enemy identity mismatch')
            paired.append(dict(saved_unit_byte_index=idx, position=list(xy),
                first_scene_robot_id=135, first_scene_pilot_id=161, first_scene_level=4,
                scene_record_file=matches[0]['file'], same_category_mask_intersection=0,
                identity_basis='Unique matching existing first-scene coordinates; not a newly decoded runtime robot-ID field'))
    return dict(saved_relation_compatible_target_count=len(selected),
        all_selected_rows_verified=True,
        unique_observed_conditions=dict(flags_word_1306=0x0740, selector_0e9b=2,
            combat_decoded_slot=1, target_mask_offset=6, target_mask=0x0038,
            weapon_mask=0x01C4, intersection=0,
            natural_first_rejection='distance', natural_target_mask_executed=False),
        selected_dratze_initial_rows=paired,
        shared_field='SFC $1307+unit byte index; high byte of observed word1306',
        existing_combat_consumer='009CD1..009D1E: Y=7-((byte>>1)&7); decoded slot=Y-3; mode3 override unchanged',
        existing_selection_consumer='009A1C..009A3A: byte&0E selects mask, AND weapon mask01C4',
        ui_semantic='Existing SFC status-template proof identifies decoded slot1 as space',
        result='blocked', conditional='With these same category fields, bringing a target within range still fails its target mask',
        natural_observation='All 16 were rejected at distance before the target-mask consumer; no movement or acceptance was run',
        scope='Same-field static connection plus saved natural rows, not general all-map category proof')


def live_u16(data, offset):
    return int.from_bytes(data[offset:offset + 2], 'little')


def neutral_tail_diagnostic(ps1, sfc_final, core, hp, result_flags):
    """An explicit mathematical implication, not proof natural helpers are neutral."""
    native_tail = ps1.tail(core, prediction_half=0, weapon_bit9=0, defense_flags=0,
                           current_hp=hp, maximum_hp=hp, weapon_type=0)
    native_final = ps1.ordinary_postcore(native_tail, attacker_flags=0, result_flags=result_flags, hp=hp)
    sfc = sfc_final.ordinary_final(core_damage=core, current_hp=hp, hit=True, defend=False, critical=False)
    require(native_final['stored_primary'] == native_final['stored_secondary'] == sfc['damage_result'] == core,
            'Not in the conditional neutral equality domain')
    return dict(core=core, current_hp=hp, ps1_tail=native_tail,
                ps1_final=native_final, sfc_final=sfc, conditional_equal=True,
                actual_natural_equivalence_proved=False)


def derive(repo, private):
    paths, data, hashes = checked_sources(repo, private)
    live = module('run46_live', paths['live_adapter'])
    rules = module('run46_rules', paths['sfc_rules'])
    final = module('run46_final', paths['sfc_final'])
    ps1 = module('run46_ps1_final', paths['ps1_final'])
    terrain = module('run46_terrain', paths['space_contract'])
    selection = module('run46_selection', paths['selection'])
    rom, ram = data['rom'], live.Memory(data['ram'])
    exe = live.Exe(data['exe'], ram)
    require([ram.u8(0x8013BFFC + i) for i in (0, 1)] == [4, 63], 'Changed participants')
    require([ram.u8(0x8013C0AC + i) for i in (0, 1)] == [0, 1], 'Changed actions')
    actors = [numeric_actor(live, exe, ram, tuple(f)) for f in FIXED]
    require([(a['hp_current'], a['en_current'], a['morale']) for a in actors] == [(3000, 175, 100), (800, 95, 100)],
            'Changed before-state; never substitute initial EN200/180')
    # Reuse unchanged full extractor for the supported enemy as independent crosscheck.
    enemy = live.extract_actor(exe, ram, 63, 1)
    for key in ('map_slot', 'robot_slot', 'robot_id', 'pilot_slot', 'pilot_id', 'level', 'morale', 'hp_current', 'en_current', 'pilot'):
        require(actors[1][key] == enemy[key], 'Existing extractor disagrees: ' + key)
    variant = json.loads(data['variant'])
    require(variant['sfc_initial']['roster']['unit_id'] == 36 and
            variant['sfc_initial']['roster']['pilot_id'] == 45, 'First-scene identity evidence changed')
    enemy_pids = [x['id'] for x in live.find_sfc_names(rom, 0x10, enemy['names']['pilot']['text'])]
    require(enemy_pids == [161, 169], 'Enemy pilot candidate set changed')
    space = terrain.validated_space_contract(paths['exe'], paths['rom'],
        global_mode_byte=ram.u8(0x80150391), movement_state=1, tile_id=24)
    for a in actors:
        require((a['terrain']['global_mode'], a['terrain']['movement_state'], a['terrain']['tile']) == (9, 1, 24),
                'Unsupported terrain')
    converted = [sfc_actor(live, rules, rom, actors[0], [45], 36, 34, 4, space),
                 sfc_actor(live, rules, rom, actors[1], enemy_pids, 135, 51, 0, space)]
    exchanges = [live.partial_exchange(converted[0], converted[1]), live.partial_exchange(converted[1], converted[0])]
    require([e['sfc_expected_damage_core'] for e in exchanges] == [252, 157], 'Unexpected diagnostic core')
    require([e['sfc_expected_hit_core'] for e in exchanges] == [130, 86], 'Unexpected diagnostic hit')
    native = [live.native_exchange(actors[0], actors[1]), live.native_exchange(actors[1], actors[0])]
    events = [json.loads(line) for line in data['events'].decode().splitlines()]
    producers = [e for e in events if e.get('label') == 'producer']
    require(len(producers) == 2 and [e['gpr']['s2'] for e in producers] == [217, 226], 'Original observed damage changed')
    observed = []
    for side, e in enumerate(producers):
        flags = e['state']['results'][str(side)]['flags']
        require(flags == side + 2 and native[side]['model']['ordinary_return'] == e['gpr']['s2'], 'Original flags/model mismatch')
        observed.append(dict(side=side, damage=e['gpr']['s2'], flags=flags, event_sequence=e['seq'],
                             observed_post_special_net_matches_native_core=True))
    run = json.loads(data['run'])
    require(run['returncode'] == 0 and run['inputs_unchanged'] and run['expected_commit_count'] == 1, 'Unclean run')
    require(sum(e.get('label') == 'commit_entry' for e in events) == 1, 'Commit cardinality changed')
    category = space_category_evidence(rom, [json.loads(x) for x in data['sfc_trace'].decode().splitlines()],
                                      selection, json.loads(data['first_scene']))
    equality = [neutral_tail_diagnostic(ps1, final, core, hp, flag)
                for core, hp, flag in [(252, 800, 2), (157, 3000, 3)]]
    for key, path in paths.items():
        require(sha(path.read_bytes()) == hashes[key], 'Immutable source changed: ' + key)
    return dict(schema_version=1, case='run46_freeze_exchange_read_only_diagnostic',
        gate='BLOCKED_SFC_TARGET_CATEGORY', native_profile_accepted=False,
        calculated_damage_is_eligibility_bypassed_diagnostic=True, native_expected_damage=None,
        source_sha256=hashes, inputs_unchanged=True, new_game_or_cpu_execution=False,
        new_original_code_branch_analysis=False, source_or_save_writes=False,
        ps1_actors=actors, original_ps1_reconstruction=native, original_ps1_observation=observed,
        sfc_diagnostic_actors=converted, sfc_diagnostic_exchanges=exchanges,
        sfc_target_category_gate=category, conditional_final_equality=equality,
        resource_state=dict(ps1_before_hp=[3000, 800], ps1_before_en=[175, 95],
            original_ps1_after_hp=[2774, 583], original_ps1_after_en=[170, 95],
            sfc_base_hp=[3000, 800], sfc_base_max_en=[200, 100],
            sfc_natural_same_progress_current_en=None, sfc_current_en_policy_selected=False,
            initial_en200_or180_substituted=False, conditional_damage_only_after_hp=[2843, 548]),
        required_rejections=[
          dict(field='SFC selected weapon target category', value='space slot1 / raw offset6 / mask0038 AND01C4=0', reason='Known incompatibility; block, never bypass for pilot-term damage'),
          dict(field='SFC status1386 focus0400/flash0800/sure-hit1000/heat4000', value=None, reason='No live translated status; zero must not be invented'),
          dict(field='SFC attacker1306 bit0100; hit/critical random draws', value=None, reason='Conditional critical thresholds1/2 and counter hit86 do not establish resolved outcomes or stream ownership'),
          dict(field='PS1 tail sp+3D8 prediction-half; weapon+32 bit9; defender sp+364 bits20/80; weapon type sp+4E+20*slot', value=None, reason='Natural tail-entry prepared fields absent from saved run46 observer; neutral values are mathematical conditions only'),
          dict(field='PS1 UNIT_WORK+8 bits27/17/22', value=[a['status_word'] for a in actors], reason='Observed clear, preserve/check rather than infer other prepared fields neutral'),
          dict(field='PS1 result flags hit2/critical4/kill8/mode30/special180/absorb400', value=[2, 3], reason='Original outcome only, not revised SFC hit/critical resolution'),
          dict(field='PS1 shield helper80098140 / barrier80097CEC / evasion80098034 results', value=None, reason='Enemy shield eligibility and skill60 present; unchanged old damage proves only old net outcome, not new-core neutral behavior'),
          dict(field='PS1 linked-target/opposite-FB action; full special and flag mapping', value=None, reason='Neutral fixture adapters do not establish natural no-effect execution'),
          dict(field='SFC special result2000/1000 and other final capabilities', value=None, reason='Weapon34/51 bit20 false closes known EN20 producer only, not all final effects'),
          dict(field='Native shared-five-caller coverage, commit owner, new-save/load', value=None, reason='Outside data diagnostic; no native readiness claim')])


def write_new(path, value):
    path = Path(path)
    require(path.parent.resolve() == HERE and not path.exists() and not path.is_symlink(),
            'Output must be a fresh direct child of this private draft directory')
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--private-root', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    out = Path(args.output)
    require(out.parent.resolve() == HERE and not out.exists() and not out.is_symlink(), 'Unsafe output path')
    result = derive(args.repo, args.private_root)
    write_new(out, result)
    print(json.dumps({'gate': result['gate'], 'native_profile_accepted': False,
                      'diagnostic_damage': [252, 157], 'source_unchanged': True}))


if __name__ == '__main__':
    main()
