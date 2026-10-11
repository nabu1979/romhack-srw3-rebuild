# SPDX-License-Identifier: MIT
"""Hash-bound representative state/buffer lifetimes; no runtime, card access or patching."""
import argparse
import hashlib
import struct
from pathlib import Path
from effective_address import lui_memory_address, written_register
from safe_output import reject_input_alias, write_json

EXE_SHA = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
SCE_SHA = '7fc122a6957f6f147a43bdd85eaa9c3e97272e4433eb9fbae107c35e888a3b95'
SPANS = {
    'main_initialization_clear': (0x80068924, 0x8006893c, 'c4fed7b9843f68e88409410071c8ddcb4e3ddd1939110133a35e7da404d4cb4b'),
    'scenario_pointer_load': (0x800b2198, 0x800b21c0, '5162870e36c81d6105e88e40df76e2bca9d776d99454f17b72a5ec10f0ff51a8'),
    'state_reset': (0x800c2ff8, 0x800c3050, '52e3e66638a454fbeb0cdcc1b67e6bfeb1fdc74783292e27e297fa1eda21ccb3'),
    'unit_reset': (0x800c71a0, 0x800c7250, '6ca33b6b4d7cf5dfbcfb5a6a34fc81180d74fa4aa2734c69fb8f8cec750d063d'),
    'zero_wrapper': (0x800b2270, 0x800b2290, '4e4ae1bde58687de9219dacdf3e9532e38b77a60fbfdc6d56e39e3cd0d53ff9d'),
    'zero_bytes': (0x80069824, 0x80069848, '0f25efbc6d8cafa59153e4ea8322951bdbcc58406ff18872983a578e8641f6cf'),
    'pack_clear': (0x8006c9c0, 0x8006ca3c, '7d8293addf2876fc9bb1062433b1be1aea9face224d72294b340d96fe5f13aae'),
    'pack_unit_copy': (0x8006caa4, 0x8006cae0, '7f1833d4ae456d462dde1a230591d19f629c97fadc2bb113090a13b6cc57c211'),
    'pack_state_copy': (0x8006ccd8, 0x8006cd2c, 'b97e0b03fad0cf9aa7c352009005d642a8fe3fd5641f55c8b86e2e484502ca6e'),
    'pack_state_rows': (0x8006cd2c, 0x8006ce08, 'e5d62bd5109a1b4ad3b102d4acc11374a28ad7b5a80fc9197c8576605a7c2602'),
    'pack_state_checksums': (0x8006ce08, 0x8006ce40, '22a1989b52ee2d85249d8c1cfddc3b2f3e23ff52005f8d2a483dc6e8bec7cd13'),
    'load_clear_and_read': (0x8006c220, 0x8006c2ac, 'aaa22d90bf0d0ff9cf52e38cea646b5f917fa23fa9bed4b230e305a65af0ddcc'),
    'unpack_state_copy': (0x8006c5a4, 0x8006c64c, '8a53972421f37e1eed80cc8f9f15bc5e0d4075ace14f8ac518b484c52fe733ab'),
    'memset_stub': (0x8010a7e0, 0x8010a7f0, 'b37fa2b9db10059f918f356ec2d8e6130006a52a972c8c07b335c8ac9cc07f58'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hx(n):
    return f'0x{n:08x}'


def signed_offset(word):
    return struct.unpack('<h', struct.pack('<H', word & 0xffff))[0]


def constant_from_lui(words):
    """Conservative local LUI + ADDIU/ORI proof; final instruction must use same register."""
    first, last = words[0], words[-1]
    reg = (first >> 16) & 31
    require(first >> 26 == 15 and reg != 0 and (first >> 21) & 31 == 0, 'LUI required')
    require(last >> 26 in (9, 13), 'ADDIU/ORI required')
    require((last >> 16) & 31 == reg and (last >> 21) & 31 == reg, 'Constant register mismatch')
    for word in words[1:-1]:
        require(written_register(word) != reg, 'Constant base clobbered')
    high = (first & 0xffff) << 16
    low = last & 0xffff
    if last >> 26 == 9:
        result = (high + signed_offset(last)) & 0xffffffff
        independent = (high + low - (0x10000 if low >= 0x8000 else 0)) & 0xffffffff
    else:
        result = high | low
        independent = high + low
    require(result == independent, 'Constant decode disagreement')
    return result


def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def overlap_independent(a, b):
    require(0 <= a[1]-a[0] <= 0x40000, 'Independent overlap check exceeds bounded scope')
    return sum(b[0] <= address < b[1] for address in range(a[0], a[1]))


def constant_in_jal_delay(high, jal, low):
    # JAL writes RA, then its delay slot runs before entering the callee.
    require(jal >> 26 == 3 and ((high >> 16)&31) != 31, 'Unsupported delay-slot constant')
    return constant_from_lui([high, low])


def inspect(exe, scenario):
    require(sha(exe) == EXE_SHA and sha(scenario) == SCE_SHA, 'Input revision/hash mismatch')
    require(exe[:8] == b'PS-X EXE', 'Not a PS-X EXE')
    require(struct.unpack_from('<II', exe, 0x18) == (0x80010000, 0x12c000), 'Mapping mismatch')
    def off(address):
        n = address - 0x8000f800
        require(0x800 <= n <= len(exe)-4, 'Address outside payload')
        return n
    def word(address):
        return struct.unpack_from('<I', exe, off(address))[0]
    def words(start, end):
        return [word(a) for a in range(start, end, 4)]
    gates = []
    for name, (start, end, digest) in SPANS.items():
        require(sha(exe[off(start):off(end-4)+4]) == digest, name+' span mismatch')
        gates.append(dict(name=name, start=hx(start), end_exclusive=hx(end),
                          file_offset=hx(off(start)), file_end_exclusive=hx(off(end-4)+4), sha256=digest))
    audit = []
    def address(start, end, expected):
        instructions = words(start, end)
        actual = lui_memory_address(instructions)
        # Separate sign extension implementation and literal register comparison.
        first, last = instructions[0], instructions[-1]
        independent = (((first & 0xffff) * 65536) + signed_offset(last)) & 0xffffffff
        require(((first >> 16) & 31) == ((last >> 21) & 31), 'Independent base mismatch')
        require(actual == independent == expected, 'EA proof mismatch')
        audit.append(dict(start=hx(start), end_exclusive=hx(end), effective_address=hx(actual), independent_match=True))
        return actual
    ptr_scenario = address(0x800b21a8, 0x800b21b0, 0x8013bd40)
    ptr_state = address(0x800c302c, 0x800c3034, 0x8013bd3c)
    ptr_unit = address(0x800c71a4, 0x800c71ac, 0x8013bd28)
    for start, end in [(0x8006ccd8,0x8006cce0),(0x8006c5f0,0x8006c5f8),
                       (0x8006cd70,0x8006cd78),(0x8006cdd0,0x8006cdd8),
                       (0x8006ce18,0x8006ce20)]:
        address(start, end, ptr_state)
    address(0x8006caa4, 0x8006caac, ptr_unit)
    address(0x8006cd3c, 0x8006cd44, ptr_unit)
    for start in (0x800c71c0,0x800c71d4,0x800c71e8,0x800c71fc,0x800c7210,0x800c7224):
        address(start,start+8,ptr_unit)
    scenario_base, state, unit = word(ptr_scenario), word(ptr_state), word(ptr_unit)
    require((scenario_base,state,unit) == (0x8019141c,0x8019b9c0,0x8019a218), 'Initial pointer mismatch')
    main_start = constant_from_lui(words(0x80068924,0x8006892c))
    # There is a JAL between high and low length halves; inspect these two immutable
    # constant-building instructions explicitly. The ORI is the call delay slot.
    main_length = constant_in_jal_delay(word(0x80068930), word(0x80068934), word(0x80068938))
    save_out = constant_from_lui(words(0x8006c9c8,0x8006c9d8))
    save_in = (word(0x8006c270)&0xffff)<<16
    require(word(0x8006c270) == 0x3c04801c and word(0x8006c24c) == 0x3c04801c,
            'Both load-clear branches must form A0=801C0000')
    require(word(0x8006c290) == 0x3c07801c, 'Load destination differs')
    short_size, long_size = signed_offset(word(0x8006c22c)), signed_offset(word(0x8006c254))
    pack_clear_size = signed_offset(word(0x8006ca38))
    head_size = signed_offset(word(0x8006cce4)) + 3*4
    tail_offset = signed_offset(word(0x800c303c))
    tail_size = signed_offset(word(0x800c3034))
    unit_size = signed_offset(word(0x800c71b4))
    rows, stride = word(0x8006cdf4)&0xffff, signed_offset(word(0x8006cdec))
    require(rows*stride == tail_size == 0x534 and head_size == 0x10c, 'State dimensions differ')
    require(signed_offset(word(0x8006cde4)) == tail_offset == 0x10a, 'Reset/pack tail bases differ')
    require(unit_size == signed_offset(word(0x8006cab0)) == 0x4a0, 'Reset/pack unit sizes differ')
    pack_state = save_out + signed_offset(word(0x8006cce0))
    unpack_state = constant_from_lui(words(0x8006c5f8,0x8006c600))
    unpack_loop_end = constant_from_lui(words(0x8006c600,0x8006c608))
    require(unpack_loop_end-unpack_state+12 == head_size, 'Pack/unpack head size mismatch')
    require(save_out == 0x801c6000 and (short_size,long_size,pack_clear_size)==(0x1b80,0x1e80,0x1e80), 'Save boundaries differ')
    slot = 8*64
    start_delta, end_delta = struct.unpack_from('<II', scenario, slot)
    block_start, block_end = slot+start_delta, slot+4+end_delta
    require((block_start,block_end) == (0x98dd0,0x9bf48), 'Block64 differs')
    ranges = {
        'main_initialization_clear': (main_start,main_start+main_length),
        'scenario_block64_logical_at_initial_pointer': (scenario_base,scenario_base+block_end-block_start),
        'unit_rows': (unit,unit+unit_size),
        'state_header': (state,state+head_size),
        'state_rows': (state+tail_offset,state+tail_offset+tail_size),
        'save_input_short_clear': (save_in,save_in+short_size),
        'save_input_long_clear': (save_in,save_in+long_size),
        'save_input_state_slice': (unpack_state,unpack_state+head_size),
        'save_output_clear': (save_out,save_out+pack_clear_size),
        'save_output_state_slice': (pack_state,pack_state+head_size),
        'unclassified_gap_between_save_buffers': (save_in+long_size,save_out),
    }
    pairs = [
        ('main_initialization_clear','scenario_block64_logical_at_initial_pointer'),
        ('main_initialization_clear','unit_rows'),('main_initialization_clear','state_header'),
        ('main_initialization_clear','state_rows'),('main_initialization_clear','save_input_long_clear'),
        ('state_header','state_rows'),('save_input_long_clear','save_input_state_slice'),
        ('save_output_clear','save_output_state_slice'),('save_input_long_clear','save_output_clear'),
        ('unclassified_gap_between_save_buffers','save_output_clear'),
    ]
    intersections = []
    for left,right in pairs:
        count = overlap(ranges[left],ranges[right])
        require(count == overlap_independent(ranges[left],ranges[right]), 'Independent interval mismatch')
        intersections.append(dict(left=left,right=right,overlap_bytes=count,independent_match=True))
    return dict(
        schema='srw3-state-lifetime-v1',input_hashes=dict(exe=EXE_SHA,scenario=SCE_SHA),
        static_span_gates=gates,lui_address_audit=audit,
        pointer_initial_values=[dict(slot=hx(p),file_offset=hx(off(p)),value=hx(word(p))) for p in (ptr_scenario,ptr_state,ptr_unit)],
        ranges={name:dict(start=hx(a),end_exclusive=hx(b),bytes=b-a) for name,(a,b) in ranges.items()},
        intersections=intersections,
        same_region_witnesses=[
            dict(region='state_header',uses=['main initialization clear at 80068934','pack source at 8006CCD8..CD28','unpack destination at 8006C5F0..C648','post-pack checksum writes first 16 bytes at 8006CE18..CE3C']),
            dict(region='state_rows',uses=['main initialization clear at 80068934','C0/00 reset calls byte-zero at 800C3038','pack reads selected rows in 8006CD70..CDE4'],rows=rows,stride=stride),
            dict(region='unit_rows',uses=['main initialization clear at 80068934','unit reset 800C71A0 clears 4A0 bytes and sets six byte sentinels per row','pack source 8006CAA4..CADC']),
            dict(region='save_input_state_slice',uses=['load clear covers it in both 1B80/1E80 branches','unpack reads it into state_header']),
            dict(region='save_output_state_slice',uses=['pack clears containing 1E80 buffer','pack copies state_header into it']),
        ],
        classifications=[
            dict(regions=['main_initialization_clear','save_input_short_clear','save_input_long_clear','save_output_clear'],
                 status='reject_as_free_resident_ram_with_existing_contracts_unchanged',
                 reason='Existing fixed clear/read/write contracts reach these addresses. This does not prohibit redesign or proven phase-specific reuse.'),
            dict(regions=['scenario_block64_logical_at_initial_pointer','unit_rows','state_header','state_rows'],
                 status='existing_use_under_initial_pointer_configuration',
                 reason='Global pointer values are initial EXE data. No exhaustive writer search or whole-game pointer stability proof.'),
            dict(regions=['unclassified_gap_between_save_buffers'],status='reuse_not_proved',
                 reason='Disjointness from selected slices does not establish ownership, lifetime or freedom from other consumers.'),
        ],
        phase_reuse_proven=False,additional_safe_resident_bytes=None,
        next_observation='One disposable representative scenario-change plus save/load roundtrip trace: record writes to these named ranges and pointer slots, with caller/PC and operation boundary timestamps. Do not expand to all allocations or all scenarios.',
        limits=['Static operational boundaries, not a proven chronological game-phase path.',
                'Scenario block logical size is not its full buffer capacity or sector-rounded I/O footprint.',
                'State reset/read witnesses assume the initial pointer configuration unless separately observed.',
                'No allocation/free census, full-game high-water, overlay lifetime or free-RAM certification.',
                'No game/BIOS execution, original save read/write, card I/O, patch or architecture selection.'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe');p.add_argument('scenario');p.add_argument('--output',required=True)
    args=p.parse_args();paths=[Path(args.exe),Path(args.scenario)]
    reject_input_alias(args.output,paths)
    inputs=[path.read_bytes() for path in paths]
    result=inspect(*inputs)
    require([sha(path.read_bytes()) for path in paths]==[sha(b) for b in inputs], 'Input changed during inspection')
    write_json(args.output,result,paths)
    print('PASS: static witnesses and independent address/range arithmetic; reuse not certified')


if __name__=='__main__':
    main()
