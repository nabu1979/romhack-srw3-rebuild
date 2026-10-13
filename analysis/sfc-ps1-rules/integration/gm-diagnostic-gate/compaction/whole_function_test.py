"""Whole nominated function, synthetic opaque helpers, bounded host execution.

Only the SHA-pinned source EXE function is interpreted. Helper bodies are never
read. This validates host integration, not native/game behavior or observer wiring.
"""
import copy
import hashlib
import json
from pathlib import Path
import random
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import generate_candidate as gen
from differential import mix, signed
from replacements import REG
from source_input import original_words, MissingPrivateInput

MASK = 0xFFFFFFFF
CALLEE_SAVED = list(range(16, 24)) + [28, 29, 30, 31]
HELPER_ARGS = {0x800B627C: (4, 5, 6), 0x800B3E90: (4, 5),
               0x800697BC: (4, 5), 0x8007BC0C: (4, 5, 6, 7), 0x800B3E88: (4,)}
INNER_SP = 0x801E0000
UNIT_BASE, ROBOT_BASE = 0x8019A218, 0x8019AC28
MAP_BASE, TILE_BASE, LOOKUP_BASE = 0x80170000, 0x80171000, 0x80172000


class Memory:
    def __init__(self):
        self.bytes = {}
        self.reads = []
        self.writes = []

    def put(self, addr, value, width, origin=None):
        if addr % width:
            raise ValueError('unaligned synthetic write')
        for i in range(width):
            self.bytes[(addr + i) & MASK] = (value >> (8 * i)) & 255
        if origin is not None:
            self.writes.append((origin, addr, width, value & ((1 << (8 * width)) - 1)))

    def get(self, addr, width):
        if addr % width:
            raise ValueError('unaligned synthetic read')
        value = sum(self.bytes.get((addr + i) & MASK, 0) << (8 * i) for i in range(width))
        self.reads.append((addr, width, value))
        return value


