#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Frozen phase65 function into a fresh disc copy. Default is read-only planning.

Only --generate writes EXE/BIN/CUE. No original file is ever opened for writing.
The preserved encoder CLIs and their historical apply functions are never used.
No emulator is imported or launched. Source contains no original game bytes.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import struct
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REVISION = '4099439b3a0b43a844a9874693a55290eb0daadd'
RAW, DATA = 2352, 2048
IMAGE_BYTES, EXE_BYTES, EXE_LBA = 579191760, 1230848, 230042
START, END, LOAD = 0x8007B598, 0x8007BC0C, 0x80010000
LO, HI = 0x6BD98, 0x6C40C
LBAS = frozenset((230257, 230258))
NAME = 'phase66-gm-diagnostic'
INPUT_HASHES = {
    'bin': 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7',
    'exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
    'cue': '20a837649d603c305ecdaca045c6a7d8e796f500880d5030a8e931ae8d147090',
}
FUNCTION_HASH = '92fd1e15d141cf3112f8c596836e2748ea399b8a80306763ec9230dcbe1b1a0c'
CANDIDATE_HASH = '8bc32a034d0a0823941939b6aab0a88cebea9a9e19a8dabe63f1777e470e69c1'
FREEZE_HASH = '12e26b3e4deb70fdb4987f6e618d2594c25ff09f1fb8fc204922610c9c07d5bd'
SOURCE_HASHES = {
    'sector_source': '250ef161562072a86f32e2edb5947d98e03e988b08a913104964073934ce331b',
    'reference_source': 'fffe7b1e80a07e20e5193e04c1b822ffe9d36fa135c36d0aae220213c6f49f42',
}
PHASE65_HASHES = {
    'generate_candidate.py': '4809ca657f24db18df57512881ce4d79aef1d105add89270395281b05afbe521',
    'compaction/replacements.py': '46ccf101ad590ce00d621b71ea998d08fde6b3b88af010a31466189f808a1bf7',
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def regular(path):
    path = Path(os.path.abspath(path))
    need(path.resolve(strict=True) == path, 'Input path contains a symlink')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        need(stat.S_ISREG(os.fstat(fd).st_mode), 'Input is not a regular file')
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


def digest(path):
    with regular(path) as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def identity(path):
    with regular(path) as source:
        s = os.fstat(source.fileno())
        return dict(sha256=hashlib.file_digest(source, 'sha256').hexdigest(),
                    bytes=s.st_size, device=s.st_dev, inode=s.st_ino,
                    mtime_ns=s.st_mtime_ns, ctime_ns=s.st_ctime_ns)


def read_bytes(path):
    with regular(path) as source:
        return source.read()


def source_pins(args):
    paths = {name: Path(getattr(args, name)).absolute() for name in INPUT_HASHES}
    paths.update({name: Path(getattr(args, name)).absolute() for name in SOURCE_HASHES})
    root = Path(args.phase65_root).absolute()
    paths['phase65/freeze-manifest.json'] = root / 'freeze-manifest.json'
    expected = dict(INPUT_HASHES, **SOURCE_HASHES)
    paths['media_builder'] = Path(__file__).resolve()
    expected['media_builder'] = digest(paths['media_builder'])
    expected['phase65/freeze-manifest.json'] = FREEZE_HASH
    need(digest(paths['phase65/freeze-manifest.json']) == FREEZE_HASH, 'Frozen phase65 manifest identity')
    frozen = json.loads(read_bytes(paths['phase65/freeze-manifest.json']))
    need(frozen['candidate']['sha256'] == CANDIDATE_HASH, 'Frozen candidate identity')
    for row in frozen['artifact_files']:
        relative = Path(row['path'])
        need(not relative.is_absolute() and '..' not in relative.parts, 'Invalid frozen source path')
        key = 'phase65/' + relative.as_posix()
        paths[key] = root / relative
        expected[key] = row['sha256']
    for relative, value in PHASE65_HASHES.items():
        need(expected.get('phase65/' + relative) == value, 'Frozen generator source mismatch')
    before = {name: identity(path) for name, path in paths.items()}
    for name, value in expected.items():
        need(before[name]['sha256'] == value, 'Source SHA-256 mismatch: ' + name)
    need(before['bin']['bytes'] == IMAGE_BYTES and before['exe']['bytes'] == EXE_BYTES,
         'Original input size mismatch')
    return paths, before, frozen


def unchanged(paths, before):
    after = {name: identity(path) for name, path in paths.items()}
    need(after == before, 'Protected source changed during operation')
    return True


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    need(spec is not None and spec.loader is not None, 'Cannot load pinned source')
    loaded = importlib.util.module_from_spec(spec)
    sys.modules[name] = loaded
    spec.loader.exec_module(loaded)
    return loaded


def encoders(sector_source, reference_source):
    need(digest(sector_source) == SOURCE_HASHES['sector_source'], 'Sector source identity')
    need(digest(reference_source) == SOURCE_HASHES['reference_source'], 'Reference source identity')
    production = module(sector_source, 'phase66_pinned_sector')
    previous = sys.modules.get('patch_disc')
    sys.modules['patch_disc'] = production
    try:
        independent = module(reference_source, 'phase66_pinned_reference')
    finally:
        if previous is None:
            sys.modules.pop('patch_disc', None)
        else:
            sys.modules['patch_disc'] = previous
    return production, independent


def bounded_exe(original, replacement):
    need(len(original) == EXE_BYTES and sha(original) == INPUT_HASHES['exe'], 'Original EXE identity')
    need(original[:8] == b'PS-X EXE', 'EXE signature')
    need(struct.unpack_from('<II', original, 24) == (LOAD, EXE_BYTES - DATA), 'EXE geometry')
    need(LO == DATA + START - LOAD and HI == DATA + END - LOAD, 'Function offset mapping')
    need(len(replacement) == END - START == 1652 and sha(replacement) == CANDIDATE_HASH,
         'Exact frozen 1652-byte candidate required')
    need(sha(original[LO:HI]) == FUNCTION_HASH, 'Original function identity')
    result = original[:LO] + replacement + original[HI:]
    need(len(result) == len(original) and result[:LO] == original[:LO]
         and result[HI:] == original[HI:], 'EXE outside-function mutation')
    need(sum(a != b for a, b in zip(original, result)) == 1211, 'Frozen changed-byte count')
    return result


def payload_bounds(lba):
    need(lba in LBAS, 'Undeclared changed sector')
    sector_exe_offset = (lba - EXE_LBA) * DATA
    return 24 + max(0, LO - sector_exe_offset), 24 + min(DATA, HI - sector_exe_offset)


def validate_changed_sector(old, new, lba, production, independent):
    need(len(old) == len(new) == RAW, 'Short changed sector')
    need(old[:24] == new[:24], 'Changed header or subheader')
    lo, hi = payload_bounds(lba)
    fields = dict(payload=0, edc=0, ecc_p=0, ecc_q=0)
    for offset, (a, b) in enumerate(zip(old, new)):
        if a == b:
            continue
        need(lo <= offset < hi or 2072 <= offset < RAW, 'Changed byte outside function/checksums')
        field = 'payload' if offset < 2072 else 'edc' if offset < 2076 else 'ecc_p' if offset < 2248 else 'ecc_q'
        fields[field] += 1
    need(fields['payload'] > 0, 'Declared candidate sector has no payload change')
    for sector in (old, new):
        production.validate_sector(sector, lba)
        need(independent.reference_sector(lba, sector[24:2072], sector[18]) == sector,
             'Independent EDC/P/Q mismatch')
    return dict(lba=lba, old_sha256=sha(old), new_sha256=sha(new),
                allowed_payload_raw_offsets=[lo, hi], changed_bytes=fields)


def embedded_exe(source, production):
    chunks = []
    for lba in range(EXE_LBA, EXE_LBA + EXE_BYTES // DATA):
        sector = production.read_sector(source, lba)
        need(len(sector) == RAW and sector[:12] == production.SYNC and sector[15] == 2
             and sector[16:20] == sector[20:24] and not sector[18] & 32, 'EXE sector geometry')
        chunks.append(sector[24:2072])
    return b''.join(chunks)


def full_stream_check(original, candidate, patches, production, independent,
                      expected_size=IMAGE_BYTES, expected_original_hash=INPUT_HASHES['bin']):
    need(set(patches) == LBAS, 'Exact two-sector patchset required')
    need(expected_size % RAW == 0 and expected_size > max(LBAS) * RAW, 'Invalid comparison length')
    original.seek(0)
    candidate.seek(0)
    old_hash, new_hash = hashlib.sha256(), hashlib.sha256()
    seen, rows = set(), []
    for lba in range(expected_size // RAW):
        old, new = original.read(RAW), candidate.read(RAW)
        need(len(old) == len(new) == RAW, 'Short BIN stream')
        need(new == patches.get(lba, old), 'Undeclared or unexpected BIN difference at ' + str(lba))
        old_hash.update(old)
        new_hash.update(new)
        if old != new:
            seen.add(lba)
            rows.append(validate_changed_sector(old, new, lba, production, independent))
    need(not original.read(1) and not candidate.read(1), 'Trailing BIN data')
    need(seen == LBAS, 'Exact changed sector set not observed')
    need(old_hash.hexdigest() == expected_original_hash, 'Original BIN changed while copying')
    return dict(original_sha256=old_hash.hexdigest(), output_sha256=new_hash.hexdigest(),
                compared_sectors=expected_size // RAW, changed_sectors=rows,
                all_undeclared_bytes_identical=True, headers_subheaders_unchanged=True,
                pregap_audio_unchanged=True, independent_edc_ecc_passed=True)


def fresh_output(path, protected):
    output = Path(os.path.abspath(path))
    need(output.resolve() == output, 'Output symlink or aliased parent')
    need(not os.path.lexists(output), 'Output must not already exist')
    need(output.parent.is_dir(), 'Output parent must already exist')
    for source in protected:
        source = Path(source).resolve(strict=True)
        need(output != source and output not in source.parents, 'Output contains a protected source')
    return output


def plan(args):
    paths, before, frozen = source_pins(args)
    p, reference = encoders(paths['sector_source'], paths['reference_source'])
    generator = module(paths['phase65/generate_candidate.py'], 'phase66_frozen_candidate')
    # Adapt only the documented input resolver. Source and generator body stay exact.
    def private_file(relative):
        need(relative == 'inputs/ps1-original.exe', 'Generator requested another private input')
        return paths['exe']
    generator.private_file = private_file
    generated = generator.generate()
    payload = generated['payload']
    need(generated['active_bytes'] == 1644 and generated['padding_bytes'] == 8,
         'Frozen candidate layout mismatch')
    original_exe = read_bytes(paths['exe'])
    candidate_exe = bounded_exe(original_exe, payload)
    original_cue = read_bytes(paths['cue'])
    old_file_line = b'FILE "ps1-original.bin" BINARY'
    new_file_line = ('FILE "' + NAME + '.bin" BINARY').encode('ascii')
    need(original_cue.count(old_file_line) == 1, 'Pinned original CUE FILE line')
    candidate_cue = original_cue.replace(old_file_line, new_file_line)
    need(candidate_cue.replace(new_file_line, old_file_line) == original_cue,
         'Only CUE basename may change')
    patches, rows = {}, []
    with regular(paths['bin']) as source:
        entries = p.iso_entries(source, set())
        need((entries['SLPS_025.30']['lba'], entries['SLPS_025.30']['size']) ==
             (EXE_LBA, EXE_BYTES), 'Original EXE ISO location')
        need((entries['SYSTEM.CNF']['lba'], entries['SYSTEM.CNF']['size']) == (230643, 61),
             'Original boot configuration location')
        need(sha(p.payload(source, 230643, 61)) ==
             '0480f482dba3c8f59f2f570924cb5e7328a35fd99e9c3c04eea46950fba8272c', 'Boot configuration identity')
        need(embedded_exe(source, p) == original_exe, 'Embedded EXE differs from original input')
        for lba in sorted(LBAS):
            old = p.read_sector(source, lba)
            new = bytearray(old)
            off = (lba - EXE_LBA) * DATA
            new[24:2072] = candidate_exe[off:off + DATA]
            patches[lba] = p.regenerated(new)
            rows.append(validate_changed_sector(old, patches[lba], lba, p, reference))
    need(sum(row['changed_bytes']['payload'] for row in rows) == 1211, 'Exact payload difference count')
    unchanged(paths, before)
    report = dict(schema='phase66-gm-diagnostic-media-v1',
        mode='READ_ONLY_PLAN', media_generated=False, emulator_launches=0,
        sources={k: dict(path=str(paths[k]), **v) for k, v in before.items()},
        encoder_repository_revision=REVISION, protected_sources_unchanged=True,
        phase65_freeze_sha256=FREEZE_HASH, phase65_saved_readback_gate_externally_required=True,
        function=dict(start=hex(START), end_exclusive=hex(END), bytes=1652,
                      original_sha256=FUNCTION_HASH, candidate_sha256=sha(payload),
                      active_bytes=1644, padding_bytes=8, changed_bytes=1211),
        exe=dict(bytes=len(candidate_exe), sha256=sha(candidate_exe), iso_path='SLPS_025.30;1',
                 lba=EXE_LBA, allowed_offsets=[LO, HI], outside_function_unchanged=True),
        cue=dict(sha256=sha(candidate_cue), only_file_basename_changed=True),
        sectors=rows, candidate_labels=generated['labels'], candidate_mapping=generated['mapping'],
        filenames={ext: NAME + '.' + ext for ext in ('bin', 'cue', 'exe')},
        iso_layout_unchanged=True, normal_boot_required=True,
        scope='Fixed-input diagnostic only; no arbitrary-state safety or native success claim')
    return dict(report=report, paths=paths, before=before, patches=patches,
                exe=candidate_exe, cue=candidate_cue, p=p, reference=reference)


def write_exclusive(path, data):
    with Path(path).open('xb') as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())


def generate_copy(prepared, output_path):
    paths, before = prepared['paths'], prepared['before']
    output = fresh_output(output_path, paths.values())
    unchanged(paths, before)
    output.mkdir(exist_ok=False)
    # No completion manifest exists until every validation below succeeds.
    target_bin = output / (NAME + '.bin')
    with regular(paths['bin']) as source, target_bin.open('xb') as target:
        for lba in range(IMAGE_BYTES // RAW):
            sector = source.read(RAW)
            need(len(sector) == RAW, 'Source truncated during copy')
            target.write(prepared['patches'].get(lba, sector))
        need(not source.read(1), 'Original grew during copy')
        target.flush()
        os.fsync(target.fileno())
    write_exclusive(output / (NAME + '.exe'), prepared['exe'])
    write_exclusive(output / (NAME + '.cue'), prepared['cue'])
    with regular(paths['bin']) as source, regular(target_bin) as candidate:
        proof = full_stream_check(source, candidate, prepared['patches'],
                                  prepared['p'], prepared['reference'])
        need(embedded_exe(candidate, prepared['p']) == prepared['exe'], 'Output embedded EXE mismatch')
        need(prepared['p'].iso_entries(source, set()) == prepared['p'].iso_entries(candidate, set()),
             'ISO directory metadata changed')
    need(read_bytes(output / (NAME + '.exe')) == prepared['exe'], 'Output EXE verification')
    need(read_bytes(output / (NAME + '.cue')) == prepared['cue'], 'Output CUE verification')
    unchanged(paths, before)
    report = dict(prepared['report'], mode='GENERATED_PRIVATE_DIAGNOSTIC', media_generated=True,
                  output_directory=str(output), whole_bin_verification=proof, complete=True)
    write_exclusive(output / 'media-manifest.json', (json.dumps(report, indent=2) + '\n').encode())
    return report


def parser():
    value = argparse.ArgumentParser(description=__doc__)
    value.add_argument('--exe', type=Path, required=True)
    value.add_argument('--bin', type=Path, required=True)
    value.add_argument('--cue', type=Path, required=True)
    value.add_argument('--phase65-root', type=Path, required=True)
    value.add_argument('--sector-source', type=Path, default=HERE / 'pinned/patch_disc.py')
    value.add_argument('--reference-source', type=Path, default=HERE / 'pinned/test_patch_disc.py')
    value.add_argument('--generate', action='store_true', help='Explicitly permit fresh EXE/BIN/CUE output')
    value.add_argument('--output', type=Path, help='Fresh directory; required only for --generate')
    value.add_argument('--report', type=Path, help='Optional fresh scalar-only JSON report')
    return value


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    if args.generate and args.output is None:
        cli.error('--generate requires --output')
    if not args.generate and args.output is not None:
        cli.error('--output requires explicit --generate; omit both for read-only planning')
    prepared = plan(args)
    report = generate_copy(prepared, args.output) if args.generate else prepared['report']
    if args.report:
        destination = fresh_output(args.report, prepared['paths'].values())
        write_exclusive(destination, (json.dumps(report, indent=2) + '\n').encode())
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as error:
        print('REJECTED: ' + str(error), file=sys.stderr)
        raise SystemExit(2)
