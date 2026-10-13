# SPDX-License-Identifier: MIT
"""One saved GM/Saber alternative, source reuse only; no new battle or branch analysis."""
import argparse
import json
from pathlib import Path
from derive_inputs import checked_sources, module, require, sha, write_new


def compare(repo, private):
    paths, data, hashes = checked_sources(repo, private)
    live = module('gm_live', paths['live_adapter'])
    require(sha(data['gm_ram']) == live.RAM_SHA, 'Wrong saved GM battle snapshot')
    rebuilt = live.extract(paths['exe'], paths['gm_ram'], paths['rom'])
    saved = json.loads(data['gm_saved'])
    for key in ('ps1_live_actors', 'native_static_reconstruction', 'sfc_partial_actors', 'sfc_partial_exchanges'):
        require(rebuilt[key] == saved[key], 'Saved GM evidence did not reproduce: ' + key)
    rom = data['rom']
    weapons = []
    for rid, wid, slot in [(135, 51, 0), (115, 178, 2)]:
        rr, wp = live.sfc_record(rom, 'robot', rid), live.sfc_record(rom, 'weapon', wid)
        word = live.u16(rom, rr + 22 + 2 * slot)
        require((word & 1023) == wid and not word & 0x8000, 'Selected SFC mount mismatch')
        mask = live.u16(rom, wp + 10)
        row = dict(robot_id=rid, weapon_id=wid, slot=slot, mount=word,
            ammo_group=(word >> 10) & 15, initial_ammo=rom[wp + 7], base_en=rom[wp + 8],
            threshold_byte9=rom[wp + 9], range_record4=rom[wp + 4],
            record0=rom[wp], target_mask=mask, space_raw_mask_offset=6,
            target_mask_word=0x0038, target_mask_intersection=mask & 0x0038,
            incoming_known_en20_attribute=bool(rom[wp] & 0x20),
            ordinary_candidate_branch_sign_bit=bool(rom[wp] & 0x80))
        require(row['target_mask_intersection'] == 0x38 and row['base_en'] == 0 and
                row['threshold_byte9'] == 0 and not row['ordinary_candidate_branch_sign_bit'],
                'Changed known eligibility subset')
        weapons.append(row)
    # This is a different saved PS1 battle, never reuse these actors for run46.
    old = rebuilt['ps1_live_actors']
    require([(a['map_slot'], a['pilot_id'], a['weapon']['id']) for a in old] ==
            [(62, 322, 825), (7, 170, 784)], 'Wrong GM alternative identity')
    positions = [a['terrain'] for a in old]
    distance = abs(positions[0]['x'] - positions[1]['x']) + abs(positions[0]['y'] - positions[1]['y'])
    require(distance == 1, 'Saved PS1 range changed')
    for key, path in paths.items():
        require(sha(path.read_bytes()) == hashes[key], 'Changed immutable source: ' + key)
    return dict(schema_version=1, case='single_saved_battle24_gm_alternative',
        result='BETTER_CATEGORY_CANDIDATE_BUT_SFC_LEGALITY_UNPROVEN',
        recommendation='Use this single existing exchange for the next bounded eligibility/status gate; do not generate a native profile yet',
        new_game_or_cpu_execution=False, new_original_code_branch_analysis=False, sources_unchanged=True,
        source_sha256=hashes, exact_old_extractor_reproduction=True,
        original_ps1=dict(actor_map_slots=[62, 7], pilot_actual_ids=[322, 170],
            robot_ids=[224, 211], weapon_ids=[825, 784], weapon_slots=[1, 2],
            level=[4, 2], morale=[100, 100], hp_before=[800, 900], en_before=[91, 80],
            distance=distance, native_damage=[336, 326], sfc_current_state_equivalence=False),
        sfc_actors=rebuilt['sfc_partial_actors'], sfc_exchanges=rebuilt['sfc_partial_exchanges'],
        sfc_weapon_eligibility_subset=weapons,
        closed_subset=[
          'Both mounted SFC weapons use the already-known normal target branch (record0 bit80 clear)',
          'For SFC raw category offset6, both masks intersect0038; Freeze34 does not',
          'The original PS1 pair is at distance1, within raw SFC maximum ranges1/3 if the same coordinate relation is retained',
          'Base EN and record9 thresholds are0; Saber group8 bypasses the known ammo gate',
          'Existing full actor/growth/core extractor reproduces325/357 damage cores and99/86 hit cores exactly'],
        not_closed=[
          'SFC runtime selected-list/cache membership and natural target acceptance for this pair',
          'SFC source relation fields, range/target state and full local gate/counter-caller preconditions at the corresponding progress point',
          'GM weapon178 current ammo at1B06+unit_byte_index+offset[group1]; initial8 and native PS1 ammo are not that value',
          'Incoming weapon178 bit20 is set: defender1907 bit80 and currentEN1786>=20 could trigger known damage-zero/EN20; total cost0 is not proved',
          'Both original PS1 robots are shield-eligible, but only the enemy pilot has active special60 (GM pilot has no active special); original net outcomes do not prove all transformed-core modifiers neutral',
          'SFC status, hit/critical RNG ownership, resolved outcomes, final flag/special mapping and exactly-once native connection'],
        unproven_scope_note='The list above records gaps in existing evidence. It does not require replaying the identical natural SFC campaign state as a prerequisite for a PS1-map-preserving port.',
        next_bounded_design_questions=[
          'Which existing PS1 live actor, action, ammo, status and defense fields can be mapped into the selected SFC rules without inventing values?',
          'Can the already-observed PS1 current ammo be processed under the SFC resource rules with explicit ownership and legality checks?',
          'Which target/defense and hit/critical conditions are strictly required for this one supported native exchange, and which belong only to generalization?'],
        native_minimum_requirements_status='Separate follow-on design gate; not inferred from absence of a same-progress natural SFC snapshot',
        future_generalization_not_required_for_single_gate=[
          'Other actor identities, arbitrary weapons, other map/category modes and all pilot aliases',
          'Campaign-wide starting-level policy, maximum-EN rebalance and save-wide stage migration',
          'All special abilities, all hit/miss/kill branches, arbitrary enemy and weapon search'],
        native_profile_accepted=False, native_expected_final_damage=None,
        conditional_neutral_damage=[325, 357], conditional_neutral_hp_after_by_actor=[443, 575],
        scope='Only this existing GM/Saber exchange; no other weapon, enemy or fresh fixture search')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--private-root', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    write_new(args.output, compare(args.repo, args.private_root))
