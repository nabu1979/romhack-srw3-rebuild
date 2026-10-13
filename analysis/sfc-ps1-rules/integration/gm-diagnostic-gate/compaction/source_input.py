"""Explicit, read-only private input resolution. No workspace-relative fallback."""
import hashlib
import os
from pathlib import Path
import struct

EXE_SHA256 = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
START, END = 0x8007B598, 0x8007BC0C


class MissingPrivateInput(RuntimeError):
    pass


def original_span():
    configured = os.environ.get('PHASE65_PRIVATE')
    if not configured:
        raise MissingPrivateInput('PHASE65_PRIVATE must explicitly identify the private input directory')
    source = Path(configured) / 'inputs' / 'ps1-original.exe'
    if not source.is_file():
        raise MissingPrivateInput('PHASE65_PRIVATE/inputs/ps1-original.exe is unavailable')
    data = source.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != EXE_SHA256:
        raise ValueError('Original EXE SHA-256 mismatch')
    if data[:8] != b'PS-X EXE':
        raise ValueError('Original EXE signature mismatch')
    load, size = struct.unpack_from('<II', data, 24)
    if len(data) != size + 2048 or not load <= START < END <= load + size:
        raise ValueError('Original EXE bounds mismatch')
    return data[2048 + START - load:2048 + END - load], actual


def original_words():
    span, _ = original_span()
    return {START + i * 4: word for i, word in enumerate(struct.unpack('<' + str(len(span) // 4) + 'I', span))}
