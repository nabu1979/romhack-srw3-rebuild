# SPDX-License-Identifier: MIT
"""Bounded, read-only SLPS-02530 memory-layout witnesses. Python 3, no dependencies.

Inputs remain local. Output contains hashes, numeric metadata and derived facts only.
This is a static verifier, not a MIPS emulator, free-space finder or game patcher.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path
from effective_address import lui_memory_address

EXPECTED = {
    'exe': 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7',
    'cnf': '0480f482dba3c8f59f2f570924cb5e7328a35fd99e9c3c04eea46950fba8272c',
    'scenario': '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95',
    'disc_inventory': '1fa2779174f31fe5d72404bd112ddd745119602e8b03b1ed79bfc476ab3c7e99',
}
SPANS = {
    'startup_clear': (0x80054274, 0x80054298, '4a643ffca17367c30424b3ef2ae711b9588f43dc8b494ab4aeba9fbf6cd1e954'),
    'startup_stack_heap': (0x80054298, 0x8005431c, 'ef8b51f512d5e19eb54e0acac095afea38716651783ece12ae4dbe09286bc592'),
    'bios_init_heap_stub': (0x8010b130, 0x8010b140, 'b2a341cca7698a1f246a9a4f43bed1f46d59a771f52cdb1602bbbbbb5ebadb5b'),
    'main_buffer_clear': (0x80068924, 0x8006893c, 'c4fed7b9843f68e88409410071c8ddcb4e3ddd1939110133a35e7da404d4cb4b'),
    'bios_memset_stub': (0x8010a7e0, 0x8010a7f0, 'b37fa2b9db10059f918f356ec2d8e6130006a52a972c8c07b335c8ac9cc07f58'),
    'scenario_read_call': (0x800b2198, 0x800b21c0, '5162870e36c81d6105e88e40df76e2bca9d776d99454f17b72a5ec10f0ff51a8'),
    'archive_read_argument_forwarder': (0x80058fe8, 0x80059164, 'd68b8a5700c411f9d1b37de1da0ddd09f82a57cfa32e8d1c71c99df680602427'),
    'file_read_helper': (0x80058724, 0x80058bc4, '9481d97aa78b5b32756389c541ff529a5c2260c3f16c4b9f2e10e60bd554c60b'),
    'read_setup_helper': (0x80100c10, 0x80100dac, '6a4cea3673ce8abbf02fb8b119720e328c37c77c33d850aeab03f2267bc515c3'),
    'different_pointer_store': (0x800dfa9c, 0x800dfab8, '043f6039d1874e58bced2902b4eb76deac217a561383b4f714574bf2237df900'),
}


class VerificationError(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise VerificationError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hx(value):
    return f'0x{value:08x}'


def s16(value):
    value &= 0xffff
    return value - 0x10000 if value & 0x8000 else value


def inspect(exe, cnf, scenario, disc_inventory):
    sources = dict(exe=exe, cnf=cnf, scenario=scenario, disc_inventory=disc_inventory)
    for label, data in sources.items():
        require(sha(data) == EXPECTED[label], f'{label}: revision/hash mismatch')
    require(exe[:8] == b'PS-X EXE', 'PS-X EXE magic required')
    u32 = lambda offset: struct.unpack_from('<I', exe, offset)[0]
    base, size = u32(0x18), u32(0x1c)
    require(base == 0x80010000 and size == 0x12c000, 'Unexpected payload mapping')
    require(len(exe) == size + 0x800, 'Unexpected file length')

    def offset(address):
        value = address - base + 0x800
        require(0x800 <= value <= len(exe) - 4, 'Address outside loaded payload')
        return value

    def word(address):
        return u32(offset(address))

    gates = []
    for label, (start, end, digest) in SPANS.items():
        first, last = offset(start), offset(end - 4) + 4
        require(sha(exe[first:last]) == digest, f'{label}: instruction span mismatch')
        gates.append(dict(name=label, start=hx(start), end_exclusive=hx(end),
                          file_offset=hx(first), file_end_exclusive=hx(last), sha256=digest, passed=True))

    def lui_add(high_at, low_at):
        return (((word(high_at) & 0xffff) << 16) + s16(word(low_at))) & 0xffffffff

    def lui_or(high_at, low_at):
        return ((word(high_at) & 0xffff) << 16) | (word(low_at) & 0xffff)

    bss_start = lui_add(0x80054274, 0x80054278)
    bss_end = lui_add(0x8005427c, 0x80054280)
    require((bss_start, bss_end) == (0x8013be70, 0x8015d970), 'Clear range differs')
    require(word(0x80054284) == 0xac400000 and word(0x80054288) == 0x24420004,
            'Clear store or stride differs')
    # Hash-gated startup loads table[1], forms SP, subtracts the reserve and BSS end,
    # then increments A0 in the JAL delay slot. These are call arguments, not free RAM.
    table = lui_add(0x800542ac, 0x800542b0)
    table_slot = table + (word(0x80054298) & 0xffff)
    top_physical = word(table_slot)
    stack = top_physical | ((word(0x800542bc) & 0xffff) << 16)
    reserve_slot = lui_memory_address([word(a) for a in range(0x800542d4, 0x800542dc, 4)])
    reserve = word(reserve_slot)
    heap_base_before_delay = lui_add(0x800542c4, 0x800542c8)
    heap_size = top_physical - reserve - (heap_base_before_delay & 0x1fffffff)
    heap_base = heap_base_before_delay + s16(word(0x80054304))
    require((word(0x8010b130), word(0x8010b134), word(0x8010b138)) ==
            (0x240a00a0, 0x01400008, 0x24090039), 'InitHeap BIOS call differs')
    stack_cnf = int(re.search(rb'(?im)^STACK\s*=\s*([0-9a-f]+)', cnf).group(1), 16)

    clear_start = lui_or(0x80068924, 0x80068928)
    clear_length = lui_or(0x80068930, 0x80068938)
    require(word(0x8006892c) == 0x00002821, 'Memset value is not zero')
    require((word(0x8010a7e0), word(0x8010a7e4), word(0x8010a7e8)) ==
            (0x240a00a0, 0x01400008, 0x2409002b), 'Memset BIOS call differs')
    scenario_slot = lui_memory_address([word(a) for a in range(0x800b21a8, 0x800b21b0, 4)])
    scenario_buffer = word(scenario_slot)
    require(scenario_slot == 0x8013bd40 and scenario_buffer == clear_start,
            'Scenario initial data pointer differs')

    correction_slot = lui_memory_address([word(a) for a in range(0x800dfa9c, 0x800dfab8, 4)])
    correction_value = lui_add(0x800dfaa8, 0x800dfab0)
    # All instructions in this seven-word slice are hash-gated, including the base
    # register's LUI. No intervening instruction writes A0. This prevents the former
    # 0x8013bd40/0x8015bd40 conflation caused by gating only the SW immediate.
    require(correction_slot == 0x8015bd40 and correction_slot != scenario_slot,
            'Different-pointer-store regression')

    slot = 8 * 64
    relative_start, relative_end = struct.unpack_from('<II', scenario, slot)
    file_start, file_end = slot + relative_start, slot + 4 + relative_end
    require((file_start, file_end) == (0x98dd0, 0x9bf48), 'Representative archive block differs')
    block_length = file_end - file_start
    sector_offset = file_start & 0x7ff
    request_sectors = (sector_offset + block_length + 0x7ff) >> 11

    inventory = json.loads(disc_inventory)
    discs = [item for item in inventory['inputs']
             if item['boot_identification']['product_code'] == 'SLPS-02530']
    require(len(discs) == 1, 'One SLPS-02530 disc required')
    disc = discs[0]
    require(disc['boot_identification']['boot_exe_sha256'] == EXPECTED['exe'], 'Disc/EXE mismatch')
    tracks = disc['chd']['track_metadata']
    raw = disc['extracted_raw_image']
    loaded_end = base + size
    return {
        'schema': 'srw3-ps1-memory-layout-v1',
        'scope': 'Hash-bound static representative witnesses; no game, BIOS, disc I/O, patch or boot execution.',
        'input_hashes': EXPECTED.copy(),
        'gates': gates,
        'header': dict(exe_bytes=len(exe), pc=hx(u32(0x10)), gp=hx(u32(0x14)),
                       load_start=hx(base), load_end_exclusive=hx(loaded_end), payload_bytes=size,
                       data_address=hx(u32(0x20)), data_bytes=u32(0x24),
                       memfill_address=hx(u32(0x28)), memfill_bytes=u32(0x2c),
                       stack_base=hx(u32(0x30)), stack_offset=u32(0x34)),
        'startup_clear': dict(start=hx(bss_start), end_exclusive=hx(bss_end), bytes=bss_end-bss_start,
                              stores=(bss_end-bss_start)//4, payload_overlap_bytes=max(0, loaded_end-bss_start),
                              classification='BSS-like explicit zero-fill; not linker section metadata or unused RAM'),
        'stack_and_heap': dict(system_cnf_stack=hx(stack_cnf), startup_sp=hx(stack),
                               startup_gp=hx(lui_add(0x800542f4, 0x800542f8)),
                               ram_top_table_slot=hx(table_slot), ram_top_value=top_physical,
                               reserve_data_slot=hx(reserve_slot), reserve_argument_bytes=reserve,
                               heap_call=hx(0x80054300), heap_bios_stub=hx(0x8010b130),
                               heap_base_argument=hx(heap_base), heap_size_argument=heap_size,
                               argument_end_exclusive=hx(heap_base+heap_size),
                               nominal_reserve_boundary=hx(stack-reserve),
                               note='Heap base includes +4 in the call delay slot, size does not subtract that +4. No allocator free-space or high-water claim.'),
        'main_buffer_clear': dict(start=hx(clear_start), end_exclusive=hx(clear_start+clear_length),
                                  bytes=clear_length, call=hx(0x80068934),
                                  wholly_within_heap_argument_window=heap_base <= clear_start and clear_start+clear_length <= heap_base+heap_size),
        'scenario_read': dict(pointer_slot=hx(scenario_slot), pointer_file_offset=hx(offset(scenario_slot)),
                              initial_destination=hx(scenario_buffer), file_index=word(0x800b21a4)&0xffff,
                              callsite=hx(0x800b21b8), forwarding_helper=hx(0x80058fe8),
                              file_read_helper=hx(0x80058724), read_setup_helper=hx(0x80100c10),
                              representative_block=64, file_start=hx(file_start), file_end_exclusive=hx(file_end),
                              logical_block_bytes=block_length, intra_sector_offset=sector_offset,
                              sector_count_argument=request_sectors,
                              write_bytes_if_2048_byte_sector_mode=request_sectors*2048,
                              write_end_if_initial_pointer_and_2048_byte_mode=hx(scenario_buffer+request_sectors*2048),
                              auxiliary_argument=hx((word(0x800b219c)&0xffff)<<16),
                              auxiliary_argument_role='Additional address argument; not certified as a CD buffer or free area.',
                              preconditions=['Loader I/O state 2 and initialized archive header cache.',
                                             'The CD branch is selected by nonzero [0x80150d5c]; the zero branch uses the file-read helper instead.',
                                             'Pointer must still equal its initial EXE value.',
                                             '7-sector argument is static; byte coverage additionally assumes 2048-byte sector mode.',
                                             'No CD I/O completion or scenario reachability was executed.']),
        'correction': dict(witness_span='different_pointer_store', store=hx(0x800dfab4),
                           actual_pointer_slot=hx(correction_slot), assigned_value=hx(correction_value),
                           rejected_pointer_slot=hx(scenario_slot),
                           statement='This store does not initialize the scenario pointer at 0x8013bd40. Its different target role is not established.'),
        'disc': dict(raw_image_bytes=raw['bytes'], raw_sector_bytes=raw['sector_bytes'], raw_sectors=raw['sectors'],
                     raw_image_sha256=raw['sha256'], chd_compressed_bytes=disc['chd']['file_bytes'],
                     chd_sha256=disc['chd']['file_sha256'],
                     data_track_frames=tracks[0]['frames'], audio_track_frames=tracks[1]['frames'],
                     boot_exe_lba=disc['boot_identification']['boot_exe_lba'],
                     note='Image/file sizes are storage metrics, not resident RAM or safe append capacity. No full directory listing.'),
        'budget_conclusions': dict(retail_main_ram_bytes=0x200000, main_ram_end_exclusive=hx(0x80200000),
                                   arithmetic_gap_after_loaded_payload_bytes=0x80200000-loaded_end,
                                   gap_is_not_free_ram=True, heap_argument_window_is_not_free_ram=True,
                                   proven_injection_span=None, safe_extra_resident_bytes_established=None),
        'not_established': ['Allocation lifetimes, free heap or peak live-set in all gameplay phases.',
                            'Full dynamic/indirect writer inventory for buffers and pointer slots.',
                            'Overlay topology, reuse phases, decompression peaks and callback ownership.',
                            'Stack high-water, interrupt nesting, GPU/SPU/streaming buffer lifetimes.',
                            'Disc rebuild/LBA/streaming timing compatibility after modification.',
                            'Retail BIOS or hardware boot and end-to-end game compatibility.'],
    }


def protect_output(output, inputs):
    """Reject path, symlink and hardlink aliases of immutable inputs before reading."""
    if output is None:
        return
    target = Path(output)
    for item in inputs:
        source = Path(item)
        if target.resolve() == source.resolve() or (target.exists() and source.exists() and target.samefile(source)):
            raise ValueError('Refusing to overwrite an input file')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe')
    p.add_argument('cnf')
    p.add_argument('scenario')
    p.add_argument('disc_inventory', help='Previously published, hash-bound disc-inventory.json')
    p.add_argument('--output', required=True)
    args = p.parse_args()
    protect_output(args.output, [getattr(args, key) for key in EXPECTED])
    result = inspect(*(Path(getattr(args, k)).read_bytes() for k in EXPECTED))
    Path(args.output).write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(dict(status='passed', span_gates=len(SPANS), injection_space_established=False)))


if __name__ == '__main__':
    main()
