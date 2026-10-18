#!/usr/bin/env python3
"""Read-only authored/dependency hash verification; no private inputs or execution."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify():
    path = HERE / "dependency_pins.json"
    pins = json.loads(path.read_text())
    require(pins["schema"] == "shared-saber-pure-dependencies-v1", "schema")
    require(pins["runtime_connected"] is False, "pure-only boundary")
    require(pins["lifetime_version"] == 2, "Lifetime version")
    for name, expected in pins["files"].items():
        rel = Path(name)
        require(not rel.is_absolute() and ".." not in rel.parts, "dependency path")
        require(digest(PUBLIC / rel) == expected, "changed dependency: " + name)
    require("sfc-profile-session-v2/profile_session.cpp" in pins["files"], "v2 implementation missing")
    require("sfc-profile-session/profile_session.cpp" not in pins["compiled_sources"], "mixed Lifetime implementation")
    for name, expected in pins["preserved_artifacts"].items():
        rel = Path(name)
        require(not rel.is_absolute() and ".." not in rel.parts, "preserved artifact path")
        require(digest(PUBLIC / rel) == expected, "changed preserved artifact: " + name)
    # Check the frozen v1 and current v2 files against their already-frozen
    # manifests, rather than accepting newly generated baseline hashes.
    frozen = json.loads((PUBLIC / "sfc-profile-session-v2/frozen_v1_inputs.json").read_text())
    for name, expected in frozen.items():
        require(digest(PUBLIC / name) == expected, "changed v1 input: " + name)
    v2 = json.loads((PUBLIC / "sfc-profile-session-v2/validation.json").read_text())
    for name, expected in v2["author_sha256"].items():
        require(digest(PUBLIC / "sfc-profile-session-v2" / name) == expected, "changed v2 artifact: " + name)
    return {"verified": True, "files": len(pins["files"]),
            "dependency_manifest_sha256": digest(path),
            "native_connection": False, "private_inputs_read": False}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
