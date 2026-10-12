# SPDX-License-Identifier: MIT
"""Bridge five native body-block captures to independently reviewed old pixels.

No image is exported. Exact pixel equality proves that the previously viewed
representatives are unchanged; this is not a fresh all-frame readability claim.
"""
import collections
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent / 'native-fastforward/private/native-held-v3'
OLD = HERE.parent / 'fastforward-prototype/private/candidate-r1-held'
REPRESENTATIVES = {
    53: (591, 224, 63, '4a11018c87cde8063663a8d446c7c8f93d99ad157ad9606e71f891a812f68032'),
    54: (1311, 192, 80, 'bd02f0e23d5d77dec8ad12bdacb3d708df57e1120c6e5a0759610fc09f51022e'),
    55: (1791, 192, 64, 'edaa868be35ee68703318902f9f8760ba717ca8fbc63de7f1b68edaa1112a4db'),
    56: (2031, 256, 112, 'cce64da0e544968b3af32c39e59ebc710d958d54b98563a200eb231ccd376a40'),
    57: (2631, 208, 48, '5ed12d16ee279436f6ec8746951c5d2916f8968e25afdbe60d2490efd915d057'),
}


def need(ok, text):
    if not ok: raise ValueError(text)


def sha(raw): return hashlib.sha256(raw).hexdigest()


def inspect():
    manifest = json.loads((NATIVE / 'run.json').read_text())
    raw = (NATIVE / 'draws.bin').read_bytes()
    need(raw and len(raw) % 64 == 0 and sha(raw) == manifest['output_sha256']['draws.bin'], 'Complete original draw evidence')
    by_shape = collections.defaultdict(list)
    for offset in range(0, len(raw), 64):
        frame, tick, logical, index = struct.unpack_from('<4I', raw, offset)
        obj = raw[offset + 16:offset + 64]
        shape = struct.unpack_from('<H', obj, 22)[0]
        if shape not in REPRESENTATIVES: continue
        x, y = struct.unpack_from('<hh', obj, 8)
        width, height = struct.unpack_from('<hh', obj, 16)
        need(struct.unpack_from('<I', obj)[0] == 0 and x == 32, 'Body direct sprite flags/position')
        need((width, height) == REPRESENTATIVES[shape][1:3], 'Body dimensions')
        need(struct.unpack_from('<II', obj, 36) == (4096, 4096), 'Body scale')
        by_shape[shape].append({'frame': frame, 'tick': tick, 'logical': logical, 'index': index,
                                'rectangle': [x, y, width, height]})
    need(list(by_shape) == [53, 54, 55, 56, 57], 'All body blocks drawn in original order')
    result = []
    for shape, (frame, width, height, digest) in REPRESENTATIVES.items():
        name = f'frame-{frame:05d}'
        pixels, old = (NATIVE / (name + '.pixels')).read_bytes(), (OLD / (name + '.pixels')).read_bytes()
        meta = json.loads((NATIVE / (name + '.json')).read_text())
        need(sha(pixels) == sha(old) == digest == manifest['output_sha256'][name + '.pixels'] and pixels == old,
             'Native pixels exactly match independently reviewed representative')
        need(len(pixels) == 320 * 232 * 2 and meta['frame'] == frame and (meta['width'], meta['height'], meta['bpp']) == (320, 232, 0), 'Capture completeness')
        candidates = [r for r in by_shape[shape] if r['tick'] == meta['tick']]
        need(len(candidates) == 1, 'Representative corresponds to one actual native draw')
        r = candidates[0]; x, y, w, h = r['rectangle']
        need(r['frame'] == frame - 1 and 32 <= x and x + w <= 288 and 44 <= y and y + h <= 196,
             'Representative is entirely inside conservative central rectangle')
        result.append({'shape': shape, 'capture_frame': frame, **r, 'pixels_sha256': digest,
                       'exact_equality_to_previously_viewed_pixels': True,
                       'body_draw_records': len(by_shape[shape])})
    return {'status': 'PASS', 'audit_source_sha256': sha(Path(__file__).read_bytes()), 'native_body_representatives': result,
            'scope': 'Five exact-pixel bridges to previously independently viewed body blocks; no new screenshot or game payload exported; not all-frame readability or audio validation'}


if __name__ == '__main__': print(json.dumps(inspect(), indent=2))
