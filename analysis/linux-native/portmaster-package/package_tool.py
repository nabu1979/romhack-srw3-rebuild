#!/usr/bin/env python3
"""Own-code host-side prototype pack/update tool; never runs archive contents.
SHA256 detects corruption against a caller-approved value, not publisher identity.
Only five immutable paths are supported; all player data is outside that allowlist.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, re, shutil, stat, tempfile, zipfile

LAUNCHER = 'SRW3 Prototype.sh'
ALLOWED = {LAUNCHER: 0o755, 'srw3/defaults/settings.toml': 0o644,
           'srw3/README.txt': 0o644, 'srw3/srw3-runtime': 0o755,
           'srw3/licenses/LICENSE-launcher.txt': 0o644}
REQUIRED = set(ALLOWED) - {'srw3/srw3-runtime'}
MAX_BYTES = 512 * 1024 * 1024
class PackageError(ValueError): pass

def digest(data): return hashlib.sha256(data).hexdigest()

def plain_path(path: pathlib.Path, is_dir=False):
    """Reject symlinks in any existing component, including dangling links."""
    path = pathlib.Path(os.path.abspath(path))
    for item in (path, *path.parents):
        if item.is_symlink(): raise PackageError(f'symlink destination: {item}')
    if path.exists() and (not path.is_dir() if is_dir else not path.is_file()):
        raise PackageError(f'wrong destination type: {path}')
    return path

def build(payload, archive, version, allow_mock_runtime=False):
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', version): raise PackageError('invalid version')
    payload = pathlib.Path(payload)
    files = {}
    for path in sorted(payload.rglob('*')):
        if path.is_symlink(): raise PackageError('symlink payload')
        if path.is_dir(): continue
        name = path.relative_to(payload).as_posix()
        if name not in ALLOWED: raise PackageError(f'unknown payload: {name}')
        data = path.read_bytes()
        if name.endswith('/srw3-runtime'):
            if not allow_mock_runtime or not data.startswith(b'#!/bin/bash\n# SRW3_SELF_AUTHORED_MOCK\n'):
                raise PackageError('only explicitly allowed self-authored mock runtimes can be packaged')
        files[name] = data
    if not REQUIRED <= files.keys(): raise PackageError('incomplete payload')
    manifest = {'format': 1, 'prototype': True, 'release_eligible': False,
                'version': version, 'files': {n: {'sha256': digest(b), 'size': len(b)} for n, b in files.items()}}
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name); info.create_system = 3
            info.external_attr = (stat.S_IFREG | ALLOWED[name]) << 16
            z.writestr(info, data)
        info = zipfile.ZipInfo('manifest.json'); info.create_system = 3
        info.external_attr = (stat.S_IFREG | 0o644) << 16
        z.writestr(info, json.dumps(manifest, sort_keys=True))
    return digest(pathlib.Path(archive).read_bytes())

def inspect_archive(archive, expected_sha256):
    archive = pathlib.Path(archive)
    if not re.fullmatch('[0-9a-f]{64}', expected_sha256): raise PackageError('expected SHA256 required')
    if archive.stat().st_size > MAX_BYTES: raise PackageError('archive too large')
    raw = archive.read_bytes()
    if digest(raw) != expected_sha256: raise PackageError('archive SHA256 mismatch')
    files = {}; seen = set(); total = 0
    with zipfile.ZipFile(archive) as z:
        if len(z.infolist()) > len(ALLOWED) + 1: raise PackageError('too many archive entries')
        for info in z.infolist():
            name = info.filename
            if info.orig_filename != name: raise PackageError('ambiguous archive filename')
            if name not in ALLOWED and name != 'manifest.json': raise PackageError(f'forbidden archive path: {name!r}')
            if name.casefold() in seen: raise PackageError('duplicate archive path')
            seen.add(name.casefold())
            kind = stat.S_IFMT(info.external_attr >> 16)
            if kind not in (0, stat.S_IFREG) or info.is_dir(): raise PackageError('non-regular archive member')
            if info.flag_bits & 1: raise PackageError('encrypted archive member')
            total += info.file_size
            if total > MAX_BYTES or info.file_size > MAX_BYTES: raise PackageError('expanded archive too large')
            files[name] = z.read(info)
        try: manifest = json.loads(files.pop('manifest.json'))
        except (KeyError, ValueError) as e: raise PackageError('invalid manifest') from e
    if not isinstance(manifest, dict): raise PackageError('manifest must be an object')
    if manifest.get('format') != 1 or manifest.get('prototype') is not True or manifest.get('release_eligible') is not False:
        raise PackageError('unsupported manifest')
    if not isinstance(manifest.get('files'), dict) or set(manifest['files']) != set(files): raise PackageError('manifest file-set mismatch')
    if not REQUIRED <= files.keys(): raise PackageError('incomplete archive')
    for name, data in files.items():
        if manifest['files'][name] != {'sha256': digest(data), 'size': len(data)}: raise PackageError('member hash/size mismatch')
        if name.endswith('/srw3-runtime') and not data.startswith(b'#!/bin/bash\n# SRW3_SELF_AUTHORED_MOCK\n'):
            raise PackageError('real game binaries are forbidden in this prototype')
    return manifest, files

def install(archive, destination, expected_sha256):
    manifest, files = inspect_archive(archive, expected_sha256)  # Before destination mutation.
    dest = plain_path(pathlib.Path(destination), is_dir=True)
    for name in files:
        target = dest / name
        for parent in target.parents:
            if parent == dest.parent: break
            plain_path(parent, is_dir=True)
        plain_path(target)
    dest.mkdir(parents=True, exist_ok=True)
    game = plain_path(dest / 'srw3', is_dir=True); game.mkdir(exist_ok=True)
    lock = game / '.srw3-lock'
    try: lock.mkdir()
    except FileExistsError as e: raise PackageError('launch/update lock exists; inspect before retry') from e
    stage = None
    try:
        stage = pathlib.Path(tempfile.mkdtemp(prefix='.srw3-stage-', dir=dest))
        for name, data in files.items():
            staged = stage / name; staged.parent.mkdir(parents=True, exist_ok=True)
            with staged.open('xb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
            staged.chmod(ALLOWED[name])
        for name in sorted(files):
            target = dest / name
            plain_path(target.parent, is_dir=True); target.parent.mkdir(parents=True, exist_ok=True)
            plain_path(target)
            os.replace(stage / name, target)
        return manifest
    finally:
        if stage is not None: shutil.rmtree(stage)
        lock.rmdir()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    b = sub.add_parser('build'); b.add_argument('payload'); b.add_argument('archive'); b.add_argument('--version', required=True)
    b.add_argument('--allow-mock-runtime', action='store_true')
    i = sub.add_parser('install'); i.add_argument('archive'); i.add_argument('destination'); i.add_argument('--sha256', required=True)
    a = parser.parse_args()
    try:
        if a.command == 'build': print(build(a.payload, a.archive, a.version, a.allow_mock_runtime))
        else: print(json.dumps(install(a.archive, a.destination, a.sha256), indent=2))
    except (PackageError, OSError, zipfile.BadZipFile) as e: parser.exit(1, f'package error: {e}\n')
if __name__ == '__main__': main()
