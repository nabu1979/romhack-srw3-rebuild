#!/usr/bin/env python3
"""Verify eleven saber hooks, or prepare additive copies in a new private directory.

The exact profile is the initial fixed-pair GM manual-saber counter only. This
wrapper reuses the frozen reviewed closure/splice verifier, not its runtime
profile. Verification is read-only; preparation never installs, builds or runs
the game. No generated game C belongs in this public directory.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys


REVIEWED_PREPARER_SHA256 = "5435b4c1959a41745800a0c72ec0f506978833b68b19e5bd7d32bd417de53c59"
REVIEWED_V1_SHA256 = "30ae0aeee6c09b35947c3c3c2da9e7db69e0cddaef0a50d8245f3a18ddd36059"
PROFILE = "fixed_pair_gm_saber_counter_v1"
RUNTIME_ENV = "SRW_SFC_GM_SABER_TRIAL"
OUTCOME_AUDIT_ENV = "SRW_SFC_SABER_OUTCOME_AUDIT"
HOOK_PREFIX = "srw_sfc_saber_"
RUNTIME_CONNECTION_READY = False
HOOKS = ("admit", "evasion", "barrier", "publish", "commit_enter", "commit_finish",
         "cleanup_scan_enter", "cleanup_scan_finish", "cleanup_pop_enter",
         "cleanup_pop_finish", "vm_decode_finish")
BUILD_GUARD = """
/* Separate initial GM manual-saber trial; original stores remain unchanged. */
#if defined(PSX_OVERLAY_DLL_BUILD) || defined(PSX_HAS_OVERLAY_DISPATCH) || defined(PSX_COSIM) || (defined(PSX_PGXP) && PSX_PGXP)
#error SFC saber trial requires static native code without overlay dispatch, COSIM or PGXP
#endif
"""


def _load_reviewed():
    """Execute the hash-checked authored wrapper bytes, without bytecode writes."""
    public = Path(__file__).resolve().parent.parent
    path = public / "sfc-owned-lethal-trial" / "prepare_lethal_source.py"
    dependency = public / "sfc-owned-trial" / "prepare_owned_source.py"
    content, dependency_content = path.read_bytes(), dependency.read_bytes()
    for label, data, expected in (("v4", content, REVIEWED_PREPARER_SHA256),
                                  ("v1", dependency_content, REVIEWED_V1_SHA256)):
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Frozen reviewed preparer identity differs: " + label)
    spec = importlib.util.spec_from_file_location("_srw_saber_reviewed_v4", path)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        exec(compile(content, str(path), "exec"), module.__dict__)
    finally:
        sys.dont_write_bytecode = previous
    if path.read_bytes() != content or dependency.read_bytes() != dependency_content:
        raise ValueError("Frozen reviewed preparer changed during import")
    return module


v4 = _load_reviewed()
v1 = v4.v1


def _require_profile(profile):
    v1.require(profile == PROFILE, "Unknown saber profile: " + str(profile))


def _require_unpatched(*originals):
    # Reject old, saber and unknown trial symbols, including reference-patched
    # inputs. There is no recovery route that accepts another bridge's output.
    v1.require(not re.search(r"\bsrw_sfc_\w*", "".join(originals)),
               "Input is already patched or contains unknown SFC hooks")


def _reviewed_additions():
    six = tuple(tuple(v4._lethal_addition(span) for span in group)
                for group in v4._original_additions())
    return {
        "shard122": (
            v4._cleanup_declarations(("cleanup_pop_enter", "cleanup_pop_finish", "vm_decode_finish")),
            "    (void)srw_sfc_lethal_cleanup_pop_enter(cpu);\n",
            "    (void)srw_sfc_lethal_cleanup_pop_finish(cpu, _jt_80069F48);\n",
            "    (void)srw_sfc_lethal_vm_decode_finish(cpu);\n",
        ),
        "shard133": (
            v4._cleanup_declarations(("cleanup_scan_enter", "cleanup_scan_finish")),
            "    (void)srw_sfc_lethal_cleanup_scan_enter(cpu);\n",
            "    (void)srw_sfc_lethal_cleanup_scan_finish(cpu, _jt_8008C3C8);\n",
        ),
        "shard136": six[0],
        "shard137": six[1],
    }


def _saber_addition(span):
    # This function only receives authored additions, never original game text.
    return span.replace(v4.BUILD_GUARD, BUILD_GUARD).replace("srw_sfc_lethal_", HOOK_PREFIX)


def _rename_additions(original, proposed, additions):
    _require_unpatched(original)
    restored = proposed
    for addition in additions:
        v1.require(restored.count(addition) == 1, "Missing or ambiguous reviewed addition")
        restored = restored.replace(addition, "", 1)
    v1.require(restored == original, "Reviewed proposal changed original bytes")
    renamed = proposed
    for addition in additions:
        v1.require(renamed.count(addition) == 1, "Ambiguous reviewed rename span")
        renamed = renamed.replace(addition, _saber_addition(addition), 1)
    restored = renamed
    for addition in additions:
        replacement = _saber_addition(addition)
        v1.require(restored.count(replacement) == 1, "Ambiguous saber addition")
        restored = restored.replace(replacement, "", 1)
    v1.require(restored == original, "Original bytes changed during saber hook rename")
    v1.require(v1.stores(original) == v1.stores(renamed), "Original instruction stores changed")
    v1.require("srw_sfc_owned_" not in renamed and "srw_sfc_lethal_" not in renamed,
               "Old trial hook leaked into saber proposal")
    return renamed


def _verify_hook_set(proposed, hooks):
    found = Counter(re.findall(r"\bsrw_sfc_\w+", "".join(proposed)))
    expected = Counter({HOOK_PREFIX + hook: 2 for hook in hooks})
    v1.require(found == expected, "Unexpected, missing or duplicate saber hook")


def patch_sources(text136, text137):
    """Pure additive splices; full input identity verification is still required."""
    originals = (text136, text137)
    _require_unpatched(*originals)
    additions = _reviewed_additions()
    result = tuple(_rename_additions(original, proposed, additions[name])
                   for name, original, proposed in zip(
                       ("shard136", "shard137"), originals, v4.patch_sources(*originals)))
    _verify_hook_set(result, HOOKS[:6])
    return result


def patch_cleanup_sources(text122, text133):
    originals = (text122, text133)
    _require_unpatched(*originals)
    additions = _reviewed_additions()
    result = tuple(_rename_additions(original, proposed, additions[name])
                   for name, original, proposed in zip(
                       ("shard122", "shard133"), originals, v4.patch_cleanup_sources(*originals)))
    _verify_hook_set(result, HOOKS[6:])
    return result


def verify(boot, shard136, shard137, dispatch, shard122, shard133, *, profile=PROFILE):
    _require_profile(profile)
    paths = tuple(map(Path, (boot, shard136, shard137, dispatch, shard122, shard133)))
    before = tuple(path.read_bytes() for path in paths)
    report, reviewed = v4.verify(*paths)
    originals = dict(zip(("shard136", "shard137", "shard122", "shard133"),
                        (before[i].decode("utf-8") for i in (1, 2, 4, 5))))
    additions = _reviewed_additions()
    v1.require(set(reviewed) == set(additions), "Reviewed proposal shard set differs")
    proposed = {name: _rename_additions(originals[name], reviewed[name], additions[name])
                for name in additions}
    _verify_hook_set(proposed.values(), HOOKS)
    v1.require(v1.function(proposed["shard137"], "func_80095DAC") ==
               v1.function(originals["shard137"], "func_80095DAC"), "Kill helper changed")
    v1.require(tuple(path.read_bytes() for path in paths) == before,
               "Input changed during saber verification")
    report = dict(report, profile=PROFILE, runtime_profiles=[PROFILE], hook_prefix=HOOK_PREFIX,
                  runtime_option={"name": RUNTIME_ENV, "value": PROFILE},
                  optional_host_outcome_audit={"name": OUTCOME_AUDIT_ENV, "value": "1"},
                  runtime_connection_ready=RUNTIME_CONNECTION_READY,
                  runtime_blocker="Corrected saber publication, original commit and causal cleanup remain native-unverified",
                  reviewed_preparer_sha256=REVIEWED_PREPARER_SHA256,
                  reviewed_v1_preparer_sha256=REVIEWED_V1_SHA256,
                  host_translation_units=len(SOURCES), component_sources=list(SOURCES),
                  component_include_directories=list(INCLUDES),
                  proposed_shard_sha256={name: v1.sha(text.encode("utf-8"))
                                         for name, text in proposed.items()},
                  all_original_bytes_retained=True, input_unchanged=True,
                  generated_source_written=False, game_execution=False,
                  scope="eleven-site initial fixed-pair GM manual-saber source verification; no live build or game execution")
    return report, proposed


SOURCES = (
    "sfc-gm-saber-trial/runtime_bridge.cpp", "sfc-gm-saber-trial/runtime_owner.cpp",
    "sfc-gm-saber-trial/trial_model.cpp", "sfc-gm-saber-trial/cleanup_guard.cpp",
    "sfc-gm-saber-trial/saber_source.cpp",
    *("sfc-gm-saber-trial/saber_packet_contract.cpp" if name ==
      "sfc-lethal-contract/sfc_lethal_contract.cpp" else name for name in v4.SOURCES[4:]),
)
INCLUDES = tuple("sfc-gm-saber-trial" if name == "sfc-owned-lethal-trial" else name
                 for name in v4.INCLUDES)


def cmake_fragment(root):
    root = Path(root).resolve()
    v1.require(not any(c in str(root) for c in '\n\r;"$\\'), "Unsupported CMake path characters")
    v1.require(len(SOURCES) == 14 and len(set(SOURCES)) == 14, "Saber source set differs")
    v1.require(len(set(INCLUDES)) == len(INCLUDES), "Duplicate saber include directory")
    v1.require(not any("sfc-owned-trial/" in name or "sfc-owned-lethal-trial/" in name
                       for name in SOURCES), "Old trial source in saber build")
    for source in SOURCES:
        v1.require((root / source).is_file(), "Missing component: " + source)
    for include in INCLUDES:
        v1.require((root / include).is_dir(), "Missing include directory: " + include)
    result = "# Separate initial GM manual-saber trial only: " + PROFILE + ".\n"
    result += "# Do not combine with fixture-v1 or any lethal/reference trial bridge.\n"
    result += "# Select all four separately prepared shards; this fragment never installs them.\n"
    result += "# Include after psx-runtime exists.\n"
    result += "target_sources(psx-runtime PRIVATE\n"
    result += "".join(f'  "{root / source}"\n' for source in SOURCES) + ")\n"
    result += "target_include_directories(psx-runtime PRIVATE\n"
    return result + "".join(f'  "{root / include}"\n' for include in INCLUDES) + ")\n"


def prepare(boot, shard136, shard137, dispatch, shard122, shard133, root, output, *, profile=PROFILE):
    _require_profile(profile)
    inputs = tuple(map(Path, (boot, shard136, shard137, dispatch, shard122, shard133)))
    root, output = v1.private_destination(root, output, inputs)
    cmake = cmake_fragment(root)
    originals = tuple(path.read_bytes() for path in inputs)
    report, proposed = verify(*inputs, profile=profile)
    v1.require(tuple(path.read_bytes() for path in inputs) == originals,
               "Input changed before preparation; no output written")
    report = dict(report, generated_source_written=True, private_game_derived_output=True,
                  scope="private additive initial GM manual-saber source preparation; no build or game execution")
    files = {"SLPS_025.30_full_" + name.removeprefix("shard") + ".c": value
             for name, value in proposed.items()}
    files["saber-trial.cmake"] = cmake
    files["manifest.json"] = json.dumps(report, indent=2) + "\n"
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name, content in files.items():
        with os.fdopen(os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                       "w", encoding="utf-8", newline="") as file:
            file.write(content)
    v1.require(tuple(path.read_bytes() for path in inputs) == originals,
               "Input changed during preparation; do not use prepared output")
    v1.require(all((output / name).read_bytes() == content.encode("utf-8")
                   for name, content in files.items()), "Prepared output verification failed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("boot", "shard136", "shard137", "dispatch", "shard122", "shard133"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--profile", default=PROFILE)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--components-root", type=Path)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    try:
        _require_profile(args.profile)
        inputs = (args.boot, args.shard136, args.shard137, args.dispatch, args.shard122, args.shard133)
        if args.verify_only:
            v1.require(args.components_root is None and args.output_dir is None,
                       "Verification does not take output/components paths")
            report, _ = verify(*inputs, profile=args.profile)
        else:
            v1.require(args.components_root is not None and args.output_dir is not None,
                       "Preparation requires --components-root and --output-dir")
            report = prepare(*inputs, args.components_root, args.output_dir, profile=args.profile)
        print(json.dumps(report, indent=2))
    except (ValueError, OSError, UnicodeError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
