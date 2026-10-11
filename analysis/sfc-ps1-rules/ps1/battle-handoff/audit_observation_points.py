"""Read-only exact-build audit of the minimum PS1 battle handoff witnesses.
No emulation, patches, repository writes, or raw game-byte output.
"""
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, importlib, json, os, struct, tempfile
from pathlib import Path
def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_dependencies(analysis_root):
    """analysis_root is the PS1 directory containing result-boundary/."""
    global boundary, lui_memory_address, written_register, AddressProofError
    global LOADS, STORES, audit_bytes, lui_addiu_address
    dependency_root = Path(analysis_root).resolve() / 'result-boundary'
    names = ('inspect_result_boundary', 'effective_address', 'audit_result_addresses')
    files = [dependency_root / (name + '.py') for name in names]
    require(all(p.is_file() for p in files),
            'Analysis root must contain result-boundary and its three audit dependencies')
    sys.path.insert(0, str(dependency_root))
    try:
        modules = [importlib.import_module(name) for name in names]
        for module, expected in zip(modules, files):
            require(Path(module.__file__).resolve() == expected,
                    'A dependency was already imported from a different analysis root')
    finally:
        sys.path.pop(0)
    boundary, ea, audit = modules
    lui_memory_address, written_register = ea.lui_memory_address, ea.written_register
    AddressProofError, LOADS, STORES = ea.AddressProofError, ea.LOADS, ea.STORES
    audit_bytes, lui_addiu_address = audit.audit_bytes, audit.lui_addiu_address
    return files


def reject_input_alias(output, protected):
    output = Path(output)
    for item in protected:
        source = Path(item)
        if output.resolve() == source.resolve():
            raise ValueError('Output aliases a protected input')
        if output.exists() and source.exists() and os.path.samefile(output, source):
            raise ValueError('Output is a hardlink/alias of a protected input')


