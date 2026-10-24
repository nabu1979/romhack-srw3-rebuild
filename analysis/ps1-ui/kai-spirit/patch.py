# SPDX-License-Identifier: MIT
"""One-byte Kai Lv1 spirit change after the fixed six-update prologue patch.

No media I/O, gameplay computation, or other pilot changes. Input/output identity
is fixed to this UI revision; no arbitrary offsets or expected hashes accepted.
"""
import hashlib

INPUT_SHA256 = '3aeebcd0acdf2065b0c2cb57c4d2c06a05029915c66e4e404fd5f90ef0fb057f'
OUTPUT_SHA256 = '1793dbf71adb27fbe32539751b606d69c4c3e0e12777c456edf7bde4424ba6cf'
OFFSET = 0x1A5F7
PILOT_ID = 159

def patch_boot(data):
    original = bytes(data)
    if hashlib.sha256(original).hexdigest() != INPUT_SHA256:
        raise ValueError('Exact six-update UI BOOT required')
    if original[OFFSET:OFFSET+2] != bytes((1, 1)):
        raise ValueError('Kai Guts / level-1 preimage mismatch')
    out = bytearray(original)
    out[OFFSET] = 30
    result = bytes(out)
    if len(result) != len(original) or [i for i,(a,b) in enumerate(zip(original,result)) if a != b] != [OFFSET]:
        raise ValueError('Change escaped the one-byte spirit-ID field')
    if result[OFFSET+1] != 1 or hashlib.sha256(result).hexdigest() != OUTPUT_SHA256:
        raise ValueError('Level or final BOOT identity mismatch')
    return result
