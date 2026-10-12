#!/usr/bin/env python3
"""Read-only, independently implemented raw CD / ISO candidate audit.

No producer helper imports, ROM constants, raw patch data, or encoded assets.
The only writes are aggregate JSON evidence selected with --output. EDC uses
bit-at-a-time reflected CRC. ECC is checked by two Reed-Solomon syndromes,
not by reproducing a producer's parity-generation recurrence or lookup tables.
Explicit exceptions are used throughout, so python -O retains every check.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

RAW = 2352
USER = 2048
TOTAL = 246255
PAYLOAD = 24


class AuditFailure(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise AuditFailure(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stamp(path):
    s = path.stat()
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def crc_edc(data):
    value = 0
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xD8018001 if value & 1 else 0)
    return value


def times_alpha(value):
    value <<= 1
    return value ^ 0x11D if value & 0x100 else value


def failed_codewords(source, major_count, minor_count, major_mult,
                     minor_inc, parity):
    """Check c(1) == c(alpha) == 0 for each full systematic RS codeword.

    Field polynomial: x^8+x^4+x^3+x^2+1. Each interleaved data codeword
    is followed by its first and second parity symbols. Horner evaluation
    directly checks the two parity equations. This routine never encodes.
    """
    require(len(source) == major_count * minor_count, 'bad ECC dimensions')
    require(len(parity) == major_count * 2, 'bad ECC parity dimensions')
    failures = []
    for major in range(major_count):
        position = (major // 2) * major_mult + major % 2
        at_one = at_alpha = 0
        for _ in range(minor_count):
            symbol = source[position]
            at_one ^= symbol
            at_alpha = times_alpha(at_alpha) ^ symbol
            position = (position + minor_inc) % len(source)
        for symbol in (parity[major], parity[major + major_count]):
            at_one ^= symbol
            at_alpha = times_alpha(at_alpha) ^ symbol
        if at_one or at_alpha:
            failures.append(major)
    return failures


def integrity(sector):
    require(len(sector) == RAW, 'short sector for integrity check')
    # For Mode 2 Form 1, the four address/mode bytes are zero for ECC only.
    source = bytes(4) + sector[16:2248]
    edc = crc_edc(sector[16:2072])
    stored = int.from_bytes(sector[2072:2076], 'little')
    p = failed_codewords(source[:2064], 86, 24, 2, 86, sector[2076:2248])
    q = failed_codewords(source[:2236], 52, 43, 86, 88, sector[2248:2352])
    return {'edc_ok': edc == stored, 'edc_stored': stored,
            'edc_calculated': edc, 'p_failed_codewords': p,
            'q_failed_codewords': q}


def check_sector(lba, original, candidate, expected_lbas,
                 exe_lba, original_exe, candidate_exe):
    errors = []
    if original != candidate and lba not in expected_lbas:
        errors.append('undeclared_sector_change')
    if lba not in expected_lbas:
        return errors, None
    if original[:24] != candidate[:24]:
        errors.append('header_or_subheader_change')
    start = (lba - exe_lba) * USER
    extent = min(USER, len(candidate_exe) - start)
    if extent <= 0:
        errors.append('outside_exe_extent')
        return errors, None
    if original[24:24 + extent] != original_exe[start:start + extent]:
        errors.append('original_exe_payload_mismatch')
    if candidate[24:24 + extent] != candidate_exe[start:start + extent]:
        errors.append('candidate_exe_payload_mismatch')
    if original[24 + extent:2072] != candidate[24 + extent:2072]:
        errors.append('file_padding_change')
    checked = {}
    for label, sector in [('original', original), ('candidate', candidate)]:
        if (sector[:12] != bytes([0] + [255] * 10 + [0]) or
                sector[15] != 2 or sector[16:20] != sector[20:24] or
                sector[18] & 0x20):
            errors.append(label + '_not_mode2_form1')
        results = integrity(sector)
        checked[label] = results
        if not results['edc_ok']:
            errors.append(label + '_edc_mismatch')
        if results['p_failed_codewords']:
            errors.append(label + '_ecc_p_mismatch')
        if results['q_failed_codewords']:
            errors.append(label + '_ecc_q_mismatch')
    return errors, checked


def both_endian(data, position, width):
    a = int.from_bytes(data[position:position + width], 'little')
    b = int.from_bytes(data[position + width:position + 2 * width], 'big')
    require(a == b, 'ISO dual-endian field differs')
    return a


def read_logical(handle, lba, size):
    result = bytearray()
    for sector_number in range(lba, lba + (size + USER - 1) // USER):
        handle.seek(sector_number * RAW)
        sector = handle.read(RAW)
        require(len(sector) == RAW, 'short ISO sector')
        require(sector[15] == 2 and not sector[18] & 0x20,
                'ISO metadata / EXE is not Mode 2 Form 1')
        result.extend(sector[24:2072])
    return bytes(result[:size])


def read_iso(path):
    with path.open('rb') as handle:
        pvd = read_logical(handle, 16, USER)
        require(pvd[:7] == b'\x01CD001\x01', 'invalid ISO primary descriptor')
        require(both_endian(pvd, 128, 2) == USER, 'unexpected ISO block size')
        require(both_endian(pvd, 80, 4) == TOTAL, 'unexpected volume blocks')
        root = pvd[156:156 + pvd[156]]
        root_lba = both_endian(root, 2, 4)
        root_size = both_endian(root, 10, 4)
        entries, visited = [], set()

        def walk(lba, size, prefix):
            require((lba, size) not in visited, 'duplicate directory / cycle')
            visited.add((lba, size))
            directory = read_logical(handle, lba, size)
            position = 0
            while position < size:
                length = directory[position]
                if not length:
                    position = (position // USER + 1) * USER
                    continue
                require(length >= 34 and position + length <= size,
                        'invalid directory record length')
                require(position // USER == (position + length - 1) // USER,
                        'directory record crosses logical block')
                record = directory[position:position + length]
                position += length
                name_bytes = record[33:33 + record[32]]
                require(len(name_bytes) == record[32], 'short ISO name')
                if name_bytes in (b'\0', b'\1'):
                    continue
                name = name_bytes.decode('ascii')
                extent = both_endian(record, 2, 4)
                byte_count = both_endian(record, 10, 4)
                flags = record[25]
                require(not flags & 0x80, 'unsupported multi-extent entry')
                require(record[1] == 0 and record[26:28] == bytes(2),
                        'unsupported extended attributes / interleaving')
                require(extent + (byte_count + USER - 1) // USER <= TOTAL,
                        'ISO file outside disc')
                entry = {'path': prefix + name, 'lba': extent,
                         'bytes': byte_count, 'sectors': (byte_count + USER - 1) // USER,
                         'directory': bool(flags & 2)}
                entries.append(entry)
                if flags & 2:
                    walk(extent, byte_count, prefix + name + '/')

        walk(root_lba, root_size, '')
        return {'volume_blocks': TOTAL, 'logical_block_bytes': USER,
                'root_lba': root_lba, 'root_bytes': root_size,
                'directory_count_including_root': len(visited), 'entries': entries}


def parse_cue(text):
    tracks = []
    file_count = 0
    for line in text.splitlines():
        line = line.strip()
        match = re.fullmatch(r'FILE "([^"\n]+)" BINARY', line)
        if match:
            file_count += 1
            require(match[1] == 'srw3.bin', 'unexpected CUE image name')
            continue
        match = re.fullmatch(r'TRACK (\d+) (MODE2/2352|AUDIO)', line)
        if match:
            tracks.append({'number': int(match[1]), 'mode': match[2], 'indexes': {}})
            continue
        match = re.fullmatch(r'INDEX (\d+) (\d+):(\d+):(\d+)', line)
        if match:
            require(bool(tracks), 'CUE index before track')
            index, minute, second, frame = map(int, match.groups())
            require(second < 60 and frame < 75, 'invalid CUE timestamp')
            require(str(index) not in tracks[-1]['indexes'], 'duplicate CUE index')
            tracks[-1]['indexes'][str(index)] = (minute * 60 + second) * 75 + frame
            continue
        require(not line, 'unsupported CUE statement')
    require(file_count == 1 and len(tracks) == 2, 'unexpected CUE topology')
    require(tracks[0] == {'number': 1, 'mode': 'MODE2/2352', 'indexes': {'1': 0}},
            'unexpected first track')
    require(tracks[1]['number'] == 2 and tracks[1]['mode'] == 'AUDIO' and
            set(tracks[1]['indexes']) == {'0', '1'}, 'unexpected second track')
    pregap, audio = (tracks[1]['indexes'][str(i)] for i in (0, 1))
    require(0 < pregap < audio < TOTAL, 'CUE boundaries outside disc')
    return tracks, pregap, audio


def exact_exe(extracted, standalone):
    require(extracted == standalone, 'ISO EXE and standalone EXE differ')


def negative_controls(samples, changed_lba, untouched_lba, expected_lbas,
                      exe_lba, original_exe, candidate_exe, extracted):
    results = []
    specifications = [
        ('undeclared_sector', untouched_lba, 24, 'undeclared_sector_change'),
        ('payload', changed_lba, 24, 'candidate_exe_payload_mismatch'),
        ('header', changed_lba, 12, 'header_or_subheader_change'),
        ('subheader', changed_lba, 16, 'header_or_subheader_change'),
        ('edc', changed_lba, 2072, 'candidate_edc_mismatch'),
        ('ecc_p', changed_lba, 2076, 'candidate_ecc_p_mismatch'),
        ('ecc_q', changed_lba, 2248, 'candidate_ecc_q_mismatch'),
    ]
    for name, lba, offset, required_error in specifications:
        original, candidate = samples[lba]
        mutated = bytearray(candidate)
        mutated[offset] ^= 1
        errors, _ = check_sector(lba, original, bytes(mutated), expected_lbas,
                                exe_lba, original_exe, candidate_exe)
        require(required_error in errors, 'missed negative control: ' + name)
        results.append({'name': name, 'mutation_bytes': 1, 'lba': lba,
                        'sector_offset': offset, 'detected': True, 'errors': errors})
    mutated = bytearray(candidate_exe)
    mutated[0] ^= 1
    caught = False
    try:
        exact_exe(extracted, mutated)
    except AuditFailure:
        caught = True
    require(caught, 'missed standalone EXE mismatch control')
    results.append({'name': 'standalone_exe_mismatch', 'mutation_bytes': 1,
                    'exe_offset': 0, 'detected': caught})
    # This real EXE ends on a block boundary. Exercise the padding branch
    # separately using an in-memory, deliberately shortened extent.
    _, candidate = samples[changed_lba]
    short_size = (changed_lba - exe_lba) * USER + 1
    shortened = candidate_exe[:short_size]
    baseline_errors, _ = check_sector(changed_lba, candidate, candidate, expected_lbas,
                                     exe_lba, shortened, shortened)
    require(not baseline_errors, 'synthetic padding control baseline fails')
    mutated = bytearray(candidate)
    mutated[2071] ^= 1
    errors, _ = check_sector(changed_lba, candidate, bytes(mutated), expected_lbas,
                            exe_lba, shortened, shortened)
    require('file_padding_change' in errors, 'missed synthetic padding control')
    results.append({'name': 'synthetic_partial_extent_padding', 'mutation_bytes': 1,
                    'lba': changed_lba, 'sector_offset': 2071, 'detected': True,
                    'errors': errors})
    return results


def audit(root):
    paths = {
        'original_bin': root / 'private/inputs/disc/srw3.bin',
        'original_cue': root / 'private/inputs/disc/srw3.cue',
        'original_exe': root / 'private/inputs/ps1-extracted/boot.exe',
        'candidate_bin': root / 'frames/native-prototype/private/build-01/srw3.bin',
        'candidate_cue': root / 'frames/native-prototype/private/build-01/srw3.cue',
        'candidate_exe': root / 'frames/native-prototype/private/build-01/boot.exe',
        'producer_report': root / 'frames/native-prototype/private/build-01/build.json',
    }
    before = {key: stamp(path) for key, path in paths.items()}
    small = {key: path.read_bytes() for key, path in paths.items() if not key.endswith('_bin')}
    require(small['original_cue'] == small['candidate_cue'], 'CUE differs')
    tracks, pregap, audio = parse_cue(small['original_cue'].decode('ascii'))
    original_exe, candidate_exe = small['original_exe'], small['candidate_exe']
    require(len(original_exe) == len(candidate_exe), 'EXE length differs')
    orig_iso, cand_iso = [read_iso(paths[k]) for k in ('original_bin', 'candidate_bin')]
    require(orig_iso == cand_iso, 'ISO directory / extents differ')
    exes = [e for e in orig_iso['entries'] if e['path'] == 'SLPS_025.30;1']
    require(len(exes) == 1 and not exes[0]['directory'], 'EXE entry not unique')
    exe = exes[0]
    require(exe['bytes'] == len(candidate_exe), 'ISO EXE length differs')
    with paths['original_bin'].open('rb') as handle:
        orig_extracted = read_logical(handle, exe['lba'], exe['bytes'])
    with paths['candidate_bin'].open('rb') as handle:
        cand_extracted = read_logical(handle, exe['lba'], exe['bytes'])
    exact_exe(orig_extracted, original_exe)
    exact_exe(cand_extracted, candidate_exe)
    changed_offsets = [i for i, (a, b) in enumerate(zip(original_exe, candidate_exe)) if a != b]
    expected_lbas = {exe['lba'] + i // USER for i in changed_offsets}
    require(bool(expected_lbas), 'candidate contains no EXE differences')
    require(max(expected_lbas) < pregap, 'EXE changes enter pregap / audio')
    for entry in orig_iso['entries']:
        if entry is not exe:
            require(not any(entry['lba'] <= lba < entry['lba'] + entry['sectors']
                            for lba in expected_lbas), 'changed sector overlaps another ISO entry')
    hashes = {key: hashlib.sha256() for key in ('original_bin', 'candidate_bin')}
    region_hashes = {region: {kind: hashlib.sha256() for kind in ('original', 'candidate')}
                     for region in ('data_track', 'pregap', 'audio', 'pregap_and_audio')}
    counts = {key: 0 for key in ('header_subheader', 'payload', 'edc', 'ecc_p', 'ecc_q')}
    spans = [('header_subheader', 0, 24), ('payload', 24, 2072),
             ('edc', 2072, 2076), ('ecc_p', 2076, 2248), ('ecc_q', 2248, RAW)]
    changed, evidence, samples = [], [], {}
    sample_lbas = {min(expected_lbas), pregap}
    with paths['original_bin'].open('rb') as original, paths['candidate_bin'].open('rb') as candidate:
        for lba in range(TOTAL):
            a, b = original.read(RAW), candidate.read(RAW)
            require(len(a) == RAW and len(b) == RAW, 'unexpected disc length')
            hashes['original_bin'].update(a)
            hashes['candidate_bin'].update(b)
            region = 'data_track' if lba < pregap else ('pregap' if lba < audio else 'audio')
            for kind, sector in [('original', a), ('candidate', b)]:
                region_hashes[region][kind].update(sector)
                if lba >= pregap:
                    region_hashes['pregap_and_audio'][kind].update(sector)
            if lba in sample_lbas:
                samples[lba] = (a, b)
            if a != b or lba in expected_lbas:
                errors, checks = check_sector(lba, a, b, expected_lbas, exe['lba'],
                                               original_exe, candidate_exe)
                require(not errors, 'sector %d: %s' % (lba, ', '.join(errors)))
                require(a != b, 'expected changed sector unchanged')
                changed.append(lba)
                local_counts = {key: sum(x != y for x, y in zip(a[start:end], b[start:end]))
                                for key, start, end in spans}
                for key, value in local_counts.items():
                    counts[key] += value
                evidence.append({'lba': lba, 'exe_offset_start': (lba - exe['lba']) * USER,
                                 'original_sha256': sha(a), 'candidate_sha256': sha(b),
                                 'changed_bytes': local_counts, 'integrity': checks})
        require(original.read(1) == candidate.read(1) == b'', 'disc has trailing bytes')
    require(set(changed) == expected_lbas, 'changed sector set differs from EXE-derived set')
    require(counts['payload'] == len(changed_offsets), 'payload diff count differs from EXE')
    require(counts['header_subheader'] == 0, 'header / subheader bytes changed')
    for region in ('pregap', 'audio', 'pregap_and_audio'):
        require(region_hashes[region]['original'].digest() == region_hashes[region]['candidate'].digest(),
                region + ' differs')
    controls = negative_controls(samples, min(expected_lbas), pregap, expected_lbas,
                                 exe['lba'], original_exe, candidate_exe, cand_extracted)
    after = {key: stamp(path) for key, path in paths.items()}
    require(before == after, 'an input changed during this read-only audit')
    file_hashes = {key: sha(value) for key, value in small.items()}
    file_hashes.update({key: value.hexdigest() for key, value in hashes.items()})
    return {
        'schema': 'independent-native-disc-audit-v1', 'status': 'PASS',
        'audit_source_sha256': sha(Path(__file__).read_bytes()),
        'file_sha256': file_hashes,
        'producer_report_used_as_oracle': False,
        'methods': {'edc': 'bitwise reflected CRC, polynomial 0xD8018001',
                    'ecc': 'GF(256), polynomial 0x11D, RS c(1)=c(alpha)=0',
                    'comparison': 'every raw sector, exact bytes; expected set derived only from two EXEs'},
        'input_files_stable_during_audit': True, 'raw_sector_bytes': RAW,
        'compared_sectors': TOTAL, 'compared_bytes_per_disc': TOTAL * RAW,
        'unchanged_sectors': TOTAL - len(changed), 'changed_sector_count': len(changed),
        'changed_sectors': changed, 'changed_raw_bytes_by_region': counts,
        'changed_exe_bytes': len(changed_offsets),
        'changed_exe_offsets_sha256': sha(b''.join(i.to_bytes(4, 'little') for i in changed_offsets)),
        'all_changed_sectors_derived_from_actual_exe_differences': True,
        'all_other_raw_sectors_identical': True,
        'all_headers_and_subheaders_identical': True,
        'original_and_candidate_exe_fully_recovered_and_match_standalone': True,
        'exe_file_padding_bytes': exe['sectors'] * USER - exe['bytes'],
        'exe_file_padding_unchanged': True,
        'mode2_form1_integrity_sectors_checked': len(changed) * 2,
        'ecc_codewords_checked': len(changed) * 2 * (86 + 52),
        'all_edc_ecc_p_ecc_q_valid': True,
        'cue': {'identical': True, 'tracks': tracks, 'pregap_lba': pregap,
                'audio_lba': audio, 'pregap_sectors': audio - pregap, 'audio_sectors': TOTAL - audio},
        'region_sha256': {region: {kind: value.hexdigest() for kind, value in values.items()}
                          for region, values in region_hashes.items()},
        'iso': dict(orig_iso, entry_count=len(orig_iso['entries']),
                    file_count=sum(not e['directory'] for e in orig_iso['entries']),
                    all_other_entry_extents_unchanged=True),
        'changed_sector_integrity': evidence,
        'negative_controls': {'all_mutations_in_memory_only': True,
                              'attempted': len(controls),
                              'detected': sum(c['detected'] for c in controls), 'cases': controls},
        'limits': ['No new game run or gameplay claim.',
                   'EDC/ECC validated for every original and candidate changed sector; '
                   'unchanged sectors are checked byte-for-byte, not revalidated as a disc-mastering test.',
                   'EXE ends exactly at a logical-block boundary, so actual file padding is empty.'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = audit(args.root)
    rendered = json.dumps(result, ensure_ascii=True, indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.write_text(rendered, encoding='utf-8')
    else:
        print(rendered, end='')


if __name__ == '__main__':
    main()
