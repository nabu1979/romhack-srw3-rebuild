#!/usr/bin/env python3
"""Read-only second check of the accepted v3 image, with an independent encoder."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import patch_disc as p
from test_patch_disc import reference_sector

OUTPUT_HASH = '9e0205243a6fc54beafe5a08969b74739d1bd82ee8b484de7b566532a2151a1d'
CHANGED_LBAS = {230477, 230478, 232099}


def verify(original_path, copy_path, cue_path):
    before = after = None
    hashes = [hashlib.sha256(), hashlib.sha256()]
    tail_hashes = [hashlib.sha256(), hashlib.sha256()]
    seen, counts, rows = set(), {name: 0 for name in p.TARGETS}, []
    with p.read_regular(original_path) as original, p.read_regular(copy_path) as copied:
        before = p.fingerprint(original)
        p.need(before[2] == p.IMAGE_SIZE and p.fingerprint(copied)[2] == p.IMAGE_SIZE, 'wrong image length')
        for lba in range(p.IMAGE_SIZE // p.RAW):
            old, new = original.read(p.RAW), copied.read(p.RAW)
            p.need(len(old) == len(new) == p.RAW, 'short sector')
            hashes[0].update(old); hashes[1].update(new)
            if lba >= p.TRACK1_END:
                tail_hashes[0].update(old); tail_hashes[1].update(new)
            if old == new:
                continue
            p.need(lba in CHANGED_LBAS, 'undeclared sector changed')
            seen.add(lba)
            p.need(old[:24] == new[:24], 'header/subheader changed')
            # Independent bit-loop CRC, polynomial long division and word-matrix ECC.
            for raw in (old, new):
                independently_encoded = reference_sector(lba, raw[24:2072], raw[18])
                p.need(raw == independently_encoded, 'independent EDC/P/Q mismatch')
            name = next((name for name, (start, size, _) in p.TARGETS.items()
                         if start <= lba < start + (size + p.DATA - 1) // p.DATA), None)
            p.need(name is not None, 'changed sector outside two files')
            start = p.TARGETS[name][0]
            fields = {field: 0 for field in p.FIELDS}
            for offset, (a, b) in enumerate(zip(old, new)):
                if a == b:
                    continue
                field = next((key for key, (lo, hi) in p.FIELDS.items() if lo <= offset < hi), None)
                p.need(field is not None, 'changed protected field')
                fields[field] += 1
                if field == 'payload':
                    file_offset = (lba - start) * p.DATA + offset - 24
                    p.need(any(lo <= file_offset < hi for lo, hi in p.APPROVED_REPLACEMENTS[name]['allowed_spans']),
                           'payload change outside allowed spans')
                    counts[name] += 1
            rows.append({'lba': lba, 'old_sha256': p.sha(old), 'new_sha256': p.sha(new), 'changed_bytes': fields})
        after = p.fingerprint(original)
    p.need(before == after, 'original changed during independent check')
    p.need(seen == CHANGED_LBAS, 'missing declared changed sector')
    p.need(hashes[0].hexdigest() == p.IMAGE_HASH and hashes[1].hexdigest() == OUTPUT_HASH, 'whole-image hash mismatch')
    p.need(tail_hashes[0].digest() == tail_hashes[1].digest(), 'pregap/audio changed')
    for name, count in counts.items():
        p.need(count == p.APPROVED_REPLACEMENTS[name]['changed_bytes'], 'wrong changed-byte count')
    with p.read_regular(cue_path) as cue:
        cue_hash = p.sha(cue.read())
    p.need(cue_hash == p.CUE_HASH, 'CUE changed')
    return {'complete': True, 'scope': 'private trial copy, not runtime/distribution acceptance',
            'compared_sectors': p.IMAGE_SIZE // p.RAW, 'compared_bytes_per_image': p.IMAGE_SIZE,
            'original_sha256': hashes[0].hexdigest(), 'copy_sha256': hashes[1].hexdigest(),
            'cue_sha256': cue_hash, 'changed_sectors': rows, 'changed_payload_bytes': counts,
            'independent_edc_p_q_passed_original_and_output_changed_sectors': True,
            'all_other_sector_bytes_identical': True, 'original_unchanged_during_check': True,
            'audio_and_pregap_sha256': tail_hashes[0].hexdigest(),
            'audio_and_pregap_bytes': (p.IMAGE_SIZE // p.RAW - p.TRACK1_END) * p.RAW}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        report = verify(p.ROOT / 'private/inputs/disc/srw3.bin',
                        p.HOME / 'private/disc-copy-v3/srw3.bin', p.HOME / 'private/disc-copy-v3/srw3.cue')
        if args.report:
            p.write_json_fresh(args.report, report)
        print(json.dumps(report, indent=2, sort_keys=True))
    except (p.Rejected, OSError) as e:
        print(f'REJECTED: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