class WholeMachine:
    def __init__(self, code, regs, memory, scenario, prefix_end, sfc=None, fallback=None, tail=None):
        self.code, self.r, self.mem = code, list(regs), memory
        self.scenario, self.prefix_end = scenario, prefix_end
        self.sfc, self.fallback, self.tail = sfc, fallback, tail
        self.pc, self.branch, self.load = gen.START, None, None
        self.hi, self.lo = 0, 0
        self.calls, self.events, self.trace = [], [], []
        self.helper_counts = {}
        self.prefix_state = None
        self.prefix_reads = None
        self.tail_core = None

    def helper(self, address):
        r, c = self.r, self.scenario['core']
        count = self.helper_counts.get(address, 0)
        self.helper_counts[address] = count + 1
        self.calls.append((address, tuple(r[i] for i in HELPER_ARGS[address])))
        args = list(r)
        origin = 'opaque_helper'
        if address == 0x800B627C:
            dest = args[4]
            for offset in range(0, 0x1B0, 4):
                self.mem.put(dest + offset, 0, 4, origin)
            self.mem.put(dest + 0x16, 900, 2, origin)
            self.mem.put(dest + 0x1A, 1000, 2, origin)
            self.mem.put(dest + 0x1E, c['armor'], 2, origin)
            # Synthetic prepared weapon records. This is an opaque input fixture,
            # not an implementation or analysis of the real builder helper.
            grade = {0: 0, 40: 1, 70: 2, 100: 3}[c['weapon_percent']]
            for slot in range(8):
                base = dest + 20 * slot
                self.mem.put(base + 44, 825 if self.scenario['side'] == 0 else 784, 2, origin)
                self.mem.put(base + 48, c['weapon_power'], 2, origin)
                self.mem.put(base + 50, c.get('selector', 0) << 8, 2, origin)
                self.mem.put(base + 56, grade * 85, 2, origin)
                self.mem.put(base + 62, 0, 1, origin)
            result = mix(dest ^ args[5])
        elif address == 0x800B3E90:
            dest = args[4]
            for offset in range(0, 0x30, 4):
                self.mem.put(dest + offset, 0, 4, origin)
            self.mem.put(dest + 9, c['attack_morale'] if count == 0 else c['defense_morale'], 1, origin)
            self.mem.put(dest + 14, c['pilot_attack'], 1, origin)
            self.mem.put(dest + 15, c['pilot_attack'], 1, origin)
            result = mix(dest ^ args[5])
        elif address == 0x800697BC:
            result = LOOKUP_BASE
        elif address == 0x8007BC0C:
            result = c['attack_percent'] if count == 0 else c['defense_percent']
        elif address == 0x800B3E88:
            result = 0  # Explicit neutral-tail fixture, not newly inspected code.
        else:
            raise ValueError('Unapproved helper')
        # Arbitrary caller-saved clobbers demonstrate that no such values are
        # assumed to survive the helpers. Callee-saved preservation is the ABI
        # contract required by this complete-function fixture.
        ordinal = len(self.calls)
        for reg in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 24, 25]:
            r[reg] = mix(self.scenario['seed'] ^ (ordinal << 8) ^ reg)
        r[2] = result & MASK
        self.hi, self.lo = mix(ordinal ^ 0x12345), mix(ordinal ^ 0x6789A)

    def run(self):
        for step in range(2500):
            pc = self.pc
            if pc == self.prefix_end and self.prefix_state is None:
                self.prefix_state = list(self.r)
                self.prefix_reads = list(self.mem.reads)
            if pc in (self.sfc, self.fallback):
                self.events.append('sfc' if pc == self.sfc else 'fallback')
            if pc == self.tail:
                self.tail_core = self.r[17]
            if pc not in self.code:
                if pc != self.scenario['caller']:
                    raise ValueError('Unexpected exit outside bounded damage function: ' + hex(pc))
                if self.branch is not None or self.load is not None:
                    raise ValueError('Unsettled delay at return')
                return step
            word = self.code[pc]
            self.trace.append(pc)
            op, rs, rt, rd = word >> 26, word >> 21 & 31, word >> 16 & 31, word >> 11 & 31
            shift, fn, imm = word >> 6 & 31, word & 63, word & 0xFFFF
            simm = signed(imm, 16)
            old = list(self.r)
            write, new_load, control = None, None, None
            if op == 0:
                if fn == 0: write = rd, old[rt] << shift
                elif fn == 2: write = rd, old[rt] >> shift
                elif fn == 3: write = rd, signed(old[rt]) >> shift
                elif fn == 4: write = rd, old[rt] << (old[rs] & 31)
                elif fn == 6: write = rd, old[rt] >> (old[rs] & 31)
                elif fn == 8: control = old[rs]
                elif fn == 0x21: write = rd, old[rs] + old[rt]
                elif fn == 0x23: write = rd, old[rs] - old[rt]
                elif fn == 0x24: write = rd, old[rs] & old[rt]
                elif fn == 0x25: write = rd, old[rs] | old[rt]
                elif fn == 0x26: write = rd, old[rs] ^ old[rt]
                elif fn == 0x2A: write = rd, int(signed(old[rs]) < signed(old[rt]))
                elif fn == 0x2B: write = rd, int(old[rs] < old[rt])
                elif fn in (24, 25):
                    x, y = (signed(old[rs]), signed(old[rt])) if fn == 24 else (old[rs], old[rt])
                    product = (x * y) & 0xFFFFFFFFFFFFFFFF
                    self.lo, self.hi = product & MASK, product >> 32
                elif fn == 27:
                    if old[rt] == 0: raise ValueError('zero divisor')
                    self.lo, self.hi = old[rs] // old[rt], old[rs] % old[rt]
                elif fn == 16: write = rd, self.hi
                elif fn == 18: write = rd, self.lo
                else: raise ValueError('Unsupported SPECIAL ' + hex(fn))
            elif op == 9: write = rt, old[rs] + simm
            elif op == 10: write = rt, int(signed(old[rs]) < simm)
            elif op == 11: write = rt, int(old[rs] < (simm & MASK))
            elif op == 12: write = rt, old[rs] & imm
            elif op == 13: write = rt, old[rs] | imm
            elif op == 14: write = rt, old[rs] ^ imm
            elif op == 15: write = rt, imm << 16
            elif op in (35, 36, 37):
                new_load = rt, self.mem.get((old[rs] + simm) & MASK, {35: 4, 36: 1, 37: 2}[op])
            elif op in (40, 41, 43):
                self.mem.put((old[rs] + simm) & MASK, old[rt], {40: 1, 41: 2, 43: 4}[op], 'damage_function')
            elif op == 1:
                if rt not in (0, 1): raise ValueError('Unsupported REGIMM')
                taken = signed(old[rs]) < 0 if rt == 0 else signed(old[rs]) >= 0
                control = pc + 4 + simm * 4 if taken else pc + 8
            elif op in (4, 5):
                taken = old[rs] == old[rt] if op == 4 else old[rs] != old[rt]
                control = pc + 4 + simm * 4 if taken else pc + 8
            elif op in (2, 3):
                control = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
                if op == 3: write = 31, pc + 8
            else: raise ValueError('Unsupported opcode ' + hex(op))
            if self.load is not None:
                target, value = self.load
                if target: self.r[target] = value
            if write is not None and write[0]: self.r[write[0]] = write[1] & MASK
            self.r[0] = 0
            self.load = new_load
            next_pc = self.branch if self.branch is not None else pc + 4
            if self.branch is not None and control is not None:
                raise ValueError('Control in delay slot')
            self.branch = control
            self.pc = next_pc
            if self.pc in HELPER_ARGS:
                if self.branch is not None or self.load is not None:
                    raise ValueError('Unsettled helper entry delay')
                self.helper(self.pc)
                self.pc = self.r[31]
        raise ValueError('Whole-function host instruction bound exceeded')


