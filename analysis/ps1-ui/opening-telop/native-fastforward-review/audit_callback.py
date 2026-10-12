# SPDX-License-Identifier: MIT
"""Read-only independent callback comparison using ABI-valid synthetic callees.

The original callback's extra update is a test oracle, not new runtime evidence.
This program does not invoke PCSX, modify original inputs, or import a producer
emulator. The separately authored MIPS model executes both instruction streams.
"""
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from mips_model import Machine, words

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
START, END = 0x800e97ac, 0x800e994c
ORIGINAL_SHA = '71dfe0a74cdb8670416c3d879b3dd64690f5574d8e5731b82b3fedbdd5dd582d'
EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
GP, SP, VP, RP, RETURN = 0x8013bcf0, 0x801fff00, 0x80160000, 0x80168000, 0x80012340
PAD, SCRIPT_PC = 0x801557e0, 0x8016b928
CALL_ARGS = {0x80104fb8: 2, 0x80069758: 2, 0x800ea350: 0,
             0x800e9d2c: 0, 0x800e9ad0: 0, 0x800e9e4c: 0,
             0x80109750: 2, 0x800ee234: 1, 0x80109790: 3}


def need(ok, message):
    if not ok: raise ValueError(message)


def sha(blob): return hashlib.sha256(blob).hexdigest()


def source():
    exe = (ROOT / 'private/inputs/ps1-extracted/boot.exe').read_bytes()
    need(sha(exe) == EXE_SHA, 'original EXE identity')
    original = exe[START - 0x8000f800:END - 0x8000f800]
    need(sha(original) == ORIGINAL_SHA, 'original callback identity')
    native, labels = public_source()
    return original, native, labels


