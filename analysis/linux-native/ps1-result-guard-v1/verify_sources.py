#!/usr/bin/env python3
"""Read-only, pinned source evidence checks. Does not patch or execute game code."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PINS = {
    "private/project/disc/SLPS_025.30": "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319",
    "private/project/generated/SLPS_025.30_full_122.c": "864c863127580188b567a2af8e802f887bbc04ddced9f8423c84e864de443002",
    "private/project/generated/SLPS_025.30_full_136.c": "b6dec2ba8b8eac8b180715ceed8a77aa0e7eeef006e7cbf65dc79bf727752c83",
    "private/project/generated/SLPS_025.30_full_137.c": "25b851136b5eb18524ba1f626e5c00a25b1410014981474417b774c9d4f83683",
    "private/project/generated/SLPS_025.30_full_158.c": "d3712670f63dfeb887dc73a0397f0e9a079a06b12c65c08d9c614b9e8659fb7b",
    "private/wait-recovery-v1-host-validation-02/game/srw_visual_title_decoder.cpp": "4ac8511e69a36868de986002bbcf88947fa6d9c15426824a0680d1e9c6e698c6",
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def function(text, name):
    marker = "void " + name + "("
    require(text.count(marker) == 1, "ambiguous function " + name)
    start = text.index(marker)
    end = text.find("\n}\n", start)
    require(end >= 0, "unterminated function " + name)
    return text[start:end + 3]

def boot_reader(boot):
    require(boot[:8] == b"PS-X EXE" and len(boot) >= 0x800, "not pinned PS-X EXE")
    base, size = struct.unpack_from("<II", boot, 0x18)
    require(base == 0x80010000 and size == 0x12c800 and len(boot) == 0x800 + size,
            "unexpected PS-X layout")
    def read(address, width):
        offset = address - base + 0x800
        require(width > 0 and offset >= 0x800 and offset + width <= len(boot), "BOOT address range")
        return boot[offset:offset + width]
    return read

def derive(boot, shard136, shard137, shard158):
    read = boot_reader(boot)
    word = lambda address: struct.unpack("<I", read(address, 4))[0]
    require(read(0x80011e4f, 2) == bytes((0x89, 4)), "original result opcode/operand")
    require(word(0x8011dc08 + 0x89 * 4) == 0x800934f4, "original opcode dispatcher")
    require(word(0x80122760 + 4 * 4) == 0x8009426c, "original 89/04 calculator target")
    require(word(0x8011dc08 + 0x70 * 4) == 0x800d46d4, "animation opcode dispatcher")
    require(word(0x80123180 + 5 * 4) == 0x800d5638, "animation 70/05 target")
    require(read(0x8001845e, 2) == bytes((0x70, 5)), "animation operand")

    result_instruction = word(0x80094bf4)
    require(result_instruction >> 16 == 0x2402, "normal result must be addiu v0,zero,imm16")
    result = result_instruction & 0xffff
    require(result == 0x6001, "derived result value changed")
    instructions = {
        0x8009426c: 0x27bdf840, # calculator SP -= 0x7c0
        0x80094270: 0xafbf07bc, # save RA
        0x80094c3c: 0x8fbf07bc, # restore RA
        0x80094c64: 0x27bd07c0, # restore SP
        0x80094c68: 0x03e00008, # JR RA
        0x80094c6c: 0x00000000, # delay NOP
        0x800934f4: 0x27bdffe8, # wrapper SP -= 24
        0x80093504: 0xafbf0010, # save wrapper RA
        0x80093520: 0x0040f809, # JALR V0, sets RA to 0x80093528
        0x80093528: 0x8fbf0010, # restore caller RA
        0x8009352c: 0x27bd0018, # wrapper SP += 24
        0x80093530: 0x03e00008, # JR RA
        0x80093534: 0x00000000, # no V0 change in delay
        0x80095758: 0xa6720004, # original damage publication S3+4
        0x8009575c: 0xa6720002, # original damage publication S3+2
    }
    for address, instruction in instructions.items():
        require(word(address) == instruction, "instruction changed at " + hex(address))
    calculator = function(shard136, "func_8009426C")
    wrapper = function(shard136, "func_800934F4")
    tail = calculator[calculator.index("\nblock_80094BF4:"):]
    require(re.findall(r"uint32_t (_jt_\w+) = cpu->gpr\[31\]", calculator) == ["_jt_80094C68"],
            "calculator normal-return count/site")
    require(len(re.findall(r"cpu->gpr\[2\]\s*=", tail)) == 1,
            "calculator V0 modified after normal-return assignment")
    require("cpu->gpr[2] = 24577;" in tail, "generated normal V0 assignment")
    wrapper_tail = wrapper[wrapper.index("\nblock_80093528:"):]
    require(not re.search(r"cpu->gpr\[2\]\s*=", wrapper_tail), "wrapper changes result V0")
    require("cpu->gpr[31] = 0x80093528u;" in wrapper, "calculator caller RA")
    require("0x2442C110u" in calculator and "0x2442C108u" in calculator,
            "primary/secondary publication record pointers")
    helper = function(shard137, "func_8009510C")
    for instruction in ("0xA6720004u", "0xA6720002u"):
        require(instruction in helper, "original damage publication store")
    animation = function(shard158, "func_800D5638")
    require("psx_slice_block(cpu, 0x800D5660u, 25u, 0)" in animation,
            "existing animation observation boundary")
    return {
        "status": "static_source_evidence_only_no_guest_execution",
        "result_operand": "0x80011E50", "opcode_dispatcher": "0x800934F4",
        "subcommand_target": "0x8009426C", "normal_return": hex(result),
        "return_value_assignment": "0x80094BF4", "calculator_jr": "0x80094C68",
        "calculator_caller_ra": "0x80093528", "vm_caller_ra": "0x80069AF4",
        "record_addresses": ["0x8013C108", "0x8013C110"],
        "calculator_sha256": hashlib.sha256(calculator.encode()).hexdigest(),
        "wrapper_sha256": hashlib.sha256(wrapper.encode()).hexdigest(),
        "helper_sha256": hashlib.sha256(helper.encode()).hexdigest(),
    }

def verify(root=ROOT):
    content = {}
    for relative, expected in PINS.items():
        raw = (root / relative).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, "unapproved source identity: " + relative)
        content[relative] = raw
    shard = lambda n: content[f"private/project/generated/SLPS_025.30_full_{n}.c"].decode()
    evidence = derive(content["private/project/disc/SLPS_025.30"], shard(136), shard(137), shard(158))
    evidence["source_pins"] = PINS
    return evidence

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(verify(args.root), indent=2))
