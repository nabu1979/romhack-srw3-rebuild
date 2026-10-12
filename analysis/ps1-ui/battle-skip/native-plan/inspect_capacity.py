# SPDX-License-Identifier: MIT
"""Read-only bounded native skip capacity audit; no game/media output."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIGINAL = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
CANDIDATE = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
HEAP, END, FIXED_COPY = 0x8015E304, 0x801F8004, 0x8015E6AC


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def owned_growth(n):
    need(n > 0 and n % 16 == 0, 'Positive 16-byte relative growth')
    need(n < END - HEAP, 'Heap remains nonempty')
    return HEAP + n, END - HEAP - n


def overlaps(lo, hi, x, y):
    return lo < y and x < hi


def inspect(root=ROOT):
    root = Path(root).resolve()
    rels = [
        'private/inputs/ps1-extracted/boot.exe',
        'episode-title/native-title-cache-integration/private/build-01/boot.exe',
        'episode-title/native-title-cache-integration/private/build-01/build.json',
        'episode-title/native-title-cache-integration/public/build_integration.py',
        'episode-title/native-title-cache-integration/public/native_fades.py',
        'episode-title/index-cache-native/public/native_cache.py',
        'episode-title/index-cache-native/public/build_native_cache.py',
        'episode-title/index-cache-native-plan/public/inspect_native_plan.py',
        'episode-title/index-cache-lifetime/public/inspect_existing_owners.py',
        'battle-skip/square-input-prototype/public/input_contract.lua',
        'battle-skip/square-input-prototype/public/observe_battle.lua',
    ]
    paths = {name: root / name for name in rels}
    before = {name: digest(path) for name, path in paths.items()}
    need(before[rels[0]] == ORIGINAL and before[rels[1]] == CANDIDATE,
         'Pinned original and integrated executable identities')
    old, current = paths[rels[0]].read_bytes(), paths[rels[1]].read_bytes()
    manifest = json.loads(paths[rels[2]].read_text())
    need(manifest['candidate']['sha256']['exe'] == CANDIDATE,
         'Integrated manifest matches the exact executable')
    def at(data, address, size):
        offset = address - 0x8000F800
        need(0x800 <= offset <= len(data)-size, 'Loaded EXE bounds')
        return data[offset:offset+size]
    def word(data, address):
        return struct.unpack('<I', at(data, address, 4))[0]
    need(len(old) == 1230848 and len(current) == 1232896,
         'Exact original and expanded file lengths')
    need(struct.unpack_from('<II', current, 0x18) == (0x80010000, 0x12C800),
         'Current load ends at8013C800')
    need(struct.unpack_from('<I', current, 0x10)[0] == 0x8013C000,
         'Current bootstrap entry')
    need(at(old, 0x8013BE70, 400) == bytes(400), 'Exact original BSS-carrier overlap')
    need(word(current, 0x800542C8) == 0x2484E300 and
         word(current, 0x80054280) == 0x2463D970,
         'Integrated heap operand and unchanged signed BSS end')
    # Exact hook candidates: all still original in the integrated executable.
    gates = {
        0x80069AD4: 0x8F82028C, 0x80069AD8: 0,
        0x80069AF4: 0x00401821, 0x80069AF8: 0x10600093,
        0x80069AFC: 0x00032303,
        0x8006A7A4: 0xA420C06C, 0x8006A7A8: 0x02628025,
        0x8006A7AC: 0x32020020,
        0x800D5660: 0x3C068016, 0x800D5664: 0x34C606AC,
        0x800D4708: 0x8FBF0010, 0x800D470C: 0x27BD0018,
        0x80069850: 0x3C028001, 0x80069854: 0x8C420614,
        0x800D4DBC: 0x34E7E6AC, 0x800D4DC0: 0x24682038,
        0x800D4E0C: 0x24E70010, 0x800D4E44: 0x24E70010,
    }
    for address, expected in gates.items():
        need(word(old, address) == word(current, address) == expected,
             'Unchanged hook/fixed-copy shape at' + hex(address))
    need(word(old, 0x80069D30) != word(current, 0x80069D30),
         'Existing cache VM-fetch hook is already owned')
    carrier = current[-2048:]
    title = at(current, 0x8013BE70, 400)
    need(len(carrier) == 2048 and carrier[120:128] == bytes(8), 'Bootstrap120/128')
    need(carrier[128+1832:] == bytes(88), 'Cache helper1832/1920')
    need(title[360:] == bytes(40), 'Title helper360/400')
    need(hashlib.sha256(title[:360]).hexdigest() == manifest['title']['sha256'],
         'Whole title-helper code identity')
    need(hashlib.sha256(carrier[128:128+1832]).hexdigest() == manifest['helper']['sha256'],
         'Whole cache-helper code identity')
    iso = load_module(paths[rels[7]], 'native_skip_readonly_iso')
    disc = root / 'episode-title/native-title-cache-integration/private/build-01/srw3.bin'
    # Only existing ISO metadata sectors are read. No raw game bytes are emitted.
    with disc.open('rb') as stream:
        entries, volume = iso.iso_entries(stream)
    boot, system, adjacent = (entries[k] for k in ('SLPS_025.30', 'SYSTEM.CNF', 'Z_SMAP.BIN'))
    need((boot['lba'], boot['size']) == (230042, 1232896), 'Actual current BOOT record')
    need((system['lba'], system['size']) == (232455, 61), 'Actual relocated SYSTEM record')
    need((adjacent['lba'], adjacent['size']) == (230644, 2958992), 'Actual adjacent Z_SMAP record')
    allocated = [(0, 23)] + [(r['lba'], r['lba']+(r['size']+2047)//2048)
                             for r in entries.values()]
    free = iso.gaps(allocated, 0, 232605)
    need(free == [(232456, 232605)], 'Remaining directory-unassigned data-track run')
    need(len(entries) == 25 and volume == 246255, 'Unchanged ISO inventory shape')
    need(before == {name: digest(path) for name, path in paths.items()},
         'Protected source identities unchanged during audit')
    return {
        'schema': 'srw3-native-square-plan-capacity-v1',
        'verdict': 'Native behavior design is feasible in principle; current owned code/carrier contract has no admitted expansion. Size and new owner/loader remain blockers.',
        'input_sha256': before,
        'hook_shape_gates': len(gates),
        'candidate_code_hook_addresses': ['80069ad4', '80069af4', '8006a7a4', '800d5660', '80069850'],
        'existing_80069d30_cache_hook_preserved': True,
        'bss': {'begin': '8013be70', 'end_exclusive': '8015d970', 'original_loaded_overlap_bytes': 400},
        'source_carriers': [
            {'begin': '8013be70', 'end_exclusive': '8013c000', 'bytes': 400, 'used_code_bytes': 360, 'zero_tail_bytes': 40, 'owner': 'title fade'},
            {'begin': '8013c000', 'end_exclusive': '8013c080', 'bytes': 128, 'used_code_bytes': 120, 'zero_tail_bytes': 8, 'owner': 'boot copy shim; erased after startup'},
            {'begin': '8013c080', 'end_exclusive': '8013c800', 'bytes': 1920, 'used_code_bytes': 1832, 'zero_tail_bytes': 88, 'owner': 'cache helper copy source'},
        ],
        'persistent_reserved': [
            {'begin': '8015d974', 'end_exclusive': '8015d9b4', 'bytes': 64, 'owner': 'cache metadata'},
            {'begin': '8015d9b4', 'end_exclusive': '8015e0dc', 'bytes': 1832, 'owner': 'cache code'},
            {'begin': '8015e0dc', 'end_exclusive': '8015e134', 'bytes': 88, 'owner': 'cache zero padding'},
            {'begin': '8015e134', 'end_exclusive': '8015e174', 'bytes': 64, 'owner': 'cache zero guard tail'},
            {'begin': '8015e174', 'end_exclusive': '8015e2dc', 'bytes': 360, 'owner': 'title code'},
            {'begin': '8015e2dc', 'end_exclusive': '8015e304', 'bytes': 40, 'owner': 'title zero tail'},
        ],
        'extension': {
            'current_heap_base': hex(HEAP), 'current_heap_size': hex(END-HEAP), 'heap_end': hex(END),
            'required_contract': 'base += N and size -= N, N multiple of16; explicit code+state owner and initialized lifetime',
            'distance_to_known_fixed_copy_bytes': FIXED_COPY-HEAP,
            'max_16byte_growth_before_that_copy_only': (FIXED_COPY-HEAP)//16*16,
            'known_fixed_copy_begin': hex(FIXED_COPY), 'known_fixed_copy_bytes': 8192,
            'gap_is_not_proven_free': True, 'approved_new_reserved_bytes': 0,
            'full_helper_assembled_bytes': None, 'proposed_control_state_bytes': 64,
        },
        'media': {
            'current_boot_file_bytes': len(current), 'current_boot_sectors': 602,
            'current_boot_start': 230042, 'current_boot_end_exclusive': 230644,
            'growth_even_one_byte_needs_next_sector': True,
            'in_place_growth_first_collision': 'Z_SMAP.BIN',
            'adjacent_file_sectors': 1445, 'remaining_unassigned_run_sectors': 149,
            'whole_boot_plus_one_sector_requirement': 603,
            'boot_only_relocation_shortfall_sectors': 454,
            'adjacent_file_only_relocation_shortfall_sectors': 1296,
            'unassigned_does_not_mean_owner_free': True,
            'current_builder_allows_general_relayout': False,
            'metadata_only_disc_read': True,
        },
        'validation': {'protected_sources_unchanged': True, 'new_game_runs': 0,
                       'new_media_outputs': 0, 'new_ram_writes': 0, 'new_tools_installed': 0,
                       'full_helper_assembled': False, 'native_runtime_validated': False},
    }


class Tests(unittest.TestCase):
    def test_owned_growth_preserves_end(self):
        for size in (16, 64, 400, 512, 928, 944, 2048):
            base, count = owned_growth(size)
            self.assertEqual(base + count, END)
            self.assertEqual((base-HEAP) % 16, 0)

    def test_no_zero_or_unaligned_growth(self):
        for size in (0, -16, 1, 936, END-HEAP):
            with self.assertRaises(ValueError):
                owned_growth(size)

    def test_fixed_copy_is_not_allocatable(self):
        self.assertEqual(FIXED_COPY-HEAP, 936)
        self.assertFalse(overlaps(HEAP, HEAP+928, FIXED_COPY, FIXED_COPY+8192))
        self.assertTrue(overlaps(HEAP, HEAP+944, FIXED_COPY, FIXED_COPY+8192))

    def test_sector_extension_collision(self):
        self.assertEqual(1232896 % 2048, 0)
        self.assertEqual((1232896+1+2047)//2048, 603)
        self.assertEqual(230042+602, 230644)
        self.assertEqual(603-149, 454)
        self.assertEqual(1445-149, 1296)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=ROOT)
    parser.add_argument('--test', action='store_true')
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=[__file__])
    else:
        print(json.dumps(inspect(args.base), indent=2, ensure_ascii=False))
