# SPDX-License-Identifier: MIT
"""Generate a wholly self-authored PS-X EXE; no SDK, game, or BIOS input.

This file builds test INPUTS and mathematical expectations, not a PS1 emulator.
Execution on an independent emulator/hardware remains a separate validation gate.
"""
import hashlib
import json
import pathlib
import struct

ROOT = pathlib.Path(__file__).resolve().parent
BASE = 0x80010000
OUT = 0x80010E00
DATA = 0x80010F00
REG = {'zero': 0, 'v0': 2, 'v1': 3, 'a0': 4, 't0': 8, 't1': 9,
       's0': 16, 'ra': 31}
words, labels, fixups, listing = [], {}, [], []

def emit(word, description):
    listing.append({'address': BASE + len(words) * 4, 'word': word,
                    'description': description})
    words.append(word)

def immediate(op, rt, rs, value, description):
    emit((op << 26) | (REG[rs] << 21) | (REG[rt] << 16) | (value & 0xFFFF), description)

def nop(): emit(0, 'nop')
def label(name): labels[name] = BASE + len(words) * 4
def move(rd, rs): emit((REG[rs] << 21) | (REG[rd] << 11) | 0x21, f'addu {rd}, {rs}, zero')
def li(rt, value): immediate(9, rt, 'zero', value, f'addiu {rt}, zero, {value:#x}')
def store(rt, offset): immediate(0x2B, rt, 's0', offset, f'sw {rt}, {offset}(s0)')
def load(rt): immediate(0x23, rt, 'a0', 0, f'lw {rt}, 0(a0)')
def address(rt, value):
    immediate(0xF, rt, 'zero', value >> 16, f'lui {rt}, {value >> 16:#x}')
    immediate(0xD, rt, rt, value & 0xFFFF, f'ori {rt}, {rt}, {value & 0xFFFF:#x}')
def branch(rs, rt, target):
    fixups.append((len(words), 'branch', target))
    immediate(4, rt, rs, 0, f'beq {rs}, {rt}, {target}')
def jump(target, link=False):
    fixups.append((len(words), 'jump', target))
    emit((3 if link else 2) << 26, f'{"jal" if link else "j"} {target}')

# Mask IRQs so the deliberate load hazard has a deterministic expectation.
emit(0x40806000, 'mtc0 zero, Status'); nop(); nop()
address('s0', OUT); address('a0', DATA)
li('t0', 0x11); load('t0'); move('v0', 't0'); move('v1', 't0')
store('v0', 0); store('v1', 4)
li('t0', 0x11); load('t0'); nop(); move('v0', 't0'); store('v0', 8)
li('t0', 1); li('t1', 1); branch('t0', 't1', 'taken'); li('v0', 7)
li('v0', 99); label('taken'); store('v0', 12)
li('t1', 2); branch('t0', 't1', 'bad_path'); li('v0', 8)
store('v0', 16)
jump('callee', True); li('v0', 5)
label('return_from_callee'); store('v0', 20); store('ra', 24)
address('t0', 0x504F4331); store('t0', 28)
label('done'); jump('done'); nop()
label('bad_path'); li('v0', 0xBAD); store('v0', 16); jump('done'); nop()
label('callee'); emit(0x03E00008, 'jr ra'); nop()
for index, kind, name in fixups:
    target = labels[name]
    if kind == 'branch':
        delta = (target - (BASE + index * 4 + 4)) // 4
        assert -0x8000 <= delta < 0x8000
        words[index] |= delta & 0xFFFF
    else:
        assert (target >> 28) == ((BASE + index * 4 + 4) >> 28)
        words[index] |= (target >> 2) & 0x03FFFFFF
    listing[index]['word'] = words[index]

payload = bytearray(0x1000)
struct.pack_into('<' + 'I' * len(words), payload, 0, *words)
struct.pack_into('<I', payload, DATA - BASE, 0x22)
header = bytearray(0x800)
header[:8] = b'PS-X EXE'
for offset, value in ((0x10, BASE), (0x14, 0), (0x18, BASE),
                      (0x1C, len(payload)), (0x30, 0x801FFFF0)):
    struct.pack_into('<I', header, offset, value)
exe = header + payload
outdir = ROOT / 'fixtures'
outdir.mkdir(exist_ok=True)
(outdir / 'cpu-delay.exe').write_bytes(exe)
(outdir / 'cpu-delay.bin').write_bytes(payload)
expected = [0x11, 0x22, 0x22, 7, 8, 5, labels['return_from_callee'], 0x504F4331]
manifest = {'format': 'PS-X EXE', 'entry': BASE, 'load': BASE,
            'payload_size': len(payload), 'output_address': OUT,
            'expected_words_no_irq': expected, 'labels': labels,
            'sha256': hashlib.sha256(exe).hexdigest(),
            'execution_status': 'not yet run on an independent PS1 emulator or hardware',
            'expectation_source': 'https://psx-spx.consoledev.net/cpuspecifications/',
            'header_source': 'https://psx-spx.consoledev.net/cdromfileformats/#filenameexe-general-purpose-executable',
            'instructions': listing}
(outdir / 'cpu-delay.json').write_text(json.dumps(manifest, indent=2) + '\n')
assert len(exe) == 0x1800 and len(payload) % 0x800 == 0
assert struct.unpack_from('<I', exe, 0x18)[0] == BASE
assert exe[0x800 + DATA - BASE:0x804 + DATA - BASE] == b'\x22\x00\x00\x00'
print(json.dumps({k: v for k, v in manifest.items() if k != 'instructions'}, indent=2))
