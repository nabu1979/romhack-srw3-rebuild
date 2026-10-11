# SPDX-License-Identifier: MIT
"""Opt-in read-only PS1 KSEG0 RAM export. Does not modify Ghidra/GDB packages."""
import gdb
from ghidragdb import commands

def record_kseg0_ram(address, length):
    if gdb.selected_inferior().architecture().name() != 'mips:3000':
        raise ValueError('This bounded probe is only for MIPS3000')
    if not (0x80000000 <= address < address + length <= 0x80200000):
        raise ValueError('This probe only reads PS1 2 MiB KSEG0 RAM')
    # GDB MIPS represents KSEG0 pointers as sign-extended CORE_ADDR.
    # Trace addresses remain 32-bit, matching the selected Ghidra language.
    canonical=address | 0xffffffff00000000
    inferior=gdb.selected_inferior()
    data=bytes(inferior.read_memory(canonical,length))
    trace,tx=commands.STATE.require_tx()
    base,mapped=trace.extra.require_mm().map(inferior,address)
    if base != mapped.space:
        trace.create_overlay_space(base,mapped.space)
    count=trace.put_bytes(mapped,data)
    return {'trace_address':hex(address),'gdb_canonical_address':hex(canonical),
            'length':length,'data_hex':data.hex(),'put_count':count,
            'adapter':'explicit PS1-only read; no monkey patch or target writes'}
