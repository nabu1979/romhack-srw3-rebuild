"""Scalar identities and static checks only: no original instruction execution."""
import hashlib
import json
from pathlib import Path
import unittest

from replacements import REPLACEMENTS, REG, encode, summary
from source_input import original_span, MissingPrivateInput

MASK = 0xFFFFFFFF


def terrain_reference(kind, map_byte, weapon, helper_byte):
    """Independent branch-level scalar contract, not an instruction runner."""
    events = []
    if kind in (2, 3):
        grade = 0
    else:
        events.append(('map_read', 1))
        bits = 1 << (map_byte & 15)
        is_space = ((bits & 0x200) >> 9) | ((bits & 0x100) >> 8) | ((bits & 0x80) >> 7)
        if is_space:
            width, shift = 1, 6
        elif kind == 0:
            width, shift = 2, 4
        else:
            events += [('helper_call', 0x800697BC), ('helper_table_read', 1)]
            width, shift = (2, 2) if helper_byte & 0x40 else (1, 0)
        events.append(('weapon_read', width))
        loaded = weapon & (0xFF if width == 1 else 0xFFFF)
        grade = (loaded >> shift) & 3
    return ((0, 40, 70, 100)[grade], grade, 3 if grade == 3 else 1, tuple(events))


def terrain_replacement(kind, map_byte, weapon, helper_byte):
    events = []
    if kind >= 2:
        grade = 0
    else:
        events.append(('map_read', 1))
        member = (((map_byte & 15) - 7) & MASK) < 3
        if member:
            shift = 6
        elif kind == 0:
            shift = 4
        else:
            events += [('helper_call', 0x800697BC), ('helper_table_read', 1)]
            shift = (helper_byte & 0x40) >> 5
        width = 2 if (shift + 2) & 4 else 1
        events.append(('weapon_read', width))
        loaded = weapon & (0xFF if width == 1 else 0xFFFF)
        grade = (loaded >> shift) & 3
    factor = 0 if grade == 0 else ((grade << 4) - grade) * 2 + 10
    last_v0 = 1 if grade == 0 else ((int(grade < 3) << 1) ^ 3)
    return (factor, grade, last_v0, tuple(events))


def reads(node):
    op, *a = node
    if op in ('nop', 'label', 'lui', 'j', 'jal'):
        return set()
    if op in ('addu', 'subu', 'slt', 'sltu', 'srlv'):
        return {a[1], a[2]}
    if op in ('sll', 'srl', 'addiu', 'andi', 'ori', 'xori', 'sltiu'):
        return {a[1]}
    if op in ('lw', 'lbu', 'lhu'):
        return {a[2]}
    if op == 'sb':
        return {a[0], a[2]}
    if op in ('beq', 'bne'):
        return {a[0], a[1]}
    if op == 'jr':
        return {a[0]}
    raise ValueError(op)


