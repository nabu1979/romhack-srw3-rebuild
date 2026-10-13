"""Bounded local host interpreter for the specified replacement spans only.

This is neither game execution nor a native CPU test. External helpers are opaque
host effects, and all memory is synthetic. No executable/media files are written.
"""
from dataclasses import dataclass, field
from pathlib import Path
import json
import random

from replacements import REPLACEMENTS, REG
from source_input import original_words, MissingPrivateInput

MASK = 0xFFFFFFFF
HELPERS = {0x800B3E90, 0x800697BC}


def signed(value, bits=32):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def mix(value):
    value = (value ^ (value >> 16)) * 0x7FEB352D & MASK
    value = (value ^ (value >> 15)) * 0x846CA68B & MASK
    return (value ^ (value >> 16)) & MASK


@dataclass
class HostState:
    seed: int
    regs: list
    memory: dict = field(default_factory=dict)
    trace: list = field(default_factory=list)
    calls: list = field(default_factory=list)
    pending_load: object = None
    hi: int = 0
    lo: int = 0

    def byte(self, addr):
        addr &= MASK
        return self.memory.get(addr, mix(addr ^ self.seed) & 255)

    def load(self, addr, width):
        addr &= MASK
        value = sum(self.byte(addr + i) << (8 * i) for i in range(width))
        self.trace.append(('read', addr, width, value))
        return value

    def store(self, addr, width, value):
        addr &= MASK
        value &= (1 << (width * 8)) - 1
        self.trace.append(('write', addr, width, value))
        for i in range(width):
            self.memory[(addr + i) & MASK] = (value >> (i * 8)) & 255

    def helper(self, target):
        # Capture every GPR except the link PC, plus HI/LO. No clobber summary is
        # assumed: even callee-saved GPRs may receive arbitrary equal host outputs.
        self.calls.append((target, tuple(self.regs[:31]), self.hi, self.lo))
        ordinal = len(self.calls)
        original = tuple(self.regs)
        for reg in range(1, 31):
            if reg != REG['sp']:
                self.regs[reg] = mix(self.seed ^ ordinal * 0x12345 ^ reg * 0x9E3779B9)
        self.hi = mix(self.seed ^ 0x11111111 ^ ordinal)
        self.lo = mix(self.seed ^ 0x22222222 ^ ordinal)
        # An opaque, equal synthetic memory side effect is carried through both
        # executions; it is not a write to an actual game/RAM image.
        self.store(0x81000000 + ordinal * 4, 4, mix(original[4] ^ original[5] ^ self.seed))


def run(code, start, state):
    pc, delayed_control = start, None
    steps = 0
    while pc in code:
        steps += 1
        if steps > 256:
            raise RuntimeError('bounded local path exceeded 256 instructions')
        word = code[pc]
        op, rs, rt, rd = word >> 26, (word >> 21) & 31, (word >> 16) & 31, (word >> 11) & 31
        shift, fn, immediate = (word >> 6) & 31, word & 63, word & 0xFFFF
        simm = signed(immediate, 16)
        r = state.regs
        write, new_load, control = None, None, None
        if op == 0:
            if fn == 0: write = rd, (r[rt] << shift) & MASK
            elif fn == 2: write = rd, r[rt] >> shift
            elif fn == 3: write = rd, signed(r[rt]) >> shift & MASK
            elif fn == 4: write = rd, r[rt] << (r[rs] & 31) & MASK
            elif fn == 6: write = rd, r[rt] >> (r[rs] & 31)
            elif fn == 8: control = r[rs]
            elif fn == 0x21: write = rd, (r[rs] + r[rt]) & MASK
            elif fn == 0x23: write = rd, (r[rs] - r[rt]) & MASK
            elif fn == 0x24: write = rd, r[rs] & r[rt]
            elif fn == 0x25: write = rd, r[rs] | r[rt]
            elif fn == 0x2A: write = rd, int(signed(r[rs]) < signed(r[rt]))
            elif fn == 0x2B: write = rd, int(r[rs] < r[rt])
            else: raise ValueError(f'unsupported SPECIAL {fn:02X}')
        elif op == 9: write = rt, (r[rs] + simm) & MASK
        elif op == 10: write = rt, int(signed(r[rs]) < simm)
        elif op == 11: write = rt, int(r[rs] < (simm & MASK))
        elif op == 12: write = rt, r[rs] & immediate
        elif op == 13: write = rt, r[rs] | immediate
        elif op == 14: write = rt, r[rs] ^ immediate
        elif op == 15: write = rt, immediate << 16
        elif op in (35, 36, 37):
            new_load = rt, state.load((r[rs] + simm) & MASK, {35: 4, 36: 1, 37: 2}[op])
        elif op == 40:
            state.store((r[rs] + simm) & MASK, 1, r[rt])
        elif op in (4, 5):
            taken = (r[rs] == r[rt]) if op == 4 else (r[rs] != r[rt])
            control = (pc + 4 + simm * 4) & MASK if taken else pc + 8
        elif op in (2, 3):
            control = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
            if op == 3:
                write = REG['ra'], pc + 8
        else:
            raise ValueError(f'unsupported opcode {op:02X}')
        # Read operands first. A preceding load becomes visible after this
        # instruction. Explicit writes supersede a coincident delayed write.
        if state.pending_load is not None:
            target, value = state.pending_load
            if target:
                r[target] = value
        if write is not None and write[0]:
            r[write[0]] = write[1] & MASK
        state.pending_load = new_load
        r[0] = 0
        next_pc = delayed_control if delayed_control is not None else pc + 4
        if delayed_control is not None and control is not None:
            raise RuntimeError('control transfer in branch delay slot')
        delayed_control = control
        pc = next_pc
        if pc in HELPERS:
            if delayed_control is not None or state.pending_load is not None:
                raise RuntimeError('unresolved delay at opaque helper entry')
            state.helper(pc)
            pc = state.regs[REG['ra']]
    if delayed_control is not None:
        raise RuntimeError('exited before branch delay slot')
    return pc, steps


