# SPDX-License-Identifier: MIT
"""Read-only exact-revision SFC source check, numeric/hash output only."""
import argparse
import hashlib
import json
from pathlib import Path
from source_contract import pair_special_eligibility

SOURCE_BYTES = 1572864
SOURCE_SHA256 = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
# Bounded high-half LoROM ranges individually reviewed with a private decoder.
SPANS = {
 'defender_preparation': (0x009BA7, 0x009C5E),
 'global_counter_policy_setter': (0x01DD15, 0x01DD48),
 'scenario_actor_input_loader': (0x01AB78, 0x01ABA7),
 'mounted_weapon_selector': (0x009746, 0x009798),
 'weapon_distance_helper': (0x0090BE, 0x0090DF),
 'ordinary_producer': (0x02D10C, 0x02D1B2),
 'defense_policy_and_selected_half': (0x02D666, 0x02D6D6),
 'policy_weapon_scan_and_fallback': (0x02D6D6, 0x02DA6C),
 'normal_pre_hit': (0x02DA6C, 0x02DAD4),
 'normal_critical': (0x02DAD4, 0x02DB39),
 'normal_minimum_and_special_tail': (0x02DB39, 0x02DBE2),
 'counter_pre_hit': (0x02DBE2, 0x02DC4A),
 'counter_critical': (0x02DC4A, 0x02DCAF),
 'counter_minimum_and_special_tail': (0x02DCAF, 0x02DD3B),
 'primary_actor_builder': (0x00A511, 0x00A642),
 'alternate_actor_builder': (0x00A739, 0x00A82B),
 'capability_refresh': (0x00A9E3, 0x00A9F0),
 'pilot_growth_dispatch': (0x00A6BE, 0x00A739),
 'raw_rng_byte_helper': (0x00AE06, 0x00AE2F),
 'rng_word': (0x00ADCF, 0x00AE06),
 'capability_ui_selectors': (0x01CA2E, 0x01CA7D),
 'barrier_cost_augmentation': (0x02D53C, 0x02D57F),
 'resource_commit': (0x02D1B2, 0x02D28C),
 'hp_result_consumer': (0x01FF06, 0x01FF60),
 'animated_effect_selector_primary': (0x0284F4, 0x02851A),
 'animated_effect_selector_counter': (0x0285B0, 0x0285DA),
 'animated_hp_dispatch_and_writers': (0x029512, 0x02957A),
}


def offset(cpu):
    bank, address = cpu >> 16, cpu & 65535
    if not 0 <= bank <= 0x7d or address < 0x8000:
        raise ValueError('Not a supported high-half LoROM CPU address')
    return bank * 0x8000 + (address & 0x7fff)


class Reader:
    def __init__(self, data):
        self.data = data
    def span(self, off, size):
        if type(off) is not int or type(size) is not int or off < 0 or size < 0 or off + size > len(self.data):
            raise ValueError('Read outside supplied source')
        return self.data[off:off + size]
    def u8(self, off):
        return self.span(off, 1)[0]
    def u16(self, off):
        return int.from_bytes(self.span(off, 2), 'little')
    def record(self, table, index):
        pointer = self.u16(table + 2 * index)
        if pointer < 0x8000:
            raise ValueError('Pointer outside bank04 high half')
        off = 0x20000 + (pointer & 0x7fff)
        self.span(off, 1)
        return off
    def digest(self, off, size):
        return hashlib.sha256(self.span(off, size)).hexdigest()


def derive(data):
    if len(data) != SOURCE_BYTES or hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError('Source identity rejected before decoding')
    r = Reader(data)
    spans = {}
    for name, (start, end) in SPANS.items():
        a, b = offset(start), offset(end)
        spans[name] = {'cpu_start': hex(start), 'cpu_end_exclusive': hex(end),
                       'file_start': hex(a), 'length': b-a, 'sha256': r.digest(a, b-a)}
    selected = []
    for unit, pilots, level, weapon in [(135, [161, 169], 4, 51), (115, [20], 2, 178)]:
        u = r.record(0x20fc2, unit)
        pp = [r.record(0x20000, p) for p in pilots]
        if len(set(pp)) != 1:
            raise ValueError('Pilot aliases do not identify one source record')
        p = pp[0]
        w = r.record(0x22f21, weapon)
        selected.append({
            'unit_id': unit, 'unit_record_file': hex(u), 'unit_prefix_sha256': r.digest(u, 0x16),
            'capability_record_offset': 7, 'capability_byte': r.u8(u+7),
            'pilot_ids': pilots, 'pilot_record_file': hex(p), 'pilot_prefix_sha256': r.digest(p, 0x12),
            'selected_level': level, 'pilot_intuition': r.u8(p+10),
            'weapon_id': weapon, 'weapon_record_file': hex(w), 'weapon_record_sha256': r.digest(w, 12),
            'weapon_attribute_word': r.u16(w),
            'unit_pointer_cell_sha256': r.digest(0x20fc2+2*unit,2),
            'pilot_pointer_cell_sha256': [r.digest(0x20000+2*i,2) for i in pilots],
            'weapon_pointer_cell_sha256': r.digest(0x22f21+2*weapon,2),
        })
    directions = []
    for a, d in [(selected[0], selected[1]), (selected[1], selected[0])]:
        directions.append({'attacker_unit': a['unit_id'], 'defender_unit': d['unit_id'],
                           'weapon_id': a['weapon_id'],
                           'eligibility': pair_special_eligibility(d['capability_byte'], a['weapon_attribute_word'])})
    # Numeric jump targets only, confirming effect4 uses the adding HP writer.
    dispatch = [r.u16(offset(0x02953B)+2*i) for i in range(5)]
    if dispatch != [0x954B, 0x9574, 0x9574, 0x9574, 0x9561]:
        raise ValueError('Unexpected animated HP dispatch')
    return {'schema_version': 1, 'scope': 'static_original_source_only',
            'source_bytes': len(data), 'source_sha256': SOURCE_SHA256,
            'cpu_executions': 0, 'game_runs': 0, 'game_or_save_writes': 0,
            'old_tools_executed': 0, 'github_writes': 0,
            'spans': spans, 'actors': selected, 'directions': directions,
            'animated_hp_effects_0_through_4_targets': [hex(x) for x in dispatch],
            'sfc_random_shield_in_reviewed_ordinary_producer': False,
            'shield_absence_basis': 'Bounded manual static review recorded in README; this reader verifies identity, fields and hashes, not an automated absence theorem.',
            'whole_game_shield_absence_claimed': False,
            'live_ps1_eligibility_proven': False,
            'static_discovery_runtime_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    path = Path(args.rom)
    before = path.read_bytes()
    result = derive(before)
    if path.read_bytes() != before:
        raise ValueError('Input changed during read-only check')
    result['source_unchanged'] = True
    with Path(args.output).open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write('\n')

if __name__ == '__main__':
    main()
