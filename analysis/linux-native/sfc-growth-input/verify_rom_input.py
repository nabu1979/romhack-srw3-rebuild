#!/usr/bin/env python3
"""Verify known private ROM identity, then run a locally built verification binary."""
import argparse
import hashlib
import pathlib
import subprocess
p = argparse.ArgumentParser()
p.add_argument("rom", type=pathlib.Path)
p.add_argument("command", nargs="+", help="Verification executable, optionally preceded by QEMU arguments")
a = p.parse_args()
rom = a.rom.resolve()
expected = "1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34"
if hashlib.sha256(rom.read_bytes()).hexdigest() != expected:
    raise SystemExit("Rejected: ROM SHA-256 mismatch")
raise SystemExit(subprocess.run(a.command + [str(rom)], check=False).returncode)
