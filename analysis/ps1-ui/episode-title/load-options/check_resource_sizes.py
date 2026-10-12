# SPDX-License-Identifier: MIT
"""Reproduce load-candidate sizes from supplied original inputs; no game run.

Use --exe, --disc, --inventory, --decoder and a fresh --output. The inventory
argument is the existing ISO inventory JSON; decoder is the existing independent
review_boundaries.py. Optional --events is the established load-boundary event
file for three asynchronous index-read matches. --self-test runs three synthetic
boundary tests alone.
Only numeric metadata and hashes are emitted. No input or decoded payload is saved.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import types
import unittest

EXPECTED_INPUTS = {
    'exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
    'disc': 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7',
    'inventory': 'a7d47b71c51b6292166d1e9525032aa6e743d2459bd5f34032e2d272ed718848',
    'decoder': '9cf47913ceb38ae2b726f289419d9da65dffcfd5270231a28ef6e96db89e5f9e',
}
EXPECTED_EVENTS_SHA = 'f16bddacafa08c3746e3d59aa95d216bac4f459bca8b5af0cc13438e5fa1f891'
ASYNC_SPANS = [
    (0x8005a2f0, 0x8005a418, 'f473fef50ca4b1b03d2277b71230a10b0326eb70e1561e166dc4f87665331a27'),
    (0x8005a4cc, 0x8005a584, 'a603a408cb04c6fb148222ac7420fee16c7deb320e76203c504b20b8984798f6'),
    (0x8005a584, 0x8005a808, '17b9debba1512d3827a727d91bf04bcf7fd077886891b45ca74b1242f8f81710'),
]
EXPECTED_ASYNC = [
    (179, 2263351, 24587, 213861, 311, 13),
    (180, 2287938, 15178, 213873, 322, 8),
    (181, 2303116, 3909, 213880, 1164, 3),
]
FILES = [
    ('EFFECT.BIN', 17, 189, 212756, 3008393,
     'd67c30b389dbc973228695671b8bcd1cdbd17c12327a9866458bfa75236affeb'),
    ('P_KOM.PAC', 2, None, 229752, 27939,
     'e3bc7eb1f1b40780832761491472564e8eb01decb47892a5952bd523e5836f45'),
    ('3_MAP.BIN', 1, 0, 156448, 296600,
     'e5f4c77348691aed14ea62a8014f70f69f7eac096bc37e76ac90e5cb343b94b0'),
    ('3_BANK.BIN', 0, 9, 156055, 804616,
     '99276266b656f0648cc15b8ef8f4f1518e4be139fa45d00400ae573ac43e2be0'),
]
EXPECTED_RECORDS = {
    'EFFECT.BIN': (2442785, 7928, 213948, 1569, 5, 1),
    'P_KOM.PAC': (0, 27939, 229752, 0, 14, 0),
    '3_MAP.BIN': (888, 1498, 156448, 888, 2, 1),
    '3_BANK.BIN': (282407, 28514, 156192, 1831, 15, 1),
}
EXPECTED_STREAMS = {
    ('P_KOM.PAC', 0): (27939, 65664, 'af015afef671a9ebf6bd374c034d0fb62006f91039c74402f612b40abd3c44b4'),
    ('3_MAP.BIN', 74): (710, 1420, '08d322f4598f97586ac99849901cdb9233a63f0fe27a5cd586412da99f4b21ab'),
    ('3_MAP.BIN', 788): (710, 1420, '08d322f4598f97586ac99849901cdb9233a63f0fe27a5cd586412da99f4b21ab'),
    ('3_BANK.BIN', 1030): (27484, 60416, 'a40d4c82dcad1f11a19acdebaab62b26d4be16bb6bf8bbb979ee4d09c1467180'),
}
# Original numerical instruction gates for stride, sector rounding, and streams.
GATES = {
    0x8005874c: 0x24160003, 0x80058960: 0x26420002,
    0x80058968: 0x02821004, 0x8005896c: 0x244207ff,
    0x80058970: 0x000212c2, 0x80058a70: 0x24c3fffc,
    0x80058a74: 0x00439823, 0x80058a78: 0x02d21004,
    0x80058a80: 0x00c29021, 0x80058b00: 0x00531021,
    0x80058b04: 0x244207ff, 0x80058b08: 0x000212c2,
    0x8008ba10: 0x0c01514e, 0x800862c0: 0x3484004a,
    0x800862c4: 0x0c01514e, 0x800863c4: 0x26340042,
    0x800863f8: 0x0282a021, 0x800863fc: 0x0c01514e,
    0x80086400: 0x26840004, 0x80086614: 0x96220000,
    0x8008661c: 0x3842ffff, 0x80086620: 0x0002902b,
    0x80086628: 0x26240604, 0x8008662c: 0x26240406,
    0x80086630: 0x0c01514e,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def signature(path):
    s = path.stat()
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


def sector_span(offset, length, file_bytes):
    need(0 <= offset < file_bytes and length > 0, 'Invalid logical range')
    need(length <= file_bytes - offset, 'Range crosses logical file end')
    first, within = divmod(offset, 2048)
    count = (within + length + 2047) // 2048
    return first, within, count


def read_range(handle, file_lba, file_bytes, offset, length, disc_sectors):
    first, within, count = sector_span(offset, length, file_bytes)
    start = file_lba + first
    need(file_lba >= 0 and 0 <= start < disc_sectors
         and count <= disc_sectors - start, 'Range crosses physical disc end')
    result = bytearray()
    for lba in range(start, start + count):
        handle.seek(lba * 2352)
        sector = handle.read(2352)
        need(len(sector) == 2352, 'Truncated raw sector')
        need(sector[15] == 2 and sector[16:20] == sector[20:24]
             and not sector[18] & 0x20, 'Expected Mode2 Form1 sector')
        result.extend(sector[24:2072])
    return bytes(result[within:within + length])


class BoundaryTests(unittest.TestCase):
    def test_exact_sector_end_and_logical_overflow(self):
        self.assertEqual(sector_span(2047, 1, 2048), (0, 2047, 1))
        self.assertEqual(sector_span(2047, 2, 2049), (0, 2047, 2))
        for args in [(2047, 2, 2048), (-1, 1, 2048), (0, 0, 2048)]:
            with self.assertRaises(ValueError):
                sector_span(*args)

    def test_physical_disc_overflow(self):
        with self.assertRaises(ValueError):
            read_range(io.BytesIO(bytes(2352)), 1, 1, 0, 1, 1)
        with self.assertRaises(ValueError):
            read_range(io.BytesIO(bytes(2352)), 0, 2049, 2047, 2, 1)

    def test_truncated_and_non_form1_sector(self):
        good = bytearray(2352)
        good[15] = 2
        good[24] = 7
        self.assertEqual(read_range(io.BytesIO(good), 0, 1, 0, 1, 1), b'\x07')
        malformed = []
        malformed.append(good[:-1])
        mismatch = bytearray(good)
        mismatch[20] = 1
        malformed.append(mismatch)
        form2 = bytearray(good)
        form2[18] = form2[22] = 0x20
        malformed.append(form2)
        for sector in malformed:
            with self.assertRaises(ValueError):
                read_range(io.BytesIO(sector), 0, 1, 0, 1, 1)


def self_test():
    result = unittest.TextTestRunner(verbosity=1).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(BoundaryTests))
    need(result.wasSuccessful() and result.testsRun == 3, 'Boundary tests failed')
    return result.testsRun


def match_async_indexes(events_source, header, exe):
    need(sha(events_source) == EXPECTED_EVENTS_SHA, 'Unestablished existing observation')
    for start, end, expected in ASYNC_SPANS:
        need(sha(exe[start - 0x8000f800:end - 0x8000f800]) == expected,
             'Async index-reader source span')
    events = [json.loads(line) for line in events_source.splitlines()]
    reads = [e for e in events if e.get('kind') == 'enter' and e.get('name') == 'cd_read']
    need(all(a['seq'] < b['seq'] for a, b in zip(reads, reads[1:])), 'Read sequence order')
    matches = []
    for position, header_read in enumerate(reads):
        if header_read['return_pc'] != 0x8005a504:
            continue
        need((header_read['location']['lba'], header_read['byte_offset'],
              header_read['sectors'], header_read['mode']) == (212756, 0, 1, 128),
             'Observed EFFECT index-prefix read')
        need(position + 1 < len(reads), 'Missing subsequent payload read')
        payload = reads[position + 1]
        need(payload['return_pc'] == 0x8005a560
             and payload['destination'] == header_read['destination']
             and payload['mode'] == header_read['mode'], 'Subsequent async payload linkage')
        observed_offset = (payload['location']['lba'] - 212756) * 2048 + payload['byte_offset']
        candidates = []
        # Header request formula requires (index + 2) * 8 to fit its one sector.
        for index in range(len(header) // 8 - 1):
            first, second = struct.unpack_from('<II', header, index * 8)
            start, length = index * 8 + first, second - first + 4
            if length <= 0 or start < 0 or start + length > 3008393:
                continue
            sector, within, count = sector_span(start, length, 3008393)
            if start == observed_offset and count == payload['sectors']:
                candidates.append((index, start, length, 212756 + sector, within, count))
        need(len(candidates) == 1, 'Async payload must uniquely match an index')
        index, start, length, lba, within, count = candidates[0]
        matches.append({'inferred_index': index, 'record_file_offset': start,
                        'record_logical_bytes': length, 'payload_lba': lba,
                        'payload_sector_offset': within, 'payload_sectors': count,
                        'candidate_index_count': len(candidates)})
    actual = [(r['inferred_index'], r['record_file_offset'], r['record_logical_bytes'],
               r['payload_lba'], r['payload_sector_offset'], r['payload_sectors']) for r in matches]
    need(actual == EXPECTED_ASYNC, 'Established three async payload matches')
    return {'file_name': 'EFFECT.BIN', 'header_lba': 212756,
            'header_sectors_per_request': 1, 'observed_header_request_count': 3,
            'header_read_return_pc': '0x8005a504', 'payload_read_return_pc': '0x8005a560',
            'index_basis': 'Unique original-table match to observed payload LBA, byte offset, and sector count; not direct index-field observation',
            'searched_index_range_inclusive': [0, 254],
            'static_source_spans': [{'start': hex(a), 'end_exclusive': hex(z), 'sha256': h}
                                    for a, z, h in ASYNC_SPANS], 'matches': matches,
            'cache_reuse_safe_or_implemented': False}


def inspect(paths, events_path=None):
    protected = dict(paths)
    expected_inputs = dict(EXPECTED_INPUTS)
    if events_path is not None:
        protected['events'] = events_path
        expected_inputs['events'] = EXPECTED_EVENTS_SHA
    before = {name: signature(path) for name, path in protected.items()}
    hashes = {name: file_sha(path) for name, path in protected.items()}
    need(hashes == expected_inputs, 'Unestablished original input, decoder or observation')
    need(paths['disc'].stat().st_size == 579191760, 'Original disc length')
    exe = paths['exe'].read_bytes()
    decoder_source = paths['decoder'].read_bytes()
    inventory_source = paths['inventory'].read_bytes()
    need(sha(exe) == hashes['exe'] and sha(decoder_source) == hashes['decoder']
         and sha(inventory_source) == hashes['inventory'], 'Input changed before parsing')
    need(exe[:8] == b'PS-X EXE' and struct.unpack_from('<I', exe, 0x18)[0] == 0x80010000,
         'EXE layout')
    for address, value in GATES.items():
        need(struct.unpack_from('<I', exe, address - 0x8000f800)[0] == value,
             'Original instruction gate: ' + hex(address))
    decoder = types.ModuleType('verified_existing_decoder')
    exec(compile(decoder_source, '<verified-existing-decoder>', 'exec'), decoder.__dict__)
    entries = json.loads(inventory_source)['iso_entries']
    rows = []
    effect_header = None
    with paths['disc'].open('rb') as f:
        for name, file_id, index, lba, length, expected_sha in FILES:
            selected = [e for e in entries if e['path'] == name]
            need(len(selected) == 1, 'Unique inventory entry')
            e = selected[0]
            need((e['lba'], e['bytes'], e['directory']) == (lba, length, False),
                 'Inventory extent gate')
            contents = read_range(f, lba, length, 0, length, 579191760 // 2352)
            need(sha(contents) == expected_sha, 'Original extracted file hash')
            if name == 'EFFECT.BIN':
                effect_header = contents[:2048]
            if index is None:
                start, size, header_sectors = 0, len(contents), 0
            else:
                slot = index * 8
                first, second = struct.unpack_from('<II', contents, slot)
                start, size = slot + first, second - first + 4
                header_sectors = ((index + 2) * 8 + 2047) // 2048
            first_sector, within, count = sector_span(start, size, len(contents))
            need((start, size, lba + first_sector, within, count, header_sectors)
                 == EXPECTED_RECORDS[name], 'Previously observed record metadata')
            record = contents[start:start + size]
            if name == 'P_KOM.PAC':
                stream_offsets = [0]
            elif name == '3_MAP.BIN':
                stream_offsets = [0x4a, 0x46 + struct.unpack_from('<I', record, 0x42)[0]]
            elif name == '3_BANK.BIN':
                stream_offsets = [0x406 if struct.unpack_from('<H', record, 0)[0] == 0xffff else 0x604]
            else:
                stream_offsets = []
            streams = []
            for offset in stream_offsets:
                need(0 <= offset < len(record), 'Stream within record')
                decoded, consumed = decoder.decode_lz(record[offset:], limit=0x30000)
                need((consumed, len(decoded), sha(decoded)) == EXPECTED_STREAMS[(name, offset)],
                     'Previously observed independent decode')
                need(consumed <= len(record) - offset, 'Stream consumption bound')
                streams.append({'record_stream_offset': offset,
                                'compressed_consumed_bytes': consumed,
                                'compressed_sha256': sha(record[offset:offset + consumed]),
                                'decoded_bytes': len(decoded), 'decoded_sha256': sha(decoded)})
            rows.append({'file_name': name, 'file_id': file_id, 'record_index': index,
                         'file_lba': lba, 'file_bytes': length, 'file_sha256': expected_sha,
                         'record_file_offset': start, 'record_logical_bytes': size,
                         'payload_lba': lba + first_sector, 'payload_sector_offset': within,
                         'payload_sectors_from_loader_formula': count,
                         'index_sectors_if_not_cached': header_sectors,
                         'decoded_streams': streams})
    async_indexes = None
    if events_path is not None:
        async_indexes = match_async_indexes(events_path.read_bytes(), effect_header, exe)
    need({name: signature(path) for name, path in protected.items()} == before,
         'Input metadata changed during read')
    need({name: file_sha(path) for name, path in protected.items()} == hashes,
         'Input contents changed during read')
    result = {'schema': 'srw3-load-candidate-static-v2',
            'scope': 'Static sizes and bounded independent decode; optional existing observation linkage, no new game run or timing measurement',
            'input_sha256': hashes, 'instruction_gate_count': len(GATES),
            'formulas': {'archive_stride_bytes': 8,
                         'record_file_offset': 'index * 8 + first_relative_offset',
                         'record_logical_bytes': 'second_relative_offset - first_relative_offset + 4',
                         'payload_sectors': 'ceil((sector_offset + logical_bytes) / 2048)',
                         'uncached_index_sectors': 'ceil((index + 2) * 8 / 2048)'},
            'resources': rows, 'validation': {'inputs_unchanged': True,
                'synthetic_boundary_tests_passed': 3, 'game_run': False,
                'decoded_payload_saved': False, 'input_modified': False},
            'limits': ['Static size rows do not establish runtime read counts or cache-pointer values.',
                       'Equal MAP stream outputs do not establish removable consumer side effects.',
                       'Decoded length alone is not peak RAM usage; timings and gain are unmeasured.']}
    if async_indexes is not None:
        result['async_index_reads'] = async_indexes
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in EXPECTED_INPUTS:
        p.add_argument('--' + name, type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--events', type=Path)
    p.add_argument('--self-test', action='store_true')
    args = p.parse_args()
    self_test()
    if args.self_test and not args.output:
        print('PASS: three synthetic sector-boundary tests')
        return
    need(args.output is not None and all(getattr(args, name) for name in EXPECTED_INPUTS),
         'All four inputs and fresh output are required')
    paths = {name: getattr(args, name).resolve() for name in EXPECTED_INPUTS}
    out = args.output.resolve()
    owned = Path(__file__).resolve().parent.parent
    need(out.is_relative_to(owned / 'public') or out.is_relative_to(owned / 'private'),
         'Output must remain within the owned load-options public/private directories')
    events_path = args.events.resolve() if args.events is not None else None
    need(not os.path.lexists(args.output) and out not in paths.values() and out != events_path,
         'Output must be fresh')
    result = inspect(paths, events_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('PASS: original hashes, loader formulas and independent decode sizes; no game run')


if __name__ == '__main__':
    main()
