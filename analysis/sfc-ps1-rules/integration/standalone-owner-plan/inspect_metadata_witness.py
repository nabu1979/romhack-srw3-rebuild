# SPDX-License-Identifier: MIT
"""Finite read-only SDK metadata witness. Never reads disc content or runs game code."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

EXE_SHA256 = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SPANS = {
    'file16_name_slot': (0x8011d178, 0x8011d17c, '03e5683b4c0c8d30dc2354cec410700efc9258bb42f61af293283345dcbf969e'),
    'file16_name': (0x800101e4, 0x800101f0, 'f2dcfc1562f68dc76061abbdb94e0609d4eb2e038173de0b7929a9bc99b68856'),
    'sdk_name_lookup': (0x800ffbdc, 0x800ffe78, '58ddf5a21231e1a90f693ffe000a504fb9fcaa723c7938d35bf67f7b6d61c798'),
    'sdk_directory_metadata': (0x80100200, 0x8010049c, '59f9a9fe874a85b87107dcfb38299d5b14dc5caa64931775763ec4f3386346f0'),
}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def signature(p):
    st = p.stat()
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

def inspect(p):
    before = signature(p)
    need(before[2] == 1230848, 'Original EXE length')
    with p.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    need(digest == EXE_SHA256, 'Original EXE identity')
    evidence, chunks = [], {}
    with p.open('rb') as f:
        for name, (lo, hi, expected) in SPANS.items():
            f.seek(lo - 0x8000f800)
            chunk = f.read(hi - lo)
            need(len(chunk) == hi - lo, 'Complete authorized span')
            observed = hashlib.sha256(chunk).hexdigest()
            need(observed == expected, 'Pinned witness ' + name)
            chunks[name] = chunk
            evidence.append({'name': name, 'begin': f'{lo:08X}',
                             'end_exclusive': f'{hi:08X}', 'bytes': hi - lo,
                             'sha256': observed})
    need(struct.unpack('<I', chunks['file16_name_slot'])[0] == 0x800101e4,
         'Known file16 name pointer')
    need(chunks['file16_name'] == b'\\Z_SMAP.BIN\0', 'Known file16 name')
    need(signature(p) == before, 'Protected EXE metadata unchanged')
    return {
        'schema': 'srw3-finite-disc-metadata-witness-v1',
        'original_exe_sha256': digest, 'source_commit': '0eb35719a7315829c69d9b4dd1e3cb546eeb10e1',
        'inspected_spans': evidence, 'semantic_read_bytes': sum(x['bytes'] for x in evidence),
        'whole_file_hash_read_is_identity_only': True,
        'observed_contract': {
            'file_id_from_existing_inspection': 16, 'filename': 'Z_SMAP.BIN',
            'sdk_cached_record_base': '8013D148', 'sdk_record_name_offset': 8,
            'sdk_record_stride': 24, 'sdk_maximum_record_iterations': 64,
            'matched_record_copy_begin': '800FFDD8', 'matched_record_copy_end_exclusive': '800FFE08',
            'copied_bytes': 24, 'success_return': 'matched internal record pointer',
            'failure_return': 0,
            'existing_metadata_callee': '80100200', 'callee_inspected': True,
            'game_file_id_to_lba_initialization_proved': False,
            'iso_extent_to_position_field_input_proved': True,
            'size_field_copy_proved': True,
            'position_conversion_helper_inspected': False,
        },
        'metadata_generation': {
            'directory_cache_id_slot': '80125960',
            'same_directory_id_reuses_cached_records': True,
            'directory_read_requested_sectors': 1,
            'directory_buffer': ['8013ED48', '8013F548'],
            'iso_extent_le32_offset': 2,
            'extent_load_sites': ['801002F4', '801002F8'],
            'extent_argument_load_site': '80100308',
            'position_conversion_call_site': '8010030C',
            'position_conversion_callee_uninspected': '800FE2BC',
            'position_conversion_destination': 'record+0',
            'iso_size_le32_offset': 10,
            'size_load_sites': ['8010031C', '80100320'],
            'size_store_sites': ['80100328', '8010032C'],
            'size_destination': 'record+4',
            'iso_name_length_offset': 32, 'iso_name_offset': 33,
            'name_destination': 'record+8',
            'record_advance_bytes': 24, 'record_limit': 64,
            'successful_rebuild_publishes_directory_id_site': '80100424',
            'directory_record_extent_and_size_big_endian_halves_checked_here': False,
            'position_conversion_representation_proved_in_this_scope': False,
        },
        'validation': {'protected_input_metadata_unchanged': True, 'disc_content_reads': 0,
                       'game_runs': 0, 'media_outputs': 0, 'raw_dump_outputs': 0,
                       'unknown_caller_traversals': 0, 'stopped_tim_analysis_resumed': False},
    }

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('exe', type=Path)
    args = ap.parse_args()
    print(json.dumps(inspect(args.exe), indent=2, sort_keys=True))
