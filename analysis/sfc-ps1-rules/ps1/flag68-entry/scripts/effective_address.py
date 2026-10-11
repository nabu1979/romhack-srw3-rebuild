# SPDX-License-Identifier: MIT
"""Conservative MIPS-I LUI-to-memory effective-address checker.

This handles one local straight-line instruction slice only, not symbolic execution.
Provide every aligned instruction from LUI through the final load/store. Intermediate
branches/calls/traps, unknown instructions and writes to the base register are rejected.
No claim is made about reachability, access success, alignment or memory ownership.
"""


class AddressProofError(ValueError):
    pass


LOADS = {0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26}
STORES = {0x28, 0x29, 0x2a, 0x2b, 0x2e}


def written_register(word):
    """Return integer register written, or None; reject unmodelled/control instructions."""
    op, fn = word >> 26, word & 63
    if op == 0:
        if fn in {0, 2, 3, 4, 6, 7, 16, 18, 32, 33, 34, 35, 36, 37, 38, 39, 42, 43}:
            return (word >> 11) & 31
        if fn in {17, 19, 24, 25, 26, 27}:
            return None
        raise AddressProofError('Control, trap or unsupported SPECIAL instruction in slice')
    if 8 <= op <= 15 or op in LOADS:
        return (word >> 16) & 31
    if op in STORES:
        return None
    raise AddressProofError('Control transfer or unsupported instruction in slice')


def lui_memory_address(words):
    """Compute EA only after checking LUI base identity and all intervening writes."""
    words = tuple(words)
    if len(words) < 2 or any(not isinstance(w, int) or not 0 <= w <= 0xffffffff for w in words):
        raise AddressProofError('At least two unsigned 32-bit instruction words required')
    first, last = words[0], words[-1]
    base = (first >> 16) & 31
    if first >> 26 != 15 or (first >> 21) & 31 or base == 0:
        raise AddressProofError('First instruction must be LUI to a nonzero register')
    if last >> 26 not in LOADS | STORES:
        raise AddressProofError('Last instruction must be a supported integer load/store')
    if (last >> 21) & 31 != base:
        raise AddressProofError('Final memory instruction uses a different base register')
    for word in words[1:-1]:
        if written_register(word) == base:
            raise AddressProofError('Intermediate instruction clobbers the base register')
    immediate = last & 0xffff
    signed_offset = immediate - 0x10000 if immediate & 0x8000 else immediate
    return (((first & 0xffff) << 16) + signed_offset) & 0xffffffff
