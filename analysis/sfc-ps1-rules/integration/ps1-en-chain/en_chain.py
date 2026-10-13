"""Selected PS1 EN dataflow; no game execution or original-input writes.

Base cost, prepared descriptor total and raw current EN are distinct quantities.
This module is not a usability check or a complete resource-commit adapter.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BASE = 0x80010000

def require(ok, message):
    if not ok:
        raise ValueError(message)

def uint(value, bits):
    require(type(value) is int and 0 <= value < 1 << bits, f'uint{bits} required')
    return value

def weapon_en_field(low, high):
    return uint(low, 8) | (uint(high, 8) << 8)

def descriptor_contribution(total, mirror, weapon_cost, *, special_mode, action):
    """95080..950AC, with preceding gates. Action domain intentionally bounded.
    Nonselected FB/FC/FD values skip this additive branch; no action labels assumed.
    The total may already contain contributions not modeled here.
    """
    for value in (total, mirror, weapon_cost): uint(value, 16)
    uint(special_mode, 8); uint(action, 8)
    require(action < 18 or action in (251, 252, 253), 'Unestablished action domain')
    applied = special_mode == 255 and action not in (251, 252, 253)
    if applied:
        total = (total + weapon_cost) & 65535
        mirror = total
    return {'total': total, 'mirror': mirror, 'weapon_contribution_applied': applied}

def en_store_pair(current_en, original_row, resolved_row, total, secondary):
    """One 95BC0..95C50 store pair, no actual state mutation.

    Explicit row identities expose aliasing. The second load sees the first store
    if both roles resolve to the same row. Caller eligibility is outside scope.
    """
    require(type(current_en) is dict and current_en, 'Explicit synthetic EN rows required')
    for key, value in current_en.items(): uint(key, 8); uint(value, 16)
    uint(original_row, 8); uint(resolved_row, 8)
    require(original_row in current_en and resolved_row in current_en, 'Unresolved row identity')
    uint(total, 16); uint(secondary, 8)
    state = dict(current_en); stores = []
    for role, row, cost in [('original', original_row, total), ('resolved', resolved_row, secondary)]:
        before = state[row]; after = (before - cost) & 65535
        state[row] = after
        stores.append({'role': role, 'row': row, 'before': before, 'cost': cost, 'after': after})
    return {'state': state, 'stores': stores}

def verify_pins():
    pins = json.loads((HERE / 'source-pins.json').read_text())
    for row in pins['sources']:
        data = (REPO / row['path']).read_bytes()
        require(hashlib.sha256(data).hexdigest() == row['sha256'], 'Saved source changed')
        require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == row['git_blob_sha'], 'Git blob changed')
    return len(pins['sources'])

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

# Sparse semantic gates, not a disassembly or source-payload copy.
ANCHORS = {
 'weapon_cost_field': {
  0x800B8730: 'lbu v0, 14(s3)', 0x800B8734: 'lbu v1, 13(s3)',
  0x800B8738: 'sll v0, v0, 8', 0x800B873C: 'or v1, v1, v0',
  0x800B8740: 'sh v1, 54(s0)', 0x800B8798: 'sb v0, 60(s0)',
  0x800B8820: 'lbu v0, 60(s0)', 0x800B8828: 'addiu v0, v0, -33',
  0x800B882C: 'sltiu v0, v0, 18', 0x800B8830: 'beq v0, zero, 0x800b8850'},
 'descriptor_initialization': {
  0x80094344: 'sh zero, 22(v1)', 0x80094350: 'sh zero, 24(v1)',
  0x8009435C: 'sb zero, 26(v1)', 0x80094388: 'sltiu v0, v0, 2',
  0x8009439C: 'sltiu v0, v0, 2', 0x800947B4: 'addiu t2, zero, 255',
  0x800947C0: 'sw t2, 452(sp)', 0x800947D4: 'jal 0x80094c70'},
 'descriptor_weapon_addition': {
  0x80094C80: 'addu s3, a2, zero', 0x80094CBC: 'lbu s5, 508(sp)',
  0x80094FE0: 'bne s5, v0, 0x800950e4', 0x80095000: 'addiu v0, v0, 5',
  0x80095004: 'andi v0, v0, 0xff', 0x80095008: 'sltiu v0, v0, 3',
  0x8009500C: 'bne v0, zero, 0x800950e4', 0x80095098: 'lhu v1, 22(s2)',
  0x8009509C: 'lhu v0, 54(v0)', 0x800950A0: 'nop',
  0x800950A4: 'addu v1, v1, v0', 0x800950A8: 'sh v1, 22(s2)',
  0x800950AC: 'sh v1, 24(s2)'},
 'commit_original_side': {
  0x800958F0: 'addiu v0, s1, -1', 0x800958F4: 'bgez v0, 0x80095900',
  0x800958F8: 'addu s3, v0, zero', 0x800958FC: 'subu s3, zero, s3',
  0x80095BC0: 'sll a1, s3, 2', 0x80095BC4: 'addu a1, a1, s6',
  0x80095BDC: 'lw v1, 440(a1)', 0x80095BEC: 'lhu v1, 22(v1)',
  0x80095BF0: 'sll a0, v0, 4', 0x80095BF4: 'subu a0, a0, v0',
  0x80095BF8: 'sll a0, a0, 1', 0x80095BFC: 'addu a0, a0, a3',
  0x80095C00: 'lhu v0, 24(a0)', 0x80095C04: 'addu t0, s7, s3',
  0x80095C08: 'subu v0, v0, v1', 0x80095C0C: 'sh v0, 24(a0)'},
 'commit_resolved_side': {
  0x80095C10: 'lbu v0, 0(t0)', 0x80095C34: 'lw v0, 440(a1)',
  0x80095C3C: 'lbu a0, 26(v0)', 0x80095C40: 'lhu v0, 24(v1)',
  0x80095C44: 'nop', 0x80095C48: 'subu v0, v0, a0',
  0x80095C4C: 'sh v0, 24(v1)', 0x80095D20: 'addiu s1, s1, 1',
  0x80095D24: 'slti v0, s1, 2', 0x80095D28: 'bne v0, zero, 0x800958d8'},
}
SPANS = {'weapon_builder': (0x800B84B8, 0x800B8888),
         'descriptor_builder': (0x80094C70, 0x8009510C),
         'descriptor_caller': (0x8009426C, 0x80094C70),
         'commit_handler': (0x800957A8, 0x80095DAC)}

def inspect(exe_path):
    verify_pins()
    source_module = load_module('bounded_space', HERE.parent / 'amuro-space-table/space_table.py')
    decoder = load_module('selected_mips', REPO / 'analysis/sfc-ps1-rules/ps1/scripts/mips_scan.py')
    path = Path(exe_path); data = path.read_bytes(); source = source_module.Source(data, 'ps1')
    read = lambda address, size: source_module.read(data, source.address(address), size)
    for name, group in ANCHORS.items():
        for address, expected in group.items():
            require(decoder.decode(read(address, 4), address) == expected, f'Instruction gate {name}/{address:08x}')
    samples = []
    for sid, pid, name in source_module.MATCHES:
        offset, _ = source.record('weapon', pid)
        low, high = (source_module.read(data, offset + at, 1) for at in (13, 14))
        qualification = source_module.read(data, offset + 16, 1)
        require(qualification == 0, 'Later weapon-bonus branch outside selected scope')
        samples.append({'weapon_id': pid, 'name': name, 'record_file': hex(offset),
                        'base_weapon_en_cost': weapon_en_field(low, high), 'qualification_raw': qualification,
                        'total_battle_en_cost': None, 'ammo_cost': None, 'usable_now': None})
    require([x['base_weapon_en_cost'] for x in samples] == [0, 0, 0], 'Selected base costs differ')
    pointers = [read(0x80052818 + 4 * i, 4) for i in range(4)]
    require(pointers == [0x8015A428, 0x801557C0, 0x8015D948, 0x80156278], 'Descriptor pointer table differs')
    require(source_module.sha(path.read_bytes()) == source_module.sha(data), 'Original input changed')
    return {'schema_version': 1, 'exe_sha256': source_module.sha(data), 'source_unchanged': True,
            'instruction_gates': {k: len(v) for k, v in ANCHORS.items()},
            'instruction_gate_count': sum(map(len, ANCHORS.values())),
            'spans': {name: {'start': hex(a), 'end_exclusive': hex(z),
                           'sha256': hashlib.sha256(data[source.address(a):source.address(z)]).hexdigest()}
                      for name, (a, z) in SPANS.items()},
            'selected_weapons': samples, 'descriptor_pointer_table': [hex(v) for v in pointers],
            'chain': {'source_offset': '0x0d', 'source_width': 2, 'effective_weapon_offset': '0x0a',
                      'descriptor_total_offset': '0x16', 'descriptor_mirror_offset': '0x18',
                      'descriptor_secondary_offset': '0x1a', 'raw_current_en_offset': '0x18',
                      'raw_row_stride': 30, 'weapon_slot_stride': 20,
                      'base_cost_field_semantic': 'Contribution to EN decrement, not a complete use/resource contract'},
            'conditions': {'weapon_addition': 'special_mode==255 and action not in FB/FC/FD',
                           'selected_later_weapon_bonus': 'qualification byte0 excludes the33..50 branch',
                           'commit_order': 'loop i=0,1 consumes descriptor j=1-i; original-row charge then resolved-row charge',
                           'subtraction': 'uint16 wrapping, no clamp in either store slice',
                           'descriptor_initialization': 'Four descriptors total/mirror/secondary cleared before preparation'},
            'not_established': ['All contributions/changes after descriptor preparation',
                 'Weapon availability and insufficient-resource rejection', 'Ammo storage and decrement',
                 'Miss/cancel and all special-battle consumption rules', 'Caller-level exactly-once guarantee',
                 'SFC equivalent rules and live port connection'],
            'new_game_execution': False, 'new_cpu_execution': False, 'resource_adapter_ready': False}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', required=True); parser.add_argument('--output', required=True)
    args = parser.parse_args(); result = inspect(args.exe)
    with Path(args.output).open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
