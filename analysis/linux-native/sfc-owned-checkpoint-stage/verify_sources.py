#!/usr/bin/env python3
"""Fail closed against reviewed dependencies; never update pins automatically."""
import hashlib,json
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
pins=json.loads((here/'source-evidence.json').read_text())['files']
for path,expected in pins.items():
    actual=hashlib.sha256((root/path).read_bytes()).hexdigest()
    if actual!=expected:raise SystemExit(f'Pinned source mismatch: {path}')
print(f'{len(pins)} reviewed source dependencies match; originals unchanged')
