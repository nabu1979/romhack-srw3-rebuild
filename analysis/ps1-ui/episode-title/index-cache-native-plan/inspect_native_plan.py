# SPDX-License-Identifier: MIT
"""Read-only native carrier/hook capacity audit. No patch generation or game run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

EXPECTED = {
    'exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
    'native': '97913fbaab5299fc83d700aa378f34a1c111a5c6589fdb34e7cf41be64cbcb55',
    'disc': 'b22afca1d2488c4bcb5d76084729f1ef28b1904b04a3233da4b723488ad61c6a',
}
GATES = {
    0x80054274: 0x3c028014, 0x80054278: 0x2442be70,
    0x8005427c: 0x3c038016, 0x80054280: 0x2463d970,
    0x800542c4: 0x3c048016, 0x800542c8: 0x2484d970,
    0x800542e0: 0x00432823, 0x800542e4: 0x00a42823,
    0x80054300: 0x0c042c4c, 0x80054304: 0x20840004,
    0x80054308: 0x3c1f8014, 0x8005430c: 0x8fffbe70,
    0x80054310: 0x00000000,
    0x80058dfc: 0x8c700000, 0x80058e00: 0x2402ffff,
    0x80058e04: 0x1602001d, 0x80058e08: 0x00d41004,
    0x80059044: 0x8c680000, 0x80059048: 0x2402ffff,
    0x8005904c: 0x15020006, 0x80059050: 0x01261004,
    0x800589bc: 0x1053ffb5, 0x800589c0: 0x02921004,
    0x80069d30: 0x90430000, 0x80069d34: 0x24420001,
    0x8010b140: 0x240a00a0, 0x8010b144: 0x01400008,
    0x8010b148: 0x24090044,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def signed16(v):
    return (v & 0x7fff) - (v & 0x8000)


def lui_addiu(lui, addiu):
    need(lui >> 26 == 15 and addiu >> 26 == 9, 'LUI/ADDIU pair')
    need((lui >> 16) & 31 == (addiu >> 21) & 31 == (addiu >> 16) & 31,
         'Register continuity')
    return (((lui & 0xffff) << 16) + signed16(addiu)) & 0xffffffff


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for data in iter(lambda: f.read(1 << 20), b''):
            h.update(data)
    return h.hexdigest()


def gaps(intervals, lo, hi):
    spans = sorted((max(lo, a), min(hi, b)) for a, b in intervals if b > lo and a < hi)
    out = []
    cursor = lo
    for a, b in spans:
        if a > cursor:
            out.append((cursor, a))
        cursor = max(cursor, b)
    if cursor < hi:
        out.append((cursor, hi))
    return out


def both(data, offset, size):
    a = int.from_bytes(data[offset:offset+size], 'little')
    b = int.from_bytes(data[offset+size:offset+size*2], 'big')
    need(a == b, 'ISO both-endian field')
    return a


def iso_entries(f):
    def sector(lba):
        f.seek(lba * 2352)
        s = f.read(2352)
        need(len(s) == 2352 and s[15] == 2 and not s[18] & 0x20,
             'Pinned metadata Mode 2/Form 1')
        need(s[16:20] == s[20:24], 'Subheader copies')
        return s[24:2072]

    def payload(lba, size):
        return b''.join(sector(x) for x in range(lba, lba+(size+2047)//2048))[:size]

    def record(raw):
        need(len(raw) >= 34 and raw[0] == len(raw), 'Directory record')
        need(raw[1] == 0 and raw[26:28] == b'\0\0' and not raw[25] & 0x80,
             'No interleave or multiextent')
        need(both(raw, 28, 2) == 1, 'Volume sequence')
        return {'name': raw[33:33+raw[32]], 'lba': both(raw, 2, 4),
                'size': both(raw, 10, 4), 'directory': bool(raw[25] & 2)}

    pvd = sector(16)
    need(pvd[:7] == b'\1CD001\1' and both(pvd, 128, 2) == 2048, 'ISO descriptor')
    root = record(pvd[156:156+pvd[156]])
    need((root['lba'], root['size']) == (22, 2048), 'Pinned root extent')
    entries, directories = {}, set()

    def walk(node, prefix):
        loc = (node['lba'], node['size'])
        need(loc not in directories and len(directories) < 32, 'Directory recursion')
        directories.add(loc)
        raw = payload(*loc)
        p = 0
        while p < len(raw):
            length = raw[p]
            if not length:
                p = (p // 2048 + 1) * 2048
                continue
            need(p % 2048 + length <= 2048, 'Sector-bounded directory record')
            r = record(raw[p:p+length]); p += length
            if r['name'] in (b'\0', b'\1'):
                continue
            name = prefix + r['name'].decode('ascii').removesuffix(';1')
            need(name not in entries, 'Unique ISO name')
            entries[name] = r
            if r['directory']:
                walk(r, name + '/')
    walk(root, '')
    return entries, both(pvd, 80, 4)


def inspect(paths):
    hashes = {k: digest(p) for k, p in paths.items()}
    need(hashes == EXPECTED, 'Pinned source identities')
    exe, native = paths['exe'].read_bytes(), paths['native'].read_bytes()
    need(exe[:8] == b'PS-X EXE', 'PS-X EXE')
    for address, word in GATES.items():
        need(struct.unpack_from('<I', exe, address - 0x8000f800)[0] == word and
             struct.unpack_from('<I', native, address - 0x80010000)[0] == word,
             'Unmodified source gate ' + hex(address))
    start = lui_addiu(GATES[0x80054274], GATES[0x80054278])
    end = lui_addiu(GATES[0x8005427c], GATES[0x80054280])
    load_base, load_bytes = struct.unpack_from('<II', exe, 0x18)
    load_end = load_base + load_bytes
    need(start == 0x8013be70 and end == 0x8015d970, 'Signed BSS bounds')
    need(load_end == 0x8013c000 and start < load_end < end, 'Loaded image overlaps BSS')
    need(struct.unpack_from('<I', exe, 0x10)[0] == 0x80054274 and
         struct.unpack_from('<I', exe, 0x30)[0] == 0x801ffff0, 'Entry and loader stack')
    arena, total, bootstrap, carrier = end+4, 0x800, 0x80, 0x800
    helper_bytes = carrier-bootstrap
    need(load_end+carrier < end and arena+64+helper_bytes <= arena+total,
         'Transient carrier cleared; copied helper survives')
    with paths['disc'].open('rb') as f:
        entries, volume = iso_entries(f)
    need(len(entries) == 25 and volume == 246255, 'Pinned ISO geometry')
    boot = entries['SLPS_025.30']
    need((boot['lba'], boot['size']) == (230042, len(exe)), 'Pinned boot extent')
    allocations = [(0, 23)] + [(r['lba'], r['lba']+(r['size']+2047)//2048)
                               for r in entries.values()]
    free = gaps(allocations, 0, 232605)
    need(free == [(232455, 232605)], 'No other directory-unassigned data-track extent')
    required = (len(exe)+carrier+2047)//2048
    adjacent = boot['lba']+(boot['size']+2047)//2048
    need(entries['SYSTEM.CNF']['lba'] == adjacent and required == 602, 'Carrier collision')
    need({k: digest(p) for k,p in paths.items()} == hashes, 'Protected sources unchanged')
    return {
        'schema': 'srw3-native-index-cache-plan-v1',
        'verdict': 'BLOCKED: preferred one-sector EXE carrier has no EXE-only contiguous placement in the existing data track',
        'input_sha256': hashes,
        'source_gate_count': len(GATES),
        'bss_correction': {'start_inclusive': start, 'end_exclusive': end,
            'prior_8014BE70_start_is_wrong': True, 'reason': 'ADDIU sign-extends BE70',
            'original_loaded_end': load_end, 'loaded_overlap_with_bss_bytes': load_end-start},
        'reservation': {'base': arena, 'bytes': total, 'metadata_and_pairs_bytes': 64,
            'helper_begin': arena+64, 'helper_max_bytes': helper_bytes,
            'helper_max_end': arena+64+helper_bytes, 'remaining_reserved_tail_bytes': 64,
            'new_heap_base': arena+total, 'new_heap_size_argument': 0x9a690-total,
            'unchanged_upper_argument_endpoint': 0x801f8004,
            'startup_immediate_before': 'D970', 'startup_immediate_after': 'E170',
            'nearest_known_fixed_copy_gap_bytes': 0x8015e6ac-(arena+total),
            'all_writers_excluded': False},
        'carrier': {'original_file_bytes': len(exe), 'new_file_bytes': len(exe)+carrier,
            'new_file_sectors': required, 'additional_boot_payload_sectors': 1,
            'new_exe_load_size': load_bytes+carrier, 'temporary_begin': load_end,
            'temporary_end_exclusive': load_end+carrier,
            'bootstrap_max_bytes': bootstrap, 'native_helper_assembled': False,
            'must_copy_then_flush_instruction_cache_before_original_startup': True,
            'original_bss_clear_will_erase_only_temporary_carrier': True,
            'root_file_entry_lba_and_size_need_update_for_relocation': True,
            'no_change_to_other_file_lbas_permitted_in_this_assessment': True},
        'media_capacity': {'volume_sectors': volume, 'data_track_end_exclusive': 232605,
            'audio_index00': 232605, 'audio_index01': 232755,
            'largest_directory_unassigned_data_track_run_sectors': 150,
            'required_new_contiguous_extent_sectors': required,
            'shortfall_sectors': required-150, 'in_place_extension_first_collision': 'SYSTEM.CNF',
            'unassigned_sectors_are_not_proven_available': True,
            'audio_pregap_and_audio_track_not_available': True},
        'native_connection': {'global_table_writes': 0, 'global_table_slot': 0x8011d0fc,
            'async_site': 0x80058dfc, 'async_resume': 0x80058e04,
            'sync_site': 0x80059044, 'sync_resume': 0x8005904c,
            'fill_site': 0x800589bc, 'vm_scope_site': 0x80069d30,
            'startup_init_site': 0x80054308,
            'one_shot_fill_per_boot': True, 'pairs_immutable_after_publish': True},
        'validation': {'protected_inputs_unchanged': True, 'game_runs': 0,
            'native_game_binaries_built': 0, 'game_ram_writes': 0, 'disc_writes': 0,
            'installed_or_downloaded_tools': 0, 'all_scene_compatibility_claimed': False},
    }


class Tests(unittest.TestCase):
    def test_signed_immediate(self):
        self.assertEqual(signed16(0xbe70), -0x4190)
        self.assertEqual(lui_addiu(0x3c028014, 0x2442be70), 0x8013be70)

    def test_heap_reservation_coupled(self):
        self.assertEqual(0x8015d974+0x9a690, 0x8015e174+0x99e90)
        self.assertEqual(0x8015d974 % 64, 0x8015e174 % 64)

    def test_bss_carrier_copy(self):
        self.assertTrue(0x8013be70 < 0x8013c000 < 0x8013c800 < 0x8015d970)
        self.assertEqual(0x8015d9b4+1920, 0x8015e134)
        self.assertLessEqual(0x8015e134, 0x8015e174)

    def test_gaps_do_not_assume_zero_is_free(self):
        self.assertEqual(gaps([(0,5),(3,9),(12,14)],0,16), [(9,12),(14,16)])
        self.assertEqual(gaps([(0,16)],0,16), [])

    def test_native_local_pointer_bound(self):
        data = 0x8015d974 + 36
        for i in [179,180,181]:
            p = data - 179*8 + i*8
            self.assertTrue(data <= p and p+8 <= data+24)
        for i in [-1,0,178,182,0xffffffff]:
            self.assertFalse(((i-179)&0xffffffff) < 3)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe', type=Path, required=True)
    p.add_argument('--native', type=Path, required=True)
    p.add_argument('--disc', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    paths = {k: getattr(a,k).resolve() for k in EXPECTED}
    output = a.output.resolve(); own = Path(__file__).resolve().parent.parent
    need(output.is_relative_to(own/'public') or output.is_relative_to(own/'private'), 'Owned output')
    need(not os.path.lexists(a.output) and output not in paths.values(), 'Fresh separate output')
    result = inspect(paths)
    with output.open('x') as f:
        json.dump(result, f, indent=2); f.write('\n')
    print('PASS: read-only arithmetic/source/media audit; native carrier placement remains blocked')
