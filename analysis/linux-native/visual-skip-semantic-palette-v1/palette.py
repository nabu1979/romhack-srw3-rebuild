"""Shape-preserving edits to an independently authenticated private task copy.
No asset bytes are stored here; the caller must bind the complete source image.
"""
def shorten(body: bytes, *, first: bool) -> bytes:
    size, loop = (30, 24) if first else (44, 38)
    if len(body) != size or body[-1] != 0xff:
        raise ValueError('palette extent/retirement')
    if body[8] != 2 or body[loop] != 1:
        raise ValueError('palette delay source identity')
    out = bytearray(body)
    out[8], out[loop] = 3, 0xec
    return bytes(out)
