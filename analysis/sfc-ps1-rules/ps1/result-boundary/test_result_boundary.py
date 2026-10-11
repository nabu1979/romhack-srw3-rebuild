# SPDX-License-Identifier: MIT
"""Identity/gate negative checks and selected MIPS edge decoding; no CPU emulation."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
import inspect_result_boundary as audit
import audit_result_addresses as addresses
import unittest
import io


def must_reject(fn, data):
    try:
        fn(data)
    except ValueError:
        return
    raise AssertionError("Negative test unexpectedly accepted input")


def word(b, pc):
    return struct.unpack("<I", audit.payload(b, pc, 4))[0]


def target(w, pc):
    op = w >> 26
    if op in (2, 3):
        return ((pc+4) & 0xf0000000) | ((w & 0x03ffffff) << 2)
    if op in (1, 4, 5, 6, 7):
        delta = w & 0xffff
        if delta & 0x8000:
            delta -= 0x10000
        return pc + 4 + delta*4
    raise ValueError("Not a supported control-transfer word")


def run(b):
    checks = []
    report = audit.inspect_bytes(b)
    checks.append("exact input passes all identity, layout, instruction, region, pointer gates")
    assert report == audit.inspect_bytes(b)
    checks.append("deterministic report")
    must_reject(audit.inspect_bytes, b[:-1])
    checks.append("truncated input rejected")
    changed = bytearray(b)
    changed[0x100] ^= 1
    must_reject(audit.inspect_bytes, changed)
    checks.append("same payload with different header rejected by identity")
    changed = bytearray(b)
    changed[0x80095758-audit.BASE+0x800] ^= 1
    must_reject(audit.inspect_bytes, changed)
    must_reject(audit.check_gates, changed)
    checks.append("paired-result-store mutation rejected by identity and independent instruction gates")
    changed = bytearray(b)
    changed[0x80095110-audit.BASE+0x800] ^= 1
    must_reject(audit.check_gates, changed)
    checks.append("non-anchor producer mutation rejected by region hash gate")
    changed = bytearray(b)
    changed[0x80052818-audit.BASE+0x800] ^= 1
    must_reject(audit.check_gates, changed)
    checks.append("side descriptor pointer mutation rejected by pointer gate")
    edges = {
        0x800949f8: 0x8009510c, 0x800951bc: 0x8007b17c,
        0x800951e4: 0x8007c798, 0x800951fc: 0x80095758,
        0x80095224: 0x80098224, 0x8009527c: 0x8007b598,
        0x80095964: 0x80095980, 0x80095970: 0x80095dac,
        0x800d2dd0: 0x800d3108, 0x800d341c: 0x800d3b50,
        0x800d7598: 0x800d2c00, 0x800982ec: 0x8010a7f0,
        0x8007c8a4: 0x8010a7f0, 0x800d3b50: 0x8010a7f0
    }
    for pc, expected in edges.items():
        assert target(word(b, pc), pc) == expected
    checks.append("14 independently decoded direct call/branch edges match")
    assert word(b, 0x80095758) >> 26 == 41
    assert word(b, 0x8009575c) >> 26 == 41
    assert word(b, 0x80095758) & 0xffff == 4
    assert word(b, 0x8009575c) & 0xffff == 2
    checks.append("paired damage stores are halfword writes at +4 and +2")
    return {"input_sha256": hashlib.sha256(b).hexdigest(), "all_passed": True,
            "check_count": len(checks), "checks": checks,
            "instruction_gate_count": report["instruction_gate_count"],
            "region_hash_gate_count": len(audit.SPANS), "pointer_gate_count": len(audit.POINTERS),
            "control_transfer_edges": {hex(k): hex(v) for k, v in edges.items()},
            "runtime_execution": False,
            "meaning": "Static artifact/gate verification only, not behavioral emulation or real-hardware validation"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exe", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    before = a.exe.read_bytes()
    result = run(before)
    ea = addresses.audit_bytes(before)
    import test_effective_address
    import test_result_address_semantics
    suite = unittest.TestSuite([
        unittest.defaultTestLoader.loadTestsFromModule(test_effective_address),
        unittest.defaultTestLoader.loadTestsFromModule(test_result_address_semantics)
    ])
    log = io.StringIO()
    tests = unittest.TextTestRunner(stream=log, verbosity=0).run(suite)
    assert tests.wasSuccessful(), log.getvalue()
    result["semantic_address_audit"] = {
        "effective_address_proofs": ea["effective_address_proof_count"],
        "bios_stub_semantic_proof": ea["bios_stub_semantic_proof"],
        "helper_unit_tests": tests.testsRun, "helper_unit_tests_passed": tests.wasSuccessful(),
        "conclusions_changed": ea["claim_changed"]
    }
    assert a.exe.read_bytes() == before
    result["input_unchanged"] = True
    text = json.dumps(result, indent=2) + "\n"
    if a.output:
        if a.output.resolve() == a.exe.resolve():
            raise ValueError("Refusing to overwrite input")
        a.output.write_text(text)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
