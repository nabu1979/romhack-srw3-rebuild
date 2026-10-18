#!/usr/bin/env python3
"""Verify pinned inputs, or prepare additive splices in a new private directory.

The public script contains integration logic and hashes, never generated game C.
--verify-only reads inputs and validates the proposed additions in memory; it does
not emit a shard, install sources, build, or run the game. Preparation is opt-in.
"""
# SPDX-License-Identifier: MIT
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

BOOT_SHA = "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319"
SHARD136_SHA = "b6dec2ba8b8eac8b180715ceed8a77aa0e7eeef006e7cbf65dc79bf727752c83"
SHARD137_SHA = "25b851136b5eb18524ba1f626e5c00a25b1410014981474417b774c9d4f83683"
DISPATCH_SHA = "4d220cf5836f0ffdc60cfe56514ddf9dd8a15b00e588975ea5a54a04df4563a8"
OUTPUT_SHARDS = ("SLPS_025.30_full_136.c", "SLPS_025.30_full_137.c")
PROFILE = "sfc_owned_ps1_selected_actions_fixed_v1"
BLOCK_DIGESTS = {
    "8009426C": "dcfdfd3b21817fb61473112aefbaac690e5c339a71dbdbd9e21333727b1d68e2",
    "80094618": "bbe67ad48e268aa5dc151f02fbbdbe191fda86c850448f60ff5ec5a46af6a9f2",
    "80094D24": "47fdb5e8430bf75a33b3da9fbfefb27b913e636830403bedde7ac4985d2203de",
    "80095194": "eca1d1102f0158496acc65c47b761eb29153355e3f3211af94e0e38eac99c14f",
    "800957A8": "6cb94ab3f2f94cc78568d888858bdf9758aa9992420a422f8174e2ca93e0975d",
}
TAIL_SHA = "ee0bc4af724e8837182f4ae971586e32ac5c4a12fe2952d0449f65051f0fe380"
COMMIT_TAIL_SHA = "20eaab71c32c71cb7e9158106f7a86a105bc6621bebf76ee48c27c4c9cf0cbea"
COMMIT_FUNCTION_SHA = "5572321e5276aaedf98912adc298fa5c74cf0332762121fc772aedd79888d7b8"
SOURCES = (
    "sfc-owned-trial/runtime_bridge.cpp", "sfc-owned-trial/owned_trial.cpp",
    "sfc-owned-packet/sfc_owned_packet.cpp",
    "sfc-exchange-state/sfc_exchange_state.cpp", "sfc-rng-wire/sfc_rng_wire.cpp",
    "sfc-resolution-kernel/sfc_resolution_kernel.cpp",
    "sfc-fixed-exchange/fixed_exchange.cpp", "sfc-growth-input/sfc_growth_input.cpp",
    "sfc-mech-input/sfc_mech_input.cpp", "sfc-prepared-input/sfc_prepared_input.cpp",
    "sfc-core/sfc_core.cpp",
)
INCLUDES = ("sfc-core", "sfc-growth-input", "sfc-mech-input", "sfc-prepared-input")
INCLUDE = '#include "SLPS_025.30_decls.h"\n'
BUILD_GUARD = """\n/* SRW owned trial: static native only; original source remains private. */
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error SFC owned trial requires static native code without COSIM or PGXP
#endif
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(text, anchor, label):
    require(text.count(anchor) == 1, "Missing or ambiguous " + label)
    return text.index(anchor)


def function(text, name):
    start = unique(text, "void " + name + "(", name)
    stop = text.find("\n}\n", start)
    require(stop >= 0, "Missing function boundary: " + name)
    return text[start:stop + 3]


def block(text, address):
    start = unique(text, "\nblock_" + address + ":\n", "block " + address) + 1
    following = re.search(r"\nblock_[0-9A-F]+:", text[start:])
    require(following is not None, "Missing block boundary: " + address)
    return text[start:start + following.start() + 1]


def tail(text, name, address="80095758"):
    body = function(text, name)
    start = unique(body, "block_" + address + ":\n", name + " tail")
    stop = body.find("    ;  /* label compatibility", start)
    require(stop >= 0, "Missing tail end: " + name)
    return body[start:stop]


def slice_anchor(address, count):
    return f"    if (psx_slice_block(cpu, 0x{address}u, {count}u, 0)) return;\n#endif\n"


def cps_anchor(target):
    return (f"    psx_check_interrupts_at(cpu, 0x{target}u);\n"
            f"    cpu->pc = 0x{target}u; return;  /* CPS jal -> 0x{target} */\n")


def bypass(hook, continuation):
    # Insert AFTER the existing flush: completed JAL and delay-slot accounting
    # is published once. The skipped helper contributes no guest cycles.
    return (f"    if (srw_sfc_owned_{hook}(cpu)) {{\n"
            f"        psx_check_interrupts_at(cpu, 0x{continuation}u);\n"
            f"        cpu->pc = 0x{continuation}u; return;\n"
            "    }\n")


ADMIT = "    (void)srw_sfc_owned_admit(cpu);\n"
COMMIT_ENTER = "    (void)srw_sfc_owned_commit_enter(cpu);\n"
COMMIT_FINISH = "    (void)srw_sfc_owned_commit_finish(cpu, _jt_80095DA4);\n"
COMMIT_RETURN = ("    psx_check_interrupts_at(cpu, _jt_80095DA4);\n"
                 "    cpu->pc = _jt_80095DA4; return;  /* CPS: jr $ra */\n")
PUBLISH = """    if (srw_sfc_owned_publish(cpu)) {
#ifdef PSX_ENABLE_BLOCK_CYCLES
        psx_cyc_bb_defer_flush();
#endif
        psx_check_interrupts_at(cpu, 0x80095758u);
        goto block_80095758;
    }
