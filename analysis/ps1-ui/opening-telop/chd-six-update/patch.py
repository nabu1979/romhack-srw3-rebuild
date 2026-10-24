# SPDX-License-Identifier: MIT
"""Six-update R1 budget in the existing 416-byte authored callback.

Pure byte transformation; caller owns fresh output and disc EDC/ECC rebuild.
No new allocation, persistent state, media writes or game execution.
"""
import hashlib
import struct

BOOT_SHA = '2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319'
CALLBACK_SHA = '87a2f2cb4ef4b4ca0f35ec818c6974024af337a03ad4188287e99f64197bf173'
START, END = 0x800e97ac, 0x800e994c
# Existing callback words are self-authored, not copied original game code.
CHANGES = (
    (0x800e97f0, 0x24120010, 0x24120006),  # s2 = six-update budget
    (0x800e9864, 0x00000000, 0x3a100010),  # call delay: s0 ^= 16
    (0x800e986c, 0x00000000, 0x2652ffff),  # call delay: --s2
    (0x800e9874, 0x00000000, 0x2e510001),  # call delay: s1 = (s2 < 1)
    (0x800e9888, 0x02125026, 0x02115025),  # t2 = count mismatch | budget exhausted
    (0x800e98bc, 0x2412ffff, 0x00000000),  # no old one-extra latch
)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def callback(data):
    if len(data) != END-START or sha(data) != CALLBACK_SHA:
        raise ValueError('Exact existing two-update callback required')
    out = bytearray(data)
    for pc, before, after in CHANGES:
        off = pc-START
        if struct.unpack_from('<I', out, off)[0] != before:
            raise ValueError('Original instruction mismatch')
        struct.pack_into('<I', out, off, after)
    return bytes(out)

def patch_boot(data):
    if sha(data) != BOOT_SHA:
        raise ValueError('Exact UI CHD BOOT required')
    off = START-0x80010000+0x800
    out = data[:off] + callback(data[off:off+END-START]) + data[off+END-START:]
    if len(out) != len(data):
        raise ValueError('BOOT size changed')
    return out
