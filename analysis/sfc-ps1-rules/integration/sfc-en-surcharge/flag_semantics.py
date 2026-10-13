"""One bounded SFC EN-triggered nullification flag; no emulator or game writes.

The model describes the producer and the immediate damage-zero stage, not a
complete battle, resource adapter, named ability, or natural runtime result.
"""
from hashlib import sha256
import importlib.util
from pathlib import Path

ROM_SHA256 = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
ROM_SIZE = 1572864
DECODER_SHA256 = '587c4c2fa4310bbad04e0956ae88abc2b5465bacb74c77a656e7f508627594df'
SPANS = {
    'normal_preparation': (0x1510c, 0x151b2, False, False,
        '0cb7d6e3287c2a7409d7f0f2b679571c842ddd573551c3ce0dd01cfe774534a8'),
    'primary_hit_or_miss': (0x15ab6, 0x15ad4, False, False,
        'de160d4e3c5cf0c7f3c5a57b008ea13ff3c69e0ae8ddc3c4b96110f7d8d6f8ca'),
    'primary_flag_and_zero': (0x15b39, 0x15bd2, False, False,
        'a4a166b7e2730fcfc78eb60537dac3fdd8dea95689953e0a47c01810c5e9ab30'),
    'counter_hit_or_miss': (0x15c2c, 0x15c4a, False, False,
        '349b60e77b8f89e2683608dc4e49080d621b1dd9efecadaa04213a12f661697c'),
    'counter_flag_and_zero': (0x15caf, 0x15d2b, False, False,
        'c53f727833f6094a317298c7df8795df3eef2386ce10aadc10fba09cd737b642'),
}

# Sparse semantic anchors, not original byte strings or a full listing.
GATES = {
    0x1510c: 'REP #$30', 0x1510e: 'STZ $0E84', 0x15111: 'STZ $0E86',
    0x1515a: 'JSR $DA6C', 0x151a9: 'STA $0E86', 0x151ac: 'JSR $DBE2',
    0x15ab6: 'SEP #$30', 0x15ab8: 'CMP $0E96', 0x15abb: 'BCC $02DAD4',
    0x15abd: 'LDA #$20', 0x15abf: 'TSB $0E84', 0x15ad3: 'RTS',
    0x15b39: 'REP #$30', 0x15b43: 'LDA $0E8E', 0x15b46: 'AND #$03FF',
    0x15b4b: 'LDA $04AF21,X', 0x15b56: 'LDY #$0000',
    0x15b59: 'LDA [$00],Y', 0x15b5b: 'STA $0EDA', 0x15b5e: 'SEP #$30',
    0x15b60: 'LDA $0EDA', 0x15b63: 'BIT #$20', 0x15b65: 'BEQ $02DB87',
    0x15b67: 'LDY $0E8D', 0x15b6a: 'LDA $1907,Y', 0x15b6d: 'BPL $02DB7B',
    0x15b6f: 'LDA $1786,Y', 0x15b72: 'CMP #$14', 0x15b74: 'BCC $02DB7B',
    0x15b76: 'LDA #$20', 0x15b78: 'TSB $0E85',
    0x15ba4: 'REP #$30', 0x15bad: 'LDA $0E84', 0x15bb0: 'BIT #$2000',
    0x15bb3: 'BEQ $02DBB8', 0x15bb5: 'STZ $0E92',
    0x15c2c: 'SEP #$30', 0x15c2e: 'CMP $0E97', 0x15c31: 'BCC $02DC4A',
    0x15c33: 'LDA #$20', 0x15c35: 'TSB $0E86', 0x15c49: 'RTS',
    0x15caf: 'REP #$30', 0x15cb9: 'LDA $0E90', 0x15cbc: 'AND #$03FF',
    0x15cc1: 'LDA $04AF21,X', 0x15ccc: 'LDY #$0000',
    0x15ccf: 'LDA [$00],Y', 0x15cd1: 'STA $0EDA', 0x15cd4: 'SEP #$30',
    0x15cd6: 'LDA $0EDA', 0x15cd9: 'BIT #$20', 0x15cdb: 'BEQ $02DCFD',
    0x15cdd: 'LDY $0E8C', 0x15ce0: 'LDA $1907,Y', 0x15ce3: 'BPL $02DCF1',
    0x15ce5: 'LDA $1786,Y', 0x15ce8: 'CMP #$14', 0x15cea: 'BCC $02DCF1',
    0x15cec: 'LDA #$20', 0x15cee: 'TSB $0E87',
    0x15cfd: 'REP #$30', 0x15d06: 'LDA $0E86', 0x15d09: 'BIT #$2000',
    0x15d0c: 'BEQ $02DD11', 0x15d0e: 'STZ $0E94',
}

def uint(value, bits):
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError(f'Expected unsigned {bits}-bit integer')
    return value

def flag_produced(*, hit, weapon_flags, defender_ability_byte, defender_en):
    """New bit, given ordinary resolution entered with the flag initially zero.

    This does not assess hit probability, full weapon eligibility, ability UI
    names, ability-field initialization, or natural reachability.
    """
    if type(hit) is not bool:
        raise ValueError('Expected hit bool')
    uint(weapon_flags, 8); uint(defender_ability_byte, 8); uint(defender_en, 8)
    return bool(hit and weapon_flags & 0x20 and
                defender_ability_byte & 0x80 and defender_en >= 20)

