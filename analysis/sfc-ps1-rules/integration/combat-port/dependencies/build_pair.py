"""Read-only, exact-revision paired input for the first combat data/core connection.

Creates only a new small JSON file; existing output paths are rejected. Does not run
an emulator, patch either source, reconstruct maps, or claim a final battle result.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RULES = HERE.parents[2]

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

sfc = module('pair_sfc_rules', RULES / 'sfc/sfc_rules.py')
ps = module('pair_ps1_rules', RULES / 'ps1/scripts/inspect_srw3_rules.py')
arithmetic = module('pair_ps1_arithmetic', RULES / 'ps1/scripts/battle_arithmetic.py')

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def make_pair(rom_path, exe_path):
    before = {'sfc': digest(rom_path), 'ps1_exe': digest(exe_path)}
    if before != {'sfc': sfc.EXPECTED_SHA256, 'ps1_exe': ps.EXPECTED_SHA256}:
        raise ValueError('Unexpected input revision')
    d = sfc.load_rom(rom_path)
    im = ps.Image(exe_path)
    level = 8
    pilot = sfc.pilot_sample(d, 3, steps=(level,))
    by_offset = {int(f['record_offset'], 16): f['at_steps'][str(level)] for f in pilot['fields']}
    unit = sfc.unit_fields(d, 39)
    p = int(pilot['record_rom_offset'], 16)
    intuition = d[p + 0x0a]
    wid = 56
    wp = sfc.cpu_to_rom(0x040000 | sfc.U16(d, 0x22f21 + wid * 2))
    sfc_stats = {
        'pilot_id': 3, 'unit_id': 39, 'weapon_id': wid,
        'level_input': level, 'growth_terms': level,
        'piloting': by_offset[0x0d], 'accuracy': by_offset[0x0e],
        'attack': by_offset[0x0f], 'reaction': by_offset[0x10],
        'sp': by_offset[0x11], 'intuition_raw': intuition,
        'hp_max': unit['hp'], 'en_max': unit['en'], 'limit': unit['limit'],
        'armor_raw': unit['armor_raw'], 'armor_battle_scale': unit['armor_raw'] * 10,
        'weapon_power': d[wp + 5] * 10, 'weapon_accuracy_unsigned': d[wp + 6],
    }
    limit = unit['limit']
    prepared = {
        'pilot_attack_scaled': sfc_stats['attack'] * 10,
        'weapon_power': sfc_stats['weapon_power'], 'weapon_terrain_percent': 100,
        'attack_terrain_percent': 100, 'attack_morale': 100,
        'defense_value': sfc_stats['armor_battle_scale'] + min(sfc_stats['piloting'], limit) + min(sfc_stats['reaction'], limit),
        'defense_terrain_percent': 100, 'defense_morale': 100,
        'tile_damage_percent': 100, 'weapon_accuracy': sfc_stats['weapon_accuracy_unsigned'],
        'attacker_accuracy': min(sfc_stats['accuracy'], limit) + intuition,
        'defender_evasion': min(sfc_stats['piloting'], limit) + min(sfc_stats['reaction'], limit) + intuition,
        'size_percent': 100, 'tile_hit_percent': 100,
    }
    expected = sfc.combat_core(**prepared)
    ps_pilot = im.pilot(181, levels=(level,))
    ps_unit = im.robot(1)
    ps_weapon = im.weapon(2)
    ps_wp = im.rel(im.u32(ps.WEAPON_PTR), 2)
    selector = (im.u8(ps_wp + 1) >> 4) & 1
    hit_byte = im.u8(ps_wp + 7)
    signed_hit = hit_byte - 256 if hit_byte >= 128 else hit_byte
    values = ps_pilot['levels'][str(level)]['base_plus_growth_capped']
    # Diagnostic only: existing PS1 arithmetic over base+growth values, not
    # the full original effective builder (which can add special-ability bonuses).
    ps1_diagnostic = {
        'pilot_id': 181, 'unit_id': 1, 'weapon_id': 2,
        'level_input': level, 'growth_terms': level - 1,
        'pilot_values_by_selector': values, 'weapon_attack_selector': selector,
        'weapon_power': ps_weapon['base_power'], 'weapon_hit_signed': signed_hit,
        'unit': {k: ps_unit[k] for k in ('hp', 'en', 'armor', 'dex', 'limit')},
        'stripped_core_damage': arithmetic.base_damage_core(ps_weapon['base_power'], 100, values[selector], 100, 100, ps_unit['armor'], 100, 100, 100),
        'stripped_core_hit': arithmetic.hit_core(ps_unit['limit'], ps_unit['dex'], values[2], values[5], ps_unit['limit'], ps_unit['dex'], values[4], values[5], signed_hit),
        'status': 'Diagnostic base-plus-growth input with all later special-ability bonuses omitted; not a natural PS1 battle expectation.',
    }
    after = {'sfc': digest(rom_path), 'ps1_exe': digest(exe_path)}
    if before != after:
        raise RuntimeError('Source changed while read-only extraction was running')
    return {
        'schema_version': 1,
        'case_id': 'amuro_gundam_beam_rifle_L8_mirror_prepared_core',
        'scope': 'One synthetic symmetric attacker/defender input, paired by verified names. Data extraction plus prepared arithmetic only; no scenario placement or original game state is changed.',
        'identity': {
            'pilot': 'アムロ', 'unit': 'ガンダム', 'weapon': 'ビームライフル',
            'sfc': {'pilot': 3, 'unit': 39, 'weapon': 56},
            'ps1': {'pilot': 181, 'unit': 1, 'weapon': 2},
            'ps1_variant_basis': 'Selector 1 deployment explicitly names pilot key 181. Robot 1 registration is a statically consumer-matched C7 candidate; natural execution of that candidate is not proven.',
            'mirror_warning': 'Two prepared copies are a test fixture, not a claim that the scenario contains two Amuros or that a mirror duel is playable.',
        },
        'synthetic_controls': {
            'attacker_and_defender': 'Same selected pilot/unit at level 8; separate test-side input records',
            'upgrade_stages': 0, 'parts_bonus': 0, 'morale_both': 100,
            'weapon_terrain_percent': 100, 'unit_pilot_terrain_percent_both': 100,
            'tile_damage_percent': 100, 'tile_hit_percent': 100, 'size_percent': 100,
            'terrain_warning': 'These are injected prepared coefficients; no PS1 tile, movement mode, or SFC terrain slot is assigned.',
            'spirits_specials_critical_counter_ai': 'Excluded at the model boundary, not disabled in a running game',
            'rng': 'Not used; the output is rate/core damage, not actual hit/miss or final damage',
        },
        'sfc_data_for_both_sides': sfc_stats,
        'sfc_prepared_core_input': prepared,
        'expected_sfc_core': expected,
        'port_contract': 'A future PS1 SFC-compatible core receives these same SFC prepared fields and must return these two core values. Do not pass SFC attack34 into the unmodified PS1 multiplier or copy unsigned hit100 into its signed bonus field.',
        'original_ps1_stripped_diagnostic': ps1_diagnostic,
        'gates_before_natural_integration': [
            'Resolve actual attacker, defender, selected weapons, pilot levels, upgrades, morale and status from the natural PS1 battle.',
            'Resolve PS1 tile/movement-state to SFC terrain-slot and map-bonus semantics without modifying map or placements.',
            'Complete applicable SFC post-core damage/critical/special rules, resource consumption and flag translation.',
            'Choose and verify RNG state ownership, initialization, draw order, and save persistence.',
            'Verify a single result producer and a single HP writer plus all other side effects in the selected integration path.',
        ],
        'natural_handoff_reference': {
            'case': 'Existing GM/Hayato attack-counter observation',
            'ps1_damage_observed': [336, 326],
            'use': 'Result/display/HP plumbing reference only; neither number is an SFC expected value.',
        },
        'source_sha256_before': before, 'source_sha256_after': after,
        'sources_unchanged': before == after,
        'source_ranges': {
            'sfc_pilot_record': hex(p), 'sfc_unit_record': unit['rom_offset'], 'sfc_weapon_record': hex(wp),
            'ps1_pilot_record': ps_pilot['address'], 'ps1_unit_record': ps_unit['address'], 'ps1_weapon_record': hex(ps_wp),
        },
        'evidence': [
            'integration/NAME_AND_BOUNDARY_REPORT.md', 'integration/FIRST_SCENARIO_REPORT.md',
            'integration/LEVEL_BASELINE_REPORT.md', 'integration/COMBAT_BOUNDARY_REPORT.md',
            'sfc/sfc_rules.py', 'ps1/scripts/inspect_srw3_rules.py', 'ps1/scripts/battle_arithmetic.py',
            'ps1/battle-handoff/REPORT.md',
        ],
    }

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', required=True)
    p.add_argument('--exe', required=True)
    p.add_argument('--output', required=True)
    args = p.parse_args()
    out = Path(args.output)
    if out.exists() or out.is_symlink():
        raise ValueError('Output must be a new regular file; existing paths and symlinks are rejected')
    out = out.resolve()
    if not out.parent.is_dir():
        raise ValueError('Output parent must exist')
    data = make_pair(args.rom, args.exe)
    with out.open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'output': str(out), 'core': data['expected_sfc_core'], 'source_unchanged': data['sources_unchanged']}))

if __name__ == '__main__':
    main()
