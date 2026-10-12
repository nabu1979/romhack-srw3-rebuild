# SPDX-License-Identifier: MIT
"""Read-only, exact-input inspection of a bounded PS1 weapon-upgrade menu path.

No emulation, patch generation, write to source, or whole executable/script dump.
Evidence is hashes, addresses, narrow instruction anchors and selected numbers.
The optional existing mips_scan helper is used only for anchor descriptions.
"""
import argparse
import hashlib
import importlib.util
import json
import struct
from pathlib import Path

SOURCE_SHA256 = 'c15799c0c9be04106b47bb2ab6a24065885ff92afa678414cd8a50eec8a8ddd7'
GP = 0x8013BCF0


def require(value, message):
    if not value:
        raise ValueError(message)


def validate_output_path(path, input_paths=()):
    """Reject existing destinations, including dangling symlinks, before any input read."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError('output already exists or is a symlink: '+str(path))
    resolved = path.resolve()
    for source in input_paths:
        if source is not None and resolved == Path(source).resolve():
            raise ValueError('output must not alias an input')
    return path


def write_evidence(path, result, input_paths=()):
    # Repeat the guard immediately before exclusive creation. A concurrent file or
    # symlink appearing after the guard makes open('x') fail, never truncate.
    payload = json.dumps(result, ensure_ascii=False, indent=2)+'\n'
    destination = validate_output_path(path, input_paths)
    with destination.open('x', encoding='utf-8') as stream:
        stream.write(payload)


def signed16(value):
    value &= 0xffff
    return value - 0x10000 if value & 0x8000 else value


def lui_addiu(high, low):
    return ((high << 16) + signed16(low)) & 0xffffffff


def stage(packed, slot):
    require(0 <= slot < 18, 'weapon slot outside bounded row field')
    return (packed >> (4 if slot % 2 == 0 else 0)) & 15


def replace_stage(row, slot, new_stage):
    """Synthetic preservation model, not a game patch or serializer."""
    require(len(row) == 30 and 0 <= slot < 18 and 0 <= new_stage < 16, 'invalid artificial row')
    out = bytearray(row)
    index, shift = 7 + slot // 2, 4 if slot % 2 == 0 else 0
    out[index] = (out[index] & ~(15 << shift)) | (new_stage << shift)
    return bytes(out)


def pay24(state, cost):
    """Original commit's 24-bit wrap; deliberately no affordability improvement."""
    require(len(state) >= 28, 'short artificial state')
    out = bytearray(state)
    money = int.from_bytes(out[22:25], 'little')
    out[22:25] = ((money - cost) & 0xffffff).to_bytes(3, 'little')
    return bytes(out)


class Image:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        require(hashlib.sha256(self.data).hexdigest() == SOURCE_SHA256, 'input hash mismatch')
        require(self.data[:8] == b'PS-X EXE', 'not PS-X EXE')
        self.base, self.length = struct.unpack_from('<II', self.data, 0x18)
        require(self.base == 0x80010000 and len(self.data) >= 0x800+self.length, 'unexpected payload')

    def read(self, address, length):
        offset = address-self.base+0x800
        require(length >= 0 and offset >= 0x800 and offset+length <= 0x800+self.length, 'outside payload')
        return self.data[offset:offset+length]

    def u8(self, address): return self.read(address, 1)[0]
    def u16(self, address): return int.from_bytes(self.read(address, 2), 'little')
    def u32(self, address): return int.from_bytes(self.read(address, 4), 'little')
    def file_offset(self, address): return address-self.base+0x800

    def check(self, address, word):
        require(self.u32(address) == word, 'instruction anchor mismatch at '+hex(address))

    def describe_range(self, start, stop):
        return dict(start=hex(start), stop_exclusive=hex(stop), file_offset=hex(self.file_offset(start)),
                    length=stop-start, sha256=hashlib.sha256(self.read(start, stop-start)).hexdigest())


