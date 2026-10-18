from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
root=here.parents[1]
pins=json.loads((here/'source-evidence.json').read_text())['files']
for p,h in pins.items():
    if hashlib.sha256((root/p).read_bytes()).hexdigest()!=h:raise SystemExit('Pinned source mismatch: '+p)
print(f'{len(pins)} pinned CD source dependencies unchanged')
