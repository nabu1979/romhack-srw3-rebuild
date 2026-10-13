# SPDX-License-Identifier: MIT
"""Aggregate existing run46 evidence and bounded original table scalars.

Only the already-hashed selector tail and its cache-copy prefix are interpreted.
No external call tracing, game/CPU run, RAM inspection, or adapter unlock.
Only the known bit2000 producer is classified; all-effects-none stays unknown.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFIX = 'analysis/sfc-ps1-rules/'
ROM_HASH = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
EXE_HASH = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_sources(repo):
    rows = json.loads((HERE / 'conditions-source-pins.json').read_text())['sources']
    for row in rows:
        require(sha((Path(repo) / row['path']).read_bytes()) == row['sha256'],
                'Saved source changed: ' + row['path'])
    return len(rows)


def u16(data, at):
    require(type(at) is int and 0 <= at <= len(data) - 2, 'Table read outside input')
    return int.from_bytes(data[at:at + 2], 'little')


def sfc_record(data, kind, ident):
    tables = {'robot': 0x20FC2, 'weapon': 0x22F21}
    pointer = u16(data, tables[kind] + ident * 2)
    require(pointer & 0x8000, 'Expected known LoROM pointer')
    return 0x20000 + (pointer & 0x7FFF)


def selected_sfc(data):
    require(len(data) == 1572864 and sha(data) == ROM_HASH, 'Exact SFC original required')
    out = []
    for robot, slot, wid, expected_record, expected_weapon in (
            (36, 4, 34, 0x21562, 0x233AD),
            (37, 3, 34, 0x21586, 0x233AD),
            (135, 0, 51, 0x22197, 0x23479)):
        r = sfc_record(data, 'robot', robot)
        w = sfc_record(data, 'weapon', wid)
        require((r, w) == (expected_record, expected_weapon), 'Selected SFC pointer changed')
        matches, terminated = [], False
        for i in range(24):
            word = u16(data, r + 0x16 + i * 2)
            if word == 0:
                terminated = True
                break
            require(word & 0x8000 == 0, 'Conditional mount outside selected scope')
            if word & 0x3FF == wid:
                matches.append((i, word))
        require(terminated and len(matches) == 1 and matches[0][0] == slot,
                'Selected SFC mount missing or ambiguous')
        fields = {f'record{k}': data[w + k] for k in (0, 4, 7, 8, 9)}
        require(fields == dict(record0=0 if wid == 34 else 64, record4=1,
                               record7=0, record8=5 if wid == 34 else 0, record9=0),
                'Selected SFC fields changed')
        group = (matches[0][1] >> 10) & 15
        require(group == 8, 'Selected SFC ammo group changed')
        out.append({'robot_id': robot, 'slot': slot, 'weapon_id': wid,
                    'robot_record_file': hex(r), 'weapon_record_file': hex(w),
                    'mount_file': hex(r + 0x16 + slot * 2), 'ammo_group': group,
                    'mount_conditional_tail_bit15': False, **fields,
                    'incoming_weapon_bit20': bool(fields['record0'] & 0x20)})
    return out


def selected_ps1_enemy(data):
    require(sha(data) == EXE_HASH and data[:8] == b'PS-X EXE', 'Exact PS1 EXE required')
    require(int.from_bytes(data[0x18:0x1C], 'little') == 0x80010000 and
            int.from_bytes(data[0x1C:0x20], 'little') == 1228800, 'PS1 layout changed')

    def read(address, width):
        at = address - 0x80010000 + 0x800
        require(width in (1, 2, 4) and 0x800 <= at <= min(len(data), 0x800 + 1228800) - width,
                'PS1 read outside known payload')
        return int.from_bytes(data[at:at + width], 'little')

    def record(table, ident):
        base = read(table, 4)
        first = read(base, 4)
        require(first % 4 == 0 and 0 <= ident < first // 4, 'PS1 record ID out of range')
        entry = base + 4 * ident
        return (entry + read(entry, 4)) & 0xFFFFFFFF

    r = record(0x80021458, 224)
    found, terminated = [], False
    for i in range(32):
        at = r + 0x30 + 4 * i
        word = read(at, 2)
        if word == 0:
            terminated = True
            break
        if word >> 11 == 1:
            found.append((at, word & 0x7FF))
    require(terminated and found == [(0x80025410, 825)], 'PS1 enemy selected mount changed')
    w = record(0x8002BD58, 825)
    require((r, w) == (0x800253DC, 0x800308E0), 'PS1 selected pointers changed')
    out = {'robot_id': 224, 'weapon_slot': 1, 'weapon_id': 825,
           'robot_record_address': hex(r), 'mount_address': hex(found[0][0]),
           'weapon_record_address': hex(w), 'base_en': read(w + 0xD, 2),
           'qualification_byte': read(w + 0x10, 1),
           'list_condition_mask': read(found[0][0] + 2, 1) & 0xC0}
    require((out['base_en'], out['qualification_byte'], out['list_condition_mask']) == (0, 0, 0),
            'Selected PS1 fields changed')
    return out


def known_producer_absence(record0):
    """Only a static necessary-input gate; not an all-defense predicate."""
    require(type(record0) is int and 0 <= record0 < 256, 'uint8 record0 required')
    return {'incoming_weapon_bit20': bool(record0 & 0x20),
            'fresh_known_bit2000_producer_forced_false': not bool(record0 & 0x20),
            'all_defense_effects_none': None, 'natural_total_en_cost': None}


def selection_tail(repo, data):
    """Re-use known span/entry widths, interpret tail/cache copy, stop at JSL."""
    saved = json.loads((Path(repo) / PREFIX / 'integration/sfc-resource-chain/evidence.json').read_text())
    span = saved['spans']['selection']
    a, z = int(span['file_start'], 16), int(span['file_end_exclusive'], 16)
    require((a, z) == (0x179A, 0x18B7) and sha(data[a:z]) == span['sha256'],
            'Existing selection span differs')
    require(span['entry_m8'] is False and span['entry_x8'] is False, 'Known entry widths changed')
    path = Path(repo) / PREFIX / 'sfc/disasm65816.py'
    spec = importlib.util.spec_from_file_location('saved_conditions_decoder', path)
    decoder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(decoder)
    decoded = {int(line[:6], 16): line[28:].strip()
               for line in decoder.decode(data, a, z, m8=False, x8=False)}
    gates = {0x17B4: 'AND #$03FF', 0x17B9: 'LDA $04AF21,X', 0x17BD: 'STA $00',
             0x17C0: 'LDY #$0000', 0x17C3: 'LDA [$00],Y', 0x17C5: 'STA $7F7C20,X',
             0x17C9: 'LDY #$0004', 0x17CC: 'LDA [$00],Y', 0x17CE: 'STA $7F7C40,X',
             0x1860: 'LDA $0E88', 0x1863: 'CMP $0E8A', 0x1866: 'BEQ $009880',
             0x1868: 'LDA $7F7C20,X', 0x186C: 'AND #$00C8', 0x186F: 'CMP #$0088',
             0x1872: 'BEQ $009880', 0x1874: 'LDA $7F7C40,X', 0x1878: 'AND #$00FF',
             0x187B: 'CMP #$0001', 0x187E: 'BNE $009886', 0x1880: 'JSL $0098C7',
             0x1884: 'BCC $009891', 0x188A: 'ORA #$8000', 0x188D: 'STA $7F7C00,X',
             0x18A1: 'LDA #$8000', 0x18A4: 'AND $7F7C00,X', 0x18B1: 'BEQ $0098B5',
             0x18B3: 'SEC', 0x18B4: 'RTL', 0x18B5: 'CLC', 0x18B6: 'RTL'}
    for at, expected in gates.items():
        require(decoded.get(at) == expected, 'Selected tail semantic gate changed')
    return {'file_start': '0x1860', 'file_end_exclusive': '0x18b7',
            'sha256': sha(data[0x1860:0x18B7]), 'known_whole_selection_span_sha256': span['sha256'],
            'semantic_gate_count': len(gates), 'entry_m8': False, 'entry_x8': False,
            'cache_copy': 'Selected mount ID&03FF resolves weapon pointer; record+0/+1 to7F7C20; record+4/+5 to7F7C40',
            'cache_copy_prefix': {'file_start': '0x179a', 'file_end_exclusive': '0x17f9',
                                  'sha256': sha(data[0x179A:0x17F9])},
            'local_call_condition': '(word0E88==word0E8A) OR ((slot7F7C20&00C8)==0088) OR ((slot7F7C40&00FF)==1)',
            'selected_record4_value': 1,
            'selected_local_post_resource_gate_passes': True,
            'selected_local_gate_precondition': 'This verified mount is present in the runtime list, cache copied from its record, and prior resource gates passed',
            'word0E88_0E8A_meaning_needed_for_selected_local_gate': False,
            'local_condition_false': 'Set bit8000 in selected 7F7C00 word',
            'external_call': '0098C7', 'external_call_traced': False,
            'external_result': 'Carry clear proceeds; carry set marks the same selected entry rejected',
            'list_result': 'AND bit8000 across all counted entries; carry set iff all are marked rejected',
            'remaining_inputs': ['Runtime selection-list membership from009746, not observed in SFC',
                                 'Natural current EN and prior resource gate result',
                                 'Input requirements and eligibility meaning of0098C7'],
            'natural_selected_gate_passed': None}


def inspect(repo, rom_path, exe_path):
    repo = Path(repo)
    pin_count = verify_sources(repo)
    get = lambda p: json.loads((repo / PREFIX / p).read_text())
    clean = get('ps1/positive-en-handoff/clean-mazinger.json')
    mapping = get('integration/mazinger-base-en/mapping-evidence.json')
    live = get('integration/combat-boundary/live-adapter/evidence.json')
    actors = clean['actors']
    require(clean['whole_observer_valid'] is True and clean['commit_count'] == 1,
            'Saved run46 is not clean')
    require([(x['side'], x['unit_index'], x['raw_index'], x['robot_id'], x['weapon_slot'])
             for x in actors] == [(0, 4, 2, 30, 0), (1, 63, 21, 224, 1)],
            'Saved run46 identity changed')
    require([(x['raw_index'], x['before'], x['cost'], x['after']) for x in clean['writers']] ==
            [(21, 95, 0, 95), (21, 95, 0, 95), (2, 175, 5, 170), (2, 170, 0, 170)],
            'Saved run46 resource receipt changed')
    require(mapping['sfc_weapon']['weapon_id'] == 34 and
            [(x['robot_id'], x['slot']) for x in mapping['sfc_mounted_candidates']] == [(36, 4), (37, 3)],
            'Saved Mazinger identity changed')
    enemies = [x for x in live['sfc_partial_actors'] if x['source_ps1_map_slot'] == 62]
    require(len(enemies) == 1 and [x['id'] for x in enemies[0]['robot_candidates']] == [135]
            and enemies[0]['weapon_mounted_candidate_ids'] == [51], 'Saved enemy name/mount mapping changed')
    old_enemy = [x for x in live['ps1_live_actors'] if x['weapon']['id'] == 825]
    require(len(old_enemy) == 1 and old_enemy[0]['weapon']['slot'] == 1,
            'Saved enemy PS1 weapon mapping changed')
    rom_path, exe_path = Path(rom_path), Path(exe_path)
    rom, exe = rom_path.read_bytes(), exe_path.read_bytes()
    sfc, enemy = selected_sfc(rom), selected_ps1_enemy(exe)
    tail = selection_tail(repo, rom)
    require(sha(rom_path.read_bytes()) == ROM_HASH and sha(exe_path.read_bytes()) == EXE_HASH,
            'Original changed while reading')
    return {'schema_version': 1,
            'scope': 'Existing run46 plus selected fixed tables; no full eligibility or total-cost proof',
            'source': {'sfc_sha256': ROM_HASH, 'ps1_exe_sha256': EXE_HASH, 'unchanged': True,
                       'saved_source_pin_count': pin_count, 'new_private_ram_reads': 0},
            'ps1_observation': {'run': '46-freeze-full-exchange', 'actors': actors,
                'attack_selected_and_accepted': True, 'counter_executed': True,
                'eligibility_scope': 'This natural PS1 input only; no inferred general gate formula',
                'saved_reviewed_context': {'moved_before_attack': True, 'distance': 1, 'morale': 100},
                'observed_actor0_en': [175, 170], 'observed_actor1_en': [95, 95],
                'descriptor_extra_en_both_sides': 0,
                'zero_extra_en_implies_no_all_defense_effects': False},
            'ps1_counter_fixed_table': enemy, 'sfc_fixed_tables': sfc,
            'sfc_eligibility': {
                'both_mazinger_variants': 'Ammo group8 bypasses known ammo gate; record9=0 skips threshold gate',
                'remaining_resource_gate': 'current EN >= 5, for selected 0097F9..00985E slice only',
                'natural_current_en': None, 'natural_full_eligibility': None,
                'ps1_en175_is_sfc_runtime_evidence': False,
                'record4_range_raw': 1, 'full_range_target_environment_rules': None,
                'saved_meaning_coverage': {
                    'selection_span': '00979A..0098B7',
                    'modeled_gate_slice': '0097F9..00985E',
                    'known_copy': 'record+6/+7 to 7F7C60+slot*2; record+8/+9 to 7F7C80+slot*2',
                    'known_rejection_marker': 'bit8000, anchor 00988A',
                    'other_eligibility_gates_established_by_saved_meaning': False},
                'bounded_new_selector_tail': tail,
                'next_bounded_consumer_candidate': {
                    'first': '0098C7, reached from the selected tail; not followed',
                    'cache_origin': 'Known prefix copies record+4/+5 to7F7C40; selected low byte1 closes the local OR gate',
                    'only_if_needed_after_tail': '009746..009797, previously identified list generation',
                    'required_inputs': ['SFC unit identity, selected mount/slot and selection cache',
                                        'Current EN byte1786+index and record9 comparison byte1607+index',
                                        'Movement-completed state, attacker/target coordinates and environment, target identity'],
                    'remaining_input_addresses': 'Movement/target/environment consumer fields not established here',
                    'stop': 'Classify the selected weapon gate or report first unresolved external dependency; no menu expansion',
                    'external_call_analysis_performed': False}},
            'known_defense_en20': {
                'primary_incoming_weapon34': known_producer_absence(sfc[0]['record0']),
                'counter_incoming_weapon51': known_producer_absence(sfc[2]['record0']),
                'counter_mapping_basis': 'Saved robot224/weapon825 same-name plus SFC135 actual mount51; run46 slot1 rechecked',
                'defender_ability_and_en_needed_for_this_negative_gate': False,
                'precondition': 'Only the saved ordinary producer entered with fresh bit2000; no claim about unrelated writers or paths',
                'primary_cost_owner_if_it_fired': 'Counter participant E99, not freeze-beam user',
                'counter_cost_owner_if_it_fired': 'Primary participant E98',
                'script_order_known': False},
            'remaining': ['SFC current EN and this-input natural selection acceptance',
                          'Full range, target, environment, movement and other eligibility consumers',
                          'All defense/special effects and all cost writers',
                          'Natural SFC preparation/addition/commit order, total costs and exactly-once',
                          'Unique cross-version Mazinger variant is not chosen by this report'],
            'adapter_changes': False, 'all_additional_effects_none': None,
            'natural_sfc_total_en_cost': None, 'native_adapter_ready': False,
            'new_game_execution': False, 'new_cpu_execution': False,
            'new_codeflow_analysis': 'Only already-hashed selector tail009860..0098B7 and prefix cache-copy mapping; external calls not followed',
            'design_adoption': False}


def write_new(path, result):
    target = Path(path)
    require(target.parent.resolve() == HERE, 'Output must be in this module directory')
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--exe', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    write_new(args.output, inspect(args.repo, args.rom, args.exe))
