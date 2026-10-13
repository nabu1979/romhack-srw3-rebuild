"""Selected SFC weapon-resource slices, not a full usability or battle adapter.

Read-only original inspection and independent host arithmetic. No game execution.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OFFSETS = (0, 1, 128, 129, 256, 257, 384, 385)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def uint(value, bits):
    require(type(value) is int and 0 <= value < 1 << bits, f'uint{bits} required')
    return value

def ammo_group(mount):
    return (uint(mount, 16) >> 10) & 15

def ammo_offset(mount):
    group = ammo_group(mount)
    return OFFSETS[group] if group < 8 else None

def selection_resource_gate(mount, ammo_word, base_ammo, current_en, en_cost,
                            current_threshold_value, required_threshold):
    """0097F9..00985E only. Later range/target gates remain unmodeled.

    A 255 sentinel loads the base count, without rechecking the loaded zero.
    This intentionally preserves that local behavior for synthetic edge cases.
    """
    uint(ammo_word, 16)
    for value in (base_ammo, current_en, en_cost, current_threshold_value, required_threshold):
        uint(value, 8)
    offset = ammo_offset(mount)
    out = {'ammo_word': ammo_word, 'ammo_written': False, 'resource_slice_passed': False,
           'failed_gate': None, 'full_weapon_usable': None}
    if offset is not None:
        count = ammo_word & 255
        if count == 0:
            out['failed_gate'] = 'ammo_zero'
            return out
        if count == 255:
            out['ammo_word'] = (ammo_word & 65280) | base_ammo
            out['ammo_written'] = True
    if en_cost and current_en < en_cost:
        out['failed_gate'] = 'en_below_cost'
    elif required_threshold and current_threshold_value < required_threshold:
        out['failed_gate'] = 'record9_threshold'
    else:
        out['resource_slice_passed'] = True
    return out

def consume_ammo(mount, ammo_word, base_ammo):
    """02DE86..02DED3: one invocation. Unknown resource values are rejected."""
    offset = ammo_offset(mount)
    uint(ammo_word, 16); uint(base_ammo, 8)
    count = ammo_word & 255
    if offset is None or count == 0:
        return {'ammo_word': ammo_word, 'written': False}
    if count == 255:
        count = base_ammo
        if count == 0:
            return {'ammo_word': ammo_word, 'written': False}
    return {'ammo_word': (ammo_word & 65280) | (count - 1), 'written': True}

def consume_en(en_word, accumulated_cost):
    """8-bit subtraction with carry check and floor zero; adjacent byte kept."""
    uint(en_word, 16); uint(accumulated_cost, 8)
    return (en_word & 65280) | max(0, (en_word & 255) - accumulated_cost)

def contribute_weapon_cost(accumulator_word, base_cost):
    """TSB at 02D154/02D1A0: bitwise OR, not arithmetic addition."""
    return uint(accumulator_word, 16) | uint(base_cost, 8)

def add_flag_cost(cost, flag_byte):
    """02D53E..02D54F / 02D568..02D579 local bit20-gated addition.
    Caller order and gameplay meaning of the flag are not established here.
    """
    uint(cost, 8); uint(flag_byte, 8)
    return min(255, cost + 20) if flag_byte & 32 else cost

def flag_cost_pair(primary_cost, counter_cost, flags85, flags87):
    """02D53C..02D57E order, omitting non-cost cleared output fields."""
    for value in (primary_cost, counter_cost, flags85, flags87): uint(value, 8)
    counter_cost = add_flag_cost(counter_cost, flags85)
    returned_early = flags85 & 0x8F != 0
    if not returned_early:
        primary_cost = add_flag_cost(primary_cost, flags87)
    return {'primary_cost': primary_cost, 'counter_cost': counter_cost,
            'returned_early': returned_early}

def counter_ammo_commit_enabled(flags_word, counter_mount):
    uint(flags_word, 16); uint(counter_mount, 16)
    return flags_word & 0x8F00 == 0 and counter_mount != 0

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result

def verify_pins():
    rows = json.loads((HERE / 'source-pins.json').read_text())['sources']
    for row in rows:
        data = (REPO / row['path']).read_bytes()
        require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Saved source hash changed')
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == row['git_blob_sha'], 'Saved Git blob changed')
    return len(rows)

# Entry widths are explicit; this linear decoder is not a control-flow oracle.
SPANS = {
    'selection': (0x179A, 0x18B7),
    'weapon_prepare_prefix': (0x1C66, 0x1C86),
    'initialization_tail': (0x25DF, 0x2642),
    'normal_counter_prepare': (0x1510C, 0x151B2),
    'normal_counter_commit': (0x151B2, 0x15266),
    'additional_flag_cost': (0x1553C, 0x1557F),
    'ammo_decrement': (0x15E86, 0x15ED4),
}
ANCHORS = {
    0x17D4: 'LDA [$00],Y', 0x17D6: 'STA $7F7C60,X',
    0x17DC: 'LDA [$00],Y', 0x17DE: 'STA $7F7C80,X',
    0x17FE: 'AND #$001E', 0x1801: 'CMP #$0010',
    0x1818: 'BEQ $009886', 0x181A: 'CMP #$00FF',
    0x181F: 'LDA $7F7C61,X', 0x1830: 'STA $1B06,Y',
    0x1836: 'LDA $7F7C80,X', 0x1841: 'LDA $1786,Y',
    0x1849: 'BCC $009886', 0x184B: 'LDA $7F7C81,X',
    0x1856: 'LDA $1607,Y', 0x185E: 'BCC $009886',
    0x188A: 'ORA #$8000', 0x1C7E: 'LDY #$0008',
    0x1C83: 'STA $0EDC', 0x25EF: 'STA $1786,X',
    0x2632: 'LDA #$FFFF', 0x2635: 'STA $1B06,X',
    0x263E: 'STA $1C86,X', 0x1510C: 'REP #$30',
    0x15120: 'STZ $0E98', 0x15134: 'JSL $009C66',
    0x15154: 'TSB $0E98', 0x15180: 'JSL $009C66',
    0x151A0: 'TSB $0E99', 0x151B2: 'SEP #$30',
    0x151F5: 'SBC $0E98', 0x151F8: 'BCS $02D1FC',
    0x151FA: 'LDA #$00', 0x151FC: 'STA $1786,Y',
    0x15204: 'JSR $DE86', 0x1524A: 'SBC $0E99',
    0x1524F: 'LDA #$00', 0x15251: 'STA $1786,Y',
    0x15259: 'AND #$8F00', 0x15261: 'BEQ $02D266',
    0x15263: 'JSR $DE86', 0x1553C: 'SEP #$30',
    0x15541: 'AND #$20', 0x15549: 'ADC #$14',
    0x1554D: 'LDA #$FF', 0x1554F: 'STA $0E99',
    0x1556B: 'AND #$20', 0x15573: 'ADC #$14',
    0x15579: 'STA $0E98', 0x15E89: 'AND #$1E00',
    0x15E8C: 'CMP #$1000', 0x15EA0: 'BEQ $02DED3',
    0x15EA2: 'CMP #$00FF', 0x15EAA: 'AND #$03FF',
    0x15EAF: 'LDA $04AF21,X', 0x15EBA: 'LDY #$0007',
    0x15EC3: 'BEQ $02DED3', 0x15EC5: 'DEC A',
    0x15ECB: 'AND #$FF00', 0x15ED0: 'STA $1B06,Y',
}

def inspect(rom_path):
    verify_pins()
    tables = module('bounded_tables', HERE.parent / 'amuro-space-table/space_table.py')
    decoder = module('selected_65816', REPO / 'analysis/sfc-ps1-rules/sfc/disasm65816.py')
    path = Path(rom_path); data = path.read_bytes(); source = tables.Source(data, 'sfc')
    decoded = {}
    for start, end in SPANS.values():
        for line in decoder.decode(data, start, end, m8=False, x8=False):
            decoded[int(line[:6], 16)] = line[28:].strip()
    for offset, expected in ANCHORS.items():
        require(decoded.get(offset) == expected, f'Instruction gate {offset:06x}: {decoded.get(offset)}')
    observed_offsets = [tables.read(data, 0x18B7 + 2*i, 2) for i in range(8)]
    require(observed_offsets == list(OFFSETS), 'Ammo slot table differs')
    robot, _ = source.record('robot', 39)
    require(source.selected_mounts() == [{'weapon_id': wid, 'slot': n} for n, wid in enumerate((52, 56, 362))], 'Mounted identity differs')
    samples = []
    for n, (wid, psid, name) in enumerate(tables.MATCHES):
        offset, _ = source.record('weapon', wid)
        mount = tables.read(data, robot + 0x16 + 2*n, 2)
        require(mount & 1023 == wid, 'Mounted ID differs')
        samples.append({'weapon_id': wid, 'name': name, 'record_file': hex(offset),
            'mount_word': hex(mount), 'ammo_group': ammo_group(mount), 'ammo_storage_offset': ammo_offset(mount),
            'base_ammo': tables.read(data, offset+7, 1), 'base_en_cost': tables.read(data, offset+8, 1),
            'record9_threshold': tables.read(data, offset+9, 1),
            'total_battle_en_cost': None, 'natural_current_ammo': None, 'full_weapon_usable': None})
    require([r['base_ammo'] for r in samples] == [0,10,5], 'Selected base ammo differs')
    require([r['base_en_cost'] for r in samples] == [0,0,0], 'Selected base EN differs')
    require([r['mount_word'] for r in samples] == ['0x2034','0x38','0x56a'], 'Selected groups differ')
    require(hashlib.sha256(path.read_bytes()).hexdigest() == hashlib.sha256(data).hexdigest(), 'Original changed')
    return {'schema_version': 1, 'rom_sha256': hashlib.sha256(data).hexdigest(), 'source_unchanged': True,
            'instruction_gate_count': len(ANCHORS), 'selected_weapons': samples,
            'spans': {key: {'file_start': hex(a), 'file_end_exclusive': hex(z),
                     'sha256': hashlib.sha256(data[a:z]).hexdigest(), 'entry_m8': False, 'entry_x8': False}
                     for key, (a,z) in SPANS.items()},
            'ammo_slot_offsets': observed_offsets,
            'chain': {'ammo_initial_source_offset': 7, 'base_en_source_offset': 8,
                      'ammo_index': '(mount >> 10) & 15; groups >=8 bypass this counter',
                      'ammo_address': '0x1b06 + unit_index + slot_offsets[group]',
                      'current_en_byte': '0x1786 + unit_index', 'en_cost_accumulator_bytes': ['0x0e98','0x0e99'],
                      'normal_selection_rejection_bit': '0x8000', 'en_commit': '8-bit subtract, floor zero'},
            'not_established': ['All resource contributions and caller order', 'All hit/miss/cancel/special-battle paths',
                                'Natural state and exactly-once invocation', 'All range/target/qualification gates',
                                'Gameplay meaning of bit20 extra EN cost', 'Native resource adapter'],
            'model_preconditions': ['Native-mode 65816 M/X widths as stated', 'Ordinary binary arithmetic D=0',
                                    'Direct-page/data-bank context established by game caller; not emulated here'],
            'new_game_execution': False, 'new_cpu_execution': False, 'resource_adapter_ready': False}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', required=True); parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = inspect(args.rom)
    with Path(args.output).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
