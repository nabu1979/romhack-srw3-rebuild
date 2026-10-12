#!/usr/bin/env python3
"""Fixed-input, same-extent SRW3 Mode 2/Form 1 patcher. Standard library only.

No game code is bundled. `inspect` is read-only; `plan` is read-only except its
optional fresh JSON report; `apply` creates a fresh private output directory.
See SOURCES.md for the media mathematics. Never use assertions for safety gates.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys

RAW, DATA = 2352, 2048
SYNC = b'\0' + b'\xff' * 10 + b'\0'
IMAGE_SIZE = 579191760
IMAGE_HASH = 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7'
CUE_HASH = '461661cc6297a2ea43aac8ecfebd3dcf6ef0547e452e142f641f11a198b84ba0'
TRACK1_END, AUDIO_START = 232605, 232755
TARGETS = {
    'SLPS_025.30': (230042, 1230848, 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'),
    'THIRD/3_SCE.BIN': (232093, 684344, '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'),
}
APPROVED_REPLACEMENTS = {
    'SLPS_025.30': {
        'sha256': '0fa3f38378764051d11dc105381bda3ad2836ee1e7699693a14262d65ecf2c30',
        'allowed_spans': ((892844, 893260),), 'changed_bytes': 323,
    },
    'THIRD/3_SCE.BIN': {
        'sha256': '64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5',
        'allowed_spans': tuple((i, i + 1) for i in (12918, 12920, 12922, 12924, 12926, 12928)),
        'changed_bytes': 6,
    },
}
CANDIDATE_REVISION = 'native-fastforward/candidate-copy-v3-private-trial'
CANDIDATE_APPLY_APPROVED = True
HOME = Path(__file__).resolve().parent
ROOT = HOME.parent.parent
FIELDS = {'payload': (24, 2072), 'edc': (2072, 2076), 'ecc_p': (2076, 2248), 'ecc_q': (2248, 2352)}


class Rejected(ValueError):
    pass


def need(ok, why):
    if not ok:
        raise Rejected(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hash_stream(f):
    f.seek(0)
    h = hashlib.sha256()
    for block in iter(lambda: f.read(1024 * 1024), b''):
        h.update(block)
    return h.hexdigest()


def fingerprint(f):
    s = os.fstat(f.fileno())
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def read_regular(path):
    """No symlink inputs, including symlink parent directories."""
    p = Path(os.path.abspath(path))
    need(p.resolve() == p, f'symlink/alias path rejected: {p.name}')
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        need(stat.S_ISREG(os.fstat(fd).st_mode), 'input is not a regular file')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def gf_mul(a, b):
    out = 0
    while b:
        if b & 1:
            out ^= a
        a <<= 1
        if a & 256:
            a ^= 0x11d
        b >>= 1
    return out


TIMES2 = tuple(gf_mul(x, 2) for x in range(256))
INV3 = next(x for x in range(256) if gf_mul(3, x) == 1)
DIV3 = tuple(gf_mul(x, INV3) for x in range(256))


def crc_table():
    result = []
    for value in range(256):
        for _ in range(8):
            value = (value >> 1) ^ (0xd8018001 if value & 1 else 0)
        result.append(value)
    return tuple(result)


CRC = crc_table()


def edc(data):
    value = 0
    for b in data:
        value = (value >> 8) ^ CRC[(value ^ b) & 255]
    return struct.pack('<I', value)


def rs_pair(values):
    """Solve the two Annex A parity-check equations, using Horner evaluation."""
    total = weighted = 0
    for value in values:
        total ^= value
        weighted = TIMES2[weighted] ^ value
    # Appending p,q must yield sum=0 and evaluation at alpha=2 equal to 0.
    p = DIV3[TIMES2[TIMES2[weighted]] ^ total]
    return p, p ^ total


def parity(data, columns, count, start_step, stride):
    need(len(data) == columns * count, 'invalid ECC source span')
    out = bytearray(columns * 2)
    for col in range(columns):
        start = (col // 2) * start_step + col % 2
        seq = (data[(start + i * stride) % len(data)] for i in range(count))
        out[col], out[col + columns] = rs_pair(seq)
    return bytes(out)


def regenerated(sector):
    need(len(sector) == RAW, 'short sector')
    s = bytearray(sector)
    s[2072:2076] = edc(s[16:2072])
    # XA excludes address and mode from ECC; on-disk header stays untouched.
    zero_head = b'\0' * 4 + s[16:2076]
    s[2076:2248] = parity(zero_head, 86, 24, 2, 86)
    s[2248:2352] = parity(zero_head + s[2076:2248], 52, 43, 86, 88)
    return bytes(s)


def address(lba):
    n = lba + 150
    values = (n // 4500, (n // 75) % 60, n % 75)
    need(0 <= lba and values[0] < 100, 'address out of range')
    return bytes((v // 10) * 16 + v % 10 for v in values)


def validate_sector(s, lba):
    need(len(s) == RAW, f'LBA {lba}: short sector')
    need(s[:12] == SYNC, f'LBA {lba}: sync')
    need(s[12:15] == address(lba), f'LBA {lba}: address')
    need(s[15] == 2, f'LBA {lba}: not Mode 2')
    need(s[16:20] == s[20:24], f'LBA {lba}: duplicated subheader mismatch')
    need(not s[18] & 0x20, f'LBA {lba}: Form 2 refused')
    need(s[16] == s[17] == s[19] == 0 and s[18] in (0x08, 0x09, 0x89),
         f'LBA {lba}: unexpected data subheader')
    expected = regenerated(s)
    for field in ('edc', 'ecc_p', 'ecc_q'):
        a, b = FIELDS[field]
        need(s[a:b] == expected[a:b], f'LBA {lba}: invalid {field}')
    return s[24:2072]


def read_sector(f, lba):
    need(0 <= lba < TRACK1_END, 'sector outside data track')
    f.seek(lba * RAW)
    return f.read(RAW)


def payload(f, lba, size, checked=None):
    need(0 < size <= IMAGE_SIZE, 'bad extent size')
    need(lba + (size + DATA - 1) // DATA <= TRACK1_END, 'extent outside data track')
    chunks = []
    for current in range(lba, lba + (size + DATA - 1) // DATA):
        chunks.append(validate_sector(read_sector(f, current), current))
        if checked is not None:
            checked.add(current)
    return b''.join(chunks)[:size]


def both(b, offset, width):
    need(offset + width * 2 <= len(b), 'short both-endian number')
    little = int.from_bytes(b[offset:offset + width], 'little')
    big = int.from_bytes(b[offset + width:offset + width * 2], 'big')
    need(little == big, 'both-endian disagreement')
    return little


def record(r):
    need(len(r) >= 34 and r[0] == len(r) and len(r) % 2 == 0, 'malformed directory record')
    need(r[1] == 0 and r[26:28] == b'\0\0', 'extended/interleaved extent refused')
    need(not r[25] & 0x80, 'multiple extent refused')
    need(r[25] in (0, 2), 'unsupported directory flags')
    need(both(r, 28, 2) == 1, 'foreign volume sequence')
    n = r[32]
    need(n > 0 and 33 + n <= len(r), 'invalid directory identifier')
    if n % 2 == 0:
        need(33 + n < len(r) and r[33 + n] == 0, 'directory identifier padding')
    return {'id': r[33:33 + n], 'lba': both(r, 2, 4), 'size': both(r, 10, 4), 'directory': r[25] == 2}


def directory_records(data):
    records = []
    pos = 0
    while pos < len(data):
        size = data[pos]
        if not size:
            end = min(((pos // DATA) + 1) * DATA, len(data))
            need(not any(data[pos:end]), 'nonzero directory tail')
            pos = end
            continue
        need(pos % DATA + size <= DATA and pos + size <= len(data), 'record crosses sector')
        records.append(record(data[pos:pos + size]))
        pos += size
    return records


def iso_entries(f, checked):
    pvd = payload(f, 16, DATA, checked)
    need(pvd[:7] == b'\1CD001\1', 'missing ISO9660 PVD')
    need(pvd[8:40].rstrip() == b'PLAYSTATION' and pvd[40:72].rstrip() == b'SLPS_02530', 'wrong ISO identity')
    need(both(pvd, 80, 4) == IMAGE_SIZE // RAW and both(pvd, 128, 2) == DATA, 'wrong ISO geometry')
    term = payload(f, 17, DATA, checked)
    need(term[:7] == b'\xffCD001\1', 'unexpected descriptor set')
    root = record(pvd[156:156 + pvd[156]])
    need(root['directory'] and root['id'] == b'\0' and (root['lba'], root['size']) == (22, DATA), 'unexpected root')
    found, seen_dirs = {}, set()

    def walk(d, parent, prefix):
        loc = (d['lba'], d['size'])
        need(loc not in seen_dirs and len(seen_dirs) < 32, 'directory alias/cycle')
        seen_dirs.add(loc)
        need(d['size'] % DATA == 0, 'partial directory extent')
        rows = directory_records(payload(f, *loc, checked))
        need(len(rows) >= 2 and rows[0]['id'] == b'\0' and rows[1]['id'] == b'\1', 'missing dot directory records')
        for row, expected in ((rows[0], d), (rows[1], parent)):
            need(row['directory'] and (row['lba'], row['size']) == (expected['lba'], expected['size']), 'dot directory mismatch')
        for row in rows[2:]:
            try:
                name = row['id'].decode('ascii')
            except UnicodeDecodeError as e:
                raise Rejected('non-ASCII directory name') from e
            if row['directory']:
                need(re.fullmatch(r'[A-Z0-9_]+', name), 'unsupported directory name')
            else:
                need(re.fullmatch(r'[A-Z0-9_.]+;1', name), 'unsupported file version/name')
                name = name[:-2]
            path = prefix + name
            need(path not in found, 'duplicate/multiple-extent path')
            need(row['size'] > 0 and row['lba'] > 17, 'invalid extent')
            need(row['lba'] + (row['size'] + DATA - 1) // DATA <= IMAGE_SIZE // RAW, 'extent beyond image')
            found[path] = row
            if row['directory']:
                walk(row, d, path + '/')
    walk(root, root, '')
    for name, (lba, size, _) in TARGETS.items():
        row = found.get(name)
        need(row is not None and not row['directory'] and (row['lba'], row['size']) == (lba, size), f'wrong/missing target {name}')
        end = lba + (size + DATA - 1) // DATA
        for other, r in found.items():
            if other != name:
                o_end = r['lba'] + (r['size'] + DATA - 1) // DATA
                need(end <= r['lba'] or o_end <= lba, f'target aliases extent {other}')
    return found


def check_cue(cue_bytes):
    need(sha(cue_bytes) == CUE_HASH, 'original CUE hash mismatch')


def inspect_source(f, cue_bytes, extracted):
    before = fingerprint(f)
    need(before[2] == IMAGE_SIZE, 'original image length mismatch')
    need(hash_stream(f) == IMAGE_HASH, 'original image hash mismatch')
    check_cue(cue_bytes)
    checked = set()
    entries = iso_entries(f, checked)
    originals, files = {}, []
    for name, (lba, size, digest) in TARGETS.items():
        original = payload(f, lba, size, checked)
        need(sha(original) == digest, f'ISO payload hash mismatch {name}')
        with read_regular(extracted[name]) as ext:
            need(fingerprint(ext)[2] == size, f'extracted length mismatch {name}')
            need(ext.read() == original, f'extracted payload differs {name}')
        originals[name] = original
        files.append({'iso_path': name, 'lba': lba, 'size': size, 'sha256': digest,
                      'validated_sectors': (size + DATA - 1) // DATA})
    need(fingerprint(f) == before, 'original changed during inspection')
    return originals, {'original_sha256': IMAGE_HASH, 'original_size': IMAGE_SIZE,
        'cue_sha256': CUE_HASH, 'iso_entry_count': len(entries), 'files': files,
        'validated_sector_count': len(checked), 'checked_lbas': sorted(checked),
        'track1_frames': TRACK1_END, 'audio_index00': TRACK1_END, 'audio_index01': AUDIO_START,
        'raw_sector_integrity_scope': 'ISO descriptor/directory and both complete target extents; not all data sectors'}


def changed_ranges(old, new):
    need(len(old) == len(new), 'range inputs differ in length')
    ranges, start = [], None
    for i, (a, b) in enumerate(zip(old, new)):
        if a != b and start is None:
            start = i
        elif a == b and start is not None:
            ranges.append([start, i])
            start = None
    if start is not None:
        ranges.append([start, len(old)])
    return ranges


def plan_patch(f, originals, replacements):
    need(set(replacements) == set(TARGETS), 'exactly the two fixed replacement files required')
    patched, rows, file_rows = {}, [], []
    for name, (lba, size, _) in TARGETS.items():
        new = replacements[name]
        need(len(new) == size, f'replacement length differs: {name}')
        approved = APPROVED_REPLACEMENTS[name]
        need(sha(new) == approved['sha256'], f'replacement is not the pinned native candidate: {name}')
        ranges = changed_ranges(originals[name], new)
        need(ranges, f'unchanged replacement refused: {name}')
        need(sum(b - a for a, b in ranges) == approved['changed_bytes'], f'unexpected changed-byte count: {name}')
        for a, b in ranges:
            need(any(lo <= a and b <= hi for lo, hi in approved['allowed_spans']),
                 f'replacement changes bytes outside approved native spans: {name}')
        file_rows.append({'iso_path': name, 'size': size, 'old_sha256': sha(originals[name]),
                          'new_sha256': sha(new), 'changed_file_ranges': ranges,
                          'changed_payload_bytes': sum(b - a for a, b in ranges)})
        for off in range(0, size, DATA):
            end = min(off + DATA, size)
            if new[off:end] == originals[name][off:end]:
                continue
            current = lba + off // DATA
            old = read_sector(f, current)
            validate_sector(old, current)
            s = bytearray(old)
            s[24:24 + end - off] = new[off:end]
            candidate = regenerated(s)
            validate_sector(candidate, current)
            need(candidate[:24] == old[:24], 'header/subheader changed')
            need(candidate[24 + end - off:2072] == old[24 + end - off:2072], 'file-tail padding changed')
            need(current not in patched, 'overlapping replacement sectors')
            patched[current] = candidate
            field_rows = {}
            for field, (a, b) in FIELDS.items():
                field_rows[field] = {'old_sha256': sha(old[a:b]), 'new_sha256': sha(candidate[a:b]),
                                     'changed_bytes': sum(x != y for x, y in zip(old[a:b], candidate[a:b]))}
            rows.append({'lba': current, 'iso_path': name, 'old_sha256': sha(old),
                         'new_sha256': sha(candidate), 'header_subheader_sha256': sha(old[:24]),
                         'changed_raw_ranges': changed_ranges(old, candidate), 'fields': field_rows})
    return patched, {'candidate_revision': CANDIDATE_REVISION, 'replacements': file_rows, 'changed_sectors': rows,
                     'changed_sector_count': len(rows), 'payload_or_edc_ecc_only': True}


def verify_streams(original, output, patches):
    """Full byte comparison against original plus the exact planned sectors."""
    original.seek(0); output.seek(0)
    old_hash, new_hash = hashlib.sha256(), hashlib.sha256()
    seen, lba = set(), 0
    while True:
        old = original.read(RAW)
        new = output.read(RAW)
        if not old:
            need(not new, 'output has trailing bytes')
            break
        need(len(old) == RAW and len(new) == RAW, 'truncated image')
        expected = patches.get(lba, old)
        need(new == expected, f'output byte mismatch at LBA {lba}')
        if lba in patches:
            need(old != new, 'declared changed sector unchanged')
            need(old[:24] == new[:24], 'output header/subheader changed')
            validate_sector(new, lba)
            seen.add(lba)
        old_hash.update(old); new_hash.update(new)
        lba += 1
    need(seen == set(patches), 'missing declared sectors')
    return {'original_sha256': old_hash.hexdigest(), 'output_sha256': new_hash.hexdigest(),
            'all_sector_comparison_passed': True, 'compared_sectors': lba,
            'changed_sectors': sorted(seen), 'all_undeclared_bytes_identical': True}


def fresh_path(path):
    p = Path(os.path.abspath(path))
    need(p.resolve() == p and HOME in p.parents, 'output must be under patcher directory without aliases')
    need(not p.exists() and not p.is_symlink(), 'fresh output only; destination already exists')
    need(p.parent.is_dir(), 'output parent must already exist')
    return p


def write_json_fresh(path, data):
    p = fresh_path(path)
    with p.open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write('\n')


def validate_patchset(f, patches):
    # The apply helper also validates its caller; it does not trust a supplied map.
    originals, replacements, owned = {}, {}, set()
    for name, (start, size, digest) in TARGETS.items():
        old = payload(f, start, size)
        need(sha(old) == digest, 'patchset original payload mismatch')
        new = bytearray(old)
        for off in range(0, size, DATA):
            lba = start + off // DATA
            if lba not in patches:
                continue
            owned.add(lba)
            end = min(off + DATA, size)
            sector = patches[lba]
            original_sector = read_sector(f, lba)
            validate_sector(sector, lba)
            need(sector[:24] == original_sector[:24], 'patchset changes header/subheader')
            need(sector[24 + end - off:2072] == original_sector[24 + end - off:2072], 'patchset changes file padding')
            new[off:end] = sector[24:24 + end - off]
        originals[name], replacements[name] = old, bytes(new)
    need(owned == set(patches), 'patchset changes an undeclared file/sector')
    derived, _ = plan_patch(f, originals, replacements)
    need(derived == patches, 'patchset differs from fixed native plan')


def apply_fresh(f, cue_bytes, patches, output_dir, manifest):
    need(CANDIDATE_APPLY_APPROVED, 'candidate not approved for disc generation')
    out = fresh_path(output_dir)
    before = fingerprint(f)
    need(before[2] == IMAGE_SIZE and hash_stream(f) == IMAGE_HASH, 'source changed before copy')
    check_cue(cue_bytes)
    validate_patchset(f, patches)
    out.mkdir()  # Exclusive: never copy into an existing directory.
    image = out / 'srw3.bin'
    with image.open('xb') as dest:
        f.seek(0)
        for lba in range(IMAGE_SIZE // RAW):
            old = f.read(RAW)
            need(len(old) == RAW, 'source truncated during copy')
            dest.write(patches.get(lba, old))
        dest.flush(); os.fsync(dest.fileno())
    with (out / 'srw3.cue').open('xb') as dest:
        dest.write(cue_bytes)
        dest.flush(); os.fsync(dest.fileno())
    with image.open('rb') as dest:
        proof = verify_streams(f, dest, patches)
        proof['output_payload_sha256'] = {}
        iso_entries(dest, set())
        for name, (lba, size, _) in TARGETS.items():
            digest = sha(payload(dest, lba, size))
            need(digest == APPROVED_REPLACEMENTS[name]['sha256'], f'output payload hash mismatch: {name}')
            proof['output_payload_sha256'][name] = digest
    need(proof['original_sha256'] == IMAGE_HASH and fingerprint(f) == before, 'source changed during copy')
    need((out / 'srw3.cue').read_bytes() == cue_bytes, 'output CUE differs')
    manifest = dict(manifest, verification=proof, original_unchanged_after=True, complete=True)
    write_json_fresh(out / 'patch-manifest.json', manifest)
    return manifest


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('inspect', 'plan', 'apply'))
    p.add_argument('--original', type=Path, default=ROOT / 'private/inputs/disc/srw3.bin')
    p.add_argument('--cue', type=Path, default=ROOT / 'private/inputs/disc/srw3.cue')
    p.add_argument('--extracted-exe', type=Path, default=ROOT / 'private/inputs/ps1-extracted/boot.exe')
    p.add_argument('--extracted-sce', type=Path, default=ROOT / 'private/inputs/ps1-extracted/3_SCE.BIN')
    p.add_argument('--replacement-exe', type=Path)
    p.add_argument('--replacement-sce', type=Path)
    p.add_argument('--expect-exe-sha256')
    p.add_argument('--expect-sce-sha256')
    p.add_argument('--output-dir', type=Path)
    p.add_argument('--report', type=Path)
    args = p.parse_args(argv)
    try:
        with read_regular(args.cue) as cue:
            cue_bytes = cue.read()
        extracted = dict(zip(TARGETS, (args.extracted_exe, args.extracted_sce)))
        with read_regular(args.original) as source:
            originals, manifest = inspect_source(source, cue_bytes, extracted)
            manifest['schema'] = 'srw3-fixed-extent-patch-v1'
            manifest['action'] = args.action
            manifest['patcher_sha256'] = sha(Path(__file__).read_bytes())
            manifest['candidate_contract'] = APPROVED_REPLACEMENTS
            manifest['candidate_apply_approved'] = CANDIDATE_APPLY_APPROVED
            manifest['scope'] = 'private experimental disc copy; no distribution or runtime acceptance claim'
            if args.action != 'inspect':
                replacements = {}
                for name, path, digest in zip(TARGETS,
                        (args.replacement_exe, args.replacement_sce),
                        (args.expect_exe_sha256, args.expect_sce_sha256)):
                    need(path and digest and re.fullmatch(r'[0-9a-f]{64}', digest), 'replacement path and reviewed SHA256 required')
                    with read_regular(path) as replacement:
                        need(fingerprint(replacement)[2] == TARGETS[name][1], f'replacement length differs: {name}')
                        new = replacement.read()
                    need(sha(new) == digest, f'replacement hash mismatch: {name}')
                    replacements[name] = new
                patches, planned = plan_patch(source, originals, replacements)
                manifest.update(planned)
                if args.action == 'apply':
                    need(args.output_dir is not None, 'fresh output directory required')
                    manifest = apply_fresh(source, cue_bytes, patches, args.output_dir, manifest)
            need(hash_stream(source) == IMAGE_HASH, 'source hash changed after operation')
            manifest['original_unchanged_after'] = True
        if args.report:
            write_json_fresh(args.report, manifest)
        print(json.dumps(manifest, indent=2, sort_keys=True))
    except (Rejected, OSError) as e:
        print(f'REJECTED: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