def public_source():
    """Self-authored producer code only; no private original or trace needed."""
    spec = importlib.util.spec_from_file_location('producer_builder', HERE.parent / 'native-fastforward/build_hook.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    native, rows, labels = module.generate()
    need(len(native) <= END - START and len(native) % 4 == 0, 'fixed callback allocation')
    need(len(rows) * 4 == len(native), 'builder row coverage')
    native += bytes(END - START - len(native))
    return native, labels


def run(blob, end_pc, config, oracle=False):
    initial = [((i + 17) * 0x1234567) & 0xffffffff for i in range(32)]
    initial[0], initial[28], initial[29], initial[31] = 0, GP, SP, RETURN
    m = Machine(words(blob, START), START, initial)
    for address in range(SP - 64, SP + 32): m.put(address, 0x51, 1)
    m.put(GP + 0x314, RP); m.put(GP + 0x374, VP); m.put(GP + 0x368, 0)
    m.put(0x8013c060, config.get('buffer', 0))
    for buf in range(2):
        for offset in (12, 20, 28): m.put(RP + buf * 4 + offset, 0x80170000 + offset * 0x100 + buf * 0x1000)
        m.put(VP + 0xa38 + buf * 4, 0x80178000 + buf * 0x1000)
    for offset in (0, 4, 8): m.put(RP + offset, 0xdead0000 + offset)
    m.put(VP, config.get('threads', 16), 2)
    m.put(VP + 0xa24, config.get('palette', 0), 2)
    m.put(VP + 0xa28, 0x1234)
    m.put(VP + 0xf4, config.get('script_pc', SCRIPT_PC))
    m.put(PAD + 2, config.get('pressed', 0), 2)
    m.put(PAD + 4, config.get('held', 0), 2)
    log, endpoints, vm_calls, callbacks, extras, steps = [], [], 0, 0, 0, 0
    update_visits, last_visits = 0, 0
    while m.pc != RETURN:
        steps += 1
        need(steps < 10000, 'synthetic execution did not terminate')
        if m.pc == end_pc:
            signal = m.get(VP + 0xa28)
            endpoints.append((signal, m.get(VP + 0xf4), m.r[29]))
            if oracle:
                extra = (extras == 0 and config.get('held', 0) & 8 != 0 and signal == 0
                         and (config.get('held', 0) | config.get('pressed', 0)) & 0x820 == 0
                         and last_visits == 16
                         and m.get(VP + 0xf4) == SCRIPT_PC)
                if extra:
                    extras += 1
                    m.pc, m.next_pc = 0x800e97fc, 0x800e9800
                    continue
        if m.pc in CALL_ARGS:
            target = m.pc
            need(m.pending_load is None, 'load result pending across synthetic call')
            args = tuple(m.r[4:4 + CALL_ARGS[target]])
            if target == 0x800ea350:
                vm_calls += 1
                update_visits += 1
                args = (m.get(GP + 0x368),)
                mutation = config.get('change_threads')
                if mutation and vm_calls == mutation[0]: m.put(VP, mutation[1], 2)
            elif target == 0x800e9e4c:
                callbacks += 1
                last_visits, update_visits = update_visits, 0
                signals = config.get('signals', [0, 0])
                m.put(VP + 0xa28, signals[min(callbacks - 1, len(signals) - 1)])
                if 'helper_threads' in config:
                    values = config['helper_threads']
                    m.put(VP, values[min(callbacks - 1, len(values) - 1)], 2)
                if config.get('skip_on_first') and callbacks == 1: m.put(VP + 0xf4, 0x8016b939)
            log.append((target, args))
            return_pc = m.r[31]
            # Every caller-saved GPR is deliberately overwritten, independently
            # of the builder's chosen register allocation. Callee-saved GPRs,
            # SP/GP, caller local slots, and return address are preserved.
            for r in list(range(2, 16)) + [24, 25]: m.r[r] = (0x9e370000 + r * 131 + len(log)) & 0xffffffff
            m.pc, m.next_pc = return_pc, return_pc + 4
        else:
            need(START <= m.pc < END, 'control transfer outside fixed callback/callee contract')
            m.step()
    need(all(m.r[r] == initial[r] for r in list(range(16, 24)) + [28, 29, 30, 31]), 'callee-saved registers, GP, SP, RA restored')
    need(not m.load_hazards, 'instruction reads a load in its delay slot')
    # Caller-local save slots are dead after return. Compare all external writes.
    external_writes = [x for x in m.writes if not SP - 32 <= x[0] < SP]
    return {'calls': log, 'endpoints': endpoints, 'writes': external_writes,
            'vm_calls': vm_calls, 'renderer_calls': sum(t == 0x800ee234 for t, _ in log),
            'instructions': len(m.executed)}


def compare(config, original, native, labels):
    expected = run(original, 0x800e9890, config, True)
    actual = run(native, labels['update_end'], config, False)
    for key in ('calls', 'endpoints', 'writes', 'vm_calls', 'renderer_calls'):
        need(expected[key] == actual[key], f'{key} differs for {config}: original={expected[key]} native={actual[key]}')
    return {'config': config, 'vm_calls': actual['vm_calls'], 'inner_updates': len(actual['endpoints']),
            'renderer_calls': actual['renderer_calls'], 'original_instructions': expected['instructions'],
            'native_instructions': actual['instructions']}


def inspect():
    original, native, labels = source()
    cases = []
    for threads, palette, buffer in itertools.product((-1, 0, 1, 16), (0, 1), (0, 1)):
        for held, pressed, signals, script in ((0, 0, [0, 0], SCRIPT_PC), (8, 0, [0, 0], SCRIPT_PC),
            (8, 0, [1, 0], SCRIPT_PC), (8, 0, [0, 7], SCRIPT_PC),
            (8 | 0x800, 0, [0, 0], SCRIPT_PC), (8, 0x20, [0, 0], SCRIPT_PC),
            (8, 0, [0, 0], 0x8016b939), (0x90f, 0, [0, 0], SCRIPT_PC)):
            cases.append(dict(threads=threads, palette=palette, buffer=buffer, held=held,
                              pressed=pressed, signals=signals, script_pc=script))
    cases += [dict(held=8, skip_on_first=True), dict(threads=16, change_threads=(3, 3)),
              dict(threads=3, change_threads=(3, 16)), dict(held=8, helper_threads=[0, 0])]
    passed, failures = [], []
    for c in cases:
        try: passed.append(compare(c, original, native, labels))
        except (ValueError, KeyError) as e: failures.append({'config': c, 'error': str(e)})
    return {'status': 'PASS' if not failures else 'FAIL', 'scope': 'synthetic independent callback equivalence, not game runtime',
            'audit_source_sha256': sha(Path(__file__).read_bytes()),
            'mips_model_sha256': sha((HERE / 'mips_model.py').read_bytes()),
            'builder_source_sha256': sha((HERE.parent / 'native-fastforward/build_hook.py').read_bytes()),
            'original_sha256': sha(original), 'native_sha256': sha(native),
            'case_count': len(cases), 'passed_count': len(passed), 'failures': failures, 'cases': passed}


if __name__ == '__main__':
    result = inspect()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] == 'PASS' else 1)
