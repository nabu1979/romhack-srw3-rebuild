# SPDX-License-Identifier: MIT
"""Independent bounded arithmetic/API checks. Not CPU or gameplay execution.

No game bytes are embedded. Each expected value below is derived from the
reviewed integer operations, independently of producer result JSON files.
"""
from pathlib import Path
import importlib.util
import hashlib
import json
import copy
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


SFC = module('audit_sfc', ROOT/'sfc-final/final_damage.py')
PS1 = module('audit_ps1', ROOT/'ps1-final/model.py')
CANDIDATE = module('audit_candidate', ROOT/'ps1-final/sfc_candidate.py')
INSPECT = module('audit_inspect', ROOT/'sfc-final/inspect_final.py')
LIVE = module('audit_live', ROOT/'live-adapter/live_adapter.py')
sys.path.insert(0, str(ROOT/'ps1-final'))
RUNNER = module('audit_runner', ROOT/'ps1-final/run_fixture.py')
VERIFIER = module('audit_verifier', ROOT/'ps1-final/verify_fixture.py')


def sfc_instruction_arithmetic(core, hp, hit, defend, boosted):
    if not hit:
        return 0, 0
    damage = core >> int(defend)
    if boosted:
        carry = bool(damage & 0x8000)
        damage = (damage << 1) & 0xffff
        if carry or damage >= 9999:
            damage = 9999
    if damage == 0:
        damage = 1
    lethal = damage >= hp
    if lethal:
        damage = hp
    return damage, 0x8000 if lethal else 0


