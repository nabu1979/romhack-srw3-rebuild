"""Self-authored, relocatable replacements. Never reads or patches an EXE.

Nodes are instruction tuples or ("label", name). Integer control targets denote
original PCs and must be relocated by the caller. String targets are block-local.
The original listing is deliberately not embedded here.
"""
from dataclasses import dataclass

REG = {name: i for i, name in enumerate((
    'zero','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3',
    't4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7',
    't8','t9','k0','k1','gp','sp','fp','ra'))}


@dataclass(frozen=True)
class Replacement:
    name: str
    start: int
    end: int
    nodes: tuple
    condition: str

    @property
    def size(self):
        return sum(n[0] != 'label' for n in self.nodes) * 4

    @property
    def saving(self):
        return self.end - self.start - self.size

    def assemble(self, pc, original_targets=None):
        """Return self-authored words and relocation records at the supplied PC.

        Missing original targets are rejected, rather than guessed. Fallthrough
        after a block must be the globally relocated original end address.
        """
        original_targets = {} if original_targets is None else original_targets
        labels = {}
        at = pc
        for node in self.nodes:
            if node[0] == 'label':
                if node[1] in labels:
                    raise ValueError('duplicate local label')
                labels[node[1]] = at
            else:
                at += 4
        words, relocations = [], []
        at = pc
        for node in self.nodes:
            if node[0] == 'label':
                continue
            op, *a = node
            if op in ('beq', 'bne', 'j', 'jal'):
                target = a[-1]
                resolved = labels[target] if isinstance(target, str) else original_targets[target]
                relocations.append({'pc': at, 'op': op, 'target': target, 'resolved': resolved})
                a[-1] = resolved
            words.append(encode(op, a, at))
            at += 4
        return words, relocations


def encode(op, a, pc):
    r = REG.__getitem__
    if op == 'nop':
        return 0
    if op in ('addu', 'subu', 'sltu', 'slt', 'srlv'):
        rd, rs, rt = a
        if op == 'srlv':  # Conventional syntax is destination, value, shift.
            rs, rt = rt, rs
        return (r(rs) << 21) | (r(rt) << 16) | (r(rd) << 11) | {
            'addu': 0x21, 'subu': 0x23, 'sltu': 0x2B, 'slt': 0x2A, 'srlv': 0x06}[op]
    if op in ('sll', 'srl'):
        rd, rt, shamt = a
        if not 0 <= shamt < 32:
            raise ValueError('shift range')
        return (r(rt) << 16) | (r(rd) << 11) | (shamt << 6) | (0 if op == 'sll' else 2)
    if op == 'jr':
        return (r(a[0]) << 21) | 8
    if op == 'lui':
        rt, imm = a
        return (0x0F << 26) | (r(rt) << 16) | (imm & 0xFFFF)
    if op in ('addiu', 'andi', 'ori', 'xori', 'sltiu'):
        rt, rs, imm = a
        return ({'addiu': 9, 'andi': 12, 'ori': 13, 'xori': 14, 'sltiu': 11}[op] << 26
                | r(rs) << 21 | r(rt) << 16 | (imm & 0xFFFF))
    if op in ('lw', 'lbu', 'lhu', 'sb'):
        rt, off, base = a
        return ({'lw': 35, 'lbu': 36, 'lhu': 37, 'sb': 40}[op] << 26
                | r(base) << 21 | r(rt) << 16 | (off & 0xFFFF))
    if op in ('beq', 'bne'):
        rs, rt, target = a
        offset = (target - (pc + 4)) // 4
        if (target - (pc + 4)) % 4 or not -32768 <= offset <= 32767:
            raise ValueError('branch target out of range')
        return ((4 if op == 'beq' else 5) << 26 | r(rs) << 21 | r(rt) << 16 | (offset & 0xFFFF))
    if op in ('j', 'jal'):
        target, = a
        if target & 3 or (target & 0xF0000000) != ((pc + 4) & 0xF0000000):
            raise ValueError('jump target out of range')
        return ((2 if op == 'j' else 3) << 26) | ((target >> 2) & 0x3FFFFFF)
    raise ValueError('unsupported instruction: ' + op)


def block(name, start, end, nodes, condition):
    return Replacement(name, start, end, tuple(nodes), condition)


