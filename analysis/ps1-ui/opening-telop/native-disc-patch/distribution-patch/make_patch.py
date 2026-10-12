#!/usr/bin/env python3
"""Generate the one pinned private patch from original and accepted trial images."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import apply_patch as a


def build(source_path, target_path):
    spans, start, new_bytes, absolute = [], None, bytearray(), 0
    h0, h1 = hashlib.sha256(), hashlib.sha256()
    with a.read_regular(source_path) as source, a.read_regular(target_path) as target:
        before0, before1 = a.identity(source), a.identity(target)
        a.need(before0[2] == before1[2] == a.IMAGE_SIZE, 'input image size mismatch')
        while True:
            old = source.read(a.MAX_BLOCK)
            new = target.read(len(old))
            if not old:
                break
            a.need(len(new) == len(old), 'target truncated')
            h0.update(old); h1.update(new)
            if old == new:
                if start is not None:
                    spans.append({'offset': start, 'new_hex': new_bytes.hex()})
                    start = None; new_bytes.clear()
                absolute += len(old)
                continue
            for i, (x, y) in enumerate(zip(old, new)):
                if x != y:
                    if start is None:
                        start = absolute + i
                    new_bytes.append(y)
                elif start is not None:
                    spans.append({'offset': start, 'new_hex': new_bytes.hex()})
                    start = None; new_bytes.clear()
            absolute += len(old)
        if start is not None:
            spans.append({'offset': start, 'new_hex': new_bytes.hex()})
        a.need(not target.read(1), 'target has trailing data')
        a.need(a.identity(source) == before0 and a.identity(target) == before1, 'inputs changed during generation')
    a.need(h0.hexdigest() == a.SOURCE_HASH and h1.hexdigest() == a.TARGET_HASH, 'wrong/reversed input image hash')
    doc = {'schema': a.SCHEMA, 'source': {'sha256': a.SOURCE_HASH, 'size': a.IMAGE_SIZE},
           'target': {'sha256': a.TARGET_HASH, 'size': a.IMAGE_SIZE}, 'cue': a.CUE_SPEC, 'spans': spans}
    blob = (json.dumps(doc, indent=2, sort_keys=True) + '\n').encode()
    a.validate_patch_blob(blob)
    return blob


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-bin', type=Path, required=True)
    parser.add_argument('--target-bin', type=Path, required=True)
    parser.add_argument('--output-patch', type=Path, required=True)
    args = parser.parse_args()
    try:
        out = a.fresh_path(args.output_patch)
        blob = build(args.source_bin, args.target_bin)
        with out.open('xb') as f:
            f.write(blob)
        print(json.dumps({'patch_sha256': a.sha(blob), 'patch_size': len(blob),
                          'span_count': a.SPAN_COUNT, 'new_bytes_only': a.NEW_BYTE_COUNT}, indent=2))
    except (a.Rejected, OSError) as e:
        print(f'REJECTED: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