"""


def declarations(hooks):
    return BUILD_GUARD + "".join(
        "extern int srw_sfc_owned_" + name + "(CPUState*" +
        (", unsigned" if name == "commit_finish" else "") + ");\n" for name in hooks
    ) + "\n"


def verify_structure(text136, text137, dispatch):
    require("srw_sfc_owned_" not in text136 + text137, "Input is already patched")
    for address, original in (("8009426C", text136), ("80094618", text136),
                              ("80094D24", text137), ("80095194", text137),
                              ("800957A8", text137)):
        require(sha(block(original, address).encode()) == BLOCK_DIGESTS[address],
                "Semantic block differs: " + address)
    commit = function(text137, "func_800957A8")
    require(sha(commit.encode()) == COMMIT_FUNCTION_SHA, "Commit function differs")
    require(sha(tail(text137, "func_800957A8", "80095D30").encode()) == COMMIT_TAIL_SHA,
            "Commit final tail differs")
    require(commit.count("/* CPS: jr $ra */") == 1, "Commit final return differs")
    require(commit.count("/* CPS jal ->") == 7, "Commit intermediate transfers differ")
    continuations = re.findall(r"case 0x([0-9A-F]+)u: goto block_\1;", commit)
    require(len(continuations) == 48, "Commit continuation count differs")
    dispatch_sites = (("8009426C", "8009426C"), ("80094624", "8009426C"),
                           ("80094D40", "80094C70"), ("80095194", "8009510C"),
                           ("80095758", "80095468"), ("800957A8", "800957A8"))
    dispatch_sites += tuple((address, "800957A8") for address in continuations)
    for address, owner in dispatch_sites:
        pattern = (r"^    \{0x" + address + r"u, 0x[0-9A-F]+u, [0-9]+u, 1u, "
                   r"func_" + owner + r"\},$")
        require(len(re.findall(pattern, dispatch, re.M)) == 1,
                "Dispatch owner differs: " + address)
    main = tail(text137, "func_8009510C")
    alias = tail(text137, "psx_alias_body_8009510C")
    require(main == alias and sha(main.encode()) == TAIL_SHA, "Main/alias tail differs")
    for address, owner in (("80094624", "func_8009426C"),
                           ("80094D40", "func_80094C70")):
        body = function(text136 if address == "80094624" else text137, owner)
        unique(body, f"case 0x{address}u: goto block_{address};", "CPS return")
    alias_wrapper = function(text137, "func_80095468")
    unique(alias_wrapper, "psx_alias_body_8009510C(cpu, 0x80095468u);", "alias wrapper")


def insert_at(text, anchor, addition, after, label):
    position = unique(text, anchor, label)
    if after:
        position += len(anchor)
    return text[:position] + addition + text[position:]


def patch_sources(text136, text137):
    """Add only integration spans; caller must have verified exact input pins."""
    require("srw_sfc_owned_" not in text136 + text137, "Input is already patched")
    additions136 = (declarations(("admit", "evasion")), ADMIT,
                    bypass("evasion", "80094624"))
    additions137 = (declarations(("barrier", "publish", "commit_enter", "commit_finish")),
                    bypass("barrier", "80094D40"), PUBLISH, COMMIT_ENTER, COMMIT_FINISH)
    a = insert_at(text136, INCLUDE, additions136[0], True, "shard136 include")
    a = insert_at(a, slice_anchor("8009426C", 33), ADMIT, True, "admission slice")
    # Scope CPS anchor uniqueness to the owned caller, then replace that whole
    # function with an additive copy. Other calls to the same helper are kept.
    original_body = function(a, "func_8009426C")
    body = insert_at(original_body, cps_anchor("80097F44"), additions136[2],
                     False, "evasion transfer")
    a = a.replace(original_body, body, 1)
    b = insert_at(text137, INCLUDE, additions137[0], True, "shard137 include")
    original_body = function(b, "func_80094C70")
    body = insert_at(original_body, cps_anchor("80097CEC"), additions137[1],
                     False, "barrier transfer")
    b = b.replace(original_body, body, 1)
    b = insert_at(b, slice_anchor("80095194", 12), PUBLISH, True, "publish slice")
    original_body = function(b, "func_800957A8")
    body = insert_at(original_body, slice_anchor("800957A8", 28), COMMIT_ENTER,
                     True, "commit entry slice")
    # Only the unique final JR tail closes lifecycle. Intermediate CPS returns
    # and every original commit store remain untouched. Use the already latched
    # target, after the original delay slot and flush, before interrupt polling.
    body = insert_at(body, COMMIT_RETURN, COMMIT_FINISH, False, "commit final return")
    b = b.replace(original_body, body, 1)
    for original, patched, additions in ((text136, a, additions136),
                                         (text137, b, additions137)):
        restored = patched
        for addition in additions:
            require(restored.count(addition) == 1, "Ambiguous added span")
            restored = restored.replace(addition, "", 1)
        require(restored == original, "Original bytes changed")
        require(stores(original) == stores(patched), "Original instruction stores changed")
    return a, b


def stores(text):
    return [line for line in text.splitlines() if re.search(r"cpu->write_(byte|half|word)\(", line)]


def verify(boot, shard136, shard137, dispatch):
    paths = (Path(boot), Path(shard136), Path(shard137), Path(dispatch))
    data = tuple(path.read_bytes() for path in paths)
    expected = (BOOT_SHA, SHARD136_SHA, SHARD137_SHA, DISPATCH_SHA)
    for label, content, wanted in zip(("BOOT", "shard136", "shard137", "dispatch"), data, expected):
        require(sha(content) == wanted, "Input identity differs: " + label)
    text136, text137, dispatch_text = (value.decode("utf-8") for value in data[1:])
    verify_structure(text136, text137, dispatch_text)
    patched = patch_sources(text136, text137)
    require(all(path.read_bytes() == content for path, content in zip(paths, data)),
            "Input changed during verification")
    report = {
        "profile": PROFILE, "boot_sha256": BOOT_SHA,
        "original_shard136_sha256": SHARD136_SHA,
        "original_shard137_sha256": SHARD137_SHA,
        "original_dispatch_sha256": DISPATCH_SHA,
        "semantic_block_sha256": BLOCK_DIGESTS,
        "main_and_alias_tail_sha256": TAIL_SHA,
        "commit_function_sha256": COMMIT_FUNCTION_SHA,
        "commit_final_tail_sha256": COMMIT_TAIL_SHA,
        "patched_shard136_sha256": sha(patched[0].encode()),
        "patched_shard137_sha256": sha(patched[1].encode()),
        "semantic_sites": ["8009426C", "8009461C", "80094D38", "80095194", "800957A8", "80095DA4"],
        "dispatch_unchanged": True, "all_original_bytes_retained": True,
        "original_instruction_store_counts": [len(stores(text136)), len(stores(text137))],
        "main_alias_tail_identical": True, "cps_dispatch_verified": True,
        "commit_original_store_count": len(stores(function(text137, "func_800957A8"))),
        "commit_intermediate_cps_transfers_retained": 7,
        "commit_dispatch_sites_verified": 49,
        "commit_finish_uses_latched_return": True,
        "commit_finish_after_delay_and_flush_before_interrupt_check": True,
        "input_unchanged": True, "generated_source_written": False,
        "scope": "static source verification; no build or game execution",
    }
    return report, patched


def private_destination(root, output, inputs):
    root, output = Path(root).resolve(), Path(output)
    require(not any(c in str(root) for c in '\n\r;"$\\'), "Unsupported CMake path characters")
    private = root.parent / "private"
    require(private.is_dir() and not private.is_symlink(), "Missing real private root")
    require(not output.exists() and not output.is_symlink(), "Output already exists")
    resolved = output.resolve()
    require(resolved != private and private in resolved.parents, "Output must be below the private root")
    require(resolved.parent.is_dir(), "Output parent must already exist")
    for source in inputs:
        parent = Path(source).resolve().parent
        require(parent != resolved and parent not in resolved.parents,
                "Output must not be inside an input directory")
    require(root != resolved and root not in resolved.parents, "Output cannot be public components")
    return root, resolved


def cmake_fragment(root):
    for source in SOURCES:
        require((root / source).is_file(), "Missing component: " + source)
    for include in INCLUDES:
        require((root / include).is_dir(), "Missing include directory: " + include)
    result = "# Private SFC-owned trial only. Include after psx-runtime is created.\n"
    result += "# Separately select the two prepared shards; this fragment never installs them.\n"
    result += "target_sources(psx-runtime PRIVATE\n"
    result += "".join(f'  "{root / source}"\n' for source in SOURCES) + ")\n"
    result += "target_include_directories(psx-runtime PRIVATE\n"
    return result + "".join(f'  "{root / include}"\n' for include in INCLUDES) + ")\n"


def prepare(boot, shard136, shard137, dispatch, root, output):
    inputs = tuple(map(Path, (boot, shard136, shard137, dispatch)))
    root, output = private_destination(root, output, inputs)
    cmake = cmake_fragment(root)
    report, patched = verify(*inputs)
    report = dict(report, generated_source_written=True,
                  scope="private source preparation only; no build or game execution",
                  private_game_derived_output=True)
    files = {OUTPUT_SHARDS[0]: patched[0], OUTPUT_SHARDS[1]: patched[1],
             "owned-trial.cmake": cmake,
             "manifest.json": json.dumps(report, indent=2) + "\n"}
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name, content in files.items():
        # Exclusive creates, restrictive permissions, and no original-file writes.
        with os.fdopen(os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                       "w", encoding="utf-8", newline="") as file:
            file.write(content)
    require(tuple(sha(path.read_bytes()) for path in inputs) ==
            (BOOT_SHA, SHARD136_SHA, SHARD137_SHA, DISPATCH_SHA),
            "Input changed during preparation; do not use prepared output")
    require(all((output / name).read_bytes() == content.encode("utf-8")
                for name, content in files.items()), "Prepared output verification failed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("boot", "shard136", "shard137", "dispatch"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--components-root", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    try:
        inputs = (args.boot, args.shard136, args.shard137, args.dispatch)
        if args.verify_only:
            require(args.output_dir is None and args.components_root is None,
                    "Verification does not take output or components paths")
            report, _ = verify(*inputs)
        else:
            require(args.components_root is not None and args.output_dir is not None,
                    "Preparation requires --components-root and --output-dir")
            report = prepare(*inputs, args.components_root, args.output_dir)
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, UnicodeError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