# Small selected anchors, not reconstructed game code.
ANCHORS = {
    0x800A5D94: 0x2446290C, 0x800A5DDC: 0x00021080, 0x800A5DEC: 0x0040F809,
    0x800A62AC: 0x3C02800B, 0x800A62B0: 0x2442E944, 0x800A62B4: 0xAC620160,
    0x800A62B8: 0x3C02800B, 0x800A62BC: 0x2442ED20, 0x800A62C0: 0xAC620164,
    0x800A63B0: 0xA382024F, 0x800A63D8: 0xA3820250,
    0x800A99FC: 0xA3820251, 0x800A9A34: 0x2C42270F,
    0x800A9A40: 0x0C02E285, 0x800A9A48: 0x93830250, 0x800A9A7C: 0x0C02E222,
    0x800A9AB0: 0x8F850244, 0x800A9AC4: 0x0065182B,
    0x800A9AFC: 0x8F870244, 0x800A9B4C: 0x00671823,
    0x800A9B5C: 0xA5230016, 0x800A9B64: 0xAD280018,
    0x800A9B74: 0x0C02E285, 0x800A9BF8: 0xA0830007,
    0x800A9D74: 0xA0820007, 0x800A9E30: 0xA0830007,
    0x800AE9D4: 0x0C02E285, 0x800AEADC: 0xA0830007,
    0x800AEB14: 0x0C02D89F, 0x800AEB50: 0xA0750007,
    0x800AEB8C: 0x0C01C710, 0x800AEBC4: 0x0C01C710,
    0x800AEC54: 0x8C633D7C, 0x800AEC84: 0xAF860244,
    0x800AEDA8: 0x8C633D7C, 0x800AEDD0: 0xAF860244,
    0x800AEE24: 0x2402000B, 0x800AEE84: 0x0C02E222,
    0x800AEF58: 0xA0930007,
    0x800A7EC0: 0x0C02A0EF, 0x800A7EF0: 0x00621823,
    0x800A7F00: 0xA4C30016, 0x800A7F08: 0xACC50018,
    0x800A83F0: 0x8C633D74,
    0x800A9DB4: 0x24026001, 0x800A9E34: 0x24026001,
    0x8006A7C0: 0x32020040, 0x8006A7C8: 0x24025004,
    0x8006AEC0: 0x03E00008, 0x8006AEC4: 0x34425001,
    0x80069BFC: 0x8F840288, 0x80069C28: 0x00822021,
    0x8006B8F8: 0x2463C640, 0x8006B90C: 0x0040F809,
}


def branch_targets(image, opcode_address, returns, expected_opcode=0xA9):
    require(image.u8(opcode_address) == expected_opcode, 'expected branch command')
    result = []
    for value in returns:
        operand = opcode_address+1+(value & 0xfff)
        target = operand+signed16(image.u16(operand))
        result.append(dict(return_code=hex(value), relative_operand=hex(operand), target=hex(target)))
    return result


