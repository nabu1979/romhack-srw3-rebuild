# SPDX-License-Identifier: MIT
"""Bounded, read-only Freeze Beam selection evidence and raw-input host model.

Not an emulator or product adapter. Unknown input stays unknown; no native output.
"""
import argparse
import hashlib
import importlib.util
import json
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREFIX = 'analysis/sfc-ps1-rules/'
ROM_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
MASKS = (0x7000, 0x0E00, 0x01C0, 0x0038, 0x0007)
SPANS = {'normal_callee': (0x18C7, 0x1934),
         'normal_candidate': (0x19EF, 0x1A40),
         'distance': (0x10BE, 0x10DF),
         'mask_table': (0x1A40, 0x1A4A),
         'existing_cache_copy': (0x17C0, 0x17EA)}
ANCHORS = {
    0x18C7: 'LDA $7F7C1F,X', 0x18CD: 'LDA $7F7CA0,X',
    0x18D3: 'LDA $7F7C40,X', 0x18D7: 'AND #$00FF',
    0x18DC: 'LDY $0E82', 0x18DF: 'STX $22',
    0x18E1: 'LDA $1506,Y', 0x18E6: 'LDA $1487,Y',
    0x18E9: 'ASL A', 0x18EA: 'AND #$01C0',
    0x18EF: 'BIT $14', 0x18F1: 'BPL $009915',
    0x1915: 'LDX #$0000', 0x1918: 'LDY #$FFFE',
    0x191B: 'JSR $99EF', 0x1921: 'STA $7F7D00,X',
    0x192A: 'BNE $009930', 0x192C: 'LDX $22', 0x192E: 'SEC',
    0x1930: 'LDX $22', 0x1932: 'CLC',
    0x19F1: 'CPY #$0080', 0x19F4: 'BEQ $009A3E',
    0x19F6: 'LDA $1586,Y', 0x19F9: 'BEQ $0099EF',
    0x19FB: 'LDA $1306,Y', 0x19FE: 'BIT #$4000',
    0x1A03: 'EOR #$01C0', 0x1A06: 'AND $1A',
    0x1A0A: 'LDA $1506,Y', 0x1A0F: 'JSL $0090BE',
    0x1A17: 'CMP $00', 0x1A19: 'BCC $0099EF',
    0x1A1C: 'LDA $1307,Y', 0x1A1F: 'AND #$000E',
    0x1A23: 'BEQ $009A33', 0x1A25: 'LDA $0E9B',
    0x1A2B: 'CMP #$0003', 0x1A30: 'LDX #$0006',
    0x1A33: 'LDA $009A40,X', 0x1A38: 'AND $16',
    0x1A3A: 'BEQ $0099EF', 0x1A3C: 'CLC', 0x1A3E: 'SEC',
    0x10BE: 'SEP #$20', 0x10C3: 'SBC $12', 0x10C7: 'EOR #$FF',
    0x10CF: 'SBC $13', 0x10D3: 'EOR #$FF', 0x10D7: 'ADC $00',
    0x10D9: 'REP #$20', 0x10DB: 'AND #$00FF',
    0x17C3: 'LDA [$00],Y', 0x17C5: 'STA $7F7C20,X',
    0x17CC: 'LDA [$00],Y', 0x17CE: 'STA $7F7C40,X',
    0x17E4: 'LDA [$00],Y', 0x17E6: 'STA $7F7CA0,X',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(value, bits, name):
    require(type(value) is int and 0 <= value < 1 << bits, name + ' must be uint' + str(bits))
    return value


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify_sources(repo):
    rows = json.loads((HERE / 'source-pins.json').read_text())['sources']
    for row in rows:
        require(sha((Path(repo) / row['path']).read_bytes()) == row['sha256'], 'Saved source changed: ' + row['path'])
    return len(rows)


def distance_binary(a, b):
    """Raw binary-mode coordinate words; low/high byte absolute differences, 8-bit sum."""
    uint(a, 16, 'position A'); uint(b, 16, 'position B')
    return (abs((a & 255) - (b & 255)) + abs((a >> 8) - (b >> 8))) & 255


@dataclass(frozen=True)
class Candidate:
    slot_byte_index: int
    presence_word_1586: int
    flags_word_1306: int
    position_word_1506: int

    def __post_init__(self):
        require(type(self.slot_byte_index) is int and self.slot_byte_index in range(0, 128, 2), 'even unit byte index 0..126 required')
        for key in ('presence_word_1586', 'flags_word_1306', 'position_word_1506'):
            uint(getattr(self, key), 16, key)


def candidate_gate(candidate, *, source_word_1487, source_position_1506, map_selector_0e9b):
    """Selected weapon34 only, raw fields, caller must separately establish resource/list."""
    require(type(candidate) is Candidate, 'typed candidate required')
    uint(source_word_1487, 16, 'source word1487')
    uint(source_position_1506, 16, 'source position1506')
    uint(map_selector_0e9b, 8, 'map selector low byte')
    if candidate.presence_word_1586 == 0:
        return {'passed': False, 'gate': 'presence_zero'}
    flags = candidate.flags_word_1306
    if flags & 0x4000:
        return {'passed': False, 'gate': 'excluded_bit4000'}
    if ((flags ^ 0x01C0) & ((source_word_1487 << 1) & 0x01C0)) == 0:
        return {'passed': False, 'gate': 'relation_mask'}
    distance = distance_binary(candidate.position_word_1506, source_position_1506)
    if distance > 1:
        return {'passed': False, 'gate': 'distance', 'distance': distance}
    offset = (flags >> 8) & 0x0E
    if offset != 0 and map_selector_0e9b == 3:
        offset = 6
    # Offsets A/C/E leave the bounded five-word table. Do not invent semantics.
    if offset > 8:
        return {'passed': None, 'gate': 'unresolved_mask_offset', 'offset': offset}
    return {'passed': bool(MASKS[offset // 2] & 0x01C4),
            'gate': 'target_mask', 'distance': distance, 'mask_offset': offset}


def enumerate_candidates(candidates, **kwargs):
    """Host projection of the normal loop, not mutation of game scratch/list memory."""
    require(type(candidates) is tuple and len(candidates) == 64, 'all 64 candidate rows required')
    require(all(type(c) is Candidate and c.slot_byte_index == i * 2 for i, c in enumerate(candidates)), 'ordered unique complete candidate rows required')
    results = tuple(candidate_gate(c, **kwargs) for c in candidates)
    accepted = tuple(c.slot_byte_index for c, r in zip(candidates, results) if r['passed'] is True)
    unknown = tuple(c.slot_byte_index for c, r in zip(candidates, results) if r['passed'] is None)
    # Actual routine continues enumeration after the first result. Unknown row
    # behavior must not silently certify the full return path or scratch output.
    carry = None if unknown else not bool(accepted)
    return {'carry_set': carry, 'accepted_indices': accepted, 'unknown_indices': unknown,
            'full_weapon_usable': None, 'native_output_ready': False}


def extract(repo, rom_path):
    verify_sources(repo)
    data = Path(rom_path).read_bytes()
    require(len(data) == 1572864 and sha(data) == ROM_SHA, 'Exact owned SFC input required')
    path = Path(repo) / PREFIX / 'sfc/disasm65816.py'
    spec = importlib.util.spec_from_file_location('freeze_decoder', path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    decoded = {}
    for name, (a, z) in SPANS.items():
        if name == 'mask_table':
            continue
        for line in module.decode(data, a, z, m8=False, x8=False):
            decoded[int(line[:6], 16)] = line[28:].strip()
    for at, expected in ANCHORS.items():
        require(decoded.get(at) == expected, 'Semantic instruction anchor changed')
    require(tuple(int.from_bytes(data[p:p + 2], 'little') for p in range(0x1A40, 0x1A4A, 2)) == MASKS, 'Bounded mask table changed')
    require(int.from_bytes(data[0x22F65:0x22F67], 'little') == 0xB3AD, 'Weapon34 pointer changed')
    fields = {'record0': data[0x233AD], 'record4': data[0x233B1],
              'record10_11_word': int.from_bytes(data[0x233B7:0x233B9], 'little')}
    require(fields == {'record0': 0, 'record4': 1, 'record10_11_word': 0x01C4}, 'Selected weapon scalars changed')
    require(sha(Path(rom_path).read_bytes()) == ROM_SHA, 'Original changed during read')
    return {'kind': 'bounded static evidence and host projection; not CPU/game execution',
            'input_sha256': ROM_SHA, 'weapon_id': 34, 'initial_robot_id': 36, 'mount_slot': 4,
            'fields': fields, 'normal_branch_reason': 'M16 load7F7C1F has weapon record0 as high byte; N=0, independent of preceding cache byte',
            'spans': {k: {'file_start': hex(a), 'file_end_exclusive': hex(z), 'sha256': sha(data[a:z])} for k, (a, z) in SPANS.items()},
            'semantic_anchor_count': len(ANCHORS), 'mask_table_words': list(MASKS),
            'mask_offsets_passing_freeze34': [4, 8],
            'map_selector3_effect': 'any nonzero selector becomes6, which fails FreezeBeam mask',
            'normal_loop': '64 even unit indices0..126; write accepted indices to scratch7F7D00; Cset iff no accepted candidates; restore selected-slot X',
            'distance': 'binary 8-bit abs(dx)+abs(dy), sum truncated to uint8; selected maximum1, no explicit minimum check in this path',
            'entry_assumptions': ['M16/X16 inherited from saved selector; normal binary arithmetic D=0', 'selected runtime cache corresponds to weapon34'],
            'raw_fields_not_newly_named': ['1487 source relation bits', '1586 candidate presence', '1306 bit4000/exclusion and relation bits', '1307&0E target category'],
            'natural_sfc_current_en': None, 'natural_runtime_list_membership': None,
            'natural_candidate_inputs': None, 'full_weapon_usable': None,
            'unresolved_mask_offsets': [10, 12, 14],
            'observed_boundary_is_adopted_spec': False, 'new_game_execution': False,
            'new_cpu_execution': False, 'native_adapter_ready': False, 'original_unchanged': True}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--repo', required=True); p.add_argument('--rom', required=True); p.add_argument('--output', required=True)
    a = p.parse_args(); out = Path(a.output)
    require(out.parent.resolve() == HERE and not out.exists() and not out.is_symlink(), 'Only new output within this module directory allowed')
    evidence = extract(a.repo, a.rom)
    with out.open('x') as f:
        json.dump(evidence, f, indent=2, ensure_ascii=False); f.write('\n')
