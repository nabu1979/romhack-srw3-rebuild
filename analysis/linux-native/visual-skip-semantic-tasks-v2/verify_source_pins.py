#!/usr/bin/env python3
"""Check approved static source identity without running original code."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def main() -> int:
    here = Path(__file__).resolve().parent
    root = here.parent.parent
    pins = json.loads((here / "source-pins.json").read_text())
    for relative, expected in pins.items():
        try:
            actual = sha256((root / relative).read_bytes()).hexdigest()
        except OSError:
            print("FAIL: a pinned static source is unavailable", file=sys.stderr)
            return 1
        if actual != expected:
            print("FAIL: a static source pin differs", file=sys.stderr)
            return 1
    print(f"PASS {len(pins)} static source pins; no original execution")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
