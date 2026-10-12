# SPDX-License-Identifier: MIT
"""Host-only candidate relocation using unchanged reviewed core sources.

No media, emulator, native game execution, or source writes. The test subclass
changes only layout-dependent expected values. The original 12 behavior methods
run at the same four placements, with the shifted candidate replacing the old
candidate. Seven relocation/handoff methods run, including the SHA-gated BOOT
read-only check. No method is omitted or skipped.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CORE = ROOT / 'battle-skip/native-build/core'
sys.path.insert(0, str(CORE))
import build_core as build
import relocatable_square as native
import test_core_behavior as behavior
import verify_relocation as existing
from core_model import Machine

OWNER = 0x801F6180
SIZE = 4096
STATE = OWNER + SIZE - 64
CODE_END = OWNER + 3908


def sha(data):
    return hashlib.sha256(data).hexdigest()


def need(condition, message):
    if not condition:
        raise ValueError(message)


class ShiftedRelocationTests(existing.RelocationTests):
    def test_stack_exception_cannot_alias_core_owner(self):
        for sp in (OWNER + 8, OWNER + SIZE - 8, OWNER + SIZE + 120, 0x801FFF04):
            with self.assertRaises(ValueError):
                build.validate_entry_stack(entry_sp=sp, frame_bytes=128,
                    owner_base=OWNER, owner_size=SIZE)
        row = build.validate_entry_stack(entry_sp=0x801FFF00, frame_bytes=128,
            owner_base=OWNER, owner_size=SIZE)
        self.assertEqual(row['begin'], 0x801FFE80)

    def test_candidate_owner_layout_and_init_payload(self):
        x = build.candidate(); m = x['manifest']; g = x['generated']
        self.assertEqual(len(x['payload']), SIZE)
        self.assertEqual(m['code']['begin'], OWNER)
        self.assertEqual(m['code']['end_exclusive'], CODE_END)
        self.assertEqual(m['state']['begin'], STATE)
        self.assertEqual(m['state']['end_exclusive'], OWNER + SIZE)
        self.assertEqual(m['padding_total_bytes'], 124)
        self.assertFalse(m['owner']['placement_safety_validated'])
        cpu = Machine(g, 'init_entry', seed=7)
        cpu.put_bytes(OWNER, x['payload'])
        before = cpu.snapshot(); cpu.run([before['r'][31]])
        self.assertEqual(cpu.snapshot(), before)
        self.assertEqual(cpu.min_sp, before['r'][29] - 64)
        self.assertEqual(cpu.get_bytes(OWNER, SIZE), x['initialized_payload'])
        existing.check_store_writes(cpu, m, before['r'][29], 64)
        self.assertEqual(sha(cpu.get_bytes(STATE, 64)), m['state']['after_init_sha256'])

    def test_bad_relocations_and_owner_bounds_rejected(self):
        for code, state in ((OWNER + 1, STATE), (OWNER, STATE + 1),
                (0xA01F6180, 0xA01F7140), (0x8FFFFFFC, 0x81010000),
                (OWNER, OWNER + 4)):
            with self.assertRaises(ValueError):
                native.generate(True, True, code_base=code, state_base=state)
        for changed in ({'state_base': OWNER + SIZE}, {'code_base': OWNER - 4},
                {'owner_size': 8192}, {'owner_base': 0x80200000}):
            values = dict(code_base=OWNER, state_base=STATE, owner_base=OWNER, owner_size=SIZE)
            values.update(changed)
            with self.assertRaises(ValueError):
                build.build_core(**values)

    def test_candidate_per_pc_store_contract_with_original_calls_separate(self):
        behavior.configure(True, True, code_base=OWNER, state_base=STATE)
        manifest = build.candidate()['manifest']
        for kind in ('input', 'adapter', 'reset'):
            cpu = behavior.adapter() if kind == 'adapter' else behavior.base(kind, native.PROMPT)
            if kind == 'input':
                cpu.put(STATE + 8, 1); behavior.buttons(cpu)
            start_sp = cpu.r[native.R['sp']]; cpu.run_kind(kind)
            existing.check_store_writes(cpu, manifest, start_sp, 128 if kind == 'adapter' else 64)
            for _, address, width, _ in cpu.writes:
                self.assertFalse(OWNER <= address < STATE)
            if kind == 'adapter':
                self.assertEqual(len(cpu.original_calls), 54)


def verify(write=False):
    protected = json.loads((HERE / 'protected-inputs-before.json').read_text())
    actual = lambda: {name: sha((ROOT / name).read_bytes()) for name in protected}
    need(actual() == protected, 'Every frozen input matches before tests')
    old = build.candidate()
    need(old['payload'] == (CORE / 'candidate-core.bin').read_bytes(), 'Old core regenerates exactly')
    old_methods = existing.unittest.defaultTestLoader.getTestCaseNames(existing.RelocationTests)
    new_methods = existing.unittest.defaultTestLoader.getTestCaseNames(ShiftedRelocationTests)
    need(old_methods == new_methods and len(new_methods) == 7, 'All seven handoff tests retained')
    # Process-local defaults only; no existing file is changed.
    build.OWNER_BASE, build.STATE_BASE = OWNER, STATE
    existing.RelocationTests = ShiftedRelocationTests
    result = existing.verify()
    need(result['test_methods_total'] == 55 and result['passed'], 'Full shifted 55-method suite')
    candidate = build.candidate(); m = candidate['manifest']
    changes = existing.compare_relocation(old['generated'], candidate['generated'])
    need(0x801F6004 <= OWNER and OWNER + SIZE <= 0x801F8004, 'Unchanged 8192B heap reservation contains owner')
    lz_begin, lz_end = 0x801CB000, 0x801F6180
    old_overlap = max(0, min(lz_end, 0x801F7004) - max(lz_begin, 0x801F6004))
    new_overlap = max(0, min(lz_end, OWNER + SIZE) - max(lz_begin, OWNER))
    need(old_overlap == 380 and new_overlap == 0, 'Only the documented LZ interval collision is removed')
    need(m['entries']['init_entry'] == OWNER, 'Loader init entry equals transfer start')
    # The two candidate images are 4096 bytes; no wrapper or media is generated.
    manifest_bytes = (json.dumps(m, indent=2) + '\n').encode()
    if write:
        files = {'candidate-core.bin': candidate['payload'],
                 'candidate-initialized.bin': candidate['initialized_payload'],
                 'candidate-manifest.json': manifest_bytes,
                 'candidate-core.asm': ''.join('%08X  %08X  %s\n' % (r['pc'], r['word'], r.get('asm', ''))
                     for r in candidate['generated']['rows']).encode()}
        for name, data in files.items():
            with (HERE / name).open('xb') as output:
                output.write(data)
            need((HERE / name).read_bytes() == data, 'Complete artifact readback: ' + name)
    for name, data in [('candidate-core.bin', candidate['payload']),
                       ('candidate-initialized.bin', candidate['initialized_payload']),
                       ('candidate-manifest.json', manifest_bytes)]:
        need((HERE / name).read_bytes() == data, 'Reproduction of saved candidate: ' + name)
    need(actual() == protected, 'Every frozen input remains unchanged after all tests')
    result.update(schema='srw3-square-shifted-layout-validation-v1',
        adaptation_source_sha256=sha(Path(__file__).read_bytes()),
        seven_test_method_names=new_methods,
        overridden_layout_expectation_methods=[name for name in new_methods if name in ShiftedRelocationTests.__dict__],
        original_core_payload_sha256=sha(old['payload']),
        candidate_manifest_sha256=sha(manifest_bytes),
        candidate_initialized_owner_sha256=sha(candidate['initialized_payload']),
        owner_begin=OWNER, owner_end_exclusive=OWNER+SIZE,
        code_end_exclusive=CODE_END, state_begin=STATE,
        relocation_delta=OWNER-0x801F6004, relocation_changes_vs_original=changes,
        reservation={'begin':0x801F6004,'end_exclusive':0x801F8004,'bytes':8192,
            'owner_contained':True,'heap_reserve_word_unchanged':0xA000},
        diagnosed_lz_interval={'begin':lz_begin,'end_exclusive':lz_end,
            'original_owner_overlap_bytes':old_overlap,'candidate_owner_overlap_bytes':new_overlap,
            'source':'runtime-prep/private/reach-04-diagnostic and parent interval diagnosis'},
        observed_neighbor_distances={'map_sp':0x801F72F8,'sp_minus_owner_end':0x801F72F8-(OWNER+SIZE),
            'memset_begin':0x801F7308,'memset_begin_minus_owner_end':0x801F7308-(OWNER+SIZE),
            'safety_margin_proven':False},
        protected_input_hashes=protected, protected_inputs_unchanged=True,
        new_game_runs=0, media_outputs=0, wrapper_outputs=0, external_writes=0,
        placement_safety_validated=False,
        remaining_limits=['Unknown CPU/DMA writers are not excluded.',
            'Actual stack high-water and original nested-callee stack remain unproven.',
            'No new native/runtime result is produced.',
            'Only the documented 380-byte LZ collision is avoided by interval proof.'])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Exclusively create self-authored candidate files in this private directory')
    args = parser.parse_args()
    print(json.dumps(verify(args.write), indent=2))