def core_fixture(side):
    return dict(weapon_power=500 if side == 0 else 420, weapon_percent=100,
                pilot_attack=76 if side == 0 else 84, attack_morale=100,
                attack_percent=120, armor=100 if side == 0 else 80,
                defense_morale=100, defense_percent=120, tile_percent=100)


def fixture(case):
    rng = random.Random(case['seed'])
    r = [0] + [rng.getrandbits(32) for _ in range(31)]
    r[29] = INNER_SP + 0x408
    r[31] = case['caller']
    att, defender, slot = case.get('direction', (62, 7, 1) if case['side'] == 0 else (7, 62, 2))
    result = case.get('result', 0x8013C110 if case['side'] == 0 else 0x8013C108)
    r[4], r[5], r[6], r[19] = att, defender, slot, result
    m = Memory()
    for addr, value in [(0x8013BD28, UNIT_BASE), (0x8013BD34, ROBOT_BASE),
                        (0x80150CF0, MAP_BASE), (0x80050E08, TILE_BASE), (0x80050E00, LOOKUP_BASE)]:
        m.put(addr, value, 4)
    for unit in range(128):
        row = unit % 64
        word = (1 << 27) | (row << 16) | (19 << 8) | 3
        m.put(UNIT_BASE + unit * 16, word, 4)
        m.put(UNIT_BASE + unit * 16 + 8, unit, 1)
        m.put(ROBOT_BASE + row * 30 + 16, row % 32, 1)
    m.put(MAP_BASE + 19 * 64 + 3, 24, 1)
    m.put(TILE_BASE + 24 * 2, case['core']['tile_percent'], 1)
    m.put(0x80150391, case.get('map_byte', 9), 1)
    m.put(LOOKUP_BASE + 24, case.get('lookup_byte', 0x40), 1)
    m.put(result, case.get('flags', 3 if case['side'] == 0 else 2), 2)
    m.put(INNER_SP + 0x5D0, 255, 1)
    return r, m


