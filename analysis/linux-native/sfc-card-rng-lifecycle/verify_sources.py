from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
root=here.parents[1]
pins=json.loads((here/'source-evidence.json').read_text())['files']
for path,digest in pins.items():
    if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest:
        raise SystemExit('Pinned source mismatch: '+path)
print(f'{len(pins)} pinned card/RNG source dependencies unchanged')