class CompactionTests(unittest.TestCase):
    def test_explicit_private_source_identity(self):
        try:
            span, digest = original_span()
        except MissingPrivateInput as exc:
            self.skipTest(str(exc))
        self.assertEqual(len(span), 1652)

    def test_exact_sizes_and_nonoverlap(self):
        self.assertEqual([b.saving for b in REPLACEMENTS], [8, 8, 8, 16, 8, 184, 4, 4, 4])
        self.assertEqual(sum(b.saving for b in REPLACEMENTS), 244)
        for first, second in zip(REPLACEMENTS, REPLACEMENTS[1:]):
            self.assertLessEqual(first.end, second.start)
        self.assertTrue(all(b.start >= 0x8007B598 and b.end <= 0x8007BC0C for b in REPLACEMENTS))

    def test_static_load_and_control_delay_slots(self):
        controls = {'beq', 'bne', 'j', 'jal', 'jr'}
        for b in REPLACEMENTS:
            code = [n for n in b.nodes if n[0] != 'label']
            for i, node in enumerate(code):
                if node[0] in controls:
                    self.assertLess(i + 1, len(code), b.name)
                    self.assertNotIn(code[i + 1][0], controls, b.name)
                if node[0] in ('lw', 'lbu', 'lhu'):
                    if i + 1 == len(code):
                        self.assertEqual(b.name, 'tile_default_first')
                        next_node = ('lui', 'v0', 0x8014)
                    else:
                        next_node = code[i + 1]
                    self.assertNotIn(node[1], reads(next_node), (b.name, node, next_node))
        # Incoming delayed loads at the altered boundaries have independent first instructions.
        for name, pending in [('unit_selection_join', 'v0'), ('tile_default_first', 's1'), ('epilogue_return_delay', 's0')]:
            b = next(b for b in REPLACEMENTS if b.name == name)
            self.assertNotIn(pending, reads(b.nodes[0]))

    def test_no_hilo_or_extra_storage_operations(self):
        nodes = [n for b in REPLACEMENTS for n in b.nodes]
        self.assertFalse(any(n[0] in {'mult', 'multu', 'div', 'divu', 'mfhi', 'mflo', 'mthi', 'mtlo'} for n in nodes))
        stores = [n for n in nodes if n[0] in {'sb', 'sh', 'sw'}]
        self.assertEqual(stores, [('sb', 't0', 0x3D8, 'sp')])

    def test_assembler_relocation(self):
        external = {0x800B3E90: 0x800B3E90, 0x800697BC: 0x800697BC, 0x8007BB78: 0x8007BA70}
        for b in REPLACEMENTS:
            pc = 0x8007B598
            words, relocs = b.assemble(pc, external)
            self.assertEqual(len(words) * 4, b.size)
            self.assertTrue(all(0 <= w <= MASK for w in words))
            for relocation in relocs:
                w = words[(relocation['pc'] - pc) // 4]
                if relocation['op'] in ('beq', 'bne'):
                    immediate = w & 0xFFFF
                    if immediate & 0x8000:
                        immediate -= 0x10000
                    decoded = relocation['pc'] + 4 + 4 * immediate
                else:
                    decoded = ((relocation['pc'] + 4) & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
                self.assertEqual(decoded, relocation['resolved'])
        # Validate variable-shift operand placement without a CPU interpreter.
        w = encode('srlv', ['s0', 'v0', 's0'], 0x8007B598)
        self.assertEqual((w >> 21) & 31, REG['s0'])
        self.assertEqual((w >> 16) & 31, REG['v0'])
        self.assertEqual((w >> 11) & 31, REG['s0'])

    def test_membership_all_input_bytes(self):
        for map_byte in range(256):
            bits = 1 << (map_byte & 15)
            original = bool(bits & 0x380)
            replacement = (((map_byte & 15) - 7) & MASK) < 3
            self.assertEqual(original, replacement)

    def test_full_terrain_low_byte_domain(self):
        for kind in range(4):
            for map_byte in range(256):
                for weapon_low_byte in range(256):
                    for helper_byte in (0, 0x40):
                        self.assertEqual(terrain_reference(kind, map_byte, weapon_low_byte, helper_byte),
                                         terrain_replacement(kind, map_byte, weapon_low_byte, helper_byte))

    def test_weapon_upper_byte_and_original_load_widths(self):
        selectors = [(0, 0, 0), (0, 7, 0), (1, 0, 0), (1, 0, 0x40)]
        for weapon in range(65536):
            for kind, map_byte, helper_byte in selectors:
                self.assertEqual(terrain_reference(kind, map_byte, weapon, helper_byte),
                                 terrain_replacement(kind, map_byte, weapon, helper_byte))

    def test_helper_flag_full_byte_domain(self):
        for flag in range(256):
            for weapon in range(256):
                self.assertEqual(terrain_reference(1, 0, weapon, flag), terrain_replacement(1, 0, weapon, flag))

    def test_slot_and_pilot_scaling(self):
        for slot in range(256):
            self.assertEqual(((slot << 2) + slot) << 2, slot * 20)
        for unit_id in range(256):
            for base in (0, 1, 0x80123456, MASK):
                self.assertEqual((((unit_id << 4) - unit_id) * 2 + base) & MASK,
                                 (30 * unit_id + base) & MASK)

    def test_tail_flag_and_clamp_identities(self):
        for field in range(65536):
            self.assertEqual(bool((field >> 9) & 1), bool(field & 0x200))
        for value in (-2147483648, -1, 0, 9, 10, 64999, 65000, 65001, 2147483647):
            copied = 65000
            self.assertEqual(int(copied < value), int(65000 < value))


def write_report(result):
    try:
        span, digest = original_span()
        input_status = 'verified'
    except MissingPrivateInput:
        span, digest = None, None
        input_status = 'missing_explicit_private_input'
    report = {
        'scope': 'Self-authored scalar identities and static assembly inspection only',
        'original_instructions_executed': False,
        'game_or_native_cpu_executed': False,
        'exe_or_media_written': False,
        'source_exe_sha256': digest,
        'source_span_sha256': hashlib.sha256(span).hexdigest() if span is not None else None,
        'source_input_status': input_status,
        'tests_run': result.testsRun,
        'tests_skipped': len(result.skipped),
        'tests_passed': result.testsRun - len(result.skipped) - len(result.failures) - len(result.errors),
        'tests_successful': result.wasSuccessful(),
        'terrain_low_byte_cases': 4 * 256 * 256 * 2,
        'terrain_full_weapon_cases': 65536 * 4,
        'helper_byte_cases': 256 * 256,
        'prefix_original_bytes': 1020,
        'prefix_reclaimed_bytes': 232,
        'tail_original_bytes': 320,
        'tail_reclaimed_bytes': 12,
        'total_reclaimed_bytes': 244,
        'whole_original_bytes': 1652,
        'whole_retained_baseline_bytes': 1408,
        'requires_whole_function_cfg_entry_and_relocation_audit': True,
        'preserves_original_helper_return_pc_literals': False,
        'native_execution_equivalence_proven': False,
        'blocks': summary(),
    }
    Path(__file__).with_name('validation.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CompactionTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    write_report(result)
    raise SystemExit(0 if result.wasSuccessful() else 1)
