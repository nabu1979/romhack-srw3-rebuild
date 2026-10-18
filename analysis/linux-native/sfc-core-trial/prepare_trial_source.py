#!/usr/bin/env python3
"""Prepare a private opt-in shard copy and CMake fragment; never edit originals."""
# SPDX-License-Identifier: MIT
import argparse
import hashlib
import json
from pathlib import Path

BOOT_SHA = "2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319"
SHARD_SHA = "f661aefe46224356cad10db60edef9f10580c5a806b61b7e143e459c1b3ed44c"
ANCHOR = "    if (psx_slice_block(cpu, 0x8007BACCu, 4u, 0)) return;\n#endif\n"
CALL = "    cpu->gpr[17] = srw_fixed_core_trial(cpu->gpr, cpu->gpr[17]);\n"
DECL = "extern unsigned srw_fixed_core_trial(const unsigned*, unsigned);\n"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def prepare(boot, shard, root, output):
    boot_data, source = boot.read_bytes(), shard.read_bytes()
    if sha(boot_data) != BOOT_SHA or sha(source) != SHARD_SHA:
        raise ValueError("Input identity differs from the verified fixed trial")
    text = source.decode("utf-8")
    if text.count(ANCHOR) != 1 or "srw_fixed_core_trial" in text:
        raise ValueError("Unexpected or already modified semantic boundary")
    root = root.resolve()
    if any(c in str(root) for c in '\n\r;"$'):
        raise ValueError("Unsupported CMake path characters")
    sources = ["sfc-core-trial/runtime_bridge.cpp", "sfc-core-trial/trial_gate.cpp",
               "sfc-fixed-exchange/fixed_exchange.cpp", "sfc-growth-input/sfc_growth_input.cpp",
               "sfc-mech-input/sfc_mech_input.cpp", "sfc-prepared-input/sfc_prepared_input.cpp",
               "sfc-core/sfc_core.cpp"]
    for name in sources:
        if not (root / name).is_file():
            raise ValueError("Missing component: " + name)
    patched = DECL + text.replace(ANCHOR, ANCHOR + CALL)
    cmake = "# Private fixed-trial build only. Include after psx-runtime is created.\n"
    cmake += "target_sources(psx-runtime PRIVATE\n" + "".join('  "' + str(root / s) + '"\n' for s in sources) + ")\n"
    cmake += "target_include_directories(psx-runtime PRIVATE\n" + "".join('  "' + str(root / s) + '"\n' for s in ["sfc-core", "sfc-growth-input", "sfc-mech-input", "sfc-prepared-input"]) + ")\n"
    # Refuse reuse; preparation is not an installer and cannot overwrite a build.
    output.mkdir(parents=False, exist_ok=False)
    (output / shard.name).write_text(patched)
    (output / "fixed-trial.cmake").write_text(cmake)
    manifest = {"boot_sha256": BOOT_SHA, "original_shard_sha256": SHARD_SHA,
                "patched_shard_sha256": sha(patched.encode()),
                "input_unchanged": boot.read_bytes() == boot_data and shard.read_bytes() == source,
                "scope": "source preparation only; no build or runtime execution",
                "private_game_derived_output": True}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("boot", "shard", "components-root", "output-dir"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.boot, args.shard, args.components_root, args.output_dir), indent=2))
    except (ValueError, OSError, UnicodeError) as error:
        parser.exit(2, str(error) + "\n")
