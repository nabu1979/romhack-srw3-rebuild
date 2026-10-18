#!/usr/bin/env python3
"""Read-only frozen-dependency and authored endpoint verification."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent
pins = json.loads((HERE / 'dependency_pins.json').read_text())
for name, expected in pins['files'].items():
    path = PUBLIC / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f'Component changed: {name}')

# Detect an added unpinned local include, including accidental v1 inclusion.
include_flags = ['-I../sfc-core', '-I../sfc-prepared-input', '-I../sfc-growth-input', '-I../sfc-mech-input']
for relative in pins['compiled_sources']:
    path = PUBLIC / relative
    flags = ['-DSRW_SABER_ENDPOINT_STUB_TEST'] if path.name == 'test_endpoint_stub.cpp' else []
    output = subprocess.check_output(['g++', '-std=c++17', *include_flags, *flags, '-MM', str(path)], cwd=HERE, text=True)
    dependencies = output.replace('\\\n', ' ').split(':', 1)[1].split()
    for dependency in dependencies:
        full = (HERE / dependency).resolve()
        try:
            local = str(full.relative_to(PUBLIC))
        except ValueError as error:
            raise SystemExit(f'Unexpected dependency outside public: {full}') from error
        if local not in pins['files']:
            raise SystemExit(f'Unpinned dependency: {local}')
        if local.startswith('sfc-profile-session/'):
            raise SystemExit('Frozen v1 dependency must not enter v2 endpoint')

endpoint = (HERE / 'saber_endpoint.cpp').read_text()
legacy = (PUBLIC / 'sfc-gm-saber-trial/runtime_bridge.cpp').read_text()
binding_fields = re.findall(r'"(initial-fixed-slot[^"\n]+|BOOT2c8fb04e:[^"\n]+)"', endpoint)
if len(binding_fields) != 2:
    raise SystemExit("Expected exact mapping and cleanup binding strings")
for text in binding_fields:
    if '"' + text + '"' not in legacy:
        raise SystemExit('Original saber binding string changed')
def numbers(source, name):
    match = re.search(r'\b' + name + r'\[\]\s*=\s*\{(.*?)\};', source, re.S)
    if not match:
        raise SystemExit(f'Missing original span array: {name}')
    content = re.sub(r'//[^\n]*', '', match.group(1))
    return [int(value, 0) for value in re.findall(r'0x[0-9a-fA-F]+|\b[0-9]+\b', content)]
header = (HERE / 'saber_endpoint.hpp').read_text()
if numbers(endpoint, 'static_spans') != numbers(legacy, 'static_spans'):
    raise SystemExit('Original static spans changed')
if numbers(header, 'extra_native_ranges') != numbers(legacy, 'extra_native_ranges'):
    raise SystemExit('Original extra native ranges changed')
for symbol in ('r::initialize', 'initialize_test_once', 'read_file', 'getenv', 'fprintf'):
    if symbol in endpoint:
        raise SystemExit(f'Forbidden endpoint ownership/I/O/logging symbol: {symbol}')
if any(name.endswith('/runtime_bridge.cpp') for name in pins['compiled_sources']):
    raise SystemExit('Old private-RNG bridge must not be linked')
print(f"PASS {len(pins['files'])} pinned endpoint/dependency files; complete local include closure; v2 only")
