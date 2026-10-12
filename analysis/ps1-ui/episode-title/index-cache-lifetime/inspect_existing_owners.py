# SPDX-License-Identifier: MIT
"""Read existing self-authored owner contracts; do not rebuild or run the game."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import types

EXPECTED = {
    'hook': 'cbffde0b35be0a288b4783b749e767d30ad12cb26f03a84dd54279b6a7999245',
    'frame_builder': 'd2c69fd72e7253fd3748db495e7b8b481508a505c1613bc3d5ddf4f5a61183cf',
    'recipe': '42037e421e42f99cc07618cafab71dbea6297440516e4070a87ae758ce149a69',
    'exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def lui_addiu_address(upper, lower):
    need(upper >> 26 == 15 and lower >> 26 == 9, 'Expected LUI/ADDIU')
    target = (upper >> 16) & 31
    need(target != 0 and (lower >> 21) & 31 == target and (lower >> 16) & 31 == target,
         'Matching address register')
    immediate = lower & 65535
    signed = immediate if immediate < 32768 else immediate - 65536
    return (((upper & 65535) << 16) + signed) & 0xffffffff


def address_self_check():
    need(lui_addiu_address(0x3c028014, 0x2442be70) == 0x8013be70, 'Negative-offset BSS start')
    need(lui_addiu_address(0x3c028014, 0x24421234) == 0x80141234, 'Positive offset')
    need(lui_addiu_address(0x3c028014, 0x24428000) == 0x80138000, 'Negative boundary')
    need(lui_addiu_address(0x3c028014, 0x2442be70) != 0x8014be70, 'Reject unsigned-offset result')
    for upper, lower in [(0x3c028014, 0x3442be70), (0x3c028014, 0x2463be70)]:
        try: lui_addiu_address(upper, lower)
        except ValueError: pass
        else: raise ValueError('Bad opcode/register accepted')
    return 6


def inspect(paths):
    address_tests = address_self_check()
    blobs = {k: p.read_bytes() for k, p in paths.items()}
    need(all(sha(blobs[k]) == expected for k, expected in EXPECTED.items()), 'Source identities')
    # This pinned self-authored generator only emits bytes in host memory.
    module = types.ModuleType('verified_existing_hook_generator')
    exec(compile(blobs['hook'], '<verified-existing-hook-generator>', 'exec'), module.__dict__)
    code, rows, labels = module.generate()
    start, end = module.START, module.END
    need(len(code) == end - start == 416 and rows[-1]['pc'] == end - 4, 'Entire hook owner occupied')
    payload, exe = blobs['payload'], blobs['exe']
    need(payload[start - 0x80010000:end - 0x80010000] == code, 'Captured native hook identity')
    recipe = json.loads(blobs['recipe'])
    lo = int(recipe['pool_replacement']['start'], 16)
    hi = int(recipe['pool_replacement']['end_exclusive'], 16)
    need(sha(payload[lo - 0x80010000:hi - 0x80010000]) == recipe['pool_replacement']['candidate_sha256'],
         'Captured relocated UI pool')
    tail = int(recipe['decoded_contract']['map_end_exclusive'], 16)
    need(hi - tail == recipe['pool_replacement']['preserved_tail_bytes'] == 67, 'Preserved tail extent')
    need(payload[tail - 0x80010000:hi - 0x80010000] == exe[tail - 0x8000f800:hi - 0x8000f800],
         'Tail bytes remain original')
    need(b"need(read_at(out,0x800506ac,67)==read_at(old,0x800506ac,67),'Tail preserved')" in blobs['frame_builder'],
         'Builder requires preserved tail')
    gates = {0x80054274: 0x3c028014, 0x80054278: 0x2442be70, 0x80054280: 0x2463d970,
             0x800542c8: 0x2484d970, 0x80054304: 0x20840004,
             0x800d4dbc: 0x34e7e6ac, 0x800d4dc0: 0x24682038,
             0x800d4e0c: 0x24e70010, 0x800d4e44: 0x24e70010}
    for address, word in gates.items():
        need(struct.unpack_from('<I', exe, address - 0x8000f800)[0] == word,
             'Heap-head/fixed-writer source gate')
    fixed_start, fixed_end = 0x800d4d9c, 0x800d4e48
    need(exe[fixed_start - 0x8000f800:fixed_end - 0x8000f800] ==
         payload[fixed_start - 0x80010000:fixed_end - 0x80010000], 'Native fixed writer unchanged')
    bss_start = lui_addiu_address(*struct.unpack_from('<II', exe, 0x80054274 - 0x8000f800))
    need(bss_start == 0x8013be70, 'Signed BSS-start calculation')
    load_base, load_size = struct.unpack_from('<II', exe, 0x18)
    need(load_base + load_size == 0x8013c000, 'Loaded image end')
    need(all(p.read_bytes() == blobs[k] for k, p in paths.items()), 'Sources changed')
    return {
        'schema': 'srw3-index-cache-existing-owners-v1',
        'input_sha256': {k: sha(b) for k, b in blobs.items()},
        'opening_hook': {'start': start, 'end_exclusive': end, 'owner_bytes': 416,
                         'generated_instruction_bytes': len(code), 'reserved_persistent_data_bytes': 0,
                         'stack_frame_bytes': 32, 'stack_state_survives_return': False,
                         'captured_code_matches_generator': True},
        'relocated_ui_tail': {'start': tail, 'end_exclusive': hi, 'bytes': hi - tail,
                             'current_contract_requires_original_bytes': True,
                             'captured_original_tail_preserved': True,
                             'cache_reservation_already_authorized_by_contract': False,
                             'enough_arithmetic_capacity_for_24_bytes_plus_up_to_43_bytes': True,
                             'all_aliases_and_writers_excluded': False},
        'new_heap_head_reservation_option': {
            'existing_bss_clear_start': bss_start, 'existing_bss_clear_end_exclusive': 0x8015d970,
            'existing_heap_start': 0x8015d974, 'existing_heap_size_argument': 0x9a690,
            'proposed_contract': 'For an aligned N, initialize a new owned arena; pass old_base+N and old_size-N to heap initialization; preserve their sum.',
            'proposal_not_implemented': True,
            'original_loaded_image_end_exclusive': load_base + load_size,
            'head_arena_loaded_by_original_exe': False,
            'head_arena_cleared_by_original_bss_loop': False,
            'nearby_known_fixed_copy_destination': 0x8015e6ac,
            'nearby_known_fixed_copy_bytes': 0x2000,
            'distance_from_heap_head_to_that_destination': 0x8015e6ac - 0x8015d974,
            'nearest_possible_writer_boundary_proved': False,
            'all_indirect_writers_or_scene_lifetimes_excluded': False,
            'helper_code_loading_requires_separate_design': True},
        'verdict': 'No existing explicit persistent cache reservation. UI tail is a bounded capacity candidate requiring a new owner contract and alias/writer verification.',
        'validation': {'signed_address_self_checks': address_tests, 'inputs_unchanged': True, 'game_runs': 0, 'game_ram_writes': 0,
                       'game_binary_outputs': 0}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['hook', 'frame_builder', 'recipe', 'exe', 'payload', 'output']:
        parser.add_argument('--' + name.replace('_', '-'), dest=name, type=Path, required=True)
    args = parser.parse_args()
    paths = {k: getattr(args, k).resolve() for k in ['hook', 'frame_builder', 'recipe', 'exe', 'payload']}
    out = args.output.resolve()
    root = Path(__file__).resolve().parent.parent
    need(out.is_relative_to(root / 'public') or out.is_relative_to(root / 'private'), 'Owned output only')
    need(not os.path.lexists(args.output) and out not in paths.values(), 'Fresh output only')
    result = inspect(paths)
    with out.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('PASS: existing owner contracts remain unchanged; no cache reservation established')


if __name__ == '__main__':
    main()
