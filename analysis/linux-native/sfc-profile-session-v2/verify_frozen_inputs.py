#!/usr/bin/env python3
"""Read-only verification of the frozen v1 copy inputs."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
manifest = json.loads((root / "frozen_v1_inputs.json").read_text())
for relative, expected in manifest.items():
    path = root.parent / relative
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit("frozen input changed: " + relative)
if (root / "test_session.cpp").read_bytes() != (root.parent / "sfc-profile-session/test_session.cpp").read_bytes():
    raise SystemExit("the original regression test copy changed")
old = root.parent / "sfc-profile-session"
header = (old / "profile_session.hpp").read_text()
header_old = "enum class Profile { unknown, rifle_fixture_v3 };"
header_new = "enum class Profile { unknown, rifle_fixture_v3, gm_saber_initial_nonlethal_v1 };"
if header.count(header_old) != 1:
    raise SystemExit("unexpected frozen profile declaration")
if (root / "profile_session.hpp").read_text() != header.replace(header_old, header_new):
    raise SystemExit("v2 header differs from the exact permitted enum extension")
source = (old / "profile_session.cpp").read_text()
replacements = [
    ("t.serial_==serial_&&t.profile_==Profile::rifle_fixture_v3&&equal(t,battle_);",
     "t.serial_==serial_&&(t.profile_==Profile::rifle_fixture_v3||\n        t.profile_==Profile::gm_saber_initial_nonlethal_v1)&&equal(t,battle_);"),
    ("if(profile!=Profile::rifle_fixture_v3)return Error::profile;",
     "if(profile!=Profile::rifle_fixture_v3&&profile!=Profile::gm_saber_initial_nonlethal_v1)return Error::profile;")
]
for before, after in replacements:
    if source.count(before) != 1:
        raise SystemExit("unexpected frozen profile check")
    source = source.replace(before, after)
if (root / "profile_session.cpp").read_text() != source:
    raise SystemExit("v2 implementation differs from the exact permitted profile checks")
print("frozen_v1_inputs=unchanged original_regression_copy=identical production_delta=exact")
