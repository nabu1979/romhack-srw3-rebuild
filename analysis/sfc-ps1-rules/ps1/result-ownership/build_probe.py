# SPDX-License-Identifier: MIT
"""Build a private self-authored fixture with five byte-identical original slices.

The game EXE is read-only. No retail boot entry, full battle, save or disc is run.
Only explicitly named original slices are copied into a zero-initialized PS-X EXE
at their original addresses; own return instructions are outside the copied spans.
Do not publish the resulting executable or any derived executable payload.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from safe_outputs import reject_output_aliases

EXPECTED = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
BASE = 0x80010000
ENTRY = 0x80160000
RAW = 0x801d0000
RESULT = 0x8013c110
DISPLAY = 0x8015d948
ACCUM = 0x80157428
STATE = 0x8015742e
OUT = 0x801e0000
STACK = 0x801ff000 - 0x400
SLICES = [
    ('paired_result_stores', 0x80095758, 0x80095760, True),
    ('result_read_and_negative_delta', 0x8009598c, 0x800959ac, True),
    ('ordinary_raw_hp_commit', 0x80095a34, 0x80095a68, True),
    ('hp_presentation_step', 0x800d0c50, 0x800d0ce8, True),
    ('absorption_enqueue_and_clear_leaf', 0x800dbc5c, 0x800dbcf4, False),
]
CASES = [
    dict(name='post_result_d30_ps1_commit_once', damage=30, flags=2, raw_hp=100, display_hp=100, commits=1, absorb=0),
    dict(name='post_result_d0_ps1_commit_once', damage=0, flags=0, raw_hp=100, display_hp=100, commits=1, absorb=0),
    dict(name='post_result_d30_ps1_commit_repeated', damage=30, flags=2, raw_hp=100, display_hp=100, commits=2, absorb=0),
    dict(name='post_result_d30_sfc_final_then_ps1_commit', damage=30, flags=2, raw_hp=70, display_hp=100, commits=1, absorb=0),
    dict(name='post_result_d30_sfc_final_display_only', damage=30, flags=2, raw_hp=70, display_hp=100, commits=0, absorb=0),
    dict(name='post_result_d0_sfc_final_display_only', damage=0, flags=0, raw_hp=100, display_hp=100, commits=0, absorb=0),
    dict(name='absorb_secondary_clear_once', damage=30, flags=0x402, raw_hp=100, display_hp=70, commits=0, absorb=1),
]
FIELDS = ['produced_primary', 'produced_secondary', 'raw_after_first_commit', 'raw_after_second_commit',
          'queued_first', 'secondary_after_enqueue', 'queued_after_repeat_enqueue',
          'display_after_first_step', 'raw_after_first_step', 'pending_after_first_step',
          'display_after_drain', 'raw_after_drain', 'pending_after_drain', 'primary_end', 'secondary_end',
          'display_after_extra_steps', 'raw_after_extra_steps', 'pending_after_extra_steps',
          'raw_guard_0', 'raw_guard_10', 'raw_guard_18', 'display_guard_0', 'result_guard_6',
          'accumulator_guard_before', 'accumulator_guard_after']
STRIDE = 128


def build(source, output):
    source, output = Path(source), Path(output)
    reject_output_aliases([source], [output/name for name in ('probe.exe', 'probe-manifest.json', 'probe-cases.lua')])
    original = source.read_bytes()
    assert hashlib.sha256(original).hexdigest() == EXPECTED
    load, size = struct.unpack_from('<II', original, 0x18)
    assert load == BASE and len(original) == size + 2048
    words = []
    def emit(w): words.append(w)
    def imm(op, rt, rs, value): emit(op << 26 | rs << 21 | rt << 16 | value & 65535)
    def addr(reg, value): imm(15, reg, 0, value >> 16); imm(13, reg, reg, value & 65535)
    def li(reg, value): imm(13, reg, 0, value)
    def nop(): emit(0)
    def call(target): emit(3 << 26 | target >> 2 & 0x3ffffff); nop()
    def store(address, value, width=41):
        addr(8, address); addr(9, value & 0xffffffff); imm(width, 9, 8, 0)
    def capture(case_index, field, address, width=37):
        addr(8, address); imm(width, 9, 8, 0); nop()
        imm(43, 9, 23, case_index * STRIDE + FIELDS.index(field) * 4)
    def step():
        addr(5, DISPLAY); addr(6, RESULT); call(0x800d0c50)
    def commit():
        addr(3, RESULT); addr(4, RAW+0x100); call(0x8009598c)
        li(19, 0); call(0x80095a34)
    emit(0x40806000); nop(); nop()  # Interrupts off for a bounded isolated fixture.
    addr(29, STACK); addr(28, 0x8013bcf0); addr(23, OUT)
    store(0x8013bd34, RAW, 43)
    store(STACK+0x1d0, 0, 40)
    store(RAW+0x100, 0, 40)  # Action 0: the copied action branch is not taken.
    for index, c in enumerate(CASES):
        for start, length in ((RAW, 64), (DISPLAY, 32), (RESULT, 8), (ACCUM-8, 24)):
            for offset in range(0, length, 4): store(start+offset, 0xa55aa55a, 43)
        store(RAW+0x16, c['raw_hp']); store(DISPLAY+0x0e, c['display_hp']); store(DISPLAY+0x10, 100)
        store(RESULT, c['flags']); store(ACCUM, 0); store(STATE, 0, 40); store(0x80151450, 0, 43)
        li(18, c['damage']); addr(19, RESULT); call(0x80095758)
        capture(index, 'produced_primary', RESULT+2); capture(index, 'produced_secondary', RESULT+4)
        if c['commits'] >= 1: commit()
        capture(index, 'raw_after_first_commit', RAW+0x16)
        if c['commits'] >= 2: commit()
        capture(index, 'raw_after_second_commit', RAW+0x16)
        if c['absorb']:
            call(0x800dbc5c)
        else:
            # Explicit fixture input: ordinary +4-to-queue enqueue chain is NOT executed/proved.
            store(ACCUM, c['damage'])
        capture(index, 'queued_first', ACCUM); capture(index, 'secondary_after_enqueue', RESULT+4)
        if c['absorb']: call(0x800dbc5c)
        capture(index, 'queued_after_repeat_enqueue', ACCUM)
        step()
        capture(index, 'display_after_first_step', DISPLAY+0x0e)
        capture(index, 'raw_after_first_step', RAW+0x16)
        capture(index, 'pending_after_first_step', ACCUM)
        for unused in range(32): step()
        capture(index, 'display_after_drain', DISPLAY+0x0e); capture(index, 'raw_after_drain', RAW+0x16)
        capture(index, 'pending_after_drain', ACCUM)
        capture(index, 'primary_end', RESULT+2); capture(index, 'secondary_end', RESULT+4)
        for unused in range(4): step()
        capture(index, 'display_after_extra_steps', DISPLAY+0x0e); capture(index, 'raw_after_extra_steps', RAW+0x16)
        capture(index, 'pending_after_extra_steps', ACCUM)
        for field, address, width in [('raw_guard_0', RAW, 35), ('raw_guard_10', RAW+0x10, 35),
            ('raw_guard_18', RAW+0x18, 35), ('display_guard_0', DISPLAY, 35),
            ('result_guard_6', RESULT+6, 37), ('accumulator_guard_before', ACCUM-4, 35),
            ('accumulator_guard_after', ACCUM+8, 35)]: capture(index, field, address, width)
    done = ENTRY + len(words)*4
    emit(2 << 26 | done >> 2 & 0x3ffffff); nop()
    payload = bytearray(ENTRY-BASE+len(words)*4)
    payload[ENTRY-BASE:] = b''.join(struct.pack('<I', w) for w in words)
    slice_evidence = []
    starts = {start for _, start, _, _ in SLICES}
    for name, start, end, own_return in SLICES:
        code = original[start-BASE+2048:end-BASE+2048]
        payload[start-BASE:end-BASE] = code
        if own_return: payload[end-BASE:end-BASE+8] = struct.pack('<II', 0x03e00008, 0)
        assert payload[start-BASE:end-BASE] == code
        edges = []
        for pc in range(start, end, 4):
            w = struct.unpack_from('<I', code, pc-start)[0]; op = w >> 26
            if op in (1, 4, 5, 6, 7):
                d = w & 65535; d = d-65536 if d & 32768 else d
                target = pc+4+d*4
            elif op in (2, 3): target = (pc+4) & 0xf0000000 | (w & 0x3ffffff) << 2
            else: continue
            assert op != 3, 'No original callee calls are permitted in this fixture'
            assert start <= target < end or (own_return and target == end) or target in starts
            edges.append(dict(pc=hex(pc), target=hex(target), target_kind='copied_slice' if start <= target < end else 'own_return_or_declared_slice'))
        slice_evidence.append(dict(name=name, start=hex(start), end_exclusive=hex(end), bytes=len(code),
            sha256=hashlib.sha256(code).hexdigest(), copied_byte_identical=True, relocated=False,
            own_return=hex(end) if own_return else None, control_transfers=edges))
    payload.extend(bytes((-len(payload)) % 2048))
    header=bytearray(2048); header[:8]=b'PS-X EXE'
    struct.pack_into('<IIII', header, 0x10, ENTRY, 0x8013bcf0, BASE, len(payload))
    struct.pack_into('<II', header, 0x30, STACK, 0)
    fixture = bytes(header)+payload
    output.mkdir(parents=True, exist_ok=True)
    (output/'probe.exe').write_bytes(fixture)
    manifest=dict(source_sha256=EXPECTED, fixture_sha256=hashlib.sha256(fixture).hexdigest(),
        original_input_unchanged=source.read_bytes()==original, original_boot_entry_executed=False,
        game_save_or_disc_loaded=False, fixture_has_full_original_payload=False, entry=hex(ENTRY), done=hex(done),
        source_bytes_copied=sum(x['bytes'] for x in slice_evidence), slices=slice_evidence, cases=CASES,
        fields=FIELDS, stride=STRIDE, out=hex(OUT),
        ordinary_enqueue='Own input; ordinary game +4-to-queue producer is not traced or executed',
        hit_miss='Already-decided result inputs damage=30/0; no original hit scheduler or damage formula execution')
    (output/'probe-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    lua = f'return {{done={done},out={OUT},stride={STRIDE},fields={{' + ','.join(repr(x) for x in FIELDS) + '},cases={\n'
    for c in CASES:
        lua += '{'+','.join(k+'='+repr(v) for k,v in c.items())+'},\n'
    (output/'probe-cases.lua').write_text(lua+'}}\n')
    return dict(cases=len(CASES), done=hex(done), source_bytes_copied=manifest['source_bytes_copied'], own_harness_bytes=len(words)*4)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source_exe',type=Path); p.add_argument('output',type=Path)
    a=p.parse_args(); print(json.dumps(build(a.source_exe,a.output)))
