# SPDX-License-Identifier: MIT
"""Bounded read-only PS1 battle input extractor and partial SFC adapter.

Standard library only. Exact EXE/ROM and one existing natural-battle RAM revision
are required. It never executes a game, writes a source, defaults terrain to 100,
or equates cross-version IDs. CLI output is a new JSON file, never a ROM patch.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import struct

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
ROM_SHA = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
RAM_SHA = '80b650dc73976f26c4b113fcafabd72c03f2ed916a2227f4718c4bddbd512878'
EVENTS_SHA = '0aaf942b28e99b2cf68021893b95d73b32769edd59a6404522f558fe98a98d96'
ROOTS = {'robot': 0x80021458, 'pilot': 0x80027E6C, 'weapon': 0x8002BD58}
NAME_ROOTS = {'robot': 0x80120760, 'pilot': 0x8011F084, 'weapon': 0x8001C224}
# Only glyphs inspected in the selected original-font previews. No full codec.
READINGS = {0: ' ', 0x11: 'ー', 0x18: 'C', 0x19: 'D', 0x1C: 'G', 0x22: 'M',
            0x96: 'ェ', 0x9B: 'ガ', 0xA2: 'コ', 0xA4: 'サ', 0xA6: 'シ',
            0xA8: 'ス', 0xB2: 'ッ', 0xB3: 'ツ', 0xB7: 'ト', 0xB8: 'ド',
            0xBE: 'ハ', 0xBF: 'バ', 0xC2: 'ビ', 0xC6: 'プ', 0xC8: 'ベ',
            0xCF: 'ム', 0xD3: 'ヤ', 0xD8: 'ラ', 0xDA: 'ル', 0xDB: 'レ',
            0xDF: 'ン', 0xE3: '＝', 0x149: '士', 0x14E: '兵',
            0x17B: '防', 0x17C: '御', 0x21: 'L', 0x31: '1'}
# Proof anchors, not instruction/payload copies.
CODE_SPANS = {
    'damage_builder_core': (0x8007B598, 0x8007BC0C),
    'joint_terrain': (0x8007BC0C, 0x8007BE38),
    'robot_builder': (0x800B627C, 0x800B6EE8),
    'pilot_builder': (0x800B3E90, 0x800B46C0),
    'weapon_list_and_builder': (0x800B81A4, 0x800B8888),
    'normal_result_call': (0x8009510C, 0x80095288),
    'selected_name_consumer': (0x800992B8, 0x8009937C),
    'selected_font_prefix': (0x800717A8, 0x800717E8),
    'skill_name_consumer': (0x8009A3F8, 0x8009A44C),
    'shield_half_helper': (0x80098140, 0x80098224),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(value, bits, name='value'):
    require(type(value) is int and 0 <= value < (1 << bits), f'{name} must be uint{bits}')
    return value


class Memory:
    def __init__(self, data):
        require(len(data) == 0x200000, 'RAM must contain exactly 2 MiB')
        self.data = data

    def read(self, address, length):
        require(type(address) is int and 0x80000000 <= address < 0x80200000,
                'Only checked KSEG0 RAM addresses are accepted; no wrapping')
        offset = address - 0x80000000
        require(type(length) is int and length >= 0 and offset + length <= len(self.data),
                'Read outside RAM')
        return self.data[offset:offset + length]

    def u8(self, address):
        return self.read(address, 1)[0]

    def u16(self, address):
        return int.from_bytes(self.read(address, 2), 'little')

    def u32(self, address):
        return int.from_bytes(self.read(address, 4), 'little')


class Exe:
    def __init__(self, data, ram=None):
        require(sha(data) == EXE_SHA, 'Unsupported EXE hash')
        require(data[:8] == b'PS-X EXE', 'Invalid PS-X EXE')
        self.base, self.length = struct.unpack_from('<II', data, 0x18)
        require((self.base, self.length) == (0x80010000, 1228800), 'Unsupported EXE layout')
        self.data, self.ram = data, ram

    def read(self, address, length):
        offset = address - self.base + 0x800
        require(type(length) is int and length >= 0 and offset >= 0x800 and
                offset + length <= min(len(self.data), 0x800 + self.length), 'Read outside EXE')
        result = self.data[offset:offset + length]
        if self.ram is not None:
            require(result == self.ram.read(address, length),
                    f'Live RAM source differs from EXE at {address:08X}')
        return result

    def u8(self, address):
        return self.read(address, 1)[0]

    def u16(self, address):
        return int.from_bytes(self.read(address, 2), 'little')

    def u32(self, address):
        return int.from_bytes(self.read(address, 4), 'little')

    def rel(self, base, index):
        uint(index, 16, 'relative-table index')
        entry = base + index * 4
        address = (entry + self.u32(entry)) & 0xFFFFFFFF
        self.read(address, 1)
        return address

    def record(self, kind, index):
        base = self.u32(ROOTS[kind])
        count = self.u32(base) // 4
        require(0 <= index < count, 'Stat ID outside inferred table bound')
        return self.rel(base, index)


def rom_offset(address):
    bank, low = (address >> 16) & 255, address & 65535
    require(bank not in (0x7E, 0x7F) and low >= 0x8000, 'Not a LoROM ROM address')
    return ((bank & 0x7F) << 15) | (low & 0x7FFF)


def u16(data, offset):
    require(0 <= offset <= len(data) - 2, 'Read outside ROM')
    return int.from_bytes(data[offset:offset + 2], 'little')


def name_codes(raw, version):
    codes, i = [], 0
    while i < len(raw):
        c = raw[i]
        i += 1
        if c == 255:
            return codes
        if version == 'ps1' and 0xEB <= c <= 0xF5:
            require(i < len(raw), 'Truncated PS1 glyph')
            c, i = (c - 0xEB) * 256 + raw[i], i + 1
        elif version == 'sfc' and 0xF0 <= c <= 0xF2:
            require(i < len(raw), 'Truncated SFC glyph')
            c, i = (c - 0xEF) * 256 + raw[i], i + 1
        else:
            require(c < (0xEB if version == 'ps1' else 0xF0), 'Unsupported text control')
        codes.append(c)
    raise ValueError('No short-name terminator')


def selected_name(raw, version):
    codes = name_codes(raw, version)
    require(all(c in READINGS for c in codes), 'Unverified selected glyph')
    return ''.join(READINGS[c] for c in codes), codes


def ps1_name(exe, kind, index):
    p = exe.rel(exe.u32(NAME_ROOTS[kind]), index)
    raw = exe.read(p, 32)
    end = raw.find(b'\xff')
    require(end >= 0, 'Name exceeds short-name bound')
    raw = raw[:end + 1]
    text, codes = selected_name(raw, 'ps1')
    return {'text': text, 'address': hex(p), 'sha256': sha(raw), 'glyph_codes': codes}


def sfc_name_raw(rom, category, index):
    require(category in (0x10, 0x11, 0x12, 0x13, 0x14), 'Unsupported name category')
    pointer = int.from_bytes(rom[0x5277 + 3 * category:0x527A + 3 * category], 'little')
    base = rom_offset(pointer)
    first = rom_offset((pointer & 0xFF0000) | u16(rom, base))
    count = (first - base) // 2
    require(0 <= index < count <= 256, 'Name index outside inferred dictionary bound')
    p = rom_offset((pointer & 0xFF0000) | u16(rom, base + 2 * index))
    end = rom.find(b'\xff', p, p + 32)
    require(end >= 0, 'Name exceeds short-name bound')
    return rom[p:end + 1], p, count


def find_sfc_names(rom, category, expected):
    _, _, count = sfc_name_raw(rom, category, 0)
    found = []
    for i in range(count):
        try:
            raw, p, _ = sfc_name_raw(rom, category, i)
            text, _ = selected_name(raw, 'sfc')
        except ValueError:
            continue  # outside selected glyph set is not a match, not decoded text
        if text == expected:
            found.append({'id': i + (256 if category == 0x14 else 0),
                          'text': text, 'rom_offset': hex(p), 'sha256': sha(raw)})
    return found


def upgrade_stages(word2, word4, word6):
    for w in (word2, word4, word6):
        uint(w, 16)
    return {'hp': (word2 >> 13) | ((word4 & 1) << 3),
            'en': (word4 >> 1) & 15, 'armor': (word4 >> 5) & 15,
            'limit': (word4 >> 9) & 15, 'dex': (word4 >> 13) | ((word6 & 1) << 3)}


def weapon_stage(packed_byte, slot):
    uint(packed_byte, 8)
    require(type(slot) is int and 0 <= slot < 18, 'Weapon slot outside bounded list')
    return (packed_byte >> (0 if slot & 1 else 4)) & 15


def native_slot(move_state, mode, tile_class):
    uint(move_state, 2, 'move_state')
    uint(mode, 4, 'mode')
    uint(tile_class, 8, 'tile_class')
    if move_state in (2, 3):
        return None
    if mode in (7, 8, 9):
        return 3
    if move_state == 0:
        return 2
    return 1 if tile_class & 0x40 else 0


def native_joint(robot_rank, pilot_rank):
    uint(robot_rank, 3)
    uint(pilot_rank, 3)
    average = (robot_rank + pilot_rank) // 2 if robot_rank and pilot_rank else 0
    return {1: 60, 2: 80, 3: 100, 4: 120}.get(average, 0)


def sfc_joint(robot_rank, pilot_rank):
    return 30 + 5 * (uint(robot_rank, 3) + uint(pilot_rank, 3))


def native_damage(inputs):
    required = ('weapon_power', 'weapon_percent', 'pilot_attack', 'attack_morale',
                'attack_percent', 'armor', 'defense_morale', 'defense_percent', 'tile_percent')
    require(all(type(inputs[k]) is int and inputs[k] >= 0 for k in required),
            'Nonnegative integer native inputs required')
    attack, attack_steps = inputs['weapon_power'], []
    for key in ('weapon_percent', 'pilot_attack', 'attack_morale', 'attack_percent'):
        attack = attack * inputs[key] // 100
        attack_steps.append(attack)
    defense = inputs['armor'] * inputs['defense_morale'] // 100
    defense_steps = [defense]
    defense = defense * inputs['defense_percent'] // 100
    defense_steps.append(defense)
    # For the supported positive result, signed-trunc vs floor is immaterial.
    difference = attack - defense
    scaled = (abs(difference) * inputs['tile_percent'] // 100) * (-1 if difference < 0 else 1)
    core = max(0, scaled)
    return {'attack_steps': attack_steps, 'defense_steps': defense_steps,
            'core_before_native_clamp': core, 'ordinary_return': min(65000, max(10, core))}


def sfc_pre_tile_damage(inputs):
    for key, maximum in {'attack_byte': 255, 'weapon_power': 2550, 'weapon_percent': 100,
                         'attack_percent': 100, 'attack_morale': 200, 'defense_value': 3060,
                         'defense_percent': 100, 'defense_morale': 200}.items():
        require(type(inputs.get(key)) is int and 0 <= inputs[key] <= maximum,
                f'Missing or unsupported SFC input {key}; no default coefficient is allowed')
    weapon = inputs['weapon_power'] * inputs['weapon_percent'] // 100
    attack = (10 * inputs['attack_byte'] + weapon) * inputs['attack_percent'] * inputs['attack_morale']
    defense = inputs['defense_value'] * inputs['defense_percent'] * inputs['defense_morale']
    return max(0, attack - defense) // 10000


def sfc_damage(inputs):
    require(type(inputs.get('tile_percent')) is int and 0 <= inputs['tile_percent'] <= 100,
            'Missing or unsupported SFC tile_percent; no default coefficient is allowed')
    return sfc_pre_tile_damage(inputs) * inputs['tile_percent'] // 100


def sfc_hit_core(inputs):
    limits = {'weapon_accuracy': 255, 'attacker_accuracy': 510, 'defender_evasion': 765,
              'size_percent': 140, 'tile_hit_percent': 100}
    for key, maximum in limits.items():
        require(type(inputs.get(key)) is int and 0 <= inputs[key] <= maximum,
                f'Missing or unsupported SFC hit input {key}')
    hit = max(0, inputs['weapon_accuracy'] + inputs['attacker_accuracy'] - inputs['defender_evasion'])
    hit = hit * inputs['size_percent'] // 100
    return min(255, hit * inputs['tile_hit_percent'] // 100)


def ps1_pilot(exe, pilot_id, level):
    require(1 <= level <= 99, 'Level outside bounded source model')
    p = exe.record('pilot', pilot_id)
    offsets = (0xB, 0xC, 0xD, 0x13, 0xF, 0x15, 0x11)
    base = [exe.u8(p + o) if i < 2 else exe.u16(p + o) for i, o in enumerate(offsets)]
    modes = [(exe.u8(p + 5 + (i >> 1)) >> (((i + 1) & 1) * 4)) & 15 for i in range(7)]
    values, gains = [], []
    for i, (b, mode) in enumerate(zip(base, modes)):
        arr = exe.rel(exe.rel(exe.u32(0x80032A80), i), mode)
        gain = sum(exe.read(arr, level - 1))
        gains.append(gain)
        values.append(min(255 if i < 2 else 999, b + gain))
    active = []
    for i in range(32):
        skill, threshold = exe.u8(p + 23 + 2 * i), exe.u8(p + 24 + 2 * i)
        if skill == 0:
            break
        require(threshold < 100, 'Scenario-flag skill condition outside bounded actor model')
        if skill >= 32 and level >= threshold:
            active.append(skill)
    else:
        raise ValueError('Pilot skill list did not terminate')
    return {'record_address': hex(p), 'level': level, 'growth_terms': level - 1,
            'base_plus_growth': values, 'base_plus_growth_only': True,
            'active_special_ids': active,
            'terrain_ranks': [(exe.u8(p + 10) >> 4) & 7, exe.u8(p + 10) & 7,
                              (exe.u8(p + 9) >> 4) & 7, exe.u8(p + 9) & 7]}


def ps1_selected_weapon(exe, robot_record, slot):
    matches = []
    for i in range(32):
        a = robot_record + 0x30 + 4 * i
        word = exe.u16(a)
        if word == 0:
            break
        if word >> 11 == slot:
            require(exe.u8(a + 2) & 0xC0 == 0, 'Conditional selected weapon is unsupported')
            matches.append((word & 0x7FF, a))
    else:
        raise ValueError('Robot weapon list did not terminate')
    require(len(matches) == 1, 'Selected weapon slot is absent or ambiguous')
    wid, list_address = matches[0]
    p = exe.record('weapon', wid)
    return wid, list_address, p


def extract_actor(exe, ram, map_slot, selected_slot):
    require(0 <= map_slot < 128, 'Map slot outside byte/flag split')
    u = ram.u32(0x8013BD28) + 16 * map_slot
    robot_slot = ram.u8(u + 2)
    r = ram.u32(0x8013BD34) + 30 * robot_slot
    robot_id = ram.u16(r)
    rr = exe.record('robot', robot_id)
    pilot_slot = ram.u8(r + 16)
    p = ram.u32(0x8013BD38) + 12 * pilot_slot
    pilot_id, level, morale = ram.u16(p), ram.u8(p + 2), ram.u8(p + 9)
    stages = upgrade_stages(ram.u16(r + 2), ram.u16(r + 4), ram.u16(r + 6))
    require(not any(stages.values()), 'This actor model supports zero machine upgrades only')
    variant = (ram.u16(r + 2) >> 9) & 15
    parts = [ram.u8(r + 18 + i) for i in range(4)]
    require(variant == 0 and parts == [0, 0, 0, 0], 'Robot rank/stat override outside bounded model')
    # Item0's checked branch returns zero stat additions.
    require(exe.u32(0x80052B6C) == 0x800B701C, 'Part0 behavior changed')
    status = ram.u32(u + 8)
    require(status >> 16 == 0, 'Active upper status bits outside neutral native damage model')
    pilot = ps1_pilot(exe, pilot_id, level)
    # For these actors, active special60 has no direct base-stat bonus.
    for sid in pilot['active_special_ids']:
        require(sid == 60 and exe.u32(0x80052A80 + 4 * (sid - 33)) == 0x800B4604,
                'Unmodeled pilot stat bonus')
    wid, wa, wp = ps1_selected_weapon(exe, rr, selected_slot)
    wstage = weapon_stage(ram.u8(r + 7 + selected_slot // 2), selected_slot)
    require(wstage <= 10, 'Weapon upgrades exceed checked 10-entry table')
    upgrade_type = exe.u8(wp + 8) & 15
    table = exe.u32(0x80033D78) + 20 * upgrade_type
    gain = sum(exe.u16(table + 2 * i) for i in range(wstage))
    power = exe.u16(wp + 5) + gain
    power = min(65000, power) if gain else power
    require(exe.u8(wp + 16) == 0, 'Weapon skill-qualified bonus outside bounded model')
    move = (ram.u32(u) >> 27) & 3
    mode = ram.u8(0x80150391) & 15
    x, y = ram.u8(u), ram.u8(u + 1)
    require(x < 64 and y < 64, 'Map coordinate outside bounded 64-stride domain')
    ta = ram.u32(0x80150CF0) + 64 * y + x
    tile = ram.u8(ta)
    class_table = exe.rel(exe.u32(0x80050E00), 3)
    tile_class = exe.u8(class_table + tile)
    pair_address = exe.u32(0x80050E08) + 2 * tile
    native_ranks = [(exe.u8(rr + 27) >> 4) & 7, exe.u8(rr + 27) & 7,
                    (exe.u8(rr + 26) >> 4) & 7, exe.u8(rr + 26) & 7]
    wterrain = exe.u8(wp + 11)
    weapon_ranks = [(wterrain >> shift) & 3 for shift in (6, 4, 2, 0)]
    return {
        'map_slot': map_slot, 'unit_work_address': hex(u), 'robot_slot': robot_slot,
        'robot_work_address': hex(r), 'robot_id': robot_id, 'robot_record_address': hex(rr),
        'pilot_slot': pilot_slot, 'pilot_work_address': hex(p), 'pilot_id': pilot_id,
        'level': level, 'morale': morale, 'hp_current': ram.u16(r + 22),
        'en_current': ram.u16(r + 24), 'machine_upgrade_stages': stages,
        'robot_variant_code': variant, 'parts_ids': parts, 'status_word': hex(status),
        'upper_status_bits': status >> 16, 'pilot': pilot,
        'robot': {'hp_max': exe.u16(rr + 36), 'en_max': exe.u16(rr + 34),
                  'armor': exe.u16(rr + 28), 'limit': exe.u16(rr + 32),
                  'dex': exe.u16(rr + 30), 'terrain_ranks': native_ranks,
                  'shield_eligible': bool(exe.u8(rr + 9) & 0x10),
                  'trait_pairs': [[exe.u8(rr + 0x26 + 2*i), exe.u8(rr + 0x27 + 2*i)] for i in range(4)]},
        'weapon': {'slot': selected_slot, 'id': wid, 'list_address': hex(wa),
                   'record_address': hex(wp), 'stage': wstage, 'upgrade_type': upgrade_type,
                   'base_power': exe.u16(wp + 5), 'upgrade_gain': gain, 'effective_power': power,
                   'pilot_attack_selector': (exe.u8(wp + 1) >> 4) & 1,
                   'environment_source_class': exe.u8(wp) >> 6, 'terrain_ranks': weapon_ranks,
                   'special_qualification': exe.u8(wp + 16)},
        'terrain': {'global_mode': mode, 'movement_state': move, 'x': x, 'y': y,
                    'tile': tile, 'tile_address': hex(ta), 'tile_class': tile_class,
                    'selected_native_slot': native_slot(move, mode, tile_class),
                    'native_tile_pair_address': hex(pair_address),
                    'native_tile_damage': exe.u8(pair_address), 'native_tile_hit': exe.u8(pair_address + 1)},
        'names': {k: ps1_name(exe, k, ident) for k, ident in
                  [('robot', robot_id), ('pilot', pilot_id), ('weapon', wid)]},
    }


def native_exchange(attacker, defender):
    # Weapon category1 uses target environment for attacker adaptation.
    env = defender if attacker['weapon']['environment_source_class'] == 1 else attacker
    a_slot = env['terrain']['selected_native_slot']
    d_slot = defender['terrain']['selected_native_slot']
    a_factor = 0 if a_slot is None else native_joint(attacker['robot']['terrain_ranks'][a_slot],
                                                     attacker['pilot']['terrain_ranks'][a_slot])
    d_factor = 0 if d_slot is None else native_joint(defender['robot']['terrain_ranks'][d_slot],
                                                     defender['pilot']['terrain_ranks'][d_slot])
    w_factor = 0 if d_slot is None else [0, 40, 70, 100][attacker['weapon']['terrain_ranks'][d_slot]]
    dterr = defender['terrain']
    tile = dterr['native_tile_damage'] if dterr['movement_state'] != 0 else 100
    inputs = {'weapon_power': attacker['weapon']['effective_power'], 'weapon_percent': w_factor,
              'pilot_attack': attacker['pilot']['base_plus_growth'][attacker['weapon']['pilot_attack_selector']],
              'attack_morale': attacker['morale'], 'attack_percent': a_factor,
              'armor': defender['robot']['armor'], 'defense_morale': defender['morale'],
              'defense_percent': d_factor, 'tile_percent': tile}
    return {'attacker_map_slot': attacker['map_slot'], 'defender_map_slot': defender['map_slot'],
            'attacker_environment_map_slot': env['map_slot'], 'attacker_slot': a_slot,
            'defender_and_weapon_slot': d_slot, 'inputs': inputs, 'model': native_damage(inputs)}


def sfc_record(rom, kind, ident):
    if kind == 'robot':
        require(1 <= ident <= 0xCF, 'SFC robot outside checked table')
    elif kind == 'pilot':
        require(0 <= ident < 192, 'SFC pilot outside checked name table')
    else:
        require(0 <= ident < 368, 'SFC weapon outside checked name categories')
    table = {'pilot': 0x20000, 'robot': 0x20FC2, 'weapon': 0x22F21}[kind]
    return rom_offset(0x040000 | u16(rom, table + 2 * ident))


def sfc_weapon_ids(rom, robot_id):
    p = sfc_record(rom, 'robot', robot_id) + 0x16
    out = []
    for i in range(24):
        word = u16(rom, p + 2 * i)
        if word == 0:
            return out
        require(word & 0x8000 == 0, 'Conditional SFC weapon list outside bounded model')
        out.append(word & 0x3FF)
    raise ValueError('SFC weapon list did not terminate')


def sfc_actor_partial(rom, actor, terrain_contract):
    names = actor['names']
    # This explicit full-name separator conversion is a selected identity check,
    # not a global alias normalizer or automatic same-name equivalence policy.
    expected_pilot = 'ハヤト コバヤシ' if names['pilot']['text'] == 'ハヤト＝コバヤシ' else names['pilot']['text']
    robots = find_sfc_names(rom, 0x12, names['robot']['text'])
    pilots = find_sfc_names(rom, 0x10, expected_pilot)
    weapons = find_sfc_names(rom, 0x13, names['weapon']['text']) + find_sfc_names(rom, 0x14, names['weapon']['text'])
    require(len(robots) == 1 and pilots, 'Unresolved SFC actor identity')
    robot_id = robots[0]['id']
    mounted = sfc_weapon_ids(rom, robot_id)
    selected = [w for w in weapons if w['id'] in mounted]
    require(len(selected) == 1, 'SFC mounted-weapon name remains ambiguous')
    records = sorted({sfc_record(rom, 'pilot', c['id']) for c in pilots})
    require(len(records) == 1, 'Same-name SFC pilot candidates have different ability records')
    p, r, w = records[0], sfc_record(rom, 'robot', robot_id), sfc_record(rom, 'weapon', selected[0]['id'])
    desc = u16(rom, p + 0xB)
    stats = {}
    for key, offset, group, shift in [('piloting', 0xD, 0, 12), ('accuracy', 0xE, 1, 9),
                                      ('attack', 0xF, 2, 6), ('reaction', 0x10, 3, 3), ('sp', 0x11, 4, 0)]:
        pattern = (desc >> shift) & 7
        arr = rom_offset(0x040000 | u16(rom, 0x22AB7 + 2 * (group * 8 + pattern)))
        gain = sum((rom[arr + i // 2] >> (4 if i % 2 == 0 else 0)) & 15 for i in range(actor['level']))
        stats[key] = min(255, rom[p + offset] + gain)
    limit, intuition, armor = rom[r + 0x12], rom[p + 0xA], rom[r + 0x11] * 10
    stats.update({'intuition': intuition, 'hp_max': u16(rom, r + 0x14), 'en_max': rom[r + 0x13],
                  'limit': limit, 'armor_raw': rom[r + 0x11], 'weapon_base_power': rom[w + 5] * 10,
                  'weapon_accuracy_unsigned': rom[w + 6],
                  'size_bits_from_record_plus4': u16(rom, r + 4) & 0x30,
                  'size_percent': u16(rom, 0x1C5E + ((u16(rom, r + 4) & 0x30) >> 3))})
    require(actor['terrain']['global_mode'] == 9 and actor['terrain']['movement_state'] == 1 and actor['terrain']['tile'] == 24,
            'Space semantic conversion is bounded to the observed environment')
    target_slot = terrain_contract['sfc_slot']  # Original UI label/producers, source-verified.
    pilot_rank = (u16(rom, p + 7) >> (3 * target_slot)) & 7
    robot_rank = (u16(rom, r + 8) >> (3 * target_slot)) & 7
    weapon_rank = (u16(rom, w + 10) >> (3 * target_slot)) & 7
    return {'source_ps1_map_slot': actor['map_slot'], 'robot_candidates': robots,
            'pilot_candidates': pilots, 'pilot_unique_record_count': len(records),
            'pilot_record_alias_warning': len(pilots) > 1,
            'weapon_same_name_candidate_ids': [x['id'] for x in weapons],
            'mounted_weapon_ids': mounted, 'weapon_mounted_candidate_ids': [x['id'] for x in selected],
            'records': {'pilot': hex(p), 'robot': hex(r), 'weapon': hex(w)},
            'level_evaluated': actor['level'], 'growth_terms': actor['level'],
            'level_policy': 'Diagnostic evaluation at observed PS1 live level; campaign initial-level policy is not selected.',
            'morale': actor['morale'], 'stats': stats,
            'derived': {'attack_byte': stats['attack'], 'attack_scaled': 10 * stats['attack'],
                        'defense_value': armor + min(stats['piloting'], limit) + min(stats['reaction'], limit),
                        'accuracy_value': min(stats['accuracy'], limit) + intuition,
                        'evasion_value': min(stats['piloting'], limit) + min(stats['reaction'], limit) + intuition},
            'terrain_rank_vectors': {
                'pilot': [(u16(rom, p + 7) >> (3 * i)) & 7 for i in range(5)],
                'robot': [(u16(rom, r + 8) >> (3 * i)) & 7 for i in range(5)],
                'weapon': [(u16(rom, w + 10) >> (3 * i)) & 7 for i in range(5)]},
            'terrain_translation': {'ps1_slot': terrain_contract['ps1_slot'], 'ps1_ui_label': '宇', 'sfc_slot': target_slot,
                                    'sfc_ui_label': '宇宙',
                                    'tile_damage_percent': terrain_contract['tile_damage_percent'],
                                    'tile_hit_percent': terrain_contract['tile_hit_percent'],
                                    'sfc_exact_tile_class': terrain_contract['sfc_exact_tile_class'],
                                    'sfc_reference_terrain_scope': terrain_contract['sfc_scope'],
                                    'sfc_tile_class_candidates': terrain_contract['sfc_same_label_class_candidates'],
                                    'tile_coefficient_basis': terrain_contract['coefficient_basis'],
                                    'joint_percent': sfc_joint(robot_rank, pilot_rank),
                                    'weapon_percent': [0, 40, 50, 60, 70, 80, 90, 100][weapon_rank],
                                    'basis': 'Original status-template labels plus original field output order; see terrain-semantics evidence. No numeric rank equality was assumed.'},
            'weapon_stage_source': actor['weapon']['stage'],
            'weapon_upgrade_policy': 'exclude_on_both_sides',
            'weapon_upgrade_contribution_to_sfc_power': 0,
            'weapon_power_for_sfc_core': stats['weapon_base_power'],
            'unresolved': ['shield_and_other_final_rule_mapping'],
            'prepared_numeric_core_complete': True, 'final_rules_complete': False}


def partial_exchange(attacker, defender):
    inputs = {'attack_byte': attacker['derived']['attack_byte'],
              'weapon_power': attacker['weapon_power_for_sfc_core'],
              'weapon_percent': attacker['terrain_translation']['weapon_percent'],
              'attack_percent': attacker['terrain_translation']['joint_percent'], 'attack_morale': attacker['morale'],
              'defense_value': defender['derived']['defense_value'],
              'defense_percent': defender['terrain_translation']['joint_percent'],
              'defense_morale': defender['morale'],
              'tile_percent': defender['terrain_translation']['tile_damage_percent']}
    before_tile = None if inputs['weapon_power'] is None else sfc_pre_tile_damage(inputs)
    hit_inputs = {'weapon_accuracy': attacker['stats']['weapon_accuracy_unsigned'],
                  'attacker_accuracy': attacker['derived']['accuracy_value'],
                  'defender_evasion': defender['derived']['evasion_value'],
                  'size_percent': defender['stats']['size_percent'],
                  'tile_hit_percent': defender['terrain_translation']['tile_hit_percent']}
    return {'attacker_map_slot': attacker['source_ps1_map_slot'],
            'defender_map_slot': defender['source_ps1_map_slot'], 'damage_core_inputs': inputs,
            'hit_inputs': hit_inputs, 'sfc_core_before_tile': before_tile,
            'pre_tile_scope': 'Product subtraction and /10000 endpoint only; not a final battle result.',
            'sfc_expected_damage_core': None if before_tile is None else sfc_damage(inputs),
            'sfc_expected_hit_core': sfc_hit_core(hit_inputs),
            'readiness': {'prepared_damage_core': before_tile is not None, 'prepared_hit_core': True,
                          'final_damage_and_flags': False, 'hit_miss_resolution': False,
                          'live_game_connection': False},
            'final_damage': None, 'final_hit_miss': None,
            'status': 'Source-derived core inputs with user-selected exclusion of weapon upgrades on both sides. Final rules/RNG and live connection are separate gates.'}


def extract(exe_path, ram_path, rom_path, events_path=None):
    paths = {'exe': Path(exe_path), 'ram': Path(ram_path), 'rom': Path(rom_path)}
    if events_path is not None:
        paths['events'] = Path(events_path)
    data = {k: p.read_bytes() for k, p in paths.items()}
    before = {k: sha(v) for k, v in data.items()}
    require(before['ram'] == RAM_SHA, 'Unsupported natural-battle RAM snapshot')
    require(before['rom'] == ROM_SHA, 'Unsupported SFC ROM')
    ram = Memory(data['ram'])
    exe = Exe(data['exe'], ram)
    sfc_spans = {key: {'file_start': hex(lo), 'file_end_exclusive': hex(hi), 'sha256': sha(data['rom'][lo:hi])}
                 for key, (lo, hi) in {'unit_record_lookup': (0x1683, 0x169B),
                                      'size_preparation': (0x1C45, 0x1C66),
                                      'target_core': (0x1D1E, 0x1E1B),
                                      'target_growth': (0x2669, 0x2739)}.items()}
    spans = {key: {'start': hex(lo), 'end_exclusive': hex(hi), 'sha256': sha(exe.read(lo, hi - lo)),
                   'snapshot_equals_exe': True} for key, (lo, hi) in CODE_SPANS.items()}
    slots = [ram.u8(0x8013BFFC + i) for i in range(2)]
    weapons = [ram.u8(0x8013C0AC + i) for i in range(2)]
    require(slots == [62, 7] and weapons == [1, 2], 'Not the checked attack/counter battle selection')
    actors = [extract_actor(exe, ram, s, w) for s, w in zip(slots, weapons)]
    native = [native_exchange(actors[0], actors[1]), native_exchange(actors[1], actors[0])]
    terrain_module_path = Path(__file__).parent / 'terrain-semantics/terrain_contract.py'
    spec = importlib.util.spec_from_file_location('live_terrain_contract', terrain_module_path)
    terrain_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(terrain_module)
    terrain_contract = terrain_module.validated_space_contract(exe_path, rom_path,
            global_mode_byte=ram.u8(0x80150391), movement_state=actors[0]['terrain']['movement_state'],
            tile_id=actors[0]['terrain']['tile'])
    sfc_actors = [sfc_actor_partial(data['rom'], a, terrain_contract) for a in actors]
    sfc_exchanges = [partial_exchange(sfc_actors[0], sfc_actors[1]), partial_exchange(sfc_actors[1], sfc_actors[0])]
    events = None
    if 'events' in data:
        require(before['events'] == EVENTS_SHA, 'Unsupported existing event capture')
        points = [json.loads(line) for line in data['events'].decode().splitlines()]
        points = [p for p in points if p.get('kind') == 'point' and p.get('label') == 'calculation_store']
        require(len(points) == 2, 'Expected one attack/counter exchange')
        events = []
        for p, calculation in zip(points, native):
            damage = p['gpr']['s2']
            flags = p['state']['result0' if len(events) == 0 else 'result1']['flags']
            require(damage == calculation['model']['ordinary_return'], 'Native model differs from observed final amount')
            require(flags & (4 | 8 | 0x400) == 0 and flags & 2, 'Unsupported critical/kill/absorb/miss result')
            events.append({'seq': p['seq'], 'pc': hex(p['pc']), 'result_address': hex(p['gpr']['s3']),
                           'damage': damage, 'flags': flags, 'critical': False,
                           'matches_native_model': True})
    skill_address = exe.rel(exe.u32(0x80020B84), 60 - 32)
    skill_raw = exe.read(skill_address, 32).split(b'\xff')[0] + b'\xff'
    skill_name, skill_codes = selected_name(skill_raw, 'ps1')
    font = exe.u32(0x80037FA0)
    skill_evidence = {'id': 60, 'name': skill_name, 'token': '0xfd1c',
                      'name_address': hex(skill_address), 'name_sha256': sha(skill_raw),
                      'ui_reader': '0x8009a420', 'ui_token_add': '0x8009a430',
                      'dictionary_root_pointer': '0x80020b84',
                      'glyph_evidence': [{'code': hex(c), 'reading': READINGS[c],
                                          'address': hex(font+32*c), 'sha256': sha(exe.read(font+32*c,32))} for c in skill_codes],
                      'half_helper': '0x80098140', 'robot_flag': 'effective+0x198 bit27',
                      'coefficient': exe.u8(0x8012270C + 60),
                      'outcome_scope': 'Shield-capable target with active skill; equal observed/native damage shows no net shield half in this exchange, not a permanently neutral effect.'}
    after = {k: sha(p.read_bytes()) for k, p in paths.items()}
    require(before == after, 'An immutable input changed during extraction')
    return {'schema_version': 1, 'case': 'natural_GM_Hayato_attack_counter_battle24',
            'scope': 'Read-only extraction plus static model replay from existing snapshots; no new CPU run or port connection.',
            'weapon_upgrade_policy': {'decision': 'exclude_on_both_sides',
                'source': 'Explicit user project decision, 2026-10-11; exact existing stages remain diagnostic source data.',
                'sfc_damage_power': 'SFC weapon record base power only; never add native PS1 weapon-stage gains.',
                'related_menu_cost_display_policy': 'Exclude weapon-upgrade-related calculation, menus, payments and related displays; do not rebalance rewards.',
                'machine_upgrades': 'Separate scope, unchanged by this weapon policy.',
                'menu_cost_display_implementation_performed': False,
                'source_save_fields_changed': False},
            'source_sha256_before': before, 'source_sha256_after': after, 'sources_unchanged': before == after,
            'source_spans': spans, 'sfc_source_spans': sfc_spans, 'battle_selection': {'map_slots': slots, 'weapon_slots': weapons},
            'ps1_live_actors': actors, 'native_static_reconstruction': native,
            'selected_special': skill_evidence, 'terrain_semantic_contract': terrain_contract,
            'existing_observation': events, 'sfc_partial_actors': sfc_actors,
            'sfc_partial_exchanges': sfc_exchanges, 'live_sfc_adapter_ready': False,
            'no_new_emulation': True, 'no_game_or_save_writes': True}


def write_new(path, data):
    # Exclusive create also refuses symlinks, existing source paths and hardlinks.
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', required=True)
    parser.add_argument('--ram', required=True)
    parser.add_argument('--rom', required=True)
    parser.add_argument('--events', help='Optional original battle24 events.jsonl for observed-value crosscheck')
    parser.add_argument('--output', required=True, help='A new JSON path; existing paths are refused')
    args = parser.parse_args()
    evidence = extract(args.exe, args.ram, args.rom, args.events)
    write_new(args.output, evidence)
    print(json.dumps({'source_check_passed': True, 'native_damage': [x['model']['ordinary_return'] for x in evidence['native_static_reconstruction']],
                      'live_sfc_adapter_ready': False, 'output_created': True}))


if __name__ == '__main__':
    main()
