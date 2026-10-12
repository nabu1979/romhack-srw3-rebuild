# SPDX-License-Identifier: MIT
"""Read-only, bounded inspection. Emits original source hashes and minimal facts only.

No emulator execution, installation, ROM modifications, or copied game code/text.
Run with -B to prevent cache creation in input directories.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

EXPECTED_EXE = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'


def digest(b):
    return hashlib.sha256(b).hexdigest()


def logical_mask(native_mask):
    """Game packet concatenation reverses the native button-status byte order."""
    return ((native_mask & 255) << 8) | ((native_mask >> 8) & 255)


def prompt_class(pad, injected=0):
    """Only the early face/button-class branches of 8006A72C, not a CPU emulator."""
    mixed = pad | injected
    if mixed & 0x20:
        return 0x5002
    if mixed & 0x40:
        return 0x5004
    if pad & (0x94 | 1 | 0x90a):
        return 0x5006
    return None


def group20_class(pad):
    """The observed script's 52/00 group 0x20 (up/down), no other groups."""
    if pad & 0x1000:
        return 0x5003
    if pad & 0x4000:
        return 0x5005
    return 0x5007


def branch_target(read_u16, parameter_pointer, result):
    slot = parameter_pointer + (result & 0xfff)
    signed = read_u16(slot)
    if signed & 0x8000:
        signed -= 65536
    return slot + signed


