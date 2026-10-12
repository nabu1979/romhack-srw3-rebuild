# SPDX-License-Identifier: MIT
"""Read-only, bounded PS1 loader/owner evidence. No emulator or media writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HEAP_BASE, HEAP_END = 0x8015E304, 0x801F8004
FIXED = (0x8015E6AC, 0x801606AC)
UPSTREAM = {
    'syscalls.h': 'fac71dc8a6bc8d6f222d6c8217c96b8150b12772',
    'vectors.s': '70367583247abc3782759ab13266350af5b48f23',
    'alloc.c': '00d258bd5620d66354c5c24c1709f5a64648e8b6',
    'handlers.c': '5e35205abaf88b85cfd24535050e10e829d5150d',
    'psxexec.s': '8ff390a0720e0806c75dae0b51da2ebe0ce4b677',
}
PINS = {
    'private/inputs/ps1-extracted/boot.exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
    'episode-title/native-title-cache-integration/private/build-01/boot.exe': '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319',
    'episode-title/load-boundary-capture/private/load-01/events.jsonl': 'f16bddacafa08c3746e3d59aa95d216bac4f459bca8b5af0cc13438e5fa1f891',
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blob(b):
    return hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()


def word(b, address):
    return struct.unpack_from('<I', b, address - 0x8000F800)[0]


def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def align8(n):
    return (n + 7) & ~7


def fresh_openbios_allocation(n):
    # Pinned OpenBIOS algorithm only, not the retail BIOS allocator.
    lo = align8(HEAP_BASE) + 8
    return (lo, lo + n)


def tail_payload(reserve, payload):
    need(0 < payload <= reserve and reserve % 16 == 0, 'Reservation includes payload')
    return (HEAP_END - reserve, HEAP_END - reserve + payload)


def publish_allowed(old_header, old_payload, aux_read, aux_verified, word_gates):
    return old_header == 2048 and old_payload == 0x12C800 and aux_read == 4096 and aux_verified and word_gates


class Tests(unittest.TestCase):
    def test_fresh_malloc_is_not_fixed_buffer_ownership(self):
        self.assertEqual(fresh_openbios_allocation(3984), (0x8015E310, 0x8015F2A0))
        self.assertGreater(overlap(fresh_openbios_allocation(3984), FIXED), 0)

    def test_direct_tail_fails_known_map_temp(self):
        self.assertEqual(overlap(tail_payload(3984, 3984), (0x801F7308, 0x801FF308)), 3324)

    def test_8k_reserve_only_avoids_this_known_writer(self):
        self.assertEqual(overlap(tail_payload(8192, 4096), (0x801F7308, 0x801FF308)), 0)
        self.assertEqual(0x801F72F8 - tail_payload(8192, 4096)[1], 756)
        self.assertEqual(align8(HEAP_BASE) + align8(0x97D00 - 8), 0x801F6000)

    def test_old_size_still_fails_8k(self):
        self.assertEqual(overlap(tail_payload(8192, 5680), (0x801F7308, 0x801FF308)), 812)

    def test_aux_failure_never_publishes(self):
        for result in (-1, 0, 2048, 4095, 4097):
            self.assertFalse(publish_allowed(2048, 0x12C800, result, True, True))

    def test_body_failure_never_publishes(self):
        self.assertFalse(publish_allowed(2048, -1, 4096, True, True))
        self.assertFalse(publish_allowed(2048, 0x12C800, 4096, False, True))
        self.assertFalse(publish_allowed(2048, 0x12C800, 4096, True, False))
        self.assertTrue(publish_allowed(2048, 0x12C800, 4096, True, True))

    def test_phase_owners_do_not_overlap(self):
        temporary = (0x801E8000, 0x801E9000)
        for other in [(0x80010000, 0x8013C800), (0x8013BE70, 0x8015D970),
                      (0x8015D974, HEAP_BASE), (0x801F6004, 0x801F7004),
                      (0x801F8000, 0x80200000)]:
            self.assertEqual(overlap(temporary, other), 0)


def inspect(root=ROOT, upstream_dir=HERE / 'private/upstream'):
    base_root = Path(root).resolve()
    upstream_dir = Path(upstream_dir).resolve()
    inputs = {p: (base_root / p).read_bytes() for p in PINS}
    need({p: sha(b) for p, b in inputs.items()} == PINS, 'Pinned protected inputs')
    old, current, trace = inputs.values()
    upstream = {n: (upstream_dir / n).read_bytes() for n in UPSTREAM}
    need({n: blob(b) for n, b in upstream.items()} == UPSTREAM, 'Exact upstream source blobs')
    h = upstream['handlers.c'].decode()
    need('user_malloc, // 30' in h and 'user_free, psxlsearch, psxbsearch, wrapper_calloc, // 34' in h and
         'user_realloc, user_initheap,' in h, 'A0 allocator selector table')
    need('loadExeHeader, loadExe, exec, // 40' in h and 'loadAndExec,' in h, 'A0 load/exec table')
    alloc = upstream['alloc.c'].decode()
    need('user_heap_head = (empty_block *)ALIGN_TO(base);' in alloc and
         'user_heap_head->size = ALIGN_TO(size - sizeof(empty_block));' in alloc,
         'OpenBIOS exact InitHeap rounding contract')
    bios_dir = base_root / 'episode-title/index-cache-native/private/media-audit'
    bios = {n: (bios_dir / n).read_bytes() for n in ['openbios-kernel-psxexe.c', 'openbios-main-main.c', 'openbios-cdrom-filesystem.c']}
    need(blob(bios['openbios-kernel-psxexe.c']) == '9de1a8630ef33b2d16f4d2ff949a8b1330342d44', 'Load source identity')
    need(blob(bios['openbios-main-main.c']) == 'b44fb54994d505945d7ae7a1b44b064de442107c', 'Boot source identity')
    need(blob(bios['openbios-cdrom-filesystem.c']) == 'd3a990db1ff2ac4be82289c087c54e1b0d4a6a6b', 'CD file source identity')
    need('syscall_read(fd, (char *)header->text_addr, header->text_size);' in bios['openbios-kernel-psxexe.c'].decode(), 'Unchecked loadExe body read')
    need('gameMainThunk(&s_binaryInfo, 1, NULL);' in bios['openbios-main-main.c'].decode(), 'Actual boot argc/argv')
    gates = {0x800542DC: 0, 0x800542E0: 0x00432823, 0x800542E4: 0x00A42823,
             0x80054324: 0x00200000, 0x80124408: 0x00008000,
             0x800788D8: 0x340C8028, 0x800788DC: 0x03ACE823,
             0x800788F8: 0x27B10010, 0x80078910: 0x02202021, 0x80078914: 0x00002821,
             0x80078918: 0x0C0429F8, 0x8007891C: 0x34068000,
             0x80086244: 0x27BDF3A0, 0x80086D64: 0x27BD0C60,
             0x80086BD8: 0x0C01E236, 0x80086C0C: 0x0C01E236, 0x80086C40: 0x0C01E236,
             0x8008B9E0: 0x27BDFFD0, 0x8008BBB8: 0x27BD0030}
    for address, value in gates.items():
        need(word(old, address) == word(current, address) == value, 'Source gate ' + hex(address))
    spans = [(0x800788D8, 0x80078920), (0x80086244, 0x80086D70), (0x8008B9E0, 0x8008BBC4),
             (0x800FCBAC, 0x800FCC20), (0x80057850, 0x8005791C), (0x8010B130, 0x8010B330)]
    for lo, hi in spans:
        need(old[lo-0x8000F800:hi-0x8000F800] == current[lo-0x8000F800:hi-0x8000F800], 'Unchanged bounded source')
    canonical = []
    for a in range(0x80054274, 0x8013BE68, 4):
        x, y, z = (word(current, a+i) for i in (0, 4, 8))
        if x in (0x240A00A0, 0x240A00B0, 0x240A00C0) and y == 0x01400008 and z >> 16 == 0x2409:
            canonical.append({'entry': a, 'vector': x & 65535, 'selector': z & 65535})
    allocation_stubs = [x for x in canonical if x['vector'] == 0xA0 and x['selector'] in (0x33, 0x34, 0x37, 0x38, 0x39)]
    need(allocation_stubs == [{'entry': 0x8010B130, 'vector': 0xA0, 'selector': 0x39}], 'Only known InitHeap stub found')
    callers = [a for a in range(0x80054274, 0x8013BE70, 4) if word(current, a) >> 26 in (2, 3) and
               0x80000000 | ((word(current, a) & 0x3FFFFFF) << 2) == 0x8010B130]
    need(callers == [0x80054300], 'Single recognized direct InitHeap caller')
    rows = [json.loads(line) for line in trace.splitlines()]
    entries = {x['id']: x for x in rows if x.get('kind') == 'enter'}
    map_entry, pkom_entry = entries[1928], entries[57]
    need(map_entry['name'] == 'map_init' and pkom_entry['name'] == 'pkom_init' and
         map_entry['entry_sp'] == pkom_entry['entry_sp'] == 0x801FFF80, 'Existing entry SP witnesses')
    known_map_sp = map_entry['entry_sp'] - 0xC60 - 0x8028
    minimum = min(x['sp'] for x in rows if 0x801F0000 <= x.get('sp', 0) < 0x80200000)
    need(known_map_sp == minimum == 0x801F72F8, 'Static frame bound and observed SP distinguished, same value')
    temp = (known_map_sp + 16, known_map_sp + 16 + 0x8000)
    headers = {}
    for name, b in [('original', old), ('integrated', current)]:
        headers[name] = dict(zip(['pc','gp','load','text_bytes','data','data_bytes','bss','bss_bytes','sp','stack_bytes'], struct.unpack_from('<10I', b, 16)))
    disc = base_root / 'episode-title/native-title-cache-integration/private/build-01/srw3.bin'
    with disc.open('rb') as f:
        f.seek(22 * 2352 + 24); root = f.read(2048)
        pos, records = 0, []
        while pos < 2048 and root[pos]:
            n = root[pos]; r = root[pos:pos+n]
            need(n >= 34 and pos+n <= 2048, 'Bounded ISO record')
            lo, size = struct.unpack_from('<I', r, 2)[0], struct.unpack_from('<I', r, 10)[0]
            need(lo == struct.unpack_from('>I', r, 6)[0] and size == struct.unpack_from('>I', r, 14)[0], 'Both-endian ISO fields')
            records.append({'name': r[33:33+r[32]].decode('latin1'), 'lba': lo, 'bytes': size})
            pos += n
        tails = []
        for lba in range(232456, 232461):
            f.seek(lba * 2352); sector = f.read(2352)
            need(len(sector) == 2352 and not any(sector[16:2072]), 'Selected auxiliary candidate remains zero payload/subheader')
            tails.append({'lba': lba, 'sha256': sha(sector)})
    need(pos == 1396 and len(records) == 24, 'Pinned current root budget')
    for p, b in inputs.items():
        need((base_root / p).read_bytes() == b, 'Protected input changed')
    return {
        'schema': 'srw3-native-skip-loading-readonly-v1', 'input_sha256': PINS,
        'upstream_commit': '7ffc2b14b3ec4b912e7e79f6e31101ff3f24cc30', 'upstream_blobs': UPSTREAM,
        'header_fields': headers, 'incoming_openbios_context': {'sp': 0x801FFF00, 'gp': 0, 'argc': 1, 'argv': 0, 'header_sp_overridden_by_system_cnf': True},
        'canonical_allocator_stubs': allocation_stubs, 'recognized_initheap_callers': callers,
        'allocator_absence_proved': False, 'noncanonical_indirect_paths_complete': False,
        'allocation_models': [{'bytes': n, 'fresh_openbios_only_range': fresh_openbios_allocation(n), 'known_fixed_copy_overlap': overlap(fresh_openbios_allocation(n), FIXED)} for n in (3984,5680)],
        'stack': {'observed_minimum_sp': minimum, 'static_map_large_frame_sp': known_map_sp, 'static_map_temporary_write': temp,
                  'entry_sp': map_entry['entry_sp'], 'map_frame_bytes': 0xC60, 'nested_frame_bytes': 0x8028,
                  'map_to_large_frame_direct_call_sites': [0x80086BD8,0x80086C0C,0x80086C40], 'complete_stack_high_water_proved': False},
        'tail_models': [{'reserved': n, 'payload': p, 'range': tail_payload(n,p), 'known_map_write_overlap': overlap(tail_payload(n,p),temp)} for n,p in [(3984,3984),(4096,3984),(8192,3984),(8192,4096),(8192,5680)]],
        'candidate_contract': {'adopted': False, 'temporary_text_budget': [0x801E8000,0x801E9000], 'header_scratch_within_temporary_text': [0x801E8800,0x801E9000],
            'bootstrap_stack_phase_bound_to_verify': [0x801F8000,0x80200000], 'preserve_actual_incoming_sp': True,
            'permanent_aux_transfer_owner': [0x801F6004,0x801F7004], 'heap_base_unchanged': HEAP_BASE,
            'heap_size_after_8192_reduction': 0x97D00, 'heap_end_after': 0x801F6004,
            'openbios_aligned_heap_head': align8(HEAP_BASE),
            'openbios_effective_free_block_end': align8(HEAP_BASE) + align8(0x97D00 - 8),
            'openbios_effective_end_to_aux_begin_bytes': 4,
            'retail_allocator_end_proved': False,
            'stack_reserve_operand_before': 0x8000, 'stack_reserve_operand_after': 0xA000,
            'native_stack_extra_bytes_from_budget': 128, 'known_sp_margin_bytes': 756,
            'direct_handoff_preserve': ['incoming ra','incoming sp','incoming gp','incoming a0 argc','incoming a1 argv','s0-s8'],
            'aux_failure': 'Close completed request; leave old BOOT heap and skip hooks unmodified; restore entry context and hand off only if old BOOT body was read completely.',
            'old_boot_read_failure': 'Do not execute partial old BOOT; retry/failure behavior must be designed before implementation.',
            'critical_section': 'OpenBIOS enters Exec with interrupts disabled; temporarily establish the BIOS CD event-wait state for I/O, then restore the actual incoming state before publication/handoff. Fixture and native observation required.',
            'bios_exception_recovery': 'Not added. Aux fallback covers returned failure/short read/validation failure; BIOS exceptions may not return.',
            'success_order': ['read/validate old BOOT','read/validate aux4096','initialize complete control state','verify all original patch words','apply coupled heap and skip hooks','FlushCache','restore original entry context','jump integrated entry8013C000'],
            'bios_load42_complete_body_check': False, 'bios_loadexec51_has_patch_window': False},
        'media': {'root_used_bytes':pos, 'root_remaining_bytes':2048-pos, 'root_record_count':len(records), 'new_short_records_minimum_bytes':88,
                  'wrapper_budget_file_sectors':3, 'aux_file_sectors':2, 'candidate_extent': [232456,232461],
                  'current_file_lbas_must_remain_unchanged':True, 'tail_sample_hashes':tails, 'new_extent_all_owners_excluded':False,
                  'whole_disc_hash_recomputed':False, 'new_edc_ecc_generated':False},
        'validation': {'source_gates':len(gates),'model_tests':7,'protected_sources_unchanged':True,'game_runs':0,'media_outputs':0,'game_ram_writes':0,'external_writes':0,'tools_installed':0,'native_loader_assembled':False,'native_runtime_validated':False},
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test', action='store_true')
    parser.add_argument('--base', type=Path, default=ROOT)
    parser.add_argument('--upstream', type=Path, default=HERE / 'private/upstream')
    args = parser.parse_args()
    if args.test:
        result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
        need(result.wasSuccessful(), 'Model tests')
    else:
        print(json.dumps(inspect(args.base, args.upstream), indent=2, sort_keys=True))
