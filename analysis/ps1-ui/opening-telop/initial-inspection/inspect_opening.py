# SPDX-License-Identifier: MIT
"""Read-only, bounded opening-telop inspection for the established SLPS-02530.

No emulator is started. No original file, image, audio, decoded script or game
asset is written. Output is numerical structure/hash evidence only. The output
directory is intentionally fixed to this independent inspection directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
DISC_SHA = 'e4c3d13d42fc89d180ce87e0713765a00df4465bdb6843980e4ba8009971ebf7'
GATES = {
    0x8011de90: 0x800ef7a0, 0x8011dd90: 0x800dcee4,
    0x8011dd88: 0x800dbd50, 0x80123974: 0x800e97ac,
    0x80053334: 0x800e8634, 0x8011d178: 0x800101e4,
    0x8011d1ac: 0x80010158, 0x8011d150: 0x8001025c,
    0x800ef868: 0x8c620a28, 0x800ef874: 0x24026007,
    0x800ef87c: 0x24026001, 0x800ef888: 0xa023c0fd,
    0x800eaed8: 0x8f830374, 0x800eaee4: 0xac620a28,
    0x800ea770: 0x944257e2, 0x800ea778: 0x00441024,
    0x800ea7b4: 0x00a32821, 0x800e97fc: 0x8f840374,
    0x800e9804: 0xac800a28, 0x800dcf50: 0x3c020d00,
    0x800dcf64: 0x24026004, 0x800dd07c: 0x3c040e00,
    0x800ef850: 0x3402d001, 0x800e8870: 0x24040026,
    0x800e887c: 0x0c03a653, 0x800e9aa0: 0x0c03a86c,
    0x800ea2d4: 0x9442a818, 0x800ea310: 0x00491021,
    0x80054a1c: 0x91820002, 0x80054a24: 0x00021200,
    0x80054a2c: 0x91840003, 0x80054a34: 0x00441021,
    0x80059e04: 0x8c820074, 0x80059f84: 0x2404000d,
    0x80059f98: 0x0c03f797, 0x80059fa0: 0x24040002,
    0x800572f8: 0x24056006,
    0x800e9810: 0x3042090f, 0x800e9814: 0x14430006,
    0x800e981c: 0x2404000f, 0x800e9820: 0x0c01a5d6,
    0x800e9824: 0x00002821,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def u16(data, offset):
    return struct.unpack_from('<H', data, offset)[0]


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def bounded_prefix(data, length):
    """Original 80054538 format; stop at requested prefix, never emit payload."""
    require(length >= 0, 'Decoded prefix length must be nonnegative')
    p = control = left = 0
    out = bytearray()

    def byte():
        nonlocal p
        require(p < len(data), 'Compressed source exhausted')
        v = data[p]
        p += 1
        return v

    def bit():
        nonlocal control, left
        if not left:
            control, left = byte(), 8
        v = control >> 7
        control = (control << 1) & 255
        left -= 1
        return v

    while len(out) < length:
        if bit():
            out.append(byte())
            continue
        if bit():
            pair = 256 * byte() + byte()
            offset, count = (pair >> 3) - 8192, pair & 7
            if count:
                count += 2
            else:
                count = byte()
                require(count != 0, 'Compressed terminator before bounded prefix')
                count += 1
        else:
            count, offset = 2 * bit() + bit() + 2, byte() - 256
        require(-len(out) <= offset < 0, 'Back-reference outside output')
        for _ in range(count):
            out.append(out[offset])
            if len(out) == length:
                break
    return bytes(out), p


def inspect(root):
    exe_path = root / 'private/inputs/ps1-extracted/boot.exe'
    sce_path = root / 'private/inputs/ps1-extracted/3_SCE.BIN'
    disc_path = root / 'private/inputs/disc/srw3.bin'
    expected = {exe_path: EXE_SHA, sce_path: SCE_SHA, disc_path: DISC_SHA}
    for path, digest in expected.items():
        require(file_sha(path) == digest, 'Unestablished original input: ' + path.name)
    exe, sce = exe_path.read_bytes(), sce_path.read_bytes()
    word = lambda a: u32(exe, a - 0x8000f800)
    for address, value in GATES.items():
        require(word(address) == value, 'Instruction/pointer gate: ' + hex(address))
    for slot, name in [(0x8011d178, b'\\Z_SMAP.BIN\0'),
                       (0x8011d1ac, b'\\VOICE2.STR\0'),
                       (0x8011d150, b'\\F_BGM.BIN\0')]:
        off = word(slot) - 0x8000f800
        require(exe[off:off + len(name)] == name, 'File table identity')

    # Original selector 1 / entry 2 boundaries, not a search for byte patterns.
    block = 8 + u32(sce, 8)
    slot = block + 8
    entry = slot + u32(sce, slot)
    require((block, entry) == (0x23bc, 0x3251), 'Scene boundary')
    require(sce[0x3254:0x3259] == bytes([0x60, 0, 0x33, 0x58, 0]), 'BGM start')
    require(sce[0x3262:0x3267] == bytes([0xa2, 0, 10, 1, 0xa2]), 'Scene setup')
    cases = []
    for i in range(8):
        slot = 0x3274 + 2 * i
        cases.append(slot + struct.unpack_from('<h', sce, slot)[0])
    require(cases == [0x32b4, 0x3284, 0x328c, 0x3294, 0x329c,
                      0x32a4, 0x32ac, 0x32b4], 'Signal branch table')
    triggers = []
    for i in range(1, 7):
        p = cases[i]
        require(sce[p:p+2] == bytes([0x62, 0]), 'Voice dispatch opcode')
        require(u16(sce, p+2) == 0x17a and sce[p+4] == i, 'Voice operand')
        require(sce[p+5] == 3, 'Return to signal polling')
        target = p+6 + struct.unpack_from('<h', sce, p+6)[0]
        require(target == 0x3268, 'One-tick wait preceding signal polling')
        triggers.append({'signal': i, 'scenario_offset': hex(p), 'group': 378,
                         'clip': i, 'polling_return': hex(target)})
    require(sce[0x32b4:0x32b8] == bytes([0x62, 4, 0xa2, 4]), 'Cleanup sequence')

    inventory = json.loads((root / 'private/inputs/disc/inventory.json').read_text())
    entries = {e['path']: e for e in inventory['iso_entries']}
    zsm, voice = entries['Z_SMAP.BIN'], entries['VOICE2.STR']
    require((zsm['lba'], zsm['bytes'], voice['lba']) == (230644, 2958992, 23),
            'Established disc extents')
    with disc_path.open('rb') as f:
        def sector(lba):
            require(0 <= lba < disc_path.stat().st_size // 2352, 'LBA bound')
            f.seek(lba * 2352)
            s = f.read(2352)
            require(s[:12] == b'\0' + b'\xff' * 10 + b'\0', 'Raw sector header')
            return s

        def iso_part(offset, count):
            require(0 <= offset and offset + count <= zsm['bytes'], 'Z_SMAP extent')
            result = bytearray()
            while count:
                q, r = divmod(offset, 2048)
                s = sector(zsm['lba'] + q)
                require(s[15] == 2 and not s[18] & 32, 'Mode2 Form1 required')
                n = min(count, 2048-r)
                result.extend(s[24+r:24+r+n])
                offset += n
                count -= n
            return bytes(result)

        archive_slot = 38 * 8
        pair = iso_part(archive_slot, 8)
        start = archive_slot + u32(pair, 0)
        end = archive_slot + 4 + u32(pair, 4)
        require((start, end) == (0x16ce03, 0x172f13), 'Opening controller archive')
        packed = iso_part(start, end-start)
        prefix, consumed = bounded_prefix(packed, 0x2000)
        # Only the script-controller prefix is inspected, not text/image payload.
        script = prefix[0x800:]
        n = u16(script, 0)
        require(n == 16, 'Opening controller thread count')
        thread15 = u32(script, 4 + 15*4)
        require(thread15 == 0x110c, 'Input-monitor thread')
        require(script[thread15] == 1 and u16(script, thread15+1) == 1,
                'One tick polling wait')
        p = thread15 + 3
        require(script[p] == 6 and u16(script, p+3) == 0x820, 'Input mask')
        target = p+1 + struct.unpack_from('<h', script, p+1)[0]
        require(target == 0x1117 and script[target] == 0x0e, 'Input branch target')
        require(script[0x1120] == 1 and u16(script, 0x1121) == 64,
                'Completion wait')
        require(script[0x1123:0x1125] == bytes([15, 7]), 'Completion signal')
        require(script[0x1125] == 1 and u16(script, 0x1126) == 0,
                'Terminal indefinite wait')
        audio = []
        first = u16(exe, 0x8010c304-0x8000f800 + 378*2)
        last = u16(exe, 0x8010c304-0x8000f800 + 379*2)
        require((first, last) == (9474, 9480), 'Voice group boundaries')
        for index in range(first, last):
            off = 0x8010c610 - 0x8000f800 + index*5
            a, b, c, d, e = exe[off:off+5]
            relative_lba = c + d*256 + (e & 3)*65536
            length = ((e >> 2) + ((b & 224) << 1) + ((a & 128) << 2))*32
            s = sector(voice['lba'] + relative_lba)
            require(s[15] == 2 and s[16:20] == s[20:24], 'XA subheader')
            require(list(s[16:20]) == [1, b & 31, 0x64, 4], 'XA file/channel')
            audio.append({'clip': a & 127, 'relative_lba': relative_lba,
                          'start_lba': voice['lba'] + relative_lba,
                          'span_sectors': length, 'xa_file': 1,
                          'xa_channel': b & 31, 'submode': '0x64', 'coding': '0x04',
                          'first_sector_sha256': sha(s),
                          'limit': 'First sector verified; span is encoded bound, not payload audition'})

    captures = []
    for run, label, description, digest in [
        (1, 'final', 'World-situation explanatory text and space backdrop',
         '4f80ed86cb28097fe8ed979af4c68baa4886db82ecc2b38ab5e96fe728cb6b1b'),
        (2, 'final', 'World-situation explanatory text and map backdrop',
         '516a86e0e433c50da33b7d8e2bd4e254b7d67f9004ee8dbe4ea5970361919eed'),
        (3, 'frame-0300', 'Black transition frame after START at frame30',
         '76729054429e44b77122ea89246165164e80e50af549203248688f593449bca8'),
        (3, 'frame-0600', 'Bright speaks in the episode-1 introduction',
         'd234f1c1efb65d8c93b2cc91fbd58cb949ef0673f0ae9787e59088d678dd6fc7')]:
        p = root / f'battle-handoff/private/replay/run{run:02}'
        actual = file_sha(p / (label + '.pixels'))
        require(actual == digest, 'Previously inspected capture changed')
        captures.append({'run': run, 'capture': label, 'description': description,
                         'pixels_sha256': actual})
    for path, digest in expected.items():
        require(file_sha(path) == digest, 'Original input changed during read-only inspection')
    return {
        'status': 'PASS', 'scope': 'Opening world-situation telop, static and existing-capture inspection only',
        'input_sha256': {'exe': EXE_SHA, 'scenario': SCE_SHA, 'disc': DISC_SHA},
        'original_inputs_unchanged': True, 'new_emulator_runs': 0,
        'instruction_gates': {hex(a): hex(w) for a, w in GATES.items()},
        'scenario': {'selector': 1, 'entry': 2, 'entry_offset': hex(entry),
                     'signal_poll': '0x326b', 'signal_case_targets': list(map(hex, cases)),
                     'voice_triggers': triggers, 'cleanup': '0x32b4: voice stop; 0x32b6: remove visual task15',
                     'after_cleanup': '0x32b8 continues episode-1 introductory setup, not direct map/battle entry'},
        'visual_controller': {'file_id': 16, 'file': 'Z_SMAP.BIN', 'archive_index': 38,
                              'start': hex(start), 'end_exclusive': hex(end),
                              'packed_sha256': sha(packed), 'decoded_prefix_bytes': len(prefix),
                              'compressed_bytes_consumed_for_prefix': consumed,
                              'decoded_prefix_sha256': sha(prefix),
                              'script_offset_in_decoded_asset': '0x800', 'thread_count': n,
                              'initializer': '0x800e811c(mode10)', 'per_tick': '0x800e97ac(task15)',
                              'subvm': '0x800ea350', 'signal_writer': '0x800eaee4',
                              'signal_field': 'visual-state pointer 0x8013c064 + 0xA28'},
        'existing_early_exit': {'subthread_index': 15, 'script_offset': hex(thread15),
                               'input_opcode': 6, 'handler': '0x800ea724',
                               'input_source': '0x801557e2; optional OR with second pad +8 when state+0xA7 bit0x40',
                               'mask': '0x0820', 'target_offset': hex(target),
                               'wait_ticks_before_signal': 64, 'completion_signal': 7,
                               'button_assignment': 'Not newly assigned; START actuation supported by existing capture; other named-bit interpretation not certified here',
                               'limit': 'No dedicated fresh button matrix, initial-held-input test, or speed test'},
        'separate_task_cancellation': {
            'check': '0x800e9808..0x800e9814', 'input_source': '0x801557e4',
            'condition': '(held_mask & 0x090f) == 0x090f',
            'action': '0x800e981c..0x800e9824 calls 0x80069758(task15, null)',
            'limit': 'Separate direct task removal; no dynamic confirmation or guarantee of signal7 cleanup for arbitrary input combinations'},
        'audio': {'voice_file': 'VOICE2.STR', 'voice_file_id': 29,
                  'voice_group': 378, 'voice_clips': audio,
                  'voice_dispatch': 'scenario62/00 -> 800DCF28 -> queue0D -> 80056B94 -> 80058BC8 -> CD job type2 -> VOICE2.STR',
                  'bgm_dispatch': 'scenario60/00 at3254 -> 800DBD94 -> separate queue commands -> file6 F_BGM.BIN',
                  'bgm_bank_operand': 51, 'bgm_lookup_index': exe[0x8011cfd4+51-0x8000f800],
                  'separation': 'Separate command and resource paths established; no audition proving voice clips contain no baked-in music',
                  'unsafe_scope': 'Do not disable the shared queue, all62 commands, all XA/CD audio, or SPU output'},
        'visual_observations': captures,
        'limits': ['Owner reports narration; this inspection does not audition audio',
                   'No patch, repository write, ROM/EXE/BIOS/save mutation or new external acquisition',
                   'No F input conventions inferred from filenames shared within this game',
                   'No claim of complete scenario root reachability or exact live instruction sequence',
                   'No file input is missing; targeted dynamic telemetry and audio-content verification remain']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('recovery_root', type=Path)
    args = p.parse_args()
    root = args.recovery_root.resolve()
    report = inspect(root)
    destination = root / 'opening-telop/initial-inspection/evidence.json'
    require(destination.parent.resolve() == Path(__file__).resolve().parent,
            'Output must remain in the independent inspection directory')
    require(not destination.is_symlink(), 'Output symlink forbidden')
    if destination.exists():
        for relative in ['private/inputs/ps1-extracted/boot.exe',
                         'private/inputs/ps1-extracted/3_SCE.BIN',
                         'private/inputs/disc/srw3.bin']:
            require(not os.path.samefile(destination, root / relative),
                    'Output hardlink to original forbidden')
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print('PASS: original inputs unchanged; no game execution; numeric/hash report only')


if __name__ == '__main__':
    main()