def write_json_atomic(output, value, protected):
    """Replace only a validated destination; failed writes preserve existing output."""
    output = Path(output)
    reject_input_alias(output, protected)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent,
                                         prefix='.battle-audit-', suffix='.tmp', delete=False) as f:
            temporary = Path(f.name)
            json.dump(value, f, indent=2, ensure_ascii=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        reject_input_alias(output, protected)
        os.replace(temporary, output)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def prove_addiu_memory(words):
    """Compose existing strict LUI/ADDIU proof and conservative clobber checker."""
    base = lui_addiu_address(words[:2])
    reg = (words[1] >> 16) & 31
    for w in words[2:-1]:
        if written_register(w) == reg:
            raise AddressProofError('Intermediate instruction clobbers ADDIU-derived base')
    w = words[-1]
    if w >> 26 not in LOADS | STORES or (w >> 21) & 31 != reg:
        raise AddressProofError('Memory instruction does not use derived base')
    imm = w & 65535
    return (base + (imm - 65536 if imm & 32768 else imm)) & 0xffffffff

WITNESSES = [
 ('normal state current read',0x80064578,0x80064584,0x8015742e,'derived'),
 ('normal state limit read',0x80064578,0x80064580,0x80157431,'derived'),
 ('normal side selector',0x800645a0,0x800645a4,0x80151450,'memory'),
 ('side 1 secondary read',0x800645b8,0x800645bc,0x8013c10c,'memory'),
 ('side 1 secondary decrease',0x800645f8,0x800645fc,0x8013c10c,'memory'),
 ('side 0 secondary read',0x80064608,0x8006460c,0x8013c114,'memory'),
 ('side 0 secondary decrease',0x8006464c,0x80064650,0x8013c114,'memory'),
 ('normal accumulator read',0x80064654,0x8006465c,0x80157428,'derived'),
 ('normal accumulator write',0x80064654,0x80064668,0x80157428,'derived'),
 ('normal state increment',0x80064654,0x80064674,0x8015742e,'derived'),
 ('raw pointer slot',0x80095a48,0x80095a4c,0x8013bd34,'memory'),
]
ANCHORS = {
 'producer result+4':(0x80095758,0xa6720004),
 'producer result+2':(0x8009575c,0xa6720002),
 'descriptor currentHP initial copy':(0x80094e14,0xa642000e),
 'descriptor maxHP initial copy':(0x80094e20,0xa6420010),
 'raw index is byte':(0x80095a38,0x904201d0),
 'normal raw HP write':(0x80095a64,0xa4620016),
 'presentation accumulator decrement':(0x800d0c84,0xa4820770),
 'presentation positive HP branch':(0x800d0cdc,0x0803433a),
 'presentation positive HP store in jump delay':(0x800d0ce0,0xa4a2000e),
 'presentation zero HP store':(0x800d0ce4,0xa4a0000e),
 'normal enqueue accumulator write':(0x80064668,0xa4820770),
 'raw save loop size':(0x8006cb50,0x24c80d90),
}

# Only the already-selected ROBOT_WORK copy. Both loops reach the same tail.
SAVE_COPY_GATES = {
    0x8006caec:0x30c20003, 0x8006caf0:0x10400017,
    0x8006caf4:0x26871008, 0x8006caf8:0x24c80d90,
    0x8006cafc:0x88c20003, 0x8006cb00:0x98c20000,
    0x8006cb04:0x88c30007, 0x8006cb08:0x98c30004,
    0x8006cb0c:0x88c4000b, 0x8006cb10:0x98c40008,
    0x8006cb14:0x88c5000f, 0x8006cb18:0x98c5000c,
    0x8006cb1c:0xa8e20003, 0x8006cb20:0xb8e20000,
    0x8006cb24:0xa8e30007, 0x8006cb28:0xb8e30004,
    0x8006cb2c:0xa8e4000b, 0x8006cb30:0xb8e40008,
    0x8006cb34:0xa8e5000f, 0x8006cb38:0xb8e5000c,
    0x8006cb3c:0x24c60010, 0x8006cb40:0x14c8ffee,
    0x8006cb44:0x24e70010, 0x8006cb48:0x0801b2e0,
    0x8006cb4c:0x00000000, 0x8006cb50:0x24c80d90,
    0x8006cb54:0x8cc20000, 0x8006cb58:0x8cc30004,
    0x8006cb5c:0x8cc40008, 0x8006cb60:0x8cc5000c,
    0x8006cb64:0xace20000, 0x8006cb68:0xace30004,
    0x8006cb6c:0xace40008, 0x8006cb70:0xace5000c,
    0x8006cb74:0x24c60010, 0x8006cb78:0x14c8fff6,
    0x8006cb7c:0x24e70010,
}


def verify_save_copy_paths(b):
    def word(pc): return struct.unpack('<I', boundary.payload(b, pc, 4))[0]
    for pc, expected in SAVE_COPY_GATES.items():
        require(word(pc) == expected, f'Save-copy instruction gate failed at {pc:08x}')
    def branch_target(pc, op, rs, rt):
        w=word(pc)
        require((w>>26, (w>>21)&31, (w>>16)&31) == (op,rs,rt),
                f'Save-copy branch operands differ at {pc:08x}')
        offset=w&65535
        if offset&32768: offset-=65536
        return (pc+4+offset*4)&0xffffffff
    require(branch_target(0x8006caf0,4,2,0) == 0x8006cb50,
            'Aligned dispatch target differs')
    require(branch_target(0x8006cb40,5,6,8) == 0x8006cafc,
            'Unaligned loop target differs')
    jump=word(0x8006cb48)
    require(jump>>26 == 2 and (0x80000000 | ((jump&0x3ffffff)<<2)) == 0x8006cb80,
            'Unaligned loop does not jump to the common tail')
    require(branch_target(0x8006cb78,5,6,8) == 0x8006cb54,
            'Aligned loop target differs')
    require(0x8006cb78+8 == 0x8006cb80,
            'Aligned loop exit does not fall through to the common tail after its delay slot')
    loop_length=word(0x8006caf8)&65535
    require(loop_length == (word(0x8006cb50)&65535) == 0xd90,
            'The two copy loops have different lengths')
    require(loop_length%16 == 0, 'Copy loop length is not divisible by its 16-byte stride')
    return dict(source_pointer_slot='0x8013bd34', output_offset='0x1008',
                loop_length='0xd90', tail_length='0x8', total_length=hex(loop_length+8),
                loop_iterations=loop_length//16, loop_stride='0x10',
                alignment_dispatch=dict(pc='0x8006caf0',condition='(source & 3) == 0',
                                        aligned_target='0x8006cb50',unaligned_fallthrough='0x8006caf8'),
                unaligned_path=dict(loop='0x8006cafc..0x8006cb44',exit_jump='0x8006cb48',
                                    delay_slot='0x8006cb4c',next_pc='0x8006cb80'),
                aligned_path=dict(loop='0x8006cb54..0x8006cb7c',exit_branch='0x8006cb78',
                                  delay_slot='0x8006cb7c',next_pc='0x8006cb80'),
                common_tail='0x8006cb80..0x8006cb9c',both_paths_use_common_tail=True,
                path_instruction_gate_count=len(SAVE_COPY_GATES),
                limit='Static original control flow for this one copy only; not a runtime card/save test.')


def verify_local_gates(b):
    """Independent local instruction/structure gates, including under python -O."""
    def word(pc): return struct.unpack('<I', boundary.payload(b, pc, 4))[0]
    for name, (pc, expected) in ANCHORS.items():
        require(word(pc) == expected, f'Instruction gate failed: {name} at {pc:08x}')
    require(word(0x8013bd3c)-word(0x8013bd34) == 0xd98 == 116*0x1e,
            'Raw table extent gate failed')
    tails={0x8006cb80:0x88c20003,0x8006cb84:0x98c20000,0x8006cb88:0x88c30007,0x8006cb8c:0x98c30004,0x8006cb90:0xa8e20003,0x8006cb94:0xb8e20000,0x8006cb98:0xa8e30007,0x8006cb9c:0xb8e30004}
    for pc, expected in tails.items():
        require(word(pc) == expected, f'Tail-copy instruction gate failed at {pc:08x}')
    verify_save_copy_paths(b)


def inspect_bytes(b):
    original = hashlib.sha256(b).hexdigest()
    existing = audit_bytes(b)
    verify_local_gates(b)
    def word(pc): return struct.unpack('<I',boundary.payload(b,pc,4))[0]
    proofs=[]
    for name,start,end,expected,kind in WITNESSES:
        words=[word(pc) for pc in range(start,end+4,4)]
        actual=(lui_memory_address if kind=='memory' else prove_addiu_memory)(words)
        require(actual == expected, f'Semantic EA gate failed: {name}, got {actual:08x}')
        proofs.append(dict(name=name,start=hex(start),end_inclusive=hex(end),address=hex(actual),base_clobber_and_signed_offset_checked=True))
    negative=[]
    # A deceptive same low offset / wrong high half must not alias the real slot.
    w=[word(pc) for pc in (0x80095a48,0x80095a4c)]
    w[0]=(w[0]&0xffff0000)|0x8016
    require(lui_memory_address(w) == 0x8015bd34, 'Wrong-high-half negative control failed')
    negative.append('wrong LUI high half does not alias 8013BD34')
    # An inserted write to the ADDIU-derived base must be rejected.
    w=[word(pc) for pc in range(0x80064654,0x80064668+4,4)]
    w[2]=0x24840001 # ADDIU a0,a0,1
    try: prove_addiu_memory(w)
    except AddressProofError: negative.append('intermediate ADDIU base clobber rejected')
    else: raise ValueError('Base clobber negative control failed')
    # The true accumulator proof rejects a control transfer inserted mid-slice.
    w=[word(pc) for pc in range(0x80064654,0x80064668+4,4)]
    w[3]=0x10000000
    try: prove_addiu_memory(w)
    except AddressProofError: negative.append('intermediate control transfer rejected')
    else: raise ValueError('Control-transfer negative control failed')
    pointers={hex(a):hex(word(a)) for a in [0x8013bd34,0x8013bd3c,0x80052818,0x8005281c,0x80052820,0x80052824,0x8011d738,0x80122770,0x80122774]}
    spans=[dict(start=hex(a),end_exclusive=hex(z),sha256=hashlib.sha256(boundary.payload(b,a,z-a)).hexdigest()) for a,z in [(0x80064578,0x80064694),(0x80094e0c,0x80094e24),(0x80095a34,0x80095a68),(0x8006cae0,0x8006cba0)]]
    result=dict(schema_version=1,input_sha256=original,input_unchanged=True,existing_ea_audit_passed=existing['all_passed'],existing_ea_proof_count=len(existing['proofs']),new_ea_proofs=proofs,anchor_count=len(ANCHORS),negative_controls=negative,pointer_words=pointers,spans=spans,raw_table_capacity=dict(initial_base='0x8019ac28',next_state_base='0x8019b9c0',extent_hex='0xd98',row_stride_hex='0x1e',row_count=116,limit='Static contiguous capacity corroborated by save copy; live pointer and chosen index must be read at runtime. Byte index allows 256 numerical candidates, not proof of 256 valid rows.'),save_length_correction='The existing save-boundary report lists 0xD90 loop bytes. Original 8006CB80..9C copies an additional 8 bytes, making 0xD98 total.',normal_enqueue=dict(entry='0x80064578',result_selection='80151450 bit1: set -> 8013C108, clear -> 8013C110',state_current='0x8015742e',state_limit='0x80157431',operation='If current != 255 and N=(limit-current)&255 != 0, Q=floor(result+4 / N); result+4 -= Q; accumulator += Q; current++; set current=255 when it reaches limit.',result_writers=['0x800645fc','0x80064650'],accumulator_writer='0x80064668',accumulator_after='0x8006466c',classification='Strong static regular enqueue candidate; routine has no absorption-bit test. Only observed non-absorption flags establish a normal battle handoff.',limit='Reachability and exactly-once per battle are not yet established.'),full_game_execution=False)
    result['save_copy_paths'] = verify_save_copy_paths(b)
    result['save_length_correction'] = 'Both aligned (CB50) and unaligned (CAF8) D90-byte loops reach the common eight-byte tail at 8006CB80..9C; total copy length is D98. CAF8 is the unaligned path, not the aligned path.'
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe', type=Path, help='Private exact-build PS-X EXE; read only')
    parser.add_argument('--analysis-root', type=Path,
                        default=Path(__file__).resolve().parent.parent,
                        help='PS1 analysis directory containing result-boundary/; '
                             'default: parent of this script directory (published layout)')
    parser.add_argument('--output', type=Path, required=True,
                        help='Explicit JSON destination, atomically replaced; must not alias an input')
    args = parser.parse_args(argv)
    # Reject the primary aliases before loading dependencies or reading game bytes.
    protected = [args.exe, Path(__file__)]
    reject_input_alias(args.output, protected)
    protected.extend(load_dependencies(args.analysis_root))
    reject_input_alias(args.output, protected)
    original = args.exe.read_bytes()
    result = inspect_bytes(original)
    require(args.exe.read_bytes() == original, 'Input changed during audit')
    write_json_atomic(args.output, result, protected)
    print(json.dumps({'all_passed': True, 'input_unchanged': True,
                      'new_ea_proofs': len(result['new_ea_proofs']),
                      'negative_controls': len(result['negative_controls'])}))


if __name__ == '__main__':
    main()