def direct_reads_writes(word):
    op, rs, rt, rd, fn = word >> 26, word >> 21 & 31, word >> 16 & 31, word >> 11 & 31, word & 63
    if op == 0:
        if fn in (0, 2, 3): return {rt}, {rd}
        if fn in (4, 6, 33, 35, 36, 37, 38, 42, 43): return {rs, rt}, {rd}
        if fn == 8: return {rs}, set()
        if fn in (16, 18): return set(), {rd}
        if fn in (24, 25, 26, 27): return {rs, rt}, set()
    if op in (9, 10, 11, 12, 13, 14): return {rs}, {rt}
    if op == 15: return set(), {rt}
    if op in (35, 36, 37): return {rs}, {rt}
    if op in (40, 41, 43): return {rs, rt}, set()
    if op in (1, 6, 7): return {rs}, set()
    if op in (4, 5): return {rs, rt}, set()
    if op == 2: return set(), set()
    if op == 3: return set(), {31}
    raise ValueError('Unrecognized source word during operand audit')


def scratch_audit(words):
    spans = [('fallback', gen.CORE, gen.TAIL), ('tail', gen.TAIL, gen.END)]
    result = []
    for name, low, high in spans:
        for reg in (6, 7):
            reads, writes = [], []
            for pc in range(low, high, 4):
                rr, ww = direct_reads_writes(words[pc])
                if reg in rr: reads.append(hex(pc))
                if reg in ww: writes.append(hex(pc))
            if reads:
                raise AssertionError((name, reg, reads))
            result.append({'span': name, 'register': gen.REGS[reg], 'direct_read_pcs': reads, 'direct_write_pcs': writes})
    return {'passed': True, 'rows': result,
            'scope': 'Direct instructions only; helper signature contracts are separate and explicit.'}


def compare(case, source, generated, candidate):
    regs, memory = fixture(case)
    left = WholeMachine(source, regs, copy.deepcopy(memory), case, gen.CORE, tail=gen.TAIL)
    right = WholeMachine(candidate, regs, copy.deepcopy(memory), case, generated['asm'].start,
                         generated['labels']['sfc'], generated['labels']['fallback'], generated['labels']['tail'])
    old_steps, new_steps = left.run(), right.run()
    if left.calls != right.calls:
        raise AssertionError((case['name'], 'helper argument/order mismatch', left.calls, right.calls))
    if left.mem.writes != right.mem.writes or left.mem.bytes != right.mem.bytes:
        raise AssertionError((case['name'], 'memory side effects mismatch'))
    if left.prefix_reads != right.prefix_reads:
        raise AssertionError((case['name'], 'prefix read trace mismatch'))
    if any(left.prefix_state[i] != right.prefix_state[i] for i in range(31)):
        raise AssertionError((case['name'], 'prefix GPR mismatch'))
    if any(left.r[i] != regs[i] or right.r[i] != regs[i] for i in CALLEE_SAVED):
        raise AssertionError((case['name'], 'saved GPR/stack/return restoration mismatch'))
    expected = (325, 357)[case['side']] if case['sfc'] else left.r[2]
    if right.r[2] != expected:
        raise AssertionError((case['name'], 'return mismatch', left.r[2], right.r[2], expected))
    expected_path = ['sfc'] if case['sfc'] else ['fallback']
    if right.events != expected_path:
        raise AssertionError((case['name'], 'wrong arithmetic path', right.events))
    if case['sfc'] and (right.tail_core != expected or left.r[2] != (336, 326)[case['side']]):
        raise AssertionError((case['name'], 'representative core or PS1 baseline mismatch', left.r[2], right.tail_core))
    return {'name': case['name'], 'caller': hex(case['caller']), 'side': case['side'],
            'path': right.events[0], 'original_return': left.r[2], 'candidate_return': right.r[2],
            'helper_count': len(right.calls), 'stack_store_count': sum(x[0] == 'damage_function' for x in right.mem.writes),
            'original_host_steps': old_steps, 'candidate_host_steps': new_steps}


