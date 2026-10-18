#!/usr/bin/env python3
# Private prototype additions; no new license grant.
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
pins=json.loads((HERE/'source-pins.json').read_text())['files']
for name,want in pins.items():
 if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=want:raise ValueError('source changed: '+name)
print(json.dumps({'verified_source_pins':len(pins),'source_content_modified':False},sort_keys=True))
