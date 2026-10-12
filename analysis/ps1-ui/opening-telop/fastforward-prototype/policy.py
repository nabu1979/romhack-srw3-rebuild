# SPDX-License-Identifier: MIT
"""Executable host specification of the narrow runtime decision, not an emulator."""
def extra_update(mode, inner, held, pressed, signal, skip_active):
    if mode not in ('baseline','candidate'):
        raise ValueError('Unknown mode')
    if type(inner) is not int or not 1 <= inner <= 2:
        raise ValueError('Inner update outside bound')
    if any(type(x) is not int or x < 0 for x in (held,pressed,signal)):
        raise ValueError('Invalid observed field')
    return (mode == 'candidate' and inner == 1 and held & 8 != 0
            and signal == 0 and not skip_active and (held | pressed) & 0x820 == 0)