REPLACEMENTS = (
    block('linked_selection', 0x8007B5DC, 0x8007B608, [
        ('addu','s5','a0','zero'),
        ('beq','a1','zero','join'),
        ('sb','t0',0x3D8,'sp'),
        ('lui','v1',0x8014),
        ('lw','v1',-17112,'v1'),
        ('sll','v0','s2',4),
        ('addu','v0','v0','v1'),
        ('lbu','s5',8,'v0'),
        ('label','join'),
        ('andi','a2','fp',255),
    ], 'Same all registers and store/load sequence at end; branch fallthrough only.'),
    block('attacker_pilot_load_schedule', 0x8007B644, 0x8007B680, [
        ('lui','v0',0x8014),
        ('lw','v0',-17112,'v0'),
        ('lui','v1',0x8014),
        ('addu','v0','s1','v0'),
        ('lbu','v0',2,'v0'),
        ('lw','v1',-17100,'v1'),
        ('sll','a1','v0',4),
        ('subu','a1','a1','v0'),
        ('sll','a1','a1',1),
        ('addu','v0','a1','v1'),
        ('lbu','a1',16,'v0'),
        ('jal',0x800B3E90),
        ('addiu','a0','sp',0x370),
    ], 'Identical registers at helper entry except relocated ra; same ordered reads.'),
    block('defender_pilot_load_schedule', 0x8007B680, 0x8007B6BC, [
        ('lui','v0',0x8014),
        ('lw','v0',-17112,'v0'),
        ('lui','v1',0x8014),
        ('addu','s0','s0','v0'),
        ('lbu','v0',2,'s0'),
        ('lw','v1',-17100,'v1'),
        ('sll','a1','v0',4),
        ('subu','a1','a1','v0'),
        ('sll','a1','a1',1),
        ('addu','v0','a1','v1'),
        ('lbu','a1',16,'v0'),
        ('jal',0x800B3E90),
        ('addiu','a0','sp',0x3A0),
    ], 'Identical registers at helper entry except relocated ra; same ordered reads.'),
    block('unit_selection_join', 0x8007B6D4, 0x8007B708, [
        ('addiu','v1','zero',1),
        ('andi','v0','v0',3),
        ('beq','v0','v1','load_base'),
        ('sll','v1','s2',4),
        ('addu','v1','s1','zero'),
        ('label','load_base'),
        ('lui','v0',0x8014),
        ('lw','v0',-17112,'v0'),
        ('lui','a0',0x8015),
        ('addu','v1','v1','v0'),
    ], 'v0 difference is killed by original lw at 8007B708 before any use; other registers equal.'),
    block('tile_default_first', 0x8007B76C, 0x8007B794, [
        ('addiu','s7','zero',100),
        ('beq','v1','zero','join'),
        ('sll','v0','s1',1),
        ('lui','v1',0x8005),
        ('lw','v1',0x0E08,'v1'),
        ('nop',),
        ('addu','v0','v0','v1'),
        ('lbu','s7',0,'v0'),
        ('label','join'),
    ], 'Original following lui v0 at 8007B794 separates final lbu from any s7 consumer.'),
    block('terrain_adaptation_shared', 0x8007B7AC, 0x8007B938, [
        ('srl','v0','v0',27),
        ('andi','a0','v0',3),
        ('sltiu','v1','a0',2),
        ('beq','v1','zero','grade_ready'),
        ('addu','s0','zero','zero'),
        ('lui','v0',0x8015),
        ('lbu','v0',0x0391,'v0'),
        ('andi','v1','s4',255),
        ('andi','v0','v0',15),
        ('addiu','v0','v0',-7),
        ('sltiu','v0','v0',3),
        ('bne','v0','zero','grade_six'),
        ('nop',),
        ('beq','a0','zero','grade_four'),
        ('lui','a0',0x8005),
        ('lw','a0',0x0E00,'a0'),
        ('jal',0x800697BC),
        ('addiu','a1','zero',3),
        ('addu','v0','s1','v0'),
        ('lbu','v0',0,'v0'),
        ('nop',),
        ('andi','v0','v0',0x40),
        ('j','extract'),
        ('srl','s0','v0',5),
        ('label','grade_six'),
        ('j','extract'),
        ('addiu','s0','zero',6),
        ('label','grade_four'),
        ('addiu','s0','zero',4),
        ('label','extract'),
        ('andi','v1','s4',255),
        ('sll','v0','v1',2),
        ('addu','v0','v0','v1'),
        ('sll','v0','v0',2),
        ('addiu','v1','s0',2),
        ('andi','v1','v1',4),
        ('beq','v1','zero','load_byte'),
        ('addu','v0','sp','v0'),
        ('lhu','v0',0x48,'v0'),
        ('j','apply_shift'),
        ('nop',),
        ('label','load_byte'),
        ('lbu','v0',0x48,'v0'),
        ('nop',),
        ('label','apply_shift'),
        ('srlv','s0','v0','s0'),
        ('andi','s0','s0',3),
        ('label','grade_ready'),
        ('addu','v1','s0','zero'),
        ('beq','s0','zero','done'),
        ('addiu','v0','zero',1),
        ('sll','s0','v1',4),
        ('subu','s0','s0','v1'),
        ('sll','s0','s0',1),
        ('addiu','s0','s0',10),
        ('sltiu','v0','v1',3),
        ('sll','v0','v0',1),
        ('xori','v0','v0',3),
        ('label','done'),
        ('addiu','a0','sp',16),
    ], 'Same helper predicate/order and entire live register state; byte/halfword read widths retained.'),
    block('tail_flag_bit_test', 0x8007BB2C, 0x8007BB44, [
        ('lhu','v0',50,'s3'),
        ('nop',),
        ('andi','v0','v0',0x200),
        ('beq','v0','zero',0x8007BB78),
        ('andi','v1','s4',255),
    ], 'Only nonzero v0 differs (512 versus 1), killed by original lw at 8007BB44 before use.'),
    block('tail_clamp_copy', 0x8007BBC0, 0x8007BBCC, [
        ('ori','v0','zero',65000),
        ('slt','v1','v0','s1'),
    ], 'Identical v0/v1 and other register state at end.'),
    block('epilogue_return_delay', 0x8007BC00, 0x8007BC0C, [
        ('jr','ra'),
        ('addiu','sp','sp',0x408),
    ], 'Same return state; preceding lw s0 uses jr as its load-delay separator.'),
)


def summary():
    return [{'name': b.name, 'start': f'{b.start:08X}', 'end': f'{b.end:08X}',
             'original_size': b.end - b.start, 'replacement_size': b.size,
             'saving': b.saving, 'condition': b.condition} for b in REPLACEMENTS]


if __name__ == '__main__':
    import json
    print(json.dumps({'blocks': summary(), 'total_saving': sum(b.saving for b in REPLACEMENTS)}, indent=2))