def inspect(image, helper=None):
    for pc, word in ANCHORS.items(): image.check(pc, word)
    require(image.u32(0x8011DC08+0xA9*4) == 0x800A5D84, 'A9 dispatcher')
    require(image.u32(0x8011DC08+0x53*4) == 0x8006B7D8, '53 dispatcher')
    handlers = []
    for index, name, target in [(0x1b,'weapon slot selection',0x800a99a0),(0x1c,'weapon eligibility',0x800a9a08),
                               (0x1d,'weapon affordability',0x800a9aa8),(0x1e,'weapon payment and stage commit',0x800a9adc),
                               (6,'machine payment and commit',0x800a7e60),(7,'machine stage input',0x800a868c),
                               (8,'machine affordability',0x800a8aa0)]:
        address = 0x8005290c+index*4
        require(image.u32(address) == target, 'A9 handler mismatch')
        handlers.append(dict(index=hex(index), purpose=name, pointer_slot=hex(address), target=hex(target)))
    pointers = {hex(a): hex(image.u32(a)) for a in [0x80033d70,0x80033d74,0x80033d78,0x80033d7c]}
    require(pointers['0x80033d7c'] == '0x80033e98', 'cost pointer mismatch')
    require(lui_addiu(0x800b,0xe944) == 0x800ae944, 'signed renderer address')
    require(lui_addiu(0x8016,0xc640) == 0x8015c640, 'signed callback base')
    # Selected real script operand/branch sites only; unknown commands are never skipped.
    commands = [(0x800141e4,0xa9,0x1b),(0x800141e6,0xa9,0x1c),
                (0x800142ae,0xa9,0x1d),(0x800142d3,0xa9,0x1e),(0x800142d5,0xa9,0x1c),
                (0x80014348,0xa9,0x1d),(0x80014354,0xa9,0x1e)]
    for pc, op, sub in commands:
        require(image.u8(pc) == op and image.u8(pc+1) == sub, 'script command mismatch')
    display_commands = []
    for pc, selector in [(0x80014266,0x58),(0x80014276,0x58),(0x80014300,0x59),(0x80014310,0x59)]:
        require([image.u8(pc+i) for i in range(3)] == [0x53,0,selector], 'renderer command mismatch')
        display_commands.append(dict(opcode_address=hex(pc), selector=hex(selector)))
    calls = []
    for pc, expected in [(0x80014200,0x80014266),(0x80014218,0x80014300)]:
        require(image.u8(pc) == 5, 'short relative call mismatch')
        target = pc+1+signed16(image.u16(pc+1))
        require(target == expected, 'short relative call target mismatch')
        calls.append(dict(opcode_address=hex(pc), target=hex(target)))
    require(image.u32(0x800104A4) == 0x80069BFC and image.u32(0x800104A8) == 0x80069C48, 'VM return handlers')
    require(image.u8(0x800142A8) == 0x51 and image.u8(0x800142A9) == 2, 'choice dispatch')
    require(image.u8(0x80014283) == 0x51 and image.u8(0x80014284) == 1, 'input dispatch')
    require(image.u8(0x800142FF) == 8, 'existing dialog return')
    for jump in [0x80014292,0x800142F0]:
        require(image.u8(jump) == 3 and jump+1+signed16(image.u16(jump+1)) == 0x800142F3, 'existing cleanup jump')
    exits = dict(commit_normal_return='0x6001', consumed_subcommand_bytes=1,
                 return5_handler='0x80069bfc', return6_handler='0x80069c48',
                 choices=branch_targets(image,0x800142A8,[0x5001,0x5003],0x51),
                 input_mask_0x40=branch_targets(image,0x80014283,[0x5004],0x51)[0],
                 cleanup_entry='0x800142f3', existing_return_opcode='0x800142ff',
                 cleanup_jumps=['0x80014292','0x800142f0'],
                 limitations=['Plain jr ra leaves v0 unspecified; not a safe replacement.',
                              'Returning 0x5003 at the commit command interprets non-branch script bytes as a relative target.',
                              'A no-op returning 0x6001 continues the success path; it is not cancellation.',
                              'Existing non-purchase cleanup is identified, but redirect safety requires VM call-stack and display-state execution tests.',
                              'Physical controller-button labels are not established.'])
    anchors = [dict(address=hex(pc), file_offset=hex(image.file_offset(pc)), word=hex(word),
                    **({'decoded':helper.decode(word,pc)} if helper else {})) for pc,word in sorted(ANCHORS.items())]
    cost_ptr = image.u32(0x80033d7c)
    return dict(
        scope='Static, bounded local menu/payment/render path; not full UI reachability, emulation, or a removal patch.',
        source=dict(sha256=SOURCE_SHA256,length=len(image.data),load_address=hex(image.base)),
        source_changed=False, gp=hex(GP), helper_reused=bool(helper),
        globals=dict(selected_weapon_slot=hex(GP+0x251),selected_robot_row=hex(GP+0x24d),weapon_cap=hex(GP+0x250),
                     machine_cap=hex(GP+0x24f),shared_cost_cache=hex(GP+0x244),state_pointer='0x8013bd3c',robot_pointer='0x8013bd34'),
        handlers=handlers, pointers=pointers,
        renderer_callbacks=[dict(selector='0x58',slot='0x8015c7a0',target='0x800ae944',registration='0x800a62b4'),
                            dict(selector='0x59',slot='0x8015c7a4',target='0x800aed20',registration='0x800a62c0')],
        cost_rule=dict(stride_bytes=22,entry_count_per_type=11,multiplier=10,type_source='weapon record +8 &15',
                       normal_index='current stage',special_index=10,
                       type1_selected_costs={str(s):image.u16(cost_ptr+22+2*s)*10 for s in [0,3,9,10]}),
        command_sites=[dict(address=hex(p),opcode=hex(o),subcommand=hex(s)) for p,o,s in commands],
        renderer_command_sites=display_commands,relative_calls=calls,
        non_purchase_exit=exits,
        branches={hex(p):branch_targets(image,p,returns) for p,returns in [
            (0x800141e6,[0x5001,0x5003,0x5005]),(0x800142ae,[0x5001,0x5003]),
            (0x800142d5,[0x5001,0x5003,0x5005]),(0x80014348,[0x5001,0x5003])]},
        ranges={name:image.describe_range(a,z) for name,a,z in [
            ('weapon_select',0x800a99a0,0x800a9a08),('weapon_eligibility',0x800a9a08,0x800a9aa8),
            ('weapon_affordability',0x800a9aa8,0x800a9adc),('weapon_commit',0x800a9adc,0x800a9e6c),
            ('normal_preview',0x800ae944,0x800aed20),('special_preview',0x800aed20,0x800af1f0),
            ('machine_commit',0x800a7e60,0x800a831c),('machine_cost',0x800a83bc,0x800a868c),
            ('local_script',0x800141e4,0x80014382)]},
        anchors=anchors,
        limitations=[
            'No original executable, save, ROM, RAM, or external state was changed.',
            'No full menu/root entry reachability, prompt text, button semantic, or runtime rendering claim.',
            'Script sites are locally checked operands and dispatch/branch targets; they are not a full unknown-opcode walk.',
            'Stage11 special route is identified in code, not proven available for any source-table weapon.',
            'Special preview has an early B8888==255 return before the restoration block; no blanket restore safety claim.',
            'Payment routine itself has no funds/cap recheck before its deduction; callers and cached cost matter.',
            'Shared cost cache, currency storage, robot builder and cap flag must not be globally disabled.',
            'Alternate list synchronization after commit is included in the weapon-specific routine but not semantically named.',
        ])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--exe',required=True);parser.add_argument('--helper');parser.add_argument('--out',required=True)
    args=parser.parse_args();helper=None
    validate_output_path(args.out, (args.exe,args.helper))
    if args.helper:
        spec=importlib.util.spec_from_file_location('reused_mips_scan',args.helper)
        helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    image=Image(args.exe);result=inspect(image,helper)
    require(hashlib.sha256(Path(args.exe).read_bytes()).hexdigest()==SOURCE_SHA256,'source changed during inspection')
    write_evidence(args.out,result,(args.exe,args.helper))
    print(json.dumps(dict(source_sha256=SOURCE_SHA256,source_unchanged=True,selected_anchor_count=len(ANCHORS),output=args.out)))

if __name__=='__main__': main()
