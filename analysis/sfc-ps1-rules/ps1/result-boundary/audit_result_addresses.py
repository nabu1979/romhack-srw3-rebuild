# SPDX-License-Identifier: MIT
"""Independent semantic EA checks for selected result-boundary witnesses.

Local straight-line proofs only. No pointer dereference ownership, code reachability,
load execution, or complete register/data-flow analysis is claimed.
"""
import argparse
import json
import struct
from pathlib import Path
from effective_address import AddressProofError, LOADS, STORES, lui_memory_address, written_register
import inspect_result_boundary as boundary


def signed16(value):
    value &= 0xffff
    return value - 0x10000 if value & 0x8000 else value


def require(ok, message):
    if not ok:
        raise AddressProofError(message)


def lui_addiu_address(words):
    words = tuple(words)
    require(len(words) >= 2, "LUI and ADDIU required")
    first, last = words[0], words[-1]
    base = (first >> 16) & 31
    require(first >> 26 == 15 and not ((first >> 21) & 31) and base != 0, "Invalid LUI")
    require(last >> 26 == 9 and ((last >> 21) & 31) == base, "ADDIU source/base mismatch")
    require((last >> 16) & 31 != 0, "Address discarded into zero register")
    for word in words[1:-1]:
        require(written_register(word) != base, "Base clobbered before ADDIU")
    return (((first & 0xffff) << 16) + signed16(last)) & 0xffffffff


def lui_addiu_memory_address(words):
    words = tuple(words)
    require(len(words) == 3, "Only contiguous LUI/ADDIU/memory triples are supported")
    address = lui_addiu_address(words[:2])
    reg = (words[1] >> 16) & 31
    require(words[2] >> 26 in LOADS | STORES, "Final instruction is not memory access")
    require((words[2] >> 21) & 31 == reg, "Memory base does not match ADDIU destination")
    return (address + signed16(words[2])) & 0xffffffff


# Expected semantic addresses are written explicitly, not inferred from opcode gates.
WITNESSES = [
    ("caller result record side 0", "addiu", 0x80094298, 0x8009429c, 0x8013c110),
    ("caller result record side 1", "addiu", 0x800942a4, 0x800942a8, 0x8013c108),
    ("caller descriptor pointer table", "addiu", 0x800942b0, 0x800942b4, 0x80052818),
    ("HP commit result record side 0", "addiu", 0x800957d4, 0x800957d8, 0x8013c110),
    ("HP commit result record side 1", "addiu", 0x800957e0, 0x800957e4, 0x8013c108),
    ("raw unit table pointer slot", "memory", 0x80095a48, 0x80095a4c, 0x8013bd34),
    ("side 0 flags consumer", "memory", 0x800c0890, 0x800c0894, 0x8013c110),
    ("side 1 flags consumer", "memory", 0x800c08c4, 0x800c08c8, 0x8013c108),
    ("side 0 primary damage consumer", "memory", 0x800c08a8, 0x800c08ac, 0x8013c112),
    ("script secondary damage consumer", "memory", 0x800d2cb0, 0x800d2cb4, 0x8013c114),
    ("script side flags", "memory", 0x800d2c34, 0x800d2c38, 0x8013c110),
    ("secondary damage clear", "memory", 0x800dbcdc, 0x800dbce0, 0x8013c114),
    ("HP presentation accumulator", "addiu_memory", 0x800d0c50, 0x800d0c58, 0x80157428),
    ("presentation state byte", "addiu_memory", 0x800dbc94, 0x800dbc9c, 0x8015742e),
    ("battle side flags", "memory", 0x800d0b98, 0x800d0b9c, 0x80151450),
    ("side 1 descriptor", "addiu", 0x800d0c48, 0x800d0c4c, 0x8015d948),
    ("scheduler history matrix", "addiu", 0x8007c7f8, 0x8007c7fc, 0x8015d730),
]


def audit_bytes(b):
    boundary.inspect_bytes(b)
    proofs = []
    checkers = {"memory": lui_memory_address, "addiu": lui_addiu_address,
                "addiu_memory": lui_addiu_memory_address}
    for label, kind, start, end, expected in WITNESSES:
        words = [struct.unpack("<I", boundary.payload(b, pc, 4))[0]
                 for pc in range(start, end+4, 4)]
        actual = checkers[kind](words)
        require(actual == expected, "Semantic EA differs: " + label)
        proofs.append({"name": label, "kind": kind, "start": hex(start), "end_inclusive": hex(end),
                       "expected": hex(expected), "decoded": hex(actual), "matched": True,
                       "initial_register": (words[0] >> 16) & 31,
                       "final_base_register": (words[-1] >> 21) & 31,
                       "final_signed_immediate": signed16(words[-1]),
                       "register_chain_and_no_clobber_checked": True})
    stub = [struct.unpack("<I", boundary.payload(b, pc, 4))[0]
            for pc in (0x8010a7f0, 0x8010a7f4, 0x8010a7f8)]
    first, jump, delay = stub
    # Independently decode ADDIU t2,zero,vector; JR t2; ADDIU t1,zero,selector.
    require(first >> 26 == 9 and ((first >> 21) & 31) == 0, "Stub does not load immediate")
    vector_register = (first >> 16) & 31
    require(vector_register != 0 and jump >> 26 == 0 and jump & 63 == 8,
            "Stub does not use JR")
    require((jump >> 21) & 31 == vector_register and (jump & 0x1fffc0) == 0,
            "JR does not use immediate-loaded vector register")
    require(delay >> 26 == 9 and (delay >> 21) & 31 == 0 and (delay >> 16) & 31 == 9,
            "Delay slot does not load BIOS selector register t1")
    require(signed16(first) == 0xa0 and signed16(delay) == 0x2f, "Unexpected BIOS vector/selector")
    return {"schema_version": 1, "input_sha256": boundary.EXPECTED_SHA256,
            "all_passed": True, "effective_address_proof_count": len(proofs), "proofs": proofs,
            "bios_stub_semantic_proof": {"entry": "0x8010a7f0", "vector": "0xa0",
                                          "selector": "0x2f", "vector_register": vector_register,
                                          "selector_register": 9, "selector_is_delay_slot": True},
            "relationships": {"secondary_damage": "0x8013c110 + 4 = 0x8013c114",
                              "hp_accumulator": "0x80156cb8 + 0x770 = 0x80157428",
                              "state_byte": "0x80156cb8 + 0x776 = 0x8015742e"},
            "claim_changed": False,
            "limit": "Selected constant addresses only. Dynamic target raw-unit address remains base-pointer value + index*0x1e + 0x16; runtime index/pointer values and reachability are not proved."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exe", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    original = a.exe.read_bytes()
    result = audit_bytes(original)
    require(a.exe.read_bytes() == original, "Input changed")
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if a.output:
        require(a.output.resolve() != a.exe.resolve(), "Refusing to overwrite input")
        a.output.write_text(text)
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