def producer_stage(*, hit, weapon_flags, defender_ability_byte, defender_en,
                   incoming_damage, initial_result_word=0):
    """Producer plus immediate bit2000 damage-zero consumer, before HP cap.

    incoming_damage is the stage value after the hit-only minimum-one step,
    not raw combat-core damage. Other damage effects and flags are excluded.
    On a miss this producer is
    skipped; it does not produce the separate low-byte miss flag.
    """
    uint(incoming_damage, 16); uint(initial_result_word, 16)
    produced = flag_produced(hit=hit, weapon_flags=weapon_flags,
        defender_ability_byte=defender_ability_byte, defender_en=defender_en)
    flags = initial_result_word | (0x2000 if produced else 0)
    return {'produced': produced, 'result_word': flags,
            'damage_at_zero_stage': (0 if flags & 0x2000 else incoming_damage)
                if hit else None,
            'current_en_unchanged': defender_en}

def inspect(rom_path, repo_path):
    """Read exact original, check finite ranges, return aggregate semantics only."""
    rom_path = Path(rom_path); repo_path = Path(repo_path)
    data = rom_path.read_bytes()
    if len(data) != ROM_SIZE or sha256(data).hexdigest() != ROM_SHA256:
        raise ValueError('Unexpected original ROM hash or size')
    decoder = repo_path / 'analysis/sfc-ps1-rules/sfc/disasm65816.py'
    if sha256(decoder.read_bytes()).hexdigest() != DECODER_SHA256:
        raise ValueError('Unexpected saved decoder source hash')
    spec = importlib.util.spec_from_file_location('sfc_en_flag_decoder', decoder)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    instructions = {}; spans = {}
    for name, (a, b, m8, x8, expected_hash) in SPANS.items():
        actual_hash = sha256(data[a:b]).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError(f'Unexpected code range: {name}')
        instructions.update({int(line[:6], 16): line[28:]
            for line in module.decode(data, a, b, m8=m8, x8=x8)})
        spans[name] = {'file_start': hex(a), 'file_end_exclusive': hex(b),
            'sha256': actual_hash, 'entry_m8': m8, 'entry_x8': x8}
    for address, expected in GATES.items():
        if instructions.get(address) != expected:
            raise ValueError(f'Semantic instruction mismatch at {address:06x}')
    # Previously identified one mounted weapon, no table enumeration.
    pointer = int.from_bytes(data[0x231a7:0x231a9], 'little')
    record_file = 0x20000 + (pointer & 0x7fff)
    if record_file != 0x24115 or data[record_file] != 0x20 or data[record_file+8] != 5:
        raise ValueError('Selected positive-EN record changed')
    result = {
        'schema_version': 1,
        'scope': 'One selected positive-EN weapon in the known ordinary resolution path; static only',
        'source': {'sha256': ROM_SHA256, 'bytes': ROM_SIZE,
                   'unchanged': sha256(rom_path.read_bytes()).hexdigest() == ROM_SHA256},
        'instruction_gate_count': len(GATES), 'code_spans': spans,
        'selected_weapon': {'id': 323, 'name': 'ハンドビーム',
            'record_file': hex(record_file), 'record0': 32, 'base_en': 5,
            'record0_bit20': True},
        'meaning': 'Hit-conditioned, weapon/defender-ability/EN-gated damage nullification result',
        'condition': {'hit': True, 'incoming_weapon_record0_mask': '0x20',
            'defender_1907_byte_mask': '0x80', 'defender_current_en_at_least': 20},
        'primary_attack': {'flag_producer_cpu': '0x02db78', 'flag_byte': '0x0e85',
            'flag_mask': '0x20', 'result_word': '0x0e84', 'result_word_mask': '0x2000',
            'defender_index_byte': '0x0e8d', 'damage_zero_cpu': '0x02dbb5',
            'damage_word': '0x0e92', 'cost_owner': 'counter participant, the primary target',
            'cost_byte': '0x0e99'},
        'counter_attack': {'flag_producer_cpu': '0x02dcee', 'flag_byte': '0x0e87',
            'flag_mask': '0x20', 'result_word': '0x0e86', 'result_word_mask': '0x2000',
            'defender_index_byte': '0x0e8c', 'damage_zero_cpu': '0x02dd0e',
            'damage_word': '0x0e94', 'cost_owner': 'primary participant, the counter target',
            'cost_byte': '0x0e98'},
        'producer_writes_current_en': False,
        'clear_state_limit': 'Normal entry clears both result words; this is not an all-transitive-writer proof. Local fresh-flag predicate assumes bit2000 clear when entering this producer.',
        'consumer_from_saved_resource_chain':
            'D53C adds decimal20 with u8 saturation to E99 for E85 bit20; after E85&8F gate, E87 bit20 adds20 to E98',
        'namespace_warning': 'Result word bit0020 is a miss; bit2000 is the separate nullification flag',
        'ui_ability_name': None,
        'natural_activation_observed': False,
        'total_battle_en_cost': None,
        'surcharge_caller_order': None,
        'new_game_execution': False, 'new_cpu_execution': False,
        'native_adapter_ready': False, 'design_adoption': False,
    }
    if not result['source']['unchanged']:
        raise ValueError('Original changed during inspection')
    return result
