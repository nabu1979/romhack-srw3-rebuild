#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only MIPS handler model for three first-episode fade boundaries.

No emulator launch, media patch, RAM injection, or complete-game equivalence claim.
Original instructions execute with the relevant native RAM checkpoints. The
candidate substitutes five precisely listed instruction words in a private copy.
"""
import hashlib
import json
import struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
EXE = ROOT / 'private/inputs/ps1-extracted/boot.exe'
EXE_SHA256 = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
RUN = ROOT / 'episode-title/japanese-title-audio/private/av-01'
PATCH46 = {2148374968: (272629764, 268435460), 2148375000: (880943104, 880934913), 2148375008: (604111104, 604110864)}
PATCH47 = {2148375592: (2420310017, 604176640), 2148375640: (604241918, 604241919)}
FLAG = 2148882432
PHASE = 2148777888
ARG = 2148777848
STOP = 3217031168
MASK = 4294967295

def s32(x):
    return x - 4294967296 if x & 2147483648 else x

def s16(x):
    return x - 65536 if x & 32768 else x

def digest(x):
    return hashlib.sha256(x).hexdigest()

class HandlerModel:
    """Subset required by these handlers; not a general PS1 emulator.

    Implements branch delay slots. This specific instruction stream separates
    loads and consumers, so immediate modeled loads produce the same values.
    GPU, CD, scheduler, cache, GTE, and interrupt behavior are outside this model.
    """

    def __init__(self, ram, patches):
        self.ram = bytearray(ram)
        self.exe = EXE.read_bytes()
        if digest(self.exe) != EXE_SHA256:
            raise ValueError('Pinned original EXE identity')
        self.base = struct.unpack_from('<I', self.exe, 24)[0]
        self.patches = patches
        self.writes = set()
        self.steps = 0
        self.trace = []
        for addr, (before, _) in patches.items():
            if not self.code(addr, False) == before:
                raise AssertionError(hex(addr))

    def code(self, addr, patched=True):
        if patched and addr in self.patches:
            return self.patches[addr][1]
        return struct.unpack_from('<I', self.exe, addr - self.base + 2048)[0]

    def read(self, addr, n=4, signed=False):
        off = addr & 536870911
        if not off + n <= len(self.ram):
            raise AssertionError('check failed')
        return int.from_bytes(self.ram[off:off + n], 'little', signed=signed)

    def write(self, addr, val, n=4):
        off = addr & 536870911
        if not off + n <= len(self.ram):
            raise AssertionError('check failed')
        self.ram[off:off + n] = (val & (1 << 8 * n) - 1).to_bytes(n, 'little')
        self.writes.update(range(addr, addr + n))

    def call(self, entry):
        r = [0] * 32
        r[29], r[31] = (2149548032, STOP)
        pc, npc, lo, hi = (entry, entry + 4, 0, 0)
        while pc != STOP:
            self.steps += 1
            if not self.steps < 3000000:
                raise AssertionError('instruction bound')
            w = self.code(pc)
            op, rs, rt, rd, sh, fn, imm = (w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63, w & 65535)
            si, following = (s16(imm), npc + 4)
            if op == 0:
                if fn == 0:
                    r[rd] = r[rt] << sh
                elif fn == 2:
                    r[rd] = r[rt] >> sh
                elif fn == 3:
                    r[rd] = s32(r[rt]) >> sh
                elif fn == 8:
                    following = r[rs]
                elif fn in (33, 32):
                    r[rd] = r[rs] + r[rt]
                elif fn == 35:
                    r[rd] = r[rs] - r[rt]
                elif fn == 36:
                    r[rd] = r[rs] & r[rt]
                elif fn == 37:
                    r[rd] = r[rs] | r[rt]
                elif fn == 43:
                    r[rd] = int(r[rs] < r[rt])
                elif fn == 24:
                    val = s32(r[rs]) * s32(r[rt])
                    lo, hi = (val & MASK, val >> 32 & MASK)
                elif fn == 18:
                    r[rd] = lo
                elif fn == 16:
                    r[rd] = hi
                else:
                    raise AssertionError(('special', hex(pc), hex(w)))
            elif op in (2, 3):
                following = pc + 4 & 4026531840 | (w & 67108863) << 2
                if op == 3:
                    r[31] = pc + 8
            elif op == 1:
                if not rt in (0, 1):
                    raise AssertionError('check failed')
                if (s32(r[rs]) < 0) == (rt == 0):
                    following = pc + 4 + si * 4
            elif op in (4, 5):
                if (r[rs] == r[rt]) == (op == 4):
                    following = pc + 4 + si * 4
            elif op == 9:
                r[rt] = r[rs] + si
            elif op == 10:
                r[rt] = int(s32(r[rs]) < si)
            elif op == 11:
                r[rt] = int(r[rs] < si & MASK)
            elif op == 12:
                r[rt] = r[rs] & imm
            elif op == 13:
                r[rt] = r[rs] | imm
            elif op == 15:
                r[rt] = imm << 16
            elif op in (32, 33, 35, 36, 37):
                size = {32: 1, 33: 2, 35: 4, 36: 1, 37: 2}[op]
                r[rt] = self.read(r[rs] + si & MASK, size, op in (32, 33))
            elif op in (40, 41, 43):
                self.write(r[rs] + si & MASK, r[rt], {40: 1, 41: 2, 43: 4}[op])
            else:
                raise AssertionError(('opcode', hex(pc), hex(w)))
            r = [v & MASK for v in r]
            r[0] = 0
            pc, npc = (npc, following & MASK)
        return r[2]

    def run(self, entry, argument, script_bytes, initial_display):
        self.write(ARG, argument)
        self.ram[argument & 536870911:(argument & 536870911) + len(script_bytes)] = script_bytes
        self.write(PHASE, 0)
        self.write(FLAG, self.read(FLAG) & ~8193 | initial_display)
        self.writes.clear()
        for call_no in range(32):
            value = self.call(entry)
            self.trace.append({'call': call_no + 1, 'return': hex(value), 'phase': self.read(PHASE), 'flags_low': hex(self.read(FLAG, 2)), 'coefficient': self.read(FLAG + 2, 2)})
            if value == 24578:
                break
            if not value == 0:
                raise AssertionError('check failed')
        else:
            raise AssertionError('handler did not complete')
        return self

def palette(ram):
    return bytes(ram[1695744:1703936])

def one(ram, which, patched, display):
    entry, arg, data, patches = {46: (2148374868, 2147552382, b'F\x10', PATCH46), 47: (2148375368, 2149324847, b'G\x10', PATCH47)}[which]
    return HandlerModel(ram, patches if patched else {}).run(entry, arg, data, display)

def main():
    before = (RUN / 'background-entry.ram').read_bytes()
    observed = (RUN / 'before-title.ram').read_bytes()
    stock46, candidate46 = (one(before, 46, False, 0), one(before, 46, True, 0))
    terminal_source = bytearray(before)
    terminal_source[1687552:1695744] = observed[1687552:1695744]
    observed_check = one(terminal_source, 46, False, 0)
    if not palette(observed_check.ram) == palette(observed):
        raise AssertionError('Native handler with observed final source must reproduce full observed destination')
    if not palette(candidate46.ram) == palette(stock46.ram):
        raise AssertionError('Exact native terminal derived palette')
    if not candidate46.read(FLAG) == stock46.read(FLAG):
        raise AssertionError('First46 terminal flags/coefficient')
    stock47, candidate47 = (one(observed, 47, False, 1), one(observed, 47, True, 1))
    if not stock47.read(FLAG) ^ candidate47.read(FLAG) == 1:
        raise AssertionError('Only display-enabled bit is intentionally retained')
    if not all((int(t['flags_low'], 16) & 8193 == 1 for t in candidate46.trace + candidate47.trace)):
        raise AssertionError('No disabled display or fade upload at a yielded handler boundary')
    stock_end = one(stock47.ram, 46, False, 0)
    candidate_end = one(candidate47.ram, 46, True, 1)
    if not palette(stock_end.ram) == palette(candidate_end.ram):
        raise AssertionError('Following46 restores exactly the same derived palette')
    if not stock_end.read(FLAG) == candidate_end.read(FLAG):
        raise AssertionError('Following46 terminal flags/coefficient')
    for m in [stock46, candidate46, stock47, candidate47, stock_end, candidate_end]:
        if not all((2149547992 <= a < 2149548032 or PHASE <= a < PHASE + 4 or FLAG <= a < FLAG + 4 or (2149179392 <= a < 2149187584) for a in m.writes)):
            raise AssertionError('check failed')
        initial = observed if m in [stock47, candidate47, stock_end, candidate_end] else before
        if not m.ram[1687552:1695744] == initial[1687552:1695744]:
            raise AssertionError('Source palette unchanged')
    bad46 = dict(PATCH46)
    bad46[2148375008] = (604111104, 604110848)
    wrong_terminal = HandlerModel(before, bad46).run(2148374868, 2147552382, b'F\x10', 0)
    if not palette(wrong_terminal.ram) != palette(stock46.ram):
        raise AssertionError('Coefficient zero is not native terminal palette 16')
    bad_following = dict(PATCH46)
    del bad_following[2148374968]
    skipped_rebuild = HandlerModel(candidate47.ram, bad_following).run(2148374868, 2147552400, b'F\x10', 1)
    changed_source = bytearray(candidate47.ram)
    changed_source[1687554:1687556] = b'\xff\xff'
    skipped_rebuild = HandlerModel(changed_source, bad_following).run(2148374868, 2147552400, b'F\x10', 1)
    proper_rebuild = HandlerModel(changed_source, PATCH46).run(2148374868, 2147552400, b'F\x10', 1)
    if not palette(skipped_rebuild.ram) != palette(proper_rebuild.ram):
        raise AssertionError('Display-on early return must not bypass derived-palette preparation')
    bad47 = dict(PATCH47)
    del bad47[2148375640]
    disabled_display = HandlerModel(observed, bad47).run(2148375368, 2149324847, b'G\x10', 1)
    if not any((int(t['flags_low'], 16) & 1 == 0 for t in disabled_display.trace)):
        raise AssertionError('Fast47 without display preservation still blanks the screen')
    result = {'passed': True, 'scope': 'static original-instruction handler model; no emulator execution or runtime candidate applied', 'input_exe_sha256': digest(EXE.read_bytes()), 'snapshots': {n: digest((RUN / (n + '.ram')).read_bytes()) for n in ['background-entry', 'before-title']}, 'patch_words': {hex(a): {'before': hex(b), 'candidate': hex(c)} for a, (b, c) in (PATCH46 | PATCH47).items()}, 'cases': {n: {'calls': len(m.trace), 'trace': m.trace, 'terminal_palette_sha256': digest(palette(m.ram)), 'instructions': m.steps} for n, m in [('stock46', stock46), ('candidate46', candidate46), ('stock47', stock47), ('candidate47', candidate47), ('stock_following46', stock_end), ('candidate_following46', candidate_end)]}, 'stable_endpoint_palette_equal_for_same_source': True, 'observed_full_palette_reproduced_from_observed_final_source': True, 'animated_source_changes_during_native_fade': {'byte_count': sum((a != b for a, b in zip(before[1687552:1695744], observed[1687552:1695744]))), 'source_range': '0x8019D822..0x8019D83F', 'meaning': 'Independent palette rotation changes with elapsed game frames; do not require wall-frame-identical bank193 colors in shortened run.'}, 'negative_controls_rejected': ['coefficient0 instead of native last16', 'early-return without following46 palette rebuild', 'fast47 that still disables display'], 'source_palette_preserved': True, 'unrelated_game_data_untouched': True, 'expected_vm_yield_reduction': sum((len(a.trace) - len(b.trace) for a, b in [(stock46, candidate46), (stock47, candidate47), (stock_end, candidate_end)])), 'limits': ['No GPU upload/display, CD readiness, job scheduling, sound, interruption, cache, or real-time proof.', 'Must gate patches to three exact command addresses and restore all five original words.', 'Root job, cleanup, 180-update hold, signals, audio wait, and 25 placements need live regression verification.']}
    out = ROOT / 'episode-title/fade-control/public/static-validation.json'
    out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'passed': True, 'output': str(out), 'expected_vm_yield_reduction': result['expected_vm_yield_reduction'], 'observed_palette_reproduced': True}, indent=2))
if __name__ == '__main__':
    main()