def inspect(base):
    exe_path = base / 'private/inputs/ps1-extracted/boot.exe'
    exe = exe_path.read_bytes()
    if digest(exe) != EXPECTED_EXE:
        raise ValueError('Unexpected source executable')
    if exe[:8] != b'PS-X EXE':
        raise ValueError('Expected PS-X EXE')
    load_address, load_size = struct.unpack_from('<II', exe, 0x18)
    def data(a, n):
        offset = a - load_address + 0x800
        if not 0x800 <= offset <= 0x800 + load_size - n:
            raise ValueError('Outside executable payload')
        return exe[offset:offset+n]
    def word(a):
        return struct.unpack('<I', data(a, 4))[0]
    def half(a):
        return struct.unpack('<H', data(a, 2))[0]
    gates = []
    def instruction(a, op, rs=None, rt=None, immediate=None, function=None):
        w = word(a)
        checks = [(w >> 26) == op]
        if rs is not None:
            checks.append(((w >> 21) & 31) == rs)
        if rt is not None:
            checks.append(((w >> 16) & 31) == rt)
        if immediate is not None:
            checks.append((w & 65535) == immediate)
        if function is not None:
            checks.append((w & 63) == function)
        if not all(checks):
            raise ValueError(f'Instruction shape changed at {a:08x}')
        gates.append(f'{a:08x}')
    # Explicit fields, not a raw instruction dump. Registers use standard MIPS numbers.
    for a, op, rs, rt, im in [
        (0x80054a1c,36,12,2,2), (0x80054a2c,36,12,4,3),
        (0x80054af4,0,None,None,None),
        (0x80054b68,41,4,2,2), (0x80054b78,41,4,2,4),
        (0x8006a788,15,None,2,0x8015), (0x8006a78c,37,2,19,0x57f2),
        (0x8006a7ac,12,16,2,0x20), (0x8006a7bc,9,0,2,0x5002),
        (0x8006a7c0,12,16,2,0x40), (0x8006a7c8,9,0,2,0x5004),
        (0x8006a7cc,12,3,2,0x94), (0x8006a7d4,9,0,2,0x5006),
        (0x8006b6b0,37,2,4,0x57f4), (0x8006b6c0,36,2,5,2),
        (0x8006b6ec,12,5,2,0x20), (0x8006b6f4,12,4,2,0x1000),
        (0x8006b700,12,4,2,0x4000), (0x8006b7cc,9,2,2,3),
        (0x8006b7d4,13,2,2,0x5000), (0x80069c00,12,3,2,0xfff),
        (0x80069c10,36,4,3,1), (0x80069c14,36,4,2,0),
        (0x80069c30,36,4,2,0), (0x80069c34,9,4,4,1),
        (0x80069fe8,35,2,2,0xbfa0), (0x8006a018,43,1,2,0xbfa0),
        (0x8006a02c,9,2,2,0xffff), (0x8006a03c,13,0,2,0xd002),
    ]:
        instruction(a,op,rs,rt,im)
    instruction(0x80054a24,0,rs=0,rt=2,function=0)
    if (word(0x80054a24) >> 6) & 31 != 8:
        raise ValueError('Packet shift changed')
    instruction(0x80054a34,0,rs=2,rt=4,function=33)
    instruction(0x80069c28,0,rs=4,rt=2,function=33)
    pointers = {
        0x800104a4:0x80069bfc, 0x8011dd4c:0x8006a5cc,
        0x8011e028:0x8006a72c, 0x8011dd50:0x8006b608,
        0x8011e054:0x8006b64c, 0x80122770:0x8009426c,
        0x80122774:0x800957a8,
    }
    if any(word(a) != value for a,value in pointers.items()):
        raise ValueError('Dispatch pointer changed')
    # Small command identities and operands required to establish this one prompt.
    for a, expected in [(0x80011d55,0x51),(0x80011d56,1),(0x80011d57,0),
                        (0x80011da7,0x52),(0x80011da8,0),(0x80011da9,0),
                        (0x80011daa,0x20),(0x80011d52,0x0a),
                        (0x80011e4f,0x89),(0x80011e50,4),
                        (0x80011e61,0x05),
                        (0x80011eee,0x89),(0x80011eef,5)]:
        if data(a,1)[0] != expected:
            raise ValueError('Bounded script identity changed')
    if half(0x80011d53) != 1:
        raise ValueError('Prompt wait changed')
    if 0x80011e62 + half(0x80011e62) != 0x8001385e:
        raise ValueError('Presentation-containing script call changed')
    square = logical_mask(1 << 15)
    first = branch_target(half,0x80011d56,prompt_class(square))
    second = branch_target(half,first+1,group20_class(square))
    if (first,second) != (0x80011da7,0x80011d52):
        raise ValueError('Square local route changed')
    spans = [(0x8005499c,0x80054bf0),(0x80069aac,0x80069d60),
             (0x8006a72c,0x8006ae90),(0x8006b64c,0x8006b7d8),
             (0x8009426c,0x80094c70),(0x800957a8,0x80095c00),
             (0x80011d45,0x80011efa)]
    span_info = [{'start':f'{a:08x}','end_exclusive':f'{b:08x}',
                  'sha256':digest(data(a,b-a))} for a,b in spans]
    runs = []
    protected = {str(exe_path.relative_to(base)):digest(exe)}
    roots = sorted((base/'battle-handoff/private').glob('battle*'))
    for root in roots:
        number = int(root.name[6:8])
        if not 23 <= number <= 31:
            continue
        entry={'run':root.name}
        for name in ['initial.ram','final.ram','events.jsonl','run.json']:
            path=root/name
            protected[str(path.relative_to(base))]=digest(path.read_bytes())
        for stage in ['initial','final']:
            ram=(root/f'{stage}.ram').read_bytes()
            if len(ram)!=0x200000:
                raise ValueError('Expected full saved RAM')
            def r16(a):return struct.unpack_from('<H',ram,a&0x1fffff)[0]
            def r32(a):return struct.unpack_from('<I',ram,a&0x1fffff)[0]
            if any(ram[a&0x1fffff:(a&0x1fffff)+(b-a)]!=data(a,b-a) for a,b in spans):
                raise ValueError('Inspected original spans differ in saved RAM')
            identity=all(r16(0x80156010+2*i)==(0xffff^(1<<i)) for i in range(16))
            entry[stage]={'script_parameter_pointer':f'{r32(0x8013bf78):08x}',
                          'opcode':r32(0x8013bf7c),'menu_id':ram[0x13c12c],
                          'pad_remap_identity':identity,
                          'raw_hp':[r16(0x8019ad4c),r16(0x8019aed2)],
                          'result_damage':[r16(0x8013c112),r16(0x8013c10a)],
                          'all_inspected_spans_match_original':True}
        events=[json.loads(line) for line in (root/'events.jsonl').read_text().splitlines()]
        entry['controller']=[{k:e[k] for k in ('frame','button','down')} for e in events if e['kind']=='controller']
        entry['point_counts']=dict(Counter(e['label'] for e in events if e['kind']=='point'))
        entry['selected_points']=[{'frame':e['frame'],'seq':e['seq'],'label':e['label']} for e in events
                                  if e['kind']=='point' and e['label'] in ('calculation_store','normal_enqueue_entry','raw_hp_store')]
        runs.append(entry)
    if len(runs)!=9 or runs[0]['final']['script_parameter_pointer']!='80011d56':
        raise ValueError('Expected captured prompt and nine bounded runs')
    # Re-read source hashes so concurrent/source modifications cannot be silently accepted.
    if any(digest((base/path).read_bytes())!=value for path,value in protected.items()):
        raise ValueError('Inputs changed during inspection')
    return {'format_version':1,'scope':'saved enemy-attack counterattack prompt and one ordinary exchange',
            'source_exe_sha256':EXPECTED_EXE,'new_dynamic_runs':0,
            'input_integrity_count':len(protected),'inputs_unchanged':True,
            'instruction_shape_gate_count':len(gates),'pointer_gate_count':len(pointers),
            'gated_addresses':gates,'spans':span_info,'source_hashes':protected,
            'input_contract':{'native_square_bit':15,'native_square_mask':0x8000,
                              'game_square_mask':square,'game_circle_mask':logical_mask(1<<13),
                              'raw_packet_buffer':'80156440','pad_raw_edge_repeat':'801557e2',
                              'pad_raw_held':'801557e4','pad_mapped_edge_repeat':'801557f2',
                              'pad_mapped_held':'801557f4','prompt_uses_mapped':True},
            'square_static_route':[f'{a:08x}' for a in (0x80011d55,first,second,0x80011d55)],
            'square_dynamic_conflict_verdict':'not observed; only local static no-action loop established',
            'calculation_script':'80011e4f','commit_script':'80011eee',
            'presentation_containing_call_site':'80011e61','presentation_containing_call_target':'8001385e',
            'render_skip_boundary':'not validated; retain original calculation and original commit owners',
            'runs':runs}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    args=p.parse_args()
    print(json.dumps(inspect(args.base.resolve()),ensure_ascii=False,indent=2))
