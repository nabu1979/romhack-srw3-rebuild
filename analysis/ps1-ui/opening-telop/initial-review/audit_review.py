# SPDX-License-Identifier: MIT
"""Bounded, read-only independent audit. Emits only JSON numbers/hashes.
Never calls producer.main(), starts a game, writes source inputs, or saves assets.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PRODUCER = ROOT / 'opening-telop/initial-inspection'


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load_producer():
    spec = importlib.util.spec_from_file_location('opening_producer_audited', PRODUCER / 'inspect_opening.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def signed16(value):
    return (value & 0x7fff) - (value & 0x8000)


def absolute_add(high, low):
    return ((high << 16) + signed16(low)) & 0xffffffff


def reference_prefix(data, count):
    """Separate bounded decoder, with explicit cursor/mask and positive distance."""
    demand(type(count) is int and count >= 0, 'invalid output bound')
    pos, mask, flags = 0, 0, 0
    result = bytearray()

    def get():
        nonlocal pos
        demand(pos < len(data), 'truncated input')
        byte = data[pos]
        pos += 1
        return byte

    def take_bit():
        nonlocal mask, flags
        if mask == 0:
            flags, mask = get(), 128
        value = bool(flags & mask)
        mask >>= 1
        return value

    while len(result) < count:
        if take_bit():
            result.append(get())
            continue
        if take_bit():
            packed = (get() << 8) | get()
            distance = 8192 - (packed // 8)
            run = packed % 8
            if run == 0:
                extra = get()
                demand(extra != 0, 'premature terminator')
                run = extra + 1
            else:
                run += 2
        else:
            run = 2 + 2 * int(take_bit()) + int(take_bit())
            distance = 256 - get()
        demand(1 <= distance <= len(result), 'invalid history distance')
        stop = min(count, len(result) + run)
        while len(result) < stop:
            result.append(result[len(result) - distance])
    return bytes(result), pos


def iso_slice(stream, lba, size, start, length):
    demand(0 <= start <= start + length <= size, 'invalid ISO slice')
    out = bytearray()
    while length:
        relative, within = divmod(start, 2048)
        stream.seek((lba + relative) * 2352)
        sector = stream.read(2352)
        demand(len(sector) == 2352, 'short sector')
        demand(sector[:12] == b'\0' + b'\xff' * 10 + b'\0', 'sector sync')
        demand(sector[15] == 2 and sector[16:20] == sector[20:24], 'Mode2 subheaders')
        demand(not sector[18] & 0x20, 'Form1 only')
        take = min(length, 2048 - within)
        out.extend(sector[24 + within:24 + within + take])
        start += take
        length -= take
    return bytes(out)


def audit():
    files = sorted(PRODUCER.iterdir())
    demand(len(files) == 6 and all(p.is_file() for p in files), 'six producer files required')
    before = {p.name: digest(p) for p in files}
    manifest = json.loads((PRODUCER / 'SHA256SUMS.json').read_text())
    demand(len(manifest) == 5, 'producer hash manifest coverage')
    demand(all(before[name] == value for name, value in manifest.items()), 'producer hash mismatch')
    producer = load_producer()
    # inspect() returns the report in memory. It does not execute the writer main().
    observed = producer.inspect(ROOT)
    expected = json.loads((PRODUCER / 'evidence.json').read_text())
    demand(observed == expected, 'producer in-memory regeneration differs')
    exe = (ROOT / 'private/inputs/ps1-extracted/boot.exe').read_bytes()
    word = lambda address: struct.unpack_from('<I', exe, address - 0x8000f800)[0]
    demand(exe[:8] == b'PS-X EXE', 'EXE format')
    demand(struct.unpack_from('<I', exe, 0x18)[0] == 0x80010000, 'EXE base')
    # The 0x800-byte header gives file_offset = virtual_address - 0x8000f800.
    extra_gates = {
        0x800542f4: 0x3c1c8014, 0x800542f8: 0x279cbcf0,
        0x80123910: 0x800ef7e4, 0x80123914: 0x800ef810,
        0x8012391c: 0x800ef85c, 0x80123920: 0x800ef838,
        0x800ef840: 0x2404000f, 0x800ef844: 0x0c01a5d6,
        0x800ef848: 0x00002821, 0x800ef860: 0x8c63c064,
        0x80123804: 0x800ea724, 0x80123828: 0x800eaecc,
        0x800ea74c: 0x10400007, 0x800ea75c: 0x94430002,
        0x800ea760: 0x9442000a, 0x800ea768: 0x00621025,
        0x800ea77c: 0x14400003, 0x800ea7ac: 0x00031c00,
        0x800ea7b0: 0x00031c03, 0x800e9854: 0x0c03a8d4,
        0x800e9874: 0x26310010, 0x800e9870: 0x1440fff4,
        0x80054700: 0x000610c2, 0x80054704: 0x2403e000,
        0x80054708: 0x00431025, 0x80054718: 0x24c60002,
        0x80054754: 0x24c60001, 0x800547dc: 0x24c60002,
        0x800547e0: 0x2402ff00, 0x800547e4: 0x00621825,
        0x800dcf58: 0x0c015504, 0x800dd078: 0x0c015504,
        0x800dbdf4: 0x3c040501, 0x800dbe0c: 0x3c040100,
        0x800dbe10: 0x3c040200, 0x800dbe24: 0x3c020300,
        0x80056bb4: 0x3c028011, 0x80056bb8: 0x2447c304,
        0x80056c2c: 0x2444c610, 0x80056c4c: 0x0c0162f2,
        0x80058c10: 0x24030002, 0x80058c14: 0xac430004,
        0x800e9808: 0x944257e4, 0x800e9810: 0x3042090f,
        0x800e9814: 0x14430006, 0x800e981c: 0x2404000f,
        0x800e9820: 0x0c01a5d6, 0x800e9824: 0x00002821,
        0x801237f0: 0x800ea52c, 0x800ea570: 0x10400003,
        0x800ea574: 0x2442ffff, 0x800ea57c: 0xac620008,
        0x800ea580: 0x0803a963, 0x800ea584: 0x00001021,
    }
    for address, value in extra_gates.items():
        demand(word(address) == value, 'independent gate ' + hex(address))
    gp = absolute_add(0x8014, 0xbcf0)
    demand(gp + 0x374 == 0x8013c064, 'signed GP signal slot')
    demand(absolute_add(0x8014, 0xc064) == 0x8013c064, 'absolute signal slot')
    demand(absolute_add(0x8011, 0xc304) == 0x8010c304, 'signed group-table address')
    demand(absolute_add(0x8011, 0xc610) == 0x8010c610, 'signed record-table address')
    with (ROOT / 'private/inputs/disc/srw3.bin').open('rb') as stream:
        slot = 38 * 8
        raw_pair = iso_slice(stream, 230644, 2958992, slot, 8)
        offsets = struct.unpack('<II', raw_pair)
        start, end = slot + offsets[0], slot + 4 + offsets[1]
        demand((start, end) == (0x16ce03, 0x172f13), 'archive entry38 bounds')
        packed = iso_slice(stream, 230644, 2958992, start, end - start)
    prefix, consumed = reference_prefix(packed, 8192)
    demand((prefix, consumed) == producer.bounded_prefix(packed, 8192), 'decoder disagreement')
    demand(hashlib.sha256(prefix).hexdigest() == expected['visual_controller']['decoded_prefix_sha256'], 'prefix hash')
    # Decoder returns early in a token if necessary, but never reads beyond source.
    script = prefix[0x800:]
    threads = struct.unpack_from('<16I', script, 4)
    demand(struct.unpack_from('<H', script, 0)[0] == 16, 'thread count')
    demand(all(0x44 <= p < len(script) for p in threads), 'thread pointer bounds')
    p = threads[15] + 3
    target = p + 1 + signed16(struct.unpack_from('<H', script, p + 1)[0])
    demand(target == 0x1117, 'signed script branch')
    demand(script[p + 5] == 3, 'input-poll loop opcode')
    loop_target = p + 6 + signed16(struct.unpack_from('<H', script, p + 6)[0])
    demand(loop_target == threads[15], 'input-poll signed back branch')
    # Scope-specific walk of thread11 uses only WAIT and SIGNAL. This is not
    # a general secondary-VM parser, nor does it claim wall-clock timings.
    cursor, wait_sum, timed_signals = threads[11], 0, []
    while cursor < threads[12]:
        op = script[cursor]
        if op == 1:
            wait = struct.unpack_from('<H', script, cursor + 1)[0]
            cursor += 3
            if wait == 0:
                demand(cursor == threads[12], 'thread11 terminal wait boundary')
                break
            wait_sum += wait
        elif op == 15:
            timed_signals.append({'signal': script[cursor + 1], 'cumulative_wait_operands': wait_sum})
            cursor += 2
        else:
            raise ValueError('unexpected thread11 opcode')
    demand([row['signal'] for row in timed_signals] == [1, 2, 3, 4, 5], 'thread11 voice signals')
    # Snapshot action provenance is read only; no replay or emulator is invoked.
    run3path = ROOT / 'battle-handoff/private/replay/run03/run.json'
    run3 = json.loads(run3path.read_text())
    demand(run3['snapshot_restore'] and run3['returncode'] == 0, 'existing run status')
    demand(run3['actions'][:3] == [
        {'frame': 30, 'button': 'START', 'down': True},
        {'frame': 45, 'button': 'START', 'down': False},
        {'frame': 300, 'button': 'CIRCLE', 'down': True}], 'existing input provenance')
    after = {p.name: digest(p) for p in files}
    demand(before == after, 'producer files changed')
    return {
        'status': 'PASS_WITH_LIMITS',
        'producer_files_sha256': before,
        'producer_manifest_entries_verified': len(manifest),
        'producer_in_memory_regeneration_equal': True,
        'producer_files_unchanged': True,
        'original_inputs_unchanged': observed['original_inputs_unchanged'],
        'independent_instruction_pointer_gates': len(extra_gates),
        'new_game_runs': 0, 'installs': 0, 'patches': 0,
        'address_validation': {'gp': hex(gp), 'signal_pointer_slot': hex(gp + 0x374),
            'group_table': hex(absolute_add(0x8011, 0xc304)),
            'record_table': hex(absolute_add(0x8011, 0xc610)),
            'branch_operand_signed_bits': 16},
        'decoder': {'packed_bytes': len(packed), 'prefix_bytes': len(prefix),
            'consumed_bytes': consumed, 'reference_matches_producer': True,
            'packed_sha256': hashlib.sha256(packed).hexdigest(),
            'prefix_sha256': hashlib.sha256(prefix).hexdigest(),
            'full_asset_decoded': False, 'payload_saved': False},
        'parallel_threads': {'count': len(threads), 'all_starts_within_prefix': True,
            'reviewed_thread_start_offsets': {str(i): hex(threads[i]) for i in [11, 12, 14, 15]},
            'tick_loop_stride_bytes': 16, 'signal_is_single_overwritten_field': True,
            'thread11_timed_signals': timed_signals,
            'time_units_limit': 'Static cumulative wait operands, not guaranteed elapsed frames',
            'thread15_poll_back_target': hex(loop_target), 'zero_wait_is_indefinite': True},
        'existing_run03': {'provenance_sha256': digest(run3path), 'snapshot_restore': True,
            'start_frames': [30, 45], 'first_circle_down_frame': 300,
            'start_only_general_guarantee': False},
        'limits': [
            'Static path and unchanged-input reproducibility are not runtime modification acceptance.',
            'Voice/BGM separate resources do not prove absence of music inside voice audio.',
            'Only the first sector of each encoded voice span is checked; no audition.',
            'No fast-forward implementation or accelerated-tick runtime validation.',
            'Existing frame300 coincides with first CIRCLE action; timing alone is not a START-only general proof.',
            'The initially reproduced negative-length acceptance was corrected by the producer; the independent negative control now requires rejection.',
            'Producer source has no general contract for malformed EXE/scenario structures; complete original hashes gate this use.',
            'A held-input 0x090f equality branch can clear task15 directly; do not generalize signal7 cleanup to every input combination.'
        ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', choices=['audit-normal.json', 'audit-optimized.json'], default='audit-normal.json')
    args = parser.parse_args()
    report = audit()
    target = HERE / args.output
    demand(not target.is_symlink(), 'output symlink')
    if target.exists():
        demand(target.stat().st_nlink == 1, 'output hardlink')
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'instruction_gates': report['independent_instruction_pointer_gates'],
                      'producer_files_unchanged': True, 'new_game_runs': 0, 'output': target.name}))


if __name__ == '__main__':
    main()
