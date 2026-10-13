# SPDX-License-Identifier: MIT
"""One named SFC positive-EN record: bounded static proof and host-only model.

Original-behavior regression fixture, not adopted game design, CPU emulator,
natural-battle observation, or finished resource adapter.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json

HERE = Path(__file__).resolve().parent
ROM_SHA256 = '1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34'
ROM_SIZE = 1572864
WEAPON_ID, ROBOT_ID, SLOT, MOUNT, BASE_EN = 323, 28, 0, 0x2143, 5
NAME = 'ハンドビーム'
CHAIN = 'analysis/sfc-ps1-rules/integration/sfc-resource-chain/'
NAMES = 'analysis/sfc-ps1-rules/integration/combat-boundary/live-adapter/'
SPAN_NAMES = ('selection', 'weapon_prepare_prefix', 'normal_counter_prepare',
              'normal_counter_commit', 'additional_flag_cost')
# Sparse semantic gates supplement saved anchors. No original instruction bytes.
EXTRA_ANCHORS = {
    0x17B4: 'AND #$03FF', 0x17B9: 'LDA $04AF21,X',
    0x1804: 'BCS $009833', 0x183A: 'AND #$00FF', 0x183D: 'BEQ $00984B',
    0x1844: 'AND #$00FF', 0x1847: 'CMP $00', 0x1852: 'BEQ $009860',
    0x1C66: 'AND #$03FF', 0x1C6B: 'LDA $04AF21,X', 0x1C81: 'LDA [$00],Y',
    0x1514E: 'LDA $0EDC', 0x15151: 'AND #$00FF',
    0x1519A: 'LDA $0EDC', 0x1519D: 'AND #$00FF',
    0x151F4: 'SEC', 0x15207: 'SEP #$30', 0x15249: 'SEC', 0x1524D: 'BCS $02D251',
    0x15548: 'CLC', 0x15555: 'AND #$8F', 0x15557: 'BEQ $02D568',
    0x15572: 'CLC', 0x15577: 'LDA #$FF',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def uint(value, bits):
    require(type(value) is int and 0 <= value < (1 << bits), f'uint{bits} required')
    return value


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked_original(data):
    require(len(data) == ROM_SIZE and sha(data) == ROM_SHA256,
            'Exact supplied original SFC input required')
    return data


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def verify_pins(repo):
    rows = json.loads((HERE / 'source-pins.json').read_text())['sources']
    for row in rows:
        data = (Path(repo) / row['path']).read_bytes()
        require(sha(data) == row['sha256'], 'Saved source hash changed: ' + row['path'])
    return len(rows)


def local_eligibility(current_en, mount=MOUNT):
    """Known resource/record+9 slice, using this actual mounted entry only.

    Group8 bypasses ammo; record+9=0 bypasses its threshold. Natural current EN,
    runtime list membership, range, target and movement are not inferred.
    """
    uint(current_en, 8); uint(mount, 16)
    require(mount == MOUNT, 'Only verified robot28 slot0 mount is modeled')
    passed = current_en >= BASE_EN
    return {'ammo_group': 8, 'ammo_gate': 'bypassed_by_actual_mount',
            'record9_gate': 'bypassed_by_zero_threshold', 'base_en_gate_passed': passed,
            'resource_slice_passed': passed, 'full_weapon_usable': None}


def reset_pair(cost_bytes):
    """M16 STZ E98 clears E98/E99; represented E9A neighbor is unchanged."""
    return uint(cost_bytes, 24) & 0xFF0000


def prepare_selected(cost_bytes, side):
    """M16 TSB of masked EDC low byte into E98 or E99, including overlap.

    cost_bytes packs E98/E99/E9A little-endian. The zero high accumulator byte
    preserves the neighboring destination byte in each 16-bit operation.
    """
    uint(cost_bytes, 24)
    require(side in ('primary', 'counter'), 'Known side required')
    return cost_bytes | (BASE_EN << (0 if side == 'primary' else 8))


def debit_one(en_word, cost):
    """One isolated M8 commit invocation; unsupported reachability not implied."""
    uint(en_word, 16); uint(cost, 8)
    return (en_word & 0xFF00) | max(0, (en_word & 255) - cost)


def flag_surcharge(cost, flag_byte):
    """Known local +20/saturate helper only; flag meaning/order is unknown."""
    uint(cost, 8); uint(flag_byte, 8)
    return min(255, cost + 20) if flag_byte & 0x20 else cost


def flag_free_baseline(current_en, neighbor=0xA5):
    """Conditional host composition, not game caller-order/reachability proof.

    Assume cleared pair, no additional contributions, this primary weapon and
    exactly one commit. A failed resource gate never produces a trace debit.
    """
    uint(neighbor, 8)
    gate = local_eligibility(current_en)
    cost = (prepare_selected(reset_pair(0), 'primary') & 255) if gate['resource_slice_passed'] else None
    after = None if cost is None else debit_one((neighbor << 8) | current_en, cost)
    return {'current_en': current_en, 'local_resource_gate': gate,
            'prepared_cost': cost,
            'en_after_one_commit': None if after is None else after & 255,
            'adjacent_byte_after': None if after is None else after >> 8,
            'natural_observation': False}


def inspect(repo, rom_path):
    repo = Path(repo)
    pin_count = verify_pins(repo)
    chain = module('saved_resource_chain', repo / CHAIN / 'resource_chain.py')
    names = module('saved_selected_names', repo / NAMES / 'live_adapter.py')
    decoder = module('saved_65816', repo / 'analysis/sfc-ps1-rules/sfc/disasm65816.py')
    legacy_pin_count = chain.verify_pins()
    path = Path(rom_path)
    data = checked_original(path.read_bytes())
    saved = json.loads((repo / CHAIN / 'evidence.json').read_text())
    spans, decoded = {}, {}
    for key in SPAN_NAMES:
        a, z = chain.SPANS[key]
        digest = sha(data[a:z])
        require(digest == saved['spans'][key]['sha256'], 'Known code range hash differs')
        spans[key] = {'file_start': hex(a), 'file_end_exclusive': hex(z), 'sha256': digest,
                      'entry_m8': False, 'entry_x8': False}
        for line in decoder.decode(data, a, z, m8=False, x8=False):
            decoded[int(line[:6], 16)] = line[28:].strip()
    anchors = {a: text for a, text in chain.ANCHORS.items() if a in decoded}
    anchors.update(EXTRA_ANCHORS)
    for offset, expected in anchors.items():
        require(decoded.get(offset) == expected, f'Known instruction gate differs at {offset:06x}')
    # One direct name entry; never enumerate or export dictionaries.
    raw, name_at, _ = names.sfc_name_raw(data, 0x14, WEAPON_ID - 256)
    name, _ = names.selected_name(raw, 'sfc')
    require(name == NAME, 'Selected checked-glyph name differs')
    require(name_at == 0x37180 and sha(raw) == '67bed2903da4325c9156e7811ad8b24324952c58510aa94be94b0eedccc4dfc5',
            'Selected name pointer/hash differs')
    robot = names.sfc_record(data, 'robot', ROBOT_ID)
    weapon = names.sfc_record(data, 'weapon', WEAPON_ID)
    require((robot, weapon) == (0x21448, 0x24115), 'Selected record pointers differ')
    mount_at = robot + 0x16
    mount = names.u16(data, mount_at)
    require(mount == MOUNT and mount & 0x8000 == 0 and mount & 0x3FF == WEAPON_ID,
            'Selected unconditional first mount differs')
    require((mount >> 10) & 15 == 8, 'Actual mount no longer bypasses ammo')
    require((data[weapon + 7], data[weapon + 8], data[weapon + 9]) == (0, BASE_EN, 0),
            'Selected resource fields differ')
    require(sha(path.read_bytes()) == ROM_SHA256, 'Immutable original changed')
    return {
        'schema_version': 1,
        'scope': 'One mounted SFC positive-EN record; finite static slices and conditional host-only baseline',
        'source': {'sha256': ROM_SHA256, 'bytes': len(data), 'unchanged': True},
        'saved_source_pin_count': pin_count, 'legacy_source_pin_count': legacy_pin_count,
        'instruction_gate_count': len(anchors), 'code_spans': spans,
        'selected_weapon': {'weapon_id': WEAPON_ID, 'name': name, 'record_file': hex(weapon),
            'record_pointer_file': hex(0x22F21 + 2 * WEAPON_ID), 'name_file': hex(name_at),
            'name_sha256': sha(raw), 'base_ammo': 0, 'base_en_cost': BASE_EN, 'record9_threshold': 0},
        'selected_mount': {'robot_record_id': ROBOT_ID, 'robot_name': None, 'slot': SLOT,
            'robot_pointer_file': hex(0x20FC2 + 2 * ROBOT_ID), 'robot_record_file': hex(robot),
            'mount_file': hex(mount_at), 'weapon_id': mount & 0x3FF,
            'ammo_group': (mount >> 10) & 15, 'conditional_tail_bit15': False,
            'mount_sha256': sha(data[mount_at:mount_at + 2]), 'natural_runtime_selected': None},
        'chain': {'record_cost_offset': 8, 'selection_copy': 'record+8/+9 -> 7F7C80+slot*2',
            'en_gate': '1786+unit_index low byte >= record+8; only if cost is nonzero',
            'preparation': 'record+8/+9 -> 0EDC; mask low byte; M16 TSB at 0E98 or 0E99',
            'clean_pair': 'M16 STZ 0E98 clears both cost bytes',
            'commit': 'M8 SEC/SBC; carry failure sets 0; byte STA 1786+unit_index',
            'selected_prepared_word': 5, 'selected_clean_base_cost': 5,
            'total_battle_cost': None, 'surcharge_caller_order': None},
        'synthetic_baseline_cases': [flag_free_baseline(n) for n in (0, 4, 5, 6, 255)],
        'order_diagnostic': {'kind': 'Synthetic demonstration of unresolved ordering, not natural totals',
            'surcharge_then_tsb': prepare_selected(flag_surcharge(0, 0x20), 'primary') & 255,
            'tsb_then_surcharge': flag_surcharge(prepare_selected(0, 'primary') & 255, 0x20)},
        'model_preconditions': ['65816 native mode; known M/X widths', 'Binary arithmetic D=0',
            'Caller direct-page/data-bank context, side index, and selected mount are correct',
            'Baseline only: cleared cost pair, no other contributions, exactly one commit'],
        'not_established': ['Natural current EN or full weapon eligibility',
            'Game meaning and full caller order of bit20 +20 cost',
            'All contributions, all hit/miss/cancel/special paths, exactly-once runtime ownership',
            'Cross-version weapon correspondence or adopted product behavior'],
        'new_game_execution': False, 'new_cpu_execution': False, 'native_adapter_ready': False,
        'design_adoption': False,
    }


def write_new(path, evidence):
    target = Path(path)
    require(target.parent.resolve() == HERE, 'Output must be a new file in this module directory')
    with target.open('x', encoding='utf-8') as out:
        out.write(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    write_new(args.output, inspect(args.repo, args.rom))
