#!/usr/bin/env python3
"""Read-only verification of the shared rifle test integration dependencies."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent
BASE_MANIFEST = "sfc-gundam-rifle-runtime/dependency_pins.json"
BASE_SHA = "c94879c3264b9079b9cf2971168e815e2d6f1dbd023178e5639be71fa468eb7c"
HEADER = "sfc-profile-rifle-adapter/contract_pins.hpp"
PRODUCTION = (
    "sfc-profile-session/profile_session.hpp",
    "sfc-profile-session/profile_session.cpp",
    "sfc-profile-rifle-adapter/rifle_session_adapter.hpp",
    "sfc-profile-rifle-adapter/rifle_session_adapter.cpp",
    "sfc-profile-rifle-adapter/runtime_bridge.hpp",
    "sfc-profile-rifle-adapter/runtime_bridge.cpp",
    "sfc-card-rng-lifecycle/card_rng_lifecycle.hpp",
    "sfc-seed-contract/reset_seed.hpp",
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def verify_components():
    raw = (HERE / "dependency_pins.json").read_bytes()
    obj = json.loads(raw)
    base_raw = (PUBLIC / BASE_MANIFEST).read_bytes()
    require(sha(base_raw) == BASE_SHA, "Frozen rifle manifest changed")
    base = json.loads(base_raw)
    pins = obj["files"]
    require(all(pins.get(p) == h for p, h in base["files"].items()),
            "Frozen rifle dependencies missing or substituted")
    require(set(PRODUCTION).issubset(pins), "Unpinned production component")
    require(pins.get(BASE_MANIFEST) == BASE_SHA, "Missing frozen manifest pin")
    for name, expected in pins.items():
        path = Path(name)
        require(not path.is_absolute() and ".." not in path.parts, "Dependency path")
        require(sha((PUBLIC / path).read_bytes()) == expected, "Dependency changed: " + name)
    require(obj["originals"] == base["originals"], "Original recipe changed")
    for name, expected in base["input_sha256"].items():
        require(obj["input_sha256"].get(name) == expected, "Source/fixture binding changed")
    canonical = json.dumps({
        "files": {p: h for p, h in pins.items() if p != HEADER},
        "originals": obj["originals"],
        "input_sha256": obj["input_sha256"],
        "integration": obj["integration"],
    }, sort_keys=True, separators=(",", ":")).encode()
    binding = {name: sha(name.encode() + b"\0" + canonical)
               for name in ("rules", "native", "cleanup")}
    require(obj["binding_sha256"] == binding, "Binding digest mismatch")
    header = (PUBLIC / HEADER).read_text()
    for name, digest in binding.items():
        require('const char* ' + name + '="' + digest + '";' in header,
                "Compiled binding mismatch")
    return sha(raw)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("sfc", "boot", "checkpoint", "rng"):
        p.add_argument("--" + name, type=Path)
    args = p.parse_args()
    try:
        digest = verify_components()
        supplied = [args.sfc, args.boot, args.checkpoint, args.rng]
        require(not any(supplied) or all(supplied), "Supply all four input paths or none")
        inputs = json.loads((HERE / "dependency_pins.json").read_text())["input_sha256"]
        if all(supplied):
            for path, name in zip(supplied, ("SFC", "UI_BOOT", "accepted_fixture", "ordinary_rng")):
                before = path.read_bytes()
                require(sha(before) == inputs[name], "Private input identity: " + name)
                require(path.read_bytes() == before, "Private input changed: " + name)
        print(json.dumps({"dependency_manifest_sha256": digest,
                          "verified": True, "private_inputs_verified": bool(all(supplied)),
                          "writes": False, "game_execution": False}, sort_keys=True))
    except (OSError, ValueError, KeyError) as error:
        p.exit(2, str(error) + "\n")

if __name__ == "__main__":
    main()
