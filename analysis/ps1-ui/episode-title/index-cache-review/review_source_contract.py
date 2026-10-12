# SPDX-License-Identifier: MIT
"""Independent read-only arithmetic/consumer check. No emulator or game launch.

Supply --exe and --payload. This emits aggregates only; source bytes and input
paths are never serialized. The miniature instruction interpreter executes only
pinned startup and pair-parser snippets with synthetic registers and memory.
It is not a general MIPS emulator or a hardware-safety proof.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

MASK = 0xffffffff
ARENA = 0x8015d974
DATA = ARENA + 36
TABLE = 0x8011d0fc
BIAS = DATA - 179 * 8
EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
NATIVE_SHA = '97913fbaab5299fc83d700aa378f34a1c111a5c6589fdb34e7cf41be64cbcb55'
SPANS = {
    'startup': (0x80054274, 0x80054330, '7b1a161a205e8b1792e8d1e8afa5d14feaa6bdca750b71de7ebbff390707452a'),
    'async_wrapper': (0x80058d8c, 0x80058fe8, '379b95b2ca86055bec8d84bbed4c249aa7064f5b19bf241ab0706c306af56491'),
    'sync_wrapper': (0x80058fe8, 0x80059164, 'd68b8a5700c411f9d1b37de1da0ddd09f82a57cfa32e8d1c71c99df680602427'),
}

def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Snippet:
    def __init__(self, code, registers, memory, pc):
        self.code = code
        self.r = [0] * 32
        for k, v in registers.items():
            self.r[k] = v & MASK
        self.mem = dict(memory)
        self.pc = pc
        self.load = None
        self.branch = None
        self.reads = []
        self.writes = []

    def step(self):
        pc, r = self.pc, self.r
        w = struct.unpack_from('<I', self.code, pc - 0x8000f800)[0]
        op, rs, rt, rd, sa, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
        imm = w & 65535
        simm = imm if imm < 32768 else imm - 65536
        old_branch, old_load = self.branch, self.load
        self.branch = self.load = None
        changed = None
        def put(reg, value):
            nonlocal changed
            changed = reg
            r[reg] = value & MASK
        if op == 0:
            if fn == 0: put(rd, r[rt] << sa)
            elif fn == 2: put(rd, r[rt] >> sa)
            elif fn == 4: put(rd, r[rt] << (r[rs] & 31))
            elif fn == 0x21: put(rd, r[rs] + r[rt])
            elif fn == 0x23: put(rd, r[rs] - r[rt])
            elif fn == 0x25: put(rd, r[rs] | r[rt])
            else: raise ValueError('Unsupported pinned special instruction')
        elif op in (8, 9): put(rt, r[rs] + simm)
        elif op == 12: put(rt, r[rs] & imm)
        elif op == 15: put(rt, imm << 16)
        elif op in (4, 5):
            take = (r[rs] == r[rt]) if op == 4 else (r[rs] != r[rt])
            self.branch = pc + 4 + simm * 4 if take else pc + 8
        elif op in (2, 3):
            if op == 3: put(31, pc + 8)
            self.branch = ((pc + 4) & 0xf0000000) | ((w & 0x3ffffff) << 2)
        elif op in (35, 36):
            n = 4 if op == 35 else 1
            address = (r[rs] + simm) & MASK
            need(n == 1 or address % 4 == 0, 'Aligned word load')
            self.reads.append((pc, address, n))
            self.load = (rt, sum(self.mem[address+i] << (8*i) for i in range(n)))
        elif op == 43:
            address = (r[rs] + simm) & MASK
            need(address % 4 == 0, 'Aligned word store')
            self.writes.append((pc, address, r[rt]))
            for i in range(4): self.mem[address+i] = (r[rt] >> (8*i)) & 255
        else:
            raise ValueError('Unsupported pinned instruction')
        if old_load is not None:
            reg, value = old_load
            # No ambiguous same-register overlap is used by these snippets.
            need(reg != changed, 'Load/write overlap outside model scope')
            r[reg] = value
        r[0] = 0
        self.pc = old_branch if old_branch is not None else pc + 4

    def until(self, stop, maximum=100):
        for _ in range(maximum):
            if self.pc == stop: return
            self.step()
        raise ValueError('Snippet did not reach expected endpoint')


def put(memory, address, value):
    for i, b in enumerate(struct.pack('<I', value)): memory[address+i] = b


def review(exe, native):
    need(digest(exe) == EXE_SHA and digest(native) == NATIVE_SHA, 'Pinned source identity')
    for begin, end, expected in SPANS.values():
        left = exe[begin-0x8000f800:end-0x8000f800]
        right = native[begin-0x80010000:end-0x80010000]
        need(digest(left) == expected and left == right, 'Pinned consumer span')
    heaps = []
    for delta in (0, 64):
        code = bytearray(exe)
        struct.pack_into('<I', code, 0x800542c8-0x8000f800, 0x2484d970+delta)
        memory = {}
        put(memory, 0x80124408, 0x8000)
        cpu = Snippet(code, {2:0x200000, 8:0x80000000}, memory, 0x800542c4)
        cpu.until(0x8010b130)
        heaps.append((cpu.r[4], cpu.r[5]))
        need(cpu.r[4] == ARENA+delta and cpu.r[5] == 0x9a690-delta, 'Actual startup arithmetic')
    need(heaps[0][0]+heaps[0][1] == heaps[1][0]+heaps[1][1] == 0x801f8004, 'Unchanged argument endpoint')
    need(all(heaps[0][0] % a == heaps[1][0] % a for a in (4,8,16,32,64)), 'Alignment residue')
    cases = 0
    for kind in ('async', 'sync'):
        for index in range(179, 182):
            # Includes nonzero high bytes to test endian assembly and arithmetic.
            for first, second in ((0,0), (0x123456, 0x129abc), (0x204081, 0x205183)):
                memory = {}
                put(memory, TABLE, BIAS)
                put(memory, 0x80150d5c, 7)
                for offset in range(24): memory[DATA+offset] = 0xa5
                pair = DATA+(index-179)*8
                put(memory, pair, first); put(memory, pair+4, second)
                if kind == 'async':
                    cpu = Snippet(exe, {3:TABLE,6:3,17:17,20:index}, memory, 0x80058dfc)
                    # Stop at the job allocator before it executes, then execute
                    # the JAL and its delay-slot offset calculation.
                    cpu.until(0x80058f4c); cpu.step(); cpu.step()
                    offset, size = cpu.r[19], cpu.r[16]
                else:
                    put(memory, 0x80150d5c, 7)
                    cpu = Snippet(exe, {3:TABLE,4:17,5:17,6:index,9:3,29:0x801f0000}, memory, 0x80059044)
                    cpu.until(0x80059140)
                    offset, size = cpu.r[6], int.from_bytes(bytes(cpu.mem[0x801f0010+i] for i in range(4)), 'little')
                need((offset,size) == (index*8+first,second-first+4), 'Original consumer formula')
                pair_reads = [(a,n) for _,a,n in cpu.reads if DATA <= a < DATA+24]
                need(len(pair_reads) == 8 and sorted(a for a,n in pair_reads) == list(range(pair,pair+8)), 'Exactly selected eight bytes')
                need(all(n == 1 for _,n in pair_reads), 'Byte consumer width')
                need(all(not (ARENA <= a < ARENA+64) or pair <= a < pair+8 for _,a,n in cpu.reads), 'No arena management reads')
                cases += 1
    return {
        'schema':'srw3-index-cache-independent-source-review-v1',
        'input_hashes':{'original_exe':digest(exe),'observed_native':digest(native)},
        'source_spans_verified':len(SPANS),
        'heap_variants_checked':2,
        'heap_base_delta':64,'heap_size_delta':-64,'upper_argument_endpoint_unchanged':True,
        'alignment_residue_preserved_through':64,
        'synthetic_original_consumer_cases_passed':cases,
        'both_wrapper_formulas_match':True,
        'selected_pair_only_eight_byte_loads':True,
        'game_emulator_launches':0,'external_writes':0,
        'limits':['Synthetic source snippets do not execute a game, BIOS allocator, interrupt, or DMA.',
                  'Runtime initialization, leases, abort cleanup and A/B semantics require separate review.',
                  'Only the current 64-byte arena and three entries are in scope; native permanent integration is unproved.']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exe',type=Path,required=True);p.add_argument('--payload',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    original=a.exe.read_bytes();native=a.payload.read_bytes()
    result=review(original,native)
    need(a.exe.read_bytes()==original and a.payload.read_bytes()==native,'Inputs unchanged')
    root=Path(__file__).resolve().parent.parent
    out=a.output.resolve()
    need(out.is_relative_to(root/'public') or out.is_relative_to(root/'private'),'Owned output only')
    need(not out.exists(),'Fresh output only')
    out.write_text(json.dumps(result,indent=2)+'\n')
    print('PASS: pinned original arithmetic and 18 synthetic consumer cases; no game launch')

if __name__=='__main__': main()