def cases():
    callers = [0x8007C69C, 0x8008D5A8, 0x80093F0C, 0x80094034, 0x80095284, 0x87654320]
    result = []
    for caller in callers:
        for side in (0, 1):
            result.append(dict(name=f'caller_{caller:08x}_side_{side}', caller=caller, side=side,
                               core=core_fixture(side), sfc=caller == 0x80095284))
    for direction in [(8, 7, 1), (62, 9, 1), (62, 7, 3), (7, 62, 1), (62, 62, 1)]:
        result.append(dict(name='unsupported_' + '_'.join(map(str, direction)), caller=0x80095284, side=0,
                           direction=direction, core=core_fixture(0), sfc=False))
    for side in (0, 1):
        for flags in (0, 1, 4, 6, 7, 0xFFFF):
            result.append(dict(name=f'flags_{flags}_side_{side}', caller=0x80095284, side=side,
                               flags=flags, core=core_fixture(side), sfc=False))
        result.append(dict(name=f'wrong_result_side_{side}', caller=0x80095284, side=side,
                           result=0x80100000, core=core_fixture(side), sfc=False))
    rng = random.Random(0x65F011)
    for index in range(256):
        side = index & 1
        c = dict(weapon_power=rng.randrange(65536), weapon_percent=rng.choice((0, 40, 70, 100)),
                 pilot_attack=rng.randrange(256), attack_morale=rng.randrange(256),
                 attack_percent=rng.randrange(256), armor=rng.randrange(65536),
                 defense_morale=rng.randrange(256), defense_percent=rng.randrange(256),
                 tile_percent=rng.randrange(256), selector=index & 1)
        result.append(dict(name=f'fallback_scalar_{index}', caller=callers[index % 4], side=side,
                           core=c, sfc=False, map_byte=index & 15, lookup_byte=0x40 if index & 1 else 0))
    for index, case in enumerate(result): case['seed'] = 0x65F00000 + index
    return result


def main():
    source = original_words()
    generated = gen.generate()
    candidate = {gen.START + 4 * i: w for i, w in enumerate(struct.unpack('<' + str(len(generated['payload']) // 4) + 'I', generated['payload']))}
    audit = scratch_audit(source)
    rows = [compare(case, source, generated, candidate) for case in cases()]
    result = {
        'status': 'passed', 'scope': 'Whole nominated damage function with synthetic opaque-helper fixtures',
        'cases': len(rows), 'sfc_cases': sum(row['path'] == 'sfc' for row in rows),
        'fallback_cases': sum(row['path'] == 'fallback' for row in rows),
        'candidate_sha256': hashlib.sha256(generated['payload']).hexdigest(),
        'active_candidate_bytes': generated['active_bytes'], 'padding_bytes': generated['padding_bytes'],
        'whole_helper_order_and_declared_arguments_equal': True,
        'prefix_registers_except_relocated_ra_and_reads_equal': True,
        'all_function_and_opaque_helper_writes_equal': True,
        'callee_saved_registers_original_sp_and_return_pc_restored': True,
        'a2_a3_audit': audit,
        'native_execution': False, 'game_execution': False, 'exe_or_media_write': False,
        'observer_or_native_helper_body_validated': False,
        'helper_contracts': {hex(k): [gen.REGS[i] for i in v] for k, v in HELPER_ARGS.items()},
        'limitations': ['Synthetic builder outputs are fixtures, not real helper execution.',
                        'Callee-saved ABI preservation and declared helper argument signatures are explicit assumptions.',
                        'Neutral tail helper result 0 is an explicit fixture.',
                        'No native observer wiring, arbitrary-state profile safety, interrupts, or cycle timing claim.',
                        'No HP, EN, ammo commit or caller outside this function is executed.'],
        'rows': rows,
    }
    Path(__file__).with_name('whole-function-validation.json').write_text(json.dumps(result, separators=(',', ':')) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except MissingPrivateInput as exc:
        result = {'status': 'skipped_missing_private_input', 'cases': 0, 'reason': str(exc)}
        Path(__file__).with_name('whole-function-validation.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
        raise SystemExit(2)