class BoundedModelAudit(unittest.TestCase):
    def test_sfc_all_u16_carry_and_half(self):
        for core in range(65536):
            for defend in (False, True):
                expected, kill = sfc_instruction_arithmetic(core, 65535, True, defend, True)
                got = SFC.ordinary_final(core_damage=core, current_hp=65535,
                    hit=True, defend=defend, critical=True, raw_u16_boundary=True)
                self.assertEqual((got['damage_result'], got['lethal_flag']),
                                 (expected, bool(kill)), (core, defend))

    def test_sfc_critical_low_byte_and_threshold_wrap(self):
        for delta in range(256):
            for halved in (False, True):
                threshold = (delta >> int(halved)) + 1
                for draw in (0, max(0, threshold-1), min(255, threshold), 255, 256, 511, 65535):
                    got = SFC.critical_outcome(attacker_reaction=delta, attacker_limit=255,
                        defender_reaction=0, defender_limit=255,
                        attacker_flag_0100=halved, rng_word=draw)
                    self.assertEqual(got['critical'], threshold == 256 or (draw & 255) < threshold)
                    self.assertEqual(got['rng_draws'], 0 if threshold == 256 else 1)
        heat = SFC.critical_outcome(attacker_reaction=0, attacker_limit=0,
            defender_reaction=255, defender_limit=255, heat=True)
        self.assertEqual((heat['critical'], heat['rng_draws']), (True, 0))

    def test_sfc_miss_skips_minimum_and_hp_lethality(self):
        for hp in (0, 1, 65535):
            got = SFC.ordinary_final(core_damage=650, current_hp=hp, hit=False, defend=True)
            self.assertEqual((got['damage_result'], got['lethal_flag'], got['result_flags']),
                             (0, False, 0x120))

    def test_sfc_hp_order_and_noncritical_uncapped(self):
        self.assertEqual(SFC.ordinary_final(core_damage=10000, current_hp=65535,
                                          hit=True)['damage_result'], 10000)
        for core in (0, 1, 3, 650, 651, 4999, 5000, 9999, 10000, 10200):
            for hp in (0, 1, 649, 650, 651, 65535):
                for defend in (False, True):
                    for critical in (False, True):
                        expected, kill = sfc_instruction_arithmetic(core, hp, True, defend, critical)
                        got = SFC.ordinary_final(core_damage=core, current_hp=hp,
                            hit=True, defend=defend, critical=critical)
                        self.assertEqual((got['damage_result'], got['lethal_flag']), (expected, bool(kill)))

    def test_ps1_tail_minimum_cap_and_prediction_half(self):
        for core in (0, 1, 9, 10, 11, 19, 20, 21, 64999, 65000, 65001, 130001, 531267):
            for half in (0, 1, 2, 128, 255):
                shifted = core >> bool(half)
                self.assertEqual(PS1.tail(core, prediction_half=half),
                                 10 if shifted < 10 else 65000 if shifted > 65000 else shifted)
        self.assertEqual(PS1.tail(651, weapon_bit9=1, defense_flags=0x20,
                                 current_hp=1499, maximum_hp=1500), 10)
        self.assertEqual(PS1.tail(0, weapon_type=2, defense_flags=0x80), 0)

    def test_ps1_signed_sum_outside_nonoverflowing_contract_rejected(self):
        with self.assertRaises(ValueError):
            PS1.tail(0x7fffffff, weapon_bit9=1, defense_flags=0x20,
                     current_hp=1, maximum_hp=2)

    def test_ps1_outer_order_and_width(self):
        for damage in (0, 1, 9, 10, 651, 65000):
            for spirit, factor in ((0, 1), (PS1.HOT_BLOOD, 2), (PS1.SOUL, 3),
                                   (PS1.HOT_BLOOD | PS1.SOUL, 3)):
                for critical in (0, 4):
                    for defend in (0, 0x20):
                        a = damage * factor
                        b = (a * 15) // 10 if critical else a
                        c = b >> bool(defend)
                        d = 10 if 1 <= c <= 9 else c
                        got = PS1.ordinary_postcore(damage, attacker_flags=spirit,
                            result_flags=2 | critical | defend, hp=65535)
                        self.assertEqual([got[k] for k in ('after_spirit','after_critical',
                            'after_defend','after_positive_minimum','stored_primary')],
                            [a, b, c, d, min(d, 65535)])
        got = PS1.ordinary_postcore(65000, attacker_flags=PS1.SOUL, result_flags=6,
            hp=100, weapon_bit9=1, defense_flags=0x20, allow_absorption=True)
        self.assertEqual((got['final_register'], got['stored_primary']), (292500, 30356))

    def test_ps1_gates_and_mercy_remain_ordered(self):
        for flags in (0x12, 0x82, 0x102):
            got = PS1.ordinary_postcore(651, result_flags=flags)
            self.assertEqual((got['stored_primary'], got['result_flags'] & 2), (0, 0))
        for hp in (0, 1, 9, 10, 11, 650, 651, 661, 662):
            got = PS1.ordinary_postcore(651, attacker_flags=PS1.MERCY,
                attacker_skill=101, defender_skill=100, hp=hp)
            expected = max(0, hp-10) if hp-651 < 10 else 651
            self.assertEqual(got['stored_primary'], expected)
        self.assertEqual(PS1.ordinary_postcore(0)['stored_primary'], 0)

    def test_native_candidate_abi_static(self):
        code = CANDIDATE.generate()
        words = struct.unpack('<'+'I'*(len(code)//4), code)
        writes = set()
        for i, word in enumerate(words):
            op, rs, rt, rd, fn = word >> 26, word >> 21 & 31, word >> 16 & 31, word >> 11 & 31, word & 63
            if op in (4, 5):
                offset = word & 65535
                if offset & 32768: offset -= 65536
                self.assertTrue(0 <= i + 1 + offset < len(words))
                self.assertEqual(words[i+1], 0, 'Branch delay slot must be explicit NOP')
            elif op == 0 and fn == 8:
                self.assertEqual(rs, 31)
                self.assertEqual(words[i+1], 0)
            elif op == 0 and fn in (0, 2, 33, 43):
                writes.add(rd)
            elif op in (12, 13):
                writes.add(rt)
            else:
                self.fail('Unexpected instruction class: memory, HI/LO or unknown operation')
        self.assertLessEqual(writes, {0, 2, 3, 8, 9})
        for case in CANDIDATE.make_cases():
            expected, kill = sfc_instruction_arithmetic(case['core'], case['hp'],
                bool(case['hit']), bool(case['defend']), bool(case['critical'] or case['heat']))
            self.assertEqual(case['expected'], {'damage':expected, 'kill_flag':kill})

    def test_invalid_public_model_types_fail_closed(self):
        for core in (-1, 10201, True, 1.0, None):
            with self.assertRaises(ValueError):
                SFC.ordinary_final(core_damage=core, current_hp=1500, hit=True)
        for value in (0, 1, None, 'yes'):
            with self.assertRaises(ValueError):
                SFC.ordinary_final(core_damage=650, current_hp=1500, hit=value)
        for value in (-1, 65001, True, 1.0, None):
            with self.assertRaises(ValueError): PS1.ordinary_postcore(value)
        with self.assertRaises(ValueError):
            PS1.ordinary_postcore(650, weapon_bit9=1, defense_flags=0x20)

    def test_sfc_existing_output_aliases_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix='alias-', dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            source = root/'source.txt'; source.write_text('immutable source marker')
            symlink = root/'symlink.txt'; symlink.symlink_to(source)
            hardlink = root/'hardlink.txt'; hardlink.hardlink_to(source)
            dangling = root/'dangling.txt'; dangling.symlink_to(root/'absent.txt')
            for output in (source, symlink, hardlink, dangling):
                with self.assertRaises(FileExistsError): INSPECT.write_new_json(output, {'x':1})
            self.assertEqual(source.read_text(), 'immutable source marker')

    def test_live_adapter_no_implicit_policy(self):
        evidence = json.loads((ROOT/'live-adapter/evidence.json').read_text())
        self.assertFalse(evidence['live_sfc_adapter_ready'])
        self.assertEqual(evidence['weapon_upgrade_policy']['decision'], 'exclude_on_both_sides')
        self.assertFalse(evidence['weapon_upgrade_policy']['source_save_fields_changed'])
        self.assertFalse(evidence['weapon_upgrade_policy']['menu_cost_display_implementation_performed'])
        self.assertEqual([x['model']['ordinary_return'] for x in evidence['native_static_reconstruction']],
                         [336, 326])
        self.assertEqual((evidence['ps1_live_actors'][0]['weapon']['stage'],
                          evidence['ps1_live_actors'][0]['weapon']['upgrade_gain'],
                          evidence['ps1_live_actors'][0]['weapon']['effective_power']), (3, 150, 500))
        self.assertEqual(evidence['source_sha256_before'], evidence['source_sha256_after'])
        stage3 = [a for a in evidence['sfc_partial_actors'] if a['weapon_stage_source'] == 3]
        self.assertEqual(len(stage3), 1)
        self.assertEqual(stage3[0]['weapon_power_for_sfc_core'], 350)
        pairs = evidence['sfc_partial_exchanges']
        self.assertEqual([p['sfc_expected_damage_core'] for p in pairs], [325, 357])
        self.assertEqual([p['sfc_expected_hit_core'] for p in pairs], [99, 86])
        self.assertIsNone(evidence['terrain_semantic_contract']['sfc_exact_tile_class'])
        for actor in evidence['sfc_partial_actors']:
            self.assertEqual(actor['weapon_power_for_sfc_core'], actor['stats']['weapon_base_power'])
            self.assertEqual(actor['weapon_upgrade_policy'], 'exclude_on_both_sides')
            self.assertEqual(actor['weapon_upgrade_contribution_to_sfc_power'], 0)
            self.assertIsNone(actor['terrain_translation']['sfc_exact_tile_class'])
            self.assertEqual(actor['terrain_translation']['sfc_tile_class_candidates'], [24, 36, 37, 38])
        self.assertEqual(LIVE.sfc_damage(pairs[0]['damage_core_inputs']), 325)
        self.assertEqual(LIVE.sfc_damage(pairs[1]['damage_core_inputs']), 357)
        for exchange in pairs:
            self.assertIsNone(exchange['final_damage'])
            self.assertIsNone(exchange['final_hit_miss'])
            self.assertFalse(exchange['readiness']['hit_miss_resolution'])
            self.assertFalse(exchange['readiness']['final_damage_and_flags'])
            self.assertFalse(exchange['readiness']['live_game_connection'])

    def test_live_output_existing_and_dangling_aliases_rejected(self):
        with tempfile.TemporaryDirectory(prefix='alias-live-', dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            source = root/'source.txt'; source.write_text('immutable source marker')
            symlink = root/'symlink.txt'; symlink.symlink_to(source)
            hardlink = root/'hardlink.txt'; hardlink.hardlink_to(source)
            dangling = root/'dangling.txt'; dangling.symlink_to(root/'absent.txt')
            for output in (source, symlink, hardlink, dangling):
                with self.assertRaises(FileExistsError): LIVE.write_new(output, {'x':1})
            self.assertEqual(source.read_text(), 'immutable source marker')

    def test_ps1_runner_dangling_output_rejected_before_launch(self):
        for name in ('observed.json', 'run.json', 'runtime.log'):
            with tempfile.TemporaryDirectory(prefix='alias-runner-', dir=Path(__file__).parent) as tmp:
                root = Path(tmp)
                source = root/'probe.exe'; source.write_text('self-authored non-executable marker')
                (root/'probe-manifest.json').write_text(json.dumps({
                    'fixture_sha256':hashlib.sha256(source.read_bytes()).hexdigest()}))
                (root/'probe-cases.lua').write_text('-- self-authored marker\n')
                (root/name).symlink_to(root/'missing-output-target')
                with self.assertRaises(ValueError): RUNNER.run(root, root/'no-emulator-present')
                self.assertFalse((root/'runtime').exists(), 'Must reject before runtime creation')
                self.assertFalse((root/'missing-output-target').exists())

    def test_public_numeric_evidence_rejects_corruption(self):
        original = json.loads((ROOT/'ps1-final/final-runtime-results.json').read_text())
        sfc_path = ROOT/'sfc-final/final-runtime-results.json'
        summary = VERIFIER.verify_public_report(original, sfc_path)
        self.assertEqual((summary['ps1_passed'], summary['sfc_candidate_passed']), (94, 183))
        mutations = []
        for field in ('native_hp_unchanged', 'native_result_guard_unchanged',
                      'runtime_code_identity_verified', 'sfc_candidate_registers_preserved'):
            data = copy.deepcopy(original); data['runtime_evidence'][field] = False; mutations.append(data)
        data = copy.deepcopy(original); data['source_sha256'] = '0'*64; mutations.append(data)
        data = copy.deepcopy(original); data['ps1_cases'][0]['observed']['stored_primary'] += 1; mutations.append(data)
        data = copy.deepcopy(original); data['sfc_cases'][0]['observed']['damage'] = True; mutations.append(data)
        data = copy.deepcopy(original); data['candidate']['sha256'] = '0'*64; mutations.append(data)
        data = copy.deepcopy(original); data['cross_cpu']['rows'][0]['damage'] += 1; mutations.append(data)
        for data in mutations:
            with self.assertRaises(ValueError): VERIFIER.verify_public_report(data, sfc_path)


if __name__ == '__main__':
    unittest.main()
