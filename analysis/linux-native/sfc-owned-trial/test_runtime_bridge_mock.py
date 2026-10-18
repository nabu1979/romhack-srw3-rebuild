#!/usr/bin/env python3
"""Compile the real bridge against runtime headers and synthetic runtime stubs."""
# SPDX-License-Identifier: MIT
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import prepare_owned_source as prep

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
VARIABLES = ("SRW_SFC_OWNED_TRIAL", "SRW_SFC_OWNED_ROM", "SRW_SFC_OWNED_BOOT", "SRW_SFC_OWNED_RNG_FIXTURE")


def run():
    compiler = shutil.which("c++")
    if compiler is None:
        raise RuntimeError("A native C++ compiler is required")
    sources = [HERE.parent / relative for relative in prep.SOURCES]
    before = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in sources}
    cases = []
    with tempfile.TemporaryDirectory(prefix=".bridge-mock-", dir=HERE) as temporary:
        directory = Path(temporary)
        executable = directory / "bridge-mock"
        command = [compiler, "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                   "-I", str(ROOT / "psxrecomp/runtime/include")]
        for include in prep.INCLUDES:
            command.extend(("-I", str(HERE.parent / include)))
        command.extend(str(path) for path in sources)
        command.extend((str(HERE / "test_runtime_bridge_mock.cpp"), "-o", str(executable)))
        compiled = subprocess.run(command, text=True, capture_output=True)
        if compiled.returncode:
            raise RuntimeError("Mock bridge compile failed:\n" + compiled.stderr)
        for feature in ("PSX_OVERLAY_DLL_BUILD", "PSX_COSIM", "PSX_PGXP=1"):
            syntax_command = [compiler, "-std=c++17", "-fsyntax-only", "-D" + feature,
                              "-I", str(ROOT / "psxrecomp/runtime/include")]
            for include in prep.INCLUDES:
                syntax_command.extend(("-I", str(HERE.parent / include)))
            syntax_command.append(str(HERE / "runtime_bridge.cpp"))
            guarded = subprocess.run(
                syntax_command, text=True, capture_output=True)
            if guarded.returncode == 0 or "requires static native" not in guarded.stderr:
                raise RuntimeError("Missing real bridge compile-time rejection: " + feature)
            cases.append({"case": "compile guard " + feature, "rejected": True})
        environment = dict(os.environ)
        for name in VARIABLES:
            environment.pop(name, None)

        def check(name, extra, hook=None, expected=0, reason=None):
            env = dict(environment, **extra)
            args = [str(executable)]
            if hook is not None:
                args.extend(("invoke", str(hook)))
            result = subprocess.run(args, env=env, text=True, capture_output=True)
            if result.returncode != expected or (reason and reason not in result.stdout):
                raise RuntimeError(f"{name}: exit={result.returncode}; {result.stdout} {result.stderr}")
            cases.append({"case": name, "exit": result.returncode})

        check("unset profile preserves CPU/RAM for all four hooks", {})
        check("empty profile preserves CPU/RAM for all four hooks", {"SRW_SFC_OWNED_TRIAL": ""})
        bad = directory / "synthetic-one-byte.bin"
        bad.write_bytes(b"x")
        for hook in range(4):
            check(f"hook {hook}: invalid profile fail-stop",
                  {"SRW_SFC_OWNED_TRIAL": "unsupported"}, hook, 86, "profile must be fixture-v1")
            check(f"hook {hook}: missing explicit file fail-stop",
                  {"SRW_SFC_OWNED_TRIAL": "fixture-v1"}, hook, 86, "missing explicit input")
            check(f"hook {hook}: nonexistent file fail-stop",
                  {"SRW_SFC_OWNED_TRIAL": "fixture-v1", "SRW_SFC_OWNED_ROM": str(directory / "absent")},
                  hook, 86, "input open")
            check(f"hook {hook}: wrong-size synthetic file fail-stop",
                  {"SRW_SFC_OWNED_TRIAL": "fixture-v1", "SRW_SFC_OWNED_ROM": str(bad)},
                  hook, 86, "input exact size")
    after = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
             for path in sources}
    if before != after:
        raise RuntimeError("A component changed during the mock test; rerun against stable sources")
    return {"status": "PASS", "case_count": len(cases), "cases": cases,
            "compiled_real_bridge": True, "real_runtime_cpu_header": True,
            "runtime_header_sha256": hashlib.sha256((ROOT / "psxrecomp/runtime/include/cpu_state.h").read_bytes()).hexdigest(),
            "component_sha256": before,
            "generated_shards_compiled": False, "private_game_inputs_read": False,
            "limitations": ["No admitted-token backend/publication path is exercised.",
                            "No real RAM writes, save/load/rewind exclusion, or callback reentry is exercised.",
                            "These are native mock tests, not a game trial or ARM runtime result."]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    arguments = parser.parse_args()
    try:
        result = run()
    except (RuntimeError, OSError) as error:
        parser.exit(2, str(error) + "\n")
    text = json.dumps(result, indent=2) + "\n"
    if arguments.report:
        arguments.report.write_text(text)
    print(text, end="")
