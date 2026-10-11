# SPDX-License-Identifier: MIT
"""Verify public scalar evidence; optional exact-source re-extraction is separate."""
from pathlib import Path
import argparse
import json
from live_adapter import (EXE_SHA, ROM_SHA, RAM_SHA, EVENTS_SHA, require, extract,
                          native_exchange, partial_exchange, sfc_damage, sfc_hit_core)


def validate_public(e):
    require(e['schema_version'] == 1, 'Unsupported schema')
    hashes = {'exe': EXE_SHA, 'ram': RAM_SHA, 'rom': ROM_SHA, 'events': EVENTS_SHA}
    require(e['source_sha256_before'] == hashes and e['source_sha256_after'] == hashes,
            'Source identities changed')
    require(e['sources_unchanged'] is True, 'Immutable source gate missing')
    require(e['live_sfc_adapter_ready'] is False and e['no_new_emulation'] is True and
            e['no_game_or_save_writes'] is True, 'Scope/ready claim changed')
    require(e['battle_selection'] == {'map_slots': [62, 7], 'weapon_slots': [1, 2]}, 'Selection changed')
    policy = e['weapon_upgrade_policy']
    require(policy['decision'] == 'exclude_on_both_sides' and
            policy['menu_cost_display_implementation_performed'] is False and policy['source_save_fields_changed'] is False,
            'User-selected weapon policy or implementation scope changed')
    contract = e['terrain_semantic_contract']
    require(contract['ps1_slot'] == 3 and contract['sfc_slot'] == 1 and
            contract['sfc_exact_tile_class'] is None and contract['sfc_same_label_class_candidates'] == [24, 36, 37, 38] and
            contract['tile_damage_percent'] == contract['tile_hit_percent'] == 100 and
            contract['source_sha256'] == {'ps1': EXE_SHA, 'sfc': ROM_SHA} and
            contract['coefficient_basis'] == 'Source-derived agreement of all same-label SFC space candidates; not neutral injection', 'Terrain semantic coefficient contract changed')
    require(contract['sfc_scope'] == {'scenario_index': 0, 'tileset_selector': 2,
            'raw_class_domain': '0..63 via original producer; relevant stream max49'}, 'Terrain reference producer scope changed')
    actors = e['ps1_live_actors']
    require(len(actors) == 2, 'Expected two actors')
    expected = [(62, 22, 224, 22, 322, 4, 100, 825, 1, 3, 500),
                (7, 9, 211, 9, 170, 2, 100, 784, 2, 0, 420)]
    for actor, known in zip(actors, expected):
        actual = tuple(actor[x] for x in ('map_slot', 'robot_slot', 'robot_id', 'pilot_slot', 'pilot_id', 'level', 'morale'))
        actual += tuple(actor['weapon'][x] for x in ('id', 'slot', 'stage', 'effective_power'))
        require(actual == known, 'Live identity or weapon upgrade changed')
        require(not any(actor['machine_upgrade_stages'].values()), 'Machine upgrades changed')
        require(actor['status_word'] == '0xffff' and actor['upper_status_bits'] == 0, 'Native status changed')
        require(actor['terrain']['global_mode'] == 9 and actor['terrain']['movement_state'] == 1 and
                actor['terrain']['tile'] == 24 and actor['terrain']['tile_class'] == 129 and
                actor['terrain']['selected_native_slot'] == 3, 'Terrain selector changed')
        require(actor['robot']['shield_eligible'] is True, 'Shield eligibility was lost')
        require(actor['robot']['trait_pairs'] == [[0, 0]] * 4, 'Robot trait changed')
    native = [native_exchange(actors[0], actors[1]), native_exchange(actors[1], actors[0])]
    require(native == e['native_static_reconstruction'], 'Native model replay differs')
    require([n['model']['ordinary_return'] for n in native] == [336, 326], 'Native expected amounts changed')
    observations = e['existing_observation']
    require([(o['seq'], o['damage'], o['flags']) for o in observations] == [(44, 336, 3), (87, 326, 2)],
            'Existing observed exchange changed')
    require(all(o['critical'] is False and o['matches_native_model'] is True for o in observations),
            'Observation flags inconsistent')
    special = e['selected_special']
    require(special['id'] == 60 and special['name'] == 'シールド防御L1' and special['coefficient'] == 1,
            'Skill60 evidence changed')
    require(actors[0]['pilot']['active_special_ids'] == [60] and actors[1]['pilot']['active_special_ids'] == [],
            'Active special list changed')
    target = e['sfc_partial_actors']
    require(len(target) == 2, 'Expected two SFC partial actors')
    expect_target = [([161, 169], 135, 51, 4, 17, 173, 221, 253, 350),
                     ([20], 115, 178, 2, 16, 187, 219, 252, 420)]
    for actor, known in zip(target, expect_target):
        actual = ([x['id'] for x in actor['pilot_candidates']], actor['robot_candidates'][0]['id'],
                  actor['weapon_mounted_candidate_ids'][0], actor['level_evaluated'],
                  actor['derived']['attack_byte'], actor['derived']['defense_value'],
                  actor['derived']['accuracy_value'], actor['derived']['evasion_value'],
                  actor['weapon_power_for_sfc_core'])
        require(actual == known and actor['growth_terms'] == actor['level_evaluated'], 'SFC preparation changed')
        require(actor['terrain_translation']['sfc_exact_tile_class'] is None and
                actor['terrain_translation']['sfc_tile_class_candidates'] == [24, 36, 37, 38] and
                actor['terrain_translation']['tile_coefficient_basis'] == contract['coefficient_basis'] and
                actor['terrain_translation']['sfc_reference_terrain_scope'] == contract['sfc_scope'], 'Unresolved tile identity was silently assigned')
        require(actor['pilot_unique_record_count'] == 1 and actor['prepared_numeric_core_complete'] is True and
                actor['final_rules_complete'] is False, 'Identity ambiguity/final-rule gate was lost')
        require(actor['weapon_upgrade_policy'] == 'exclude_on_both_sides' and
                actor['weapon_upgrade_contribution_to_sfc_power'] == 0 and
                actor['weapon_power_for_sfc_core'] == actor['stats']['weapon_base_power'], 'Weapon upgrade entered SFC core')
    require([(a['terrain_translation']['ps1_slot'], a['terrain_translation']['sfc_slot'],
              a['terrain_translation']['joint_percent'], a['terrain_translation']['weapon_percent']) for a in target]
            == [(3, 1, 95, 100), (3, 1, 90, 100)], 'Verified space factors changed')
    pairs = [partial_exchange(target[0], target[1]), partial_exchange(target[1], target[0])]
    require(pairs == e['sfc_partial_exchanges'], 'Partial SFC input fields differ')
    require([p['sfc_core_before_tile'] for p in pairs] == [325, 357], 'Pre-tile endpoint changed')
    require([p['sfc_expected_damage_core'] for p in pairs] == [325, 357], 'Prepared damage core changed')
    require([p['sfc_expected_hit_core'] for p in pairs] == [99, 86], 'Prepared hit core changed')
    require([sfc_damage(p['damage_core_inputs']) for p in pairs] == [325, 357], 'Prepared damage core replay differs')
    require([sfc_hit_core(p['hit_inputs']) for p in pairs] == [99, 86], 'Prepared hit replay differs')
    require(all(p['final_damage'] is None and p['final_hit_miss'] is None and
                p['readiness']['final_damage_and_flags'] is False and
                p['readiness']['live_game_connection'] is False and
                p['readiness']['hit_miss_resolution'] is False for p in pairs), 'Final/live gate lost')
    require(all('shield_and_other_final_rule_mapping' in actor['unresolved'] for actor in target),
            'Shield/final technical gate was removed')
    return {'public_scalar_validation': 'passed', 'native_static_model_damage': [336, 326],
            'existing_capture_comparison': 'passed', 'weapon_upgrades_excluded_from_sfc_core': True, 'sfc_damage_cores': [325, 357],
            'sfc_hit_cores': [99, 86], 'final_and_live_integration_ready': False,
            'exact_source_rechecked': False,
            'scope': 'Public checks replay saved scalars and invariants; they do not authenticate missing ROM/RAM files or prove a new CPU execution.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', default=str(Path(__file__).with_name('evidence.json')))
    for arg in ('exe', 'ram', 'rom', 'events'):
        parser.add_argument('--' + arg)
    args = parser.parse_args()
    evidence = json.loads(Path(args.evidence).read_text())
    result = validate_public(evidence)
    source_args = [args.exe, args.ram, args.rom, args.events]
    if any(source_args):
        require(all(source_args), 'Exact-source comparison requires --exe --ram --rom --events together')
        regenerated = extract(*source_args)
        require(regenerated == evidence, 'Exact-source re-extraction differs from public evidence')
        result['exact_source_rechecked'] = True
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
