#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the public-only package without private traces, game execution or writes.

This verifies preserved reports and their sources; it does not rerun a PS1 game.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate_manifest(root):
    manifest = json.loads((root / 'publication_manifest.json').read_text())
    sums = json.loads((root / 'SHA256SUMS.json').read_text())
    names = set()
    for row in manifest['files']:
        name = row['path']; path = Path(name)
        need(not path.is_absolute() and '..' not in path.parts and 'private' not in path.parts, 'Public path')
        need(name not in names, 'Duplicate public file'); names.add(name)
        file = root / path
        need(file.is_file() and not file.is_symlink(), 'Public regular file')
        data = file.read_bytes()
        need(len(data) == row['bytes'] and sha(data) == row['sha256'] == sums[name], 'Public integrity')
        need(file.suffix in ('.py', '.lua', '.md', '.json', '.txt'), 'Public text/source only')
        text = data.decode()
        forbidden = [f'/{part}/' for part in ('workspace', 'home/agent', 'root', 'tmp')]
        forbidden += ['data:' + 'image/', 'base64' + ',', 'https' + '://']
        need(not any(x in text for x in forbidden), 'Private path/link or encoded payload')
    need(set(sums) == names | {'publication_manifest.json'}, 'Exact checksum coverage')
    need(sums['publication_manifest.json'] == sha((root / 'publication_manifest.json').read_bytes()), 'Manifest checksum')
    return names


def verify():
    own = validate_manifest(HERE)
    producer = HERE.parent / 'fastforward-prototype'
    original = validate_manifest(producer)
    normal = json.loads((HERE / 'audit-normal.json').read_text())
    optimized = json.loads((HERE / 'audit-optimized.json').read_text())
    need(normal == optimized and normal['status'] == 'PASS_WITH_LIMITS', 'Normal/optimized audit agreement')
    need(normal['audit_source_sha256'] == sha((HERE / 'audit_fastforward.py').read_bytes()), 'Audit source version')
    need(len(normal['cases']) == 8 and len(normal['comparisons']) == 5, 'Review scope')
    need(len(normal['semantic_negative_tests']) == 16 and all(normal['semantic_negative_tests'].values()), 'Semantic negative coverage')
    need(all(all(row['checks'].values()) for row in normal['comparisons']), 'Comparison pass')
    for name, digest in normal['producer_source_sha256'].items():
        need(name in original and sha((producer / name).read_bytes()) == digest, 'Producer source closes over allowlist')
    need(json.loads((HERE / 'body-geometry.json').read_text()) == normal['body_geometry'], 'Body evidence matches audit')
    relocation = json.loads((HERE / 'relocation-validation.json').read_text())
    need(relocation['status'] == 'PASS' and relocation['public_only_verify_passed'] and relocation['host_tests_normal_passed'] and relocation['host_tests_optimized_passed'], 'Public-only relocation checked')
    return dict(status='PASS', producer_files=len(original), review_files=len(own),
                private_inputs_required=False, runtime_reexecuted=False)


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
