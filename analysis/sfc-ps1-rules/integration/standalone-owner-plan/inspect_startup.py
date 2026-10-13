# SPDX-License-Identifier: MIT
"""Read-only, hash-pinned startup ownership witness; no new game code/media.

Only the established startup/header and self-authored bootstrap are inspected.
Proposed coordinates below are arithmetic contracts, not authorized/free memory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ORIGINAL = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
INTEGRATED = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
SPANS = {
    'clear': (0x80054274, 0x80054298, '4a643ffca17367c30424b3ef2ae711b9588f43dc8b494ab4aeba9fbf6cd1e954'),
    'stack_heap': (0x80054298, 0x8005431c, 'ef8b51f512d5e19eb54e0acac095afea38716651783ece12ae4dbe09286bc592'),
}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def span(data, start, end):
    begin = start - 0x8000f800
    limit = end - 0x8000f800
    need(0x800 <= begin <= limit <= len(data), 'Outside declared EXE payload')
    return data[begin:limit]

def word(data, at):
    return struct.unpack('<I', span(data, at, at + 4))[0]

def signed16(value):
    value &= 0xffff
    return value - 0x10000 if value & 0x8000 else value

def pair(data, high, low):
    hi, lo = word(data, high), word(data, low)
    need(hi >> 26 == 15 and lo >> 26 == 9, 'Expected LUI/ADDIU')
    need((hi >> 16 & 31) == (lo >> 21 & 31) == (lo >> 16 & 31), 'Register chain')
    return (((hi & 0xffff) << 16) + signed16(lo)) & 0xffffffff

def overlaps(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))

def design(external_bytes=832):
    need(type(external_bytes) is int and external_bytes > 0 and external_bytes % 16 == 0,
         'Preserve existing relative heap alignment')
    old_base = 0x8015e304
    owner = (old_base, old_base + external_bytes)
    fixed = (0x8015e6ac, 0x801606ac)
    need(overlaps(owner, fixed) == 0, 'Overlaps known fixed copy')
    heap_end = 0x801f8004
    new_size = heap_end - owner[1]
    need(new_size > 0, 'Positive heap argument')
    # Existing title setup/body spans C034..C060, 44 B (five setup + six loop
    # instructions). Reserve a 16-byte relative slot for the 164-byte budget.
    # This is a source-level budget, not a newly assembled or executed bootstrap.
    bootstrap_bytes = 120 + 44
    bootstrap_slot = (bootstrap_bytes + 15) & ~15
    carrier_start = 0x8013c800
    carrier_end = 0x8013d000
    guard_source = (carrier_start + bootstrap_slot,
                    carrier_start + bootstrap_slot + external_bytes)
    need(guard_source[1] <= carrier_end, 'One additional EXE sector budget')
    copies = [
        {'name': 'cache', 'source': [0x8013c080, 0x8013c800],
         'destination': [0x8015d9b4, 0x8015e134], 'bytes': 1920},
        {'name': 'title', 'source': [0x8013be70, 0x8013c000],
         'destination': [0x8015e174, 0x8015e304], 'bytes': 400},
        {'name': 'combat_guard', 'source': list(guard_source),
         'destination': list(owner), 'bytes': external_bytes},
    ]
    clear = (0x8013be70, 0x8015d970)
    for row in copies:
        s, d, n = row['source'], row['destination'], row['bytes']
        need(s[1] - s[0] == d[1] - d[0] == n and n % 4 == 0, 'Copy geometry')
        need(overlaps(d, clear) == 0, 'Resident owner is cleared at startup')
        need(overlaps(s, clear) == n, 'Carrier cleared only after copy/return')
        for other in copies:
            need(overlaps(d, other['source']) == 0, 'Copy destroys another source')
    return {
        'proposed_owner': list(owner), 'bytes': external_bytes,
        'heap_base': owner[1], 'heap_size': new_size, 'heap_argument_end': heap_end,
        'heap_base_instruction_site': 0x800542c8,
        'heap_base_operand_before_preserved_delay_plus4': owner[1] - 4,
        'known_fixed_copy_distance': fixed[0] - owner[1],
        'additional_stack_or_mutable_state_bytes': 0,
        'bootstrap_source_budget_not_assembly': bootstrap_bytes,
        'bootstrap_reserved_bytes': bootstrap_slot,
        'proposed_entry': carrier_start, 'proposed_payload_end': carrier_end,
        'proposed_file_bytes': carrier_end - 0x80010000 + 2048,
        'new_sector_free_bytes': carrier_end - guard_source[1],
        'copies_before_original_clear': copies,
        'order': ['BIOS declared flat payload load', 'save loader SP/RA',
                  'copy cache, title, combat guard', 'one FlushCache',
                  'restore SP/RA; enter original startup', 'original BSS clear',
                  'original stack setup; InitHeap with shortened argument window',
                  'existing cache metadata/tail init; original startup return'],
        'owner_lifetime_proved': False, 'new_bootstrap_assembled': False,
        'disc_transport_proved': False, 'native_allowed': False,
    }

def standalone_design():
    """Reuse the established normal EXE +1-sector contract without UI/cache."""
    owner = (0x8015d974, 0x8015dcb4)
    source = (0x8013c080, 0x8013c3c0)
    clear = (0x8013be70, 0x8015d970)
    need(owner[1] - owner[0] == source[1] - source[0] == 832, 'One guard reservation')
    need(overlaps(owner, clear) == 0 and overlaps(source, clear) == 832,
         'Copy before clear and resident lifetime distinction')
    return {
        'status': 'preferred paper plan, not assembled or executed',
        'base': 'original game; no title or index-cache patches',
        'resident_owner': list(owner), 'resident_bytes': 832,
        'heap_base': owner[1], 'heap_size': 0x9a350,
        'heap_end': owner[1] + 0x9a350,
        'heap_base_instruction_site': 0x800542c8,
        'heap_base_before_preserved_addi_plus4': 0x8015dcb0,
        'known_fixed_copy_distance': 0x8015e6ac - owner[1],
        'guard_code_bytes': 780, 'table_bytes_with_alignment': 40, 'tail_padding_bytes': 12,
        'proposed_table_address': 0x8015dc80,
        'source_copy': list(source), 'copy_words': 208,
        'bootstrap_entry': 0x8013c000, 'bootstrap_budget': 76, 'bootstrap_slot': 128,
        'bootstrap_stack_bytes': 24, 'guard_extra_stack_or_mutable_state_bytes': 0,
        'additional_exe_payload_bytes': 2048, 'new_file_bytes': 1232896,
        'sector_payload_unused_bytes': 1088,
        'iso': {'boot_start': 230042, 'boot_end': 230644, 'boot_sectors': 602,
                'system_original_lba': 230643, 'system_new_lba': 232455,
                'system_bytes': 61, 'root_directory_lba': 22,
                'z_smap_lba_unchanged': 230644},
        'original_post_heap_instructions_retained': True,
        'cache_metadata_initialization_installed': False,
        'new_assembly_host_at_this_address_done': False,
        'native_or_media_created': False, 'other_owners_excluded': False,
        'next_gates': ['Regenerate the already-tested split at the explicit heap head and rerun five callers/ABI',
                       'Verify the 76-byte bootstrap copy, delay, SP/RA and FlushCache locally',
                       'Check fresh-boot owner access and CD transfer contracts before one diagnostic battle',
                       'Stop on any unknown owner access or unsupported combat condition; no forced results'],
    }

def inspect(original_path, integrated_path):
    original, integrated = original_path.read_bytes(), integrated_path.read_bytes()
    need(sha(original) == ORIGINAL and sha(integrated) == INTEGRATED, 'Input revision')
    for data in (original, integrated):
        need(data[:8] == b'PS-X EXE', 'Header magic')
        start, size = struct.unpack_from('<II', data, 0x18)
        need(start == 0x80010000 and size + 0x800 == len(data), 'Flat load geometry')
    evidence = []
    for name, (start, end, expected) in SPANS.items():
        before, after = span(original, start, end), span(integrated, start, end)
        need(sha(before) == expected, 'Original known witness ' + name)
        changed = [a for a in range(start, end, 4) if word(original, a) != word(integrated, a)]
        need(changed == ([] if name == 'clear' else [0x800542c8, 0x80054308, 0x8005430c]),
             'Only established startup changes')
        evidence.append({'name': name, 'start': start, 'end_exclusive': end,
                         'original_sha256': expected, 'integrated_sha256': sha(after),
                         'changed_word_sites': changed})
    need(pair(integrated, 0x80054274, 0x80054278) == 0x8013be70, 'Clear start')
    need(pair(integrated, 0x8005427c, 0x80054280) == 0x8015d970, 'Clear end')
    before_delay = pair(integrated, 0x800542c4, 0x800542c8)
    delay = word(integrated, 0x80054304)
    need(delay >> 26 == 8 and (delay >> 21 & 31) == (delay >> 16 & 31) == 4,
         'Original A0 ADDI call delay (not ADDIU)')
    need(signed16(delay) == 4 and before_delay == 0x8015e300, 'Original plus4 contract')
    need(word(integrated, 0x80054324) == 0x200000 and word(integrated, 0x80124408) == 0x8000,
         'Existing top/reserve data')
    heap_size = 0x200000 - 0x8000 - (before_delay & 0x1fffffff)
    init_jump = word(integrated, 0x80054308)
    need(init_jump >> 26 == 2 and word(integrated, 0x8005430c) == 0, 'Cache init J/NOP')
    target = ((0x8005430c & 0xf0000000) | ((init_jump & 0x3ffffff) << 2))
    need(target == 0x8015d9b4, 'Existing init helper owner')
    result = {
        'schema': 'srw3-normal-startup-ownership-read-only-v1',
        'source_commit': '0eb35719a7315829c69d9b4dd1e3cb546eeb10e1',
        'input_sha256': {'original_exe': ORIGINAL, 'integrated_title_cache_exe': INTEGRATED},
        'existing_startup_witnesses': evidence,
        'current': {'entry': struct.unpack_from('<I', integrated, 0x10)[0],
                    'file_bytes': len(integrated), 'payload_end': 0x80010000 + len(integrated) - 0x800,
                    'clear': [0x8013be70, 0x8015d970], 'heap_base': before_delay + 4,
                    'heap_size': heap_size, 'heap_end': before_delay + 4 + heap_size,
                    'cache_init_target': target},
        'integrated_plan_deferred': design(), 'preferred_standalone_plan': standalone_design(),
        'game_runs': 0, 'media_outputs': 0,
        'new_instruction_assembly': False,
        'not_proved': ['Other CPU/DMA/IRQ/stack accesses across boot, battle and save/load',
                       'Re-entry/reload contracts beyond fresh boot',
                       'Disc extent movement and its LBA dependences',
                       'New bootstrap ABI/copy implementation and native result'],
    }
    need(sha(original_path.read_bytes()) == ORIGINAL and sha(integrated_path.read_bytes()) == INTEGRATED,
         'Protected input hashes after read')
    result['inputs_unchanged'] = True
    return result

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('original', type=Path)
    p.add_argument('integrated', type=Path)
    a = p.parse_args()
    print(json.dumps(inspect(a.original, a.integrated), indent=2, sort_keys=True))
