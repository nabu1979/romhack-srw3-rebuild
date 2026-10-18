#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate a C++ test-only header from saved public numeric observations.

Never downloads, runs a game, or regenerates an emulator fixture. The 234 hit
observations end at hit/miss, so only their prefix is compared to the kernel.
The 10 critical observations include the full hit/critical draw count.
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "saved_vectors.json").read_text())
if len(data["hit_cases"]) != 240 or len(data["critical_cases"]) != 10:
    raise ValueError("Unexpected saved vector counts")
if data["hit_source"]["git_blob_sha"] != "acc384d8409289e994fc660de84c317ff64fbec9" or data["critical_source"]["git_blob_sha"] != "51c0bca502014a655961f624499c06f00cd26387":
    raise ValueError("Unexpected source identity")

lines = ["// Generated test data from saved_vectors.json; not a new game run.",
         "#pragma once", "#include <array>",
         "struct SavedHitVector { const char* name; bool direct; unsigned raw, pointer, hit, observed_first, observed_raw, observed_next; };",
         "constexpr std::array<SavedHitVector, 240> saved_hit_vectors{{"]
for i, c in enumerate(data["hit_cases"]):
    if c["passed"] is not True or c["actual_bsnes"] != c["expected"]:
        raise ValueError(f"Saved hit case {i} was not a pass")
    actual = c["actual_bsnes"]
    direct = c["kind"] == "direct_mod100"
    if not direct and c["kind"] not in ("normal", "counter"):
        raise ValueError("Unknown hit observation kind")
    raw_observed, ptr_observed = (actual[1], actual[2]) if direct else (actual[2], actual[3])
    vals = [str(c["raw"]), str(c["pointer"]), str(c.get("adjusted_hit", 0)), str(actual[0]), str(raw_observed), str(ptr_observed)]
    lines.append('    {"' + c["kind"] + "_" + str(i) + '", ' + str(direct).lower() + ", " + ", ".join(vals) + "},")
lines += ["}};", "struct SavedCriticalVector { const char* name; unsigned ar, al, dr, dl, flags, status, raw_hit, raw_critical, observed_flags, observed_next; int threshold; };",
          "constexpr std::array<SavedCriticalVector, 10> saved_critical_vectors{{"]
for c in data["critical_cases"]:
    if c["passed"] is not True or c["actual_bsnes"] != c["expected"]:
        raise ValueError("Saved critical case was not a pass")
    inp, actual = c["input"], c["actual_bsnes"]
    if not inp["hit"]:
        raise ValueError("Expected targeted critical vector to hit")
    values = inp["reaction_inputs"] + [256 if inp["flag0100"] else 0,
        16384 if inp["heat"] else 0, inp["raw_hit"], inp["raw_critical"], actual[1], actual[2],
        -1 if c["critical_model"]["threshold"] is None else c["critical_model"]["threshold"]]
    lines.append('    {"' + inp["name"] + '", ' + ", ".join(map(str, values)) + "},")
lines += ["}};", ""]
(root / ".build").mkdir(exist_ok=True)
(root / ".build" / "saved_vectors.hpp").write_text("\n".join(lines))
print("Generated 240 saved hit/RNG vectors and 10 saved critical vectors (no game execution)")
