#!/usr/bin/env python3
"""Read-only fixed-image inspection; extracts two inputs to fresh private output.

Does not patch media, install tools, execute game code, or infer that padding is
free RAM. Existing ISO/sector validators are reused without their patch actions.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
DISC_SHA = 'fba8015bf57cd41f214300d2f56976f1e8a811bc1ccc65d18516a883f49f097f'
BOOT_SHA = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'

def need(value, why):
    if not value:
        raise ValueError(why)

def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value

def sha(data):
    return hashlib.sha256(data).hexdigest()

def inspect(image, output):
    image = Path(image).absolute()
    output = Path(output).absolute()
    need(image.resolve() == image and image.is_file(), 'Regular unaliased input required')
    need(output.resolve() == output and 'private' in output.parts, 'Fresh private output required')
    need(not output.exists(), 'Output must not already exist')
    p = module(ROOT/'opening-telop/native-disc-patch/patch_disc.py', 'sector_parser')
    m = module(ROOT/'battle-skip/native-build/media/public/build_media.py', 'media_reader')
    with m.read_regular(image) as f:
        before = m.fingerprint(f)
        need(m.hash_file(f) == DISC_SHA, 'Exact UI integrated image hash')
        entries = m.inventory(f, p)
        names = ('SLPS_025.30', 'THIRD/MAP_EFF.BIN')
        need(all(n in entries and not entries[n]['directory'] for n in names), 'Required file records')
        blobs = {n: m.read_file(f, entries[n]) for n in names}
        boot, bank = (blobs[n] for n in names)
        need(sha(boot) == BOOT_SHA and boot[:8] == b'PS-X EXE', 'Exact UI executable')
        need(struct.unpack_from('<II', boot, 0x18) == (0x80010000, 0x12c800), 'Executable load geometry')
        need(0 < len(bank) <= 65536, 'Known MAP effect bank bound')
        need(m.fingerprint(f) == before, 'Input changed while inspected')
    output.mkdir(parents=True, exist_ok=False)
    for n, b in blobs.items():
        with (output/Path(n).name).open('xb') as f:
            f.write(b)
    report = {
        'schema': 'srw-chd-native-private-media-inspection-v1',
        'input_unchanged': True, 'native_execution': False, 'media_modified': False,
        'files': {n: dict(entries[n], sha256=sha(b)) for n,b in blobs.items()},
        'map_bank_capacity': 65536,
        'map_file_bytes': len(bank),
        'capacity_minus_file_bytes_is_not_free_owner_proof': True,
        'parser_sources': {str(x.relative_to(ROOT)): sha(x.read_bytes()) for x in (
            ROOT/'opening-telop/native-disc-patch/patch_disc.py',
            ROOT/'battle-skip/native-build/media/public/build_media.py')},
    }
    (output/'INSPECTION.json').write_text(json.dumps(report, indent=2)+'\n')
    return report

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('image')
    ap.add_argument('output')
    args = ap.parse_args()
    print(json.dumps(inspect(args.image, args.output), indent=2))
