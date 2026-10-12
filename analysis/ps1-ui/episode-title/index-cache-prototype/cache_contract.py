# SPDX-License-Identifier: MIT
"""Read-only source gates and a synthetic model for a bounded 64-byte reservation.

No game launch, media patch, RAM write, asset extraction or emulator dependency.
"""
from dataclasses import dataclass
import hashlib
import struct

ORIGINAL_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
NATIVE_SHA = '97913fbaab5299fc83d700aa378f34a1c111a5c6589fdb34e7cf41be64cbcb55'
ARENA = 0x8015D974
ARENA_BYTES = 64
TABLE = 0x8011D0FC
FIRST = 179
COUNT = 3
PAIR_OFFSET = 36
PAIR_BYTES = 24
BIAS = ARENA + PAIR_OFFSET - FIRST * 8
STARTUP_PATCH = (0x800542C8, 0x2484D970, 0x2484D9B0)
GATES = {
    0x80054280: 0x2463D970, 0x800542C8: 0x2484D970,
    0x800542E0: 0x00432823, 0x800542E4: 0x00A42823,
    0x80054300: 0x0C042C4C, 0x80054304: 0x20840004,
    0x800589BC: 0x1053FFB5, 0x800589C0: 0x02921004,
    0x800589C4: 0x02E22821, 0x80058B34: 0x0C040304,
    0x80058DFC: 0x8C700000, 0x80058E00: 0x2402FFFF,
    0x80058E04: 0x1602001D, 0x80058E08: 0x00D41004,
    0x80058F88: 0xAC530010, 0x80058F90: 0xAC500018,
    0x80058FE0: 0x03E00008, 0x80059044: 0x8C680000,
    0x80059048: 0x2402FFFF, 0x8005904C: 0x15020006,
    0x8005915C: 0x03E00008, 0x8005A314: 0x8C830018,
    0x8005A31C: 0x14620034,
    0x80109C20: 0xAC620000, 0x80109C30: 0x2484AB10,
    0x80109C54: 0x0C042738, 0x80109C58: 0xAC620000,
    0x80109C60: 0x2484AB94, 0x80109C64: 0x0C042738,
    0x80109C68: 0x24050020, 0x80109D20: 0x26220004,
    0x80109D24: 0xAC620000, 0x80109D30: 0x36100020,
    0x80109D34: 0xAC500000, 0x80109D40: 0x8E220000,
    0x80109D48: 0xAC620000, 0x80109D54: 0x34840201,
    0x80109D58: 0xAC440000, 0x80109D5C: 0x8FBF0018,
    0x8012AB10: 0x40000001, 0x8012AB94: 0x60000000,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]


def heap_args(base_operand, ram_top=0x200000, stack_reserve=0x8000):
    physical = base_operand & 0x1fffffff
    return (physical | 0x80000000) + 4, ram_top - stack_reserve - physical


def reservation():
    old_base, old_size = heap_args(0x8015D970)
    new_base, new_size = heap_args(0x8015D9B0)
    need(new_base-old_base == old_size-new_size == ARENA_BYTES, 'Coupled heap reservation')
    need(old_base+old_size == new_base+new_size == 0x801F8004, 'Original upper argument endpoint')
    need(old_base == ARENA and new_base == ARENA+ARENA_BYTES, 'Exact arena exclusion')
    need(all(old_base % a == new_base % a for a in [4,8,16,32,64]), 'Preserved alignment residue')
    need(PAIR_OFFSET % 4 == 0 and PAIR_OFFSET+PAIR_BYTES == 60, 'Pair layout')
    return {'arena_begin': ARENA, 'arena_end_exclusive': new_base, 'arena_bytes': ARENA_BYTES,
            'heap_original_base': old_base, 'heap_original_size_argument': old_size,
            'heap_reserved_base': new_base, 'heap_reserved_size_argument': new_size,
            'unchanged_upper_argument_endpoint': old_base+old_size,
            'base_alignment_residue_preserved_up_to': 64,
            'payload_offset': PAIR_OFFSET, 'payload_bytes': PAIR_BYTES,
            'wrapper_biased_pointer': BIAS,
            'startup_instruction_address': STARTUP_PATCH[0],
            'coupled_change_uses_existing_subtraction': True,
            'bss_end_unchanged': True, 'explicit_initialization_required': True,
            'helper_code_reserved': False}


