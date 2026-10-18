#!/usr/bin/env python3
"""Read-only drift guard for the exact locally reviewed source inputs."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
entries = json.loads((root / "evidence.json").read_text())["sources"]
for entry in entries:
    path = root / entry["path"]
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != entry["sha256"]:
        raise SystemExit("source drift: " + entry["path"])
print("source evidence: %d exact hashes verified" % len(entries))
