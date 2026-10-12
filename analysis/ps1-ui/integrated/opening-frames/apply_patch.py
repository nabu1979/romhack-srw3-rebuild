#!/usr/bin/env python3
"""Apply one pinned, same-size integrated-opening-frames patch to a fresh private disc copy.

Standard-library-only, no emulator or external programs. Inputs are opened read-only.
The patch contains new bytes only. No original image, BIOS, save or CUE is bundled.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

SCHEMA = 'srw3-integrated-opening-frames-byte-patch-v1'
SOURCE_HASH = 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7'
TARGET_HASH = 'b6601c21660834f73426fae91face69429d24d188eae3be1e982686fabac1a4a'
PATCH_HASH = 'e57794ec481c0cb9247b5c9ed9ddcf0c543d37972866ceb038309f47582378b9'
IMAGE_SIZE = 579191760
RAW, DATA = 2352, 2048
CUE_SPEC = {'sha256': '461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0',
            'image_filename': 'srw3.bin', 'sector_size': RAW, 'track1_frames': 232605,
            'audio_index00': 232605, 'audio_index01': 232755}
CHANGED_LBAS = frozenset((230120, 230121, 230122, 230123, 230124, 230125, 230126, 230127, 230128, 230129, 230130, 230131, 230132, 230133, 230134, 230135, 230136, 230137, 230138, 230139, 230140, 230141, 230142, 230143, 230144, 230145, 230146, 230147, 230148, 230149, 230150, 230151, 230157, 230158, 230159, 230160, 230161, 230162, 230163, 230164, 230165, 230166, 230167, 230168, 230169, 230170, 230171, 230280, 230342, 230477, 230478, 232099))
SPAN_COUNT, NEW_BYTE_COUNT = 12147, 83398
MAX_PATCH_SIZE = 1000000
MAX_BLOCK = 1024 * 1024


class Rejected(ValueError):
    pass


def need(ok, why):
    if not ok:
        raise Rejected(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(f):
    s = os.fstat(f.fileno())
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def read_regular(path):
    path = Path(os.path.abspath(path))
    need(path.resolve() == path, 'symlink input path or parent refused')
    need(stat.S_ISREG(path.lstat().st_mode), 'input must be a regular file')
    fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    try:
        need(stat.S_ISREG(os.fstat(fd).st_mode), 'input must be a regular file')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def file_hash(f):
    f.seek(0)
    h = hashlib.sha256()
    for b in iter(lambda: f.read(MAX_BLOCK), b''):
        h.update(b)
    return h.hexdigest()


def fresh_path(path):
    path = Path(os.path.abspath(path))
    need(path.resolve() == path, 'symlink output path or parent refused')
    need(not path.exists() and not path.is_symlink(), 'fresh output only; existing paths/aliases refused')
    need(path.parent.is_dir(), 'output parent must already exist')
    return path


def keys(obj, expected):
    need(type(obj) is dict and set(obj) == set(expected), 'unexpected/missing object fields')


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def allowed_raw_offset(offset):
    lba, local = divmod(offset, RAW)
    if lba not in CHANGED_LBAS or local < 24:
        return False
    if local >= 2072:
        return True
    if lba == 232099:
        return (lba - 232093) * DATA + local - 24 in (12918, 12920, 12922, 12924, 12926, 12928)
    file_offset = (lba - 230042) * DATA + local - 24
    return any(lo <= file_offset < hi for lo, hi in [[161852, 265967], [161448, 161452], [161452, 161456], [161456, 161460], [161460, 161464], [161464, 161468], [161468, 161472], [161472, 161476], [161476, 161480], [161480, 161484], [161484, 161488], [161488, 161492], [161492, 161496], [161496, 161500], [161500, 161504], [161504, 161508], [161508, 161512], [161512, 161516], [161516, 161520], [161520, 161524], [161524, 161528], [161528, 161532], [161532, 161536], [161536, 161540], [161540, 161544], [161544, 161548], [161548, 161552], [161552, 161556], [161556, 161560], [161560, 161564], [161564, 161568], [161568, 161572], [161572, 161576], [161576, 161580], [161580, 161584], [161584, 161588], [161588, 161592], [161592, 161596], [161596, 161600], [161600, 161604], [161604, 161608], [161608, 161612], [161612, 161616], [161616, 161620], [161620, 161624], [161628, 161632], [161632, 161636], [161636, 161640], [161640, 161644], [161644, 161648], [161648, 161652], [161652, 161656], [161656, 161660], [161660, 161664], [161664, 161668], [161668, 161672], [161672, 161676], [161676, 161680], [161680, 161684], [161684, 161688], [161688, 161692], [161692, 161696], [161696, 161700], [161700, 161704], [161704, 161708], [161708, 161712], [161712, 161716], [161716, 161720], [161720, 161724], [161724, 161728], [161728, 161732], [489364, 489368], [489368, 489372], [615968, 615972], [615972, 615976], [892844, 893260]])


def validate_document(doc):
    keys(doc, ('schema', 'source', 'target', 'cue', 'spans'))
    need(doc['schema'] == SCHEMA, 'unknown patch schema')
    for name, digest in (('source', SOURCE_HASH), ('target', TARGET_HASH)):
        keys(doc[name], ('size', 'sha256'))
        need(type(doc[name]['size']) is int and doc[name]['size'] == IMAGE_SIZE, 'image size contract mismatch')
        need(type(doc[name]['sha256']) is str and doc[name]['sha256'] == digest, 'source/target hash contract mismatch')
    keys(doc['cue'], CUE_SPEC)
    for key, value in CUE_SPEC.items():
        need(type(doc['cue'][key]) is type(value) and doc['cue'][key] == value, 'CUE/track geometry contract mismatch')
    need(type(doc['spans']) is list and len(doc['spans']) == SPAN_COUNT, 'span count mismatch')
    result, end, count = [], -1, 0
    for row in doc['spans']:
        keys(row, ('offset', 'new_hex'))
        start, text = row['offset'], row['new_hex']
        need(type(start) is int and 0 <= start < IMAGE_SIZE, 'invalid span offset')
        need(type(text) is str and len(text) > 0 and len(text) % 2 == 0
             and re.fullmatch('[0-9a-f]+', text), 'invalid canonical new-byte hex')
        size = len(text) // 2
        need(start >= end and start + size <= IMAGE_SIZE, 'unordered/overlapping/out-of-bounds span')
        need(all(allowed_raw_offset(i) for i in range(start, start + size)), 'span outside approved payload/EDC/ECC positions')
        result.append((start, bytes.fromhex(text)))
        count += size
        end = start + size
    need(count == NEW_BYTE_COUNT, 'new-byte count mismatch')
    return result


def validate_patch_blob(blob):
    need(type(blob) is bytes and 0 < len(blob) <= MAX_PATCH_SIZE, 'patch size outside bounds')
    try:
        doc = json.loads(blob.decode('utf-8'), object_pairs_hook=no_duplicate_keys,
                         parse_constant=lambda _: (_ for _ in ()).throw(Rejected('nonfinite JSON number')))
    except (UnicodeError, json.JSONDecodeError) as e:
        raise Rejected('invalid JSON encoding') from e
    spans = validate_document(doc)
    need(sha(blob) == PATCH_HASH, 'patch file hash mismatch; no alternative patch accepted')
    return doc, spans


def apply(source_path, cue_path, patch_path, output_dir):
    """Validate all metadata before creating an output; reject every existing output."""
    out = fresh_path(output_dir)
    with read_regular(patch_path) as patch_file:
        need(identity(patch_file)[2] <= MAX_PATCH_SIZE, 'patch too large')
        blob = patch_file.read(MAX_PATCH_SIZE + 1)
    _, spans = validate_patch_blob(blob)
    with read_regular(cue_path) as cue_file:
        need(identity(cue_file)[2] <= 4096, 'unexpected CUE size')
        cue = cue_file.read()
    need(sha(cue) == CUE_SPEC['sha256'], 'source CUE hash mismatch')
    with read_regular(source_path) as source:
        before = identity(source)
        need(before[2] == IMAGE_SIZE, 'source image size mismatch')
        need(file_hash(source) == SOURCE_HASH, 'source hash mismatch, already-patched or wrong image')
        need(identity(source) == before, 'source changed during preflight')
        out.mkdir()  # Exclusive creation. Existing directories are never reused.
        source.seek(0)
        copied_source_hash, generated_hash = hashlib.sha256(), hashlib.sha256()
        cursor = 0
        with (out / 'srw3.bin').open('xb') as target:
            def copy_until(end):
                nonlocal cursor
                while cursor < end:
                    data = source.read(min(MAX_BLOCK, end - cursor))
                    need(data, 'source truncated during copy')
                    copied_source_hash.update(data); generated_hash.update(data)
                    target.write(data)
                    cursor += len(data)
            for offset, new in spans:
                copy_until(offset)
                old = source.read(len(new))
                need(len(old) == len(new), 'source truncated in patch span')
                need(all(a != b for a, b in zip(old, new)), 'patch contains unchanged bytes')
                copied_source_hash.update(old); generated_hash.update(new)
                target.write(new)
                cursor += len(new)
            copy_until(IMAGE_SIZE)
            need(not source.read(1), 'source grew during copy')
            target.flush(); os.fsync(target.fileno())
        need(copied_source_hash.hexdigest() == SOURCE_HASH and identity(source) == before,
             'source changed during generation')
        need(generated_hash.hexdigest() == TARGET_HASH, 'generated target hash mismatch')
        with read_regular(out / 'srw3.bin') as target:
            need(identity(target)[2] == IMAGE_SIZE and file_hash(target) == TARGET_HASH,
                 'written target size/hash mismatch')
        with (out / 'srw3.cue').open('xb') as target:
            target.write(cue); target.flush(); os.fsync(target.fileno())
        with read_regular(cue_path) as source_cue:
            need(source_cue.read() == cue, 'original CUE changed during generation')
        need(file_hash(source) == SOURCE_HASH and identity(source) == before, 'source hash changed after generation')
    need((out / 'srw3.cue').read_bytes() == cue, 'copied CUE mismatch')
    receipt = {'complete': True, 'schema': SCHEMA, 'source_sha256_before_and_after': SOURCE_HASH,
               'source_size': IMAGE_SIZE, 'target_sha256': TARGET_HASH, 'target_size': IMAGE_SIZE,
               'patch_sha256': PATCH_HASH, 'patch_size': len(blob), 'span_count': len(spans),
               'new_byte_count': NEW_BYTE_COUNT, 'cue_sha256': CUE_SPEC['sha256'],
               'cue_byte_identical': True, 'changed_lbas': sorted(CHANGED_LBAS),
               'image_layout_unchanged': True,
               'status': 'private distribution candidate; runtime/distribution acceptance is separate'}
    with (out / 'application-receipt.json').open('x', encoding='utf-8') as output:
        json.dump(receipt, output, indent=2, sort_keys=True); output.write('\n')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-bin', type=Path, required=True)
    parser.add_argument('--source-cue', type=Path, required=True)
    parser.add_argument('--patch', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    try:
        report = apply(args.source_bin, args.source_cue, args.patch, args.output_dir)
        print(json.dumps(report, indent=2, sort_keys=True))
    except (Rejected, OSError) as e:
        print(f'REJECTED: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
