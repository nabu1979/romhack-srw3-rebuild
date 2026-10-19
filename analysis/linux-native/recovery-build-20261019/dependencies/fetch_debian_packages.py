#!/usr/bin/env python3
"""Extract Debian packages selected from the authenticated Debian 13 index.
No package installation, maintainer scripts, or system mutation is performed.
"""
from pathlib import Path
import concurrent.futures
import hashlib
import json
import lzma
import subprocess
import sys
ROOT = Path(__file__).resolve().parent
DOWNLOADS = ROOT / 'downloads'
SYSROOT = ROOT / 'sysroot'
records = {}
for paragraph in lzma.open(DOWNLOADS / 'Packages.xz', 'rt').read().split('\n\n'):
    fields = {}
    for line in paragraph.splitlines():
        if ': ' in line and not line[0].isspace():
            key, value = line.split(': ', 1)
            fields[key] = value
    if 'Package' in fields:
        records[fields['Package']] = fields
packages = sys.argv[1:]
def fetch(name):
    info = records[name]
    filename = info['Filename']
    assert filename.startswith('pool/') and '..' not in filename
    path = DOWNLOADS / Path(filename).name
    if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != info['SHA256']:
        subprocess.run(['curl', '-fLsS', '--connect-timeout', '20', '--max-time', '180',
                        'https://deb.debian.org/debian/' + filename, '-o', str(path)], check=True)
    assert path.stat().st_size == int(info['Size']), name + ': wrong length'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == info['SHA256'], name + ': wrong SHA256'
    print('verified ' + name + ' ' + info['Version'], flush=True)
    return info, path
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    ready = list(pool.map(fetch, packages))
manifest_path = ROOT / 'package-manifest.json'
manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
for info, path in ready:
    subprocess.run(['dpkg-deb', '-x', str(path), str(SYSROOT)], check=True)
    manifest[info['Package']] = {key: info[key] for key in ['Version', 'Filename', 'SHA256', 'Size']}
    print('extracted ' + info['Package'], flush=True)
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