def parse_pair(raw, index, file_bytes):
    need(len(raw) == 8 and FIRST <= index < FIRST+COUNT, 'Pair identity')
    first, second = struct.unpack('<II', raw)
    need(second >= first, 'Nonnegative source interval')
    offset, size = index * 8 + first, second - first + 4
    need(0 < size <= file_bytes and offset < file_bytes and offset+size <= file_bytes, 'Archive bounds')
    need(offset <= 0xffffffff and size <= 0x7fffffff, 'Native integer bounds')
    return offset, size


@dataclass(frozen=True)
class Guard:
    valid_mask: int = 7
    epoch: int = 1
    current_epoch: int = 1
    mode: int = 17
    index: int = 179
    table: int = 0xffffffff
    archive_lba: int = 212756
    archive_size: int = 3008393
    source_lba: int = 212756
    source_size: int = 3008393
    scoped: bool = True
    nested: bool = False
    payload_matches: bool = True
    startup_confirmed: bool = True

    def hit(self):
        return (self.startup_confirmed and self.scoped and not self.nested and
                self.valid_mask == 7 and self.epoch == self.current_epoch and
                self.epoch != 0 and self.mode == 17 and FIRST <= self.index < FIRST+COUNT and
                self.table == 0xffffffff and self.archive_lba == self.source_lba and
                self.archive_size == self.source_size and self.payload_matches)

    def pointer_span(self):
        need(self.hit(), 'Fallback must not publish pointer')
        address = BIAS + self.index * 8
        need(ARENA+PAIR_OFFSET <= address and address+8 <= ARENA+PAIR_OFFSET+PAIR_BYTES,
             'Partial-cache pointer bound')
        return address, address+8


class Lease:
    """Synthetic atomic host-side model. No emulator register/memory access."""
    def __init__(self):
        self.table = 0xffffffff
        self.saved = None
        self.owner = None

    def expose(self, guard, owner):
        need(self.saved is None, 'No nested lease')
        if not guard.hit():
            return False
        self.saved, self.owner, self.table = self.table, owner, BIAS
        return True

    def restore(self):
        if self.saved is not None:
            need(self.table == BIAS, 'Unexpected table mutation')
            self.table, self.saved, self.owner = self.saved, None, None

    def other_reader_or_interrupt(self):
        self.restore()
        return self.table


def inspect(exe, payload):
    need(sha(exe) == ORIGINAL_SHA and sha(payload) == NATIVE_SHA, 'Pinned inputs')
    for a,w in GATES.items():
        need(u32(exe,a-0x8000f800) == u32(payload,a-0x80010000) == w, 'Source gate '+hex(a))
    return {'schema':'srw3-index-cache-reservation-design-v1', 'reservation':reservation(),
            'instruction_gates':len(GATES), 'source_gates_equal_original_and_observed':True,
            'input_sha256':{'original_exe':sha(exe),'observed_native_payload':sha(payload)},
            'mdec_constant_tables':[
                {'command':0x40000001,'source':0x8012AB14,'bytes':128,
                 'sha256':sha(exe[0x8012AB14-0x8000F800:0x8012AB14-0x8000F800+128])},
                {'command':0x60000000,'source':0x8012AB98,'bytes':128,
                 'sha256':sha(exe[0x8012AB98-0x8000F800:0x8012AB98-0x8000F800+128])}],
            'first_fill':{'pc':0x800589BC,'file_and_format':17,'index':189,
                          'expected_work':0x801C0000,'wait_result_required':0,
                          'copied_header_interval':[FIRST*8,(FIRST+COUNT)*8],
                          'copy_before_next_payload_request':True},
            'scope':{'file':17,'indices':[179,180,181],'format':'stride8 little-endian; exact mode17',
                     'initial_generation':1,'reset_or_directory_identity_change':'invalidate before use'},
            'validation':{'emulator_launches':0,'ram_writes':0,'media_writes':0,
                          'native_helper_implemented':False,'host_experiment_executed':False}}
