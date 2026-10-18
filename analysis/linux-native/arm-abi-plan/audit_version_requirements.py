#!/usr/bin/env python3
"""Inspect ELF metadata with host readelf; never execute the inspected ELF.

Defaults inspect the existing SRW aarch64 experiment. Dependency lookup stays
inside the supplied sysroot. This is a DT_NEEDED / version-node audit, not a
simulation of the dynamic loader, a complete symbol resolver, or a device test.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


PREFIXES = ("GLIBC", "GLIBCXX", "CXXABI", "GCC", "OPENSSL", "ZLIB")


def readelf(path, *flags):
    return subprocess.check_output(
        ["readelf", *flags, str(path)], text=True,
        env={**os.environ, "LC_ALL": "C"},
    )


def parse_versions(text):
    """Do not confuse .gnu.version_d (exports) with .gnu.version_r (needs)."""
    mode = None
    provider = None
    needs, definitions = {}, []
    for line in text.splitlines():
        if line.startswith("Version needs section"):
            mode = "needs"
        elif line.startswith("Version definition section"):
            mode = "definitions"
        elif line.startswith("Version symbols section"):
            mode = None
        if mode == "needs":
            match = re.search(r"File: (\S+)", line)
            if match:
                provider = match.group(1)
                needs[provider] = []
            match = re.search(r"Name: (\S+)", line)
            if match and provider:
                needs[provider].append(match.group(1))
        elif mode == "definitions":
            match = re.search(r"Name: (\S+)", line)
            if match:
                definitions.append(match.group(1))
    return needs, definitions


def numeric_floors(versions):
    versions = list(versions)
    return {
        prefix: max(
            (v for v in versions if re.fullmatch(re.escape(prefix) + r"_[0-9.]+", v)),
            key=lambda v: tuple(map(int, v.split("_", 1)[1].split("."))),
            default=None,
        )
        for prefix in PREFIXES
    }


def inspect(path, base):
    header = readelf(path, "-hW")
    dynamic = readelf(path, "-dW")
    needs, definitions = parse_versions(readelf(path, "-VW"))
    undefined, unversioned = {}, []
    for line in readelf(path, "--dyn-syms", "--wide").splitlines():
        fields = line.split()
        if len(fields) < 8 or fields[6] != "UND":
            continue
        if "@" in fields[7]:
            symbol, version = fields[7].split("@", 1)
            undefined.setdefault(version, []).append(symbol)
        else:
            unversioned.append({"name": fields[7], "binding": fields[4]})
    versions = [v for group in needs.values() for v in group]
    return {
        "path": os.path.relpath(path, base),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "machine": re.search(r"Machine:\s+(.+)", header).group(1),
        "needed": re.findall(r"Shared library: \[(.*?)\]", dynamic),
        "version_needs_by_provider": needs,
        "version_definitions": definitions,
        "undefined_versioned_symbols": undefined,
        "undefined_unversioned_symbols": unversioned,
        "numeric_version_floor": numeric_floors(versions),
        "non_numeric_version_requirements": sorted(v for v in versions if not re.search(r"_[0-9.]+$", v)),
        "runpath": re.findall(r"Library runpath: \[(.*?)\]", dynamic),
        "rpath": re.findall(r"Library rpath: \[(.*?)\]", dynamic),
        "relr_tags": [line.strip() for line in dynamic.splitlines() if re.search(r"\(RELR(?:SZ|ENT)?\)", line)],
    }


def audit(exe, sysroot, base):
    report = {
        "schema_version": 2,
        "scope": "Static ELF metadata only; no target ELF execution, ldd, build, package download, container launch or GitHub change.",
        "correction": "Version requirements come only from .gnu.version_r. Exported .gnu.version_d nodes are separate.",
        "executable": inspect(exe, base),
        "interpreter": re.findall(r"Requesting program interpreter: (.*?)\]", readelf(exe, "-lW")),
        "closure": {},
        "unresolved": [],
        "dependency_edges": [],
        "limitations": [
            "Fixed sysroot directory lookup, not actual runtime loader resolution or RUNPATH simulation.",
            "DT_NEEDED only: dlopen-loaded video/audio drivers, OpenSSL providers, NSS and plugins are outside this closure.",
            "Version-node presence is necessary but does not verify every symbol/type/binding or ABI behavior.",
            "GLIBC_PRIVATE and GLIBC_ABI_DT_RELR are separate requirements; a numeric GLIBC maximum is not a complete compatibility test.",
            "No PortMaster device, firmware, kernel, display, audio, input, game correctness or performance validation.",
        ],
    }
    queue = [("executable", name) for name in report["executable"]["needed"]]
    visited = set()
    search_dirs = [
        "usr/lib/aarch64-linux-gnu", "usr/lib/aarch64-linux-gnu/pulseaudio",
        "lib/aarch64-linux-gnu", "usr/lib", "lib",
    ]
    report["search_dirs"] = search_dirs
    while queue:
        consumer, name = queue.pop(0)
        report["dependency_edges"].append({"consumer": consumer, "provider": name})
        if name in visited:
            continue
        visited.add(name)
        if "/" in name or name in (".", ".."):
            raise ValueError("Unsupported DT_NEEDED path: " + name)
        candidate = next((sysroot / d / name for d in search_dirs if (sysroot / d / name).is_file()), None)
        if candidate is None:
            report["unresolved"].append(name)
            continue
        if not candidate.resolve().is_relative_to(sysroot.resolve()):
            raise ValueError("Dependency symlink escapes sysroot: " + str(candidate))
        report["closure"][name] = inspect(candidate, base)
        queue.extend((name, dependency) for dependency in report["closure"][name]["needed"])
    all_objects = [("executable", report["executable"]), *report["closure"].items()]
    all_versions = [v for _, obj in all_objects for group in obj["version_needs_by_provider"].values() for v in group]
    report["closure_numeric_version_floor"] = numeric_floors(all_versions)
    report["missing_provider_version_definitions"] = []
    for name, obj in all_objects:
        for provider, requirements in obj["version_needs_by_provider"].items():
            if provider not in report["closure"]:
                report["missing_provider_version_definitions"].append({"consumer": name, "provider": provider, "versions": requirements, "reason": "provider unresolved"})
                continue
            missing = set(requirements) - set(report["closure"][provider]["version_definitions"])
            if missing:
                report["missing_provider_version_definitions"].append({"consumer": name, "provider": provider, "versions": sorted(missing)})
    report["machine_mismatches"] = [name for name, obj in all_objects if obj["machine"] != report["executable"]["machine"]]
    report["static_version_node_check_passed"] = not any(report[k] for k in ("unresolved", "missing_provider_version_definitions", "machine_mismatches"))
    return report


def main():
    base = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=base / "private/project-aarch64/build/SRW3_UI_Native_Prototype")
    parser.add_argument("--sysroot", type=Path, default=base / "private/aarch64-runtime-root")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("current-elf-abi.json"))
    args = parser.parse_args()
    report = audit(args.exe.resolve(), args.sysroot.resolve(), base)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"report": str(args.output), "executable_floor": report["executable"]["numeric_version_floor"], "closure_count": len(report["closure"]), "closure_floor": report["closure_numeric_version_floor"], "static_version_node_check_passed": report["static_version_node_check_passed"]}, indent=2))
    return 0 if report["static_version_node_check_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
