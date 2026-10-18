#!/usr/bin/env python3
"""Recreate extra verified Debian development dependencies, extract privately."""
from pathlib import Path
import hashlib,json,subprocess
base=Path(__file__).resolve().parents[2]
receipt=json.loads((base/'public/arm-abi-build/extra-packages-receipt.json').read_text())
cache=base/'private/bullseye-extra-debs';cache.mkdir(exist_ok=True)
for p in receipt['packages']:
 if not p['url'].startswith(('https://deb.debian.org/debian/','https://archive.debian.org/debian-security/')):raise ValueError('Nonofficial URL')
 path=cache/p['url'].rsplit('/',1)[-1]
 if not path.exists():subprocess.run(['curl','-fsSL','--retry','2','--max-time','120',p['url'],'-o',str(path)],check=True)
 if path.stat().st_size!=p['size_bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=p['sha256']:raise ValueError('Package mismatch: '+p['name'])
 subprocess.run(['dpkg-deb','-x',str(path),str(base/'private/bullseye-target-root')],check=True)
print('Verified and privately extracted',len(receipt['packages']),'packages. No maintainer scripts executed.')