def compare_case(block, words, seed, trial):
    rng = random.Random(seed)
    regs = [0] + [rng.getrandbits(32) for _ in range(31)]
    regs[REG['sp']] = 0x801A0000
    # Exercise all terrain kinds predictably, independently of the PRNG.
    regs[REG['v0']] = (regs[REG['v0']] & ~(3 << 27)) | ((trial & 3) << 27)
    pending = (REG['s0'], rng.getrandbits(32)) if block.name == 'epilogue_return_delay' else None
    left = HostState(seed, regs.copy(), pending_load=pending, hi=seed ^ 0x1234, lo=seed ^ 0x5678)
    right = HostState(seed, regs.copy(), pending_load=pending, hi=seed ^ 0x1234, lo=seed ^ 0x5678)
    # Real branch inputs are restricted masks at this boundary.
    if block.name == 'linked_selection':
        left.regs[REG['a1']] = right.regs[REG['a1']] = 0x80 if trial & 1 else 0
    if block.name == 'tile_default_first':
        left.regs[REG['v1']] = right.regs[REG['v1']] = 0 if trial & 1 else 0x18000000
    extra = 4 if block.name == 'tile_default_first' else 0
    original = {pc: word for pc, word in words.items() if block.start <= pc < block.end + extra}
    ext = {0x800B3E90: 0x800B3E90, 0x800697BC: 0x800697BC, 0x8007BB78: 0x8007BB78}
    assembled, _ = block.assemble(block.start, ext)
    replacement = {block.start + i * 4: word for i, word in enumerate(assembled)}
    if extra:
        replacement[block.start + block.size] = words[block.end]
    old_exit, old_steps = run(original, block.start, left)
    new_exit, new_steps = run(replacement, block.start, right)
    mapped_new_end = block.start + block.size + extra
    if new_exit == mapped_new_end:
        new_exit = block.end + extra
    if old_exit != new_exit:
        raise AssertionError((block.name, trial, 'different exit', hex(old_exit), hex(new_exit)))
    excluded = {REG['ra']}
    if block.name in {'unit_selection_join', 'tail_flag_bit_test'}:
        excluded.add(REG['v0'])  # Explicitly checked static dead-value discharge in README.
    differences = [(i, left.regs[i], right.regs[i]) for i in range(32) if i not in excluded and left.regs[i] != right.regs[i]]
    if differences or left.trace != right.trace or left.calls != right.calls or left.memory != right.memory or left.pending_load != right.pending_load or (left.hi, left.lo) != (right.hi, right.lo):
        raise AssertionError((block.name, trial, 'register differences', differences, 'calls_equal', left.calls == right.calls,
                              'trace_equal', left.trace == right.trace, 'pending', left.pending_load, right.pending_load))
    return len(left.calls), old_steps, new_steps


def main():
    words = original_words()
    rows = []
    for block in REPLACEMENTS:
        helper_calls, original_steps, replacement_steps = 0, 0, 0
        for trial in range(4096):
            calls, old_steps, new_steps = compare_case(block, words, 0x65C0A000 + trial, trial)
            helper_calls += calls
            original_steps += old_steps
            replacement_steps += new_steps
        rows.append({'name': block.name, 'cases': 4096, 'opaque_helper_calls': helper_calls,
                     'original_host_steps': original_steps, 'replacement_host_steps': replacement_steps,
                     'equal': True})
    result = {
        'host_interpreter_only': True,
        'native_game_cpu_execution': False,
        'synthetic_memory_only': True,
        'opaque_helpers_may_clobber_all_gprs_except_zero_sp_ra': True,
        'equal_registers_except_relocated_ra_and_explicit_dead_v0': True,
        'read_write_trace_width_address_order_and_value_equal': True,
        'hilo_equal': True,
        'cases': sum(row['cases'] for row in rows),
        'blocks': rows,
        'not_a_global_cfg_or_native_equivalence_proof': True,
    }
    Path(__file__).with_name('differential-validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    try:
        main()
    except MissingPrivateInput as exc:
        result = {'status': 'skipped_missing_private_input', 'cases': 0, 'reason': str(exc)}
        Path(__file__).with_name('differential-validation.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
        raise SystemExit(2)
