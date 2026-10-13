# SPDX-License-Identifier: MIT
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
import derive_inputs as d
from compare_gm import compare


class SelectedInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(os.environ['INPUTS_REPO'])
        cls.private = Path(os.environ['INPUTS_PRIVATE'])
        cls.paths, cls.data, cls.hashes = d.checked_sources(cls.repo, cls.private)
        cls.live = d.module('test_run46_live', cls.paths['live_adapter'])
        cls.rules = d.module('test_run46_rules', cls.paths['sfc_rules'])
        cls.ps1 = d.module('test_run46_ps1', cls.paths['ps1_final'])
        cls.final = d.module('test_run46_sfc', cls.paths['sfc_final'])
        cls.selection = d.module('test_run46_selection', cls.paths['selection'])

    def test_01_exact_run46_and_repeat(self):
        a = d.derive(self.repo, self.private)
        self.assertEqual(a, d.derive(self.repo, self.private))
        self.assertFalse(a['native_profile_accepted'])
        self.assertEqual([e['sfc_expected_damage_core'] for e in a['sfc_diagnostic_exchanges']], [252, 157])
        self.assertEqual([p['pilot_id'] for p in a['ps1_actors']], [85, 320])
        self.assertEqual(a['resource_state']['ps1_before_en'], [175, 95])
        self.assertEqual(len(a['sfc_target_category_gate']['selected_dratze_initial_rows']), 2)
        for ex in a['sfc_diagnostic_exchanges']:
            i, h = ex['damage_core_inputs'], ex['hit_inputs']
            independent = self.rules.combat_core(pilot_attack_scaled=10*i['attack_byte'],
                weapon_power=i['weapon_power'], weapon_terrain_percent=i['weapon_percent'],
                attack_terrain_percent=i['attack_percent'], attack_morale=i['attack_morale'],
                defense_value=i['defense_value'], defense_terrain_percent=i['defense_percent'],
                defense_morale=i['defense_morale'], tile_damage_percent=i['tile_percent'], **h)
            self.assertEqual(independent, dict(damage_core=ex['sfc_expected_damage_core'], hit_core=ex['sfc_expected_hit_core']))

    def test_02_old_enemy_person_rejected(self):
        raw = bytearray(self.data['ram'])
        ram = self.live.Memory(raw)
        p = ram.u32(0x8013BD38) + 12 * 21 - 0x80000000
        raw[p:p+2] = (322).to_bytes(2, 'little')
        ram = self.live.Memory(bytes(raw))
        exe = self.live.Exe(self.data['exe'], ram)
        with self.assertRaisesRegex(ValueError, 'identity'):
            d.numeric_actor(self.live, exe, ram, tuple(d.FIXED[1]))

    def test_03_current_en_cannot_be_initial200(self):
        p = d.derive(self.repo, self.private)
        self.assertEqual(p['ps1_actors'][0]['en_current'], 175)
        self.assertEqual(p['sfc_diagnostic_actors'][0]['stats']['en_max'], 200)
        self.assertIsNone(p['resource_state']['sfc_natural_same_progress_current_en'])
        self.assertIsNone(p['native_expected_damage'])

    def test_04_category_not_inferred_from_ps1(self):
        trace = [json.loads(x) for x in self.data['sfc_trace'].decode().splitlines()]
        changed = copy.deepcopy(trace)
        target = next(e for e in changed if e['kind'] == 'candidate_probe' and e['candidate']['unit_byte_index'] == 72)
        target['candidate']['word1306'] = 0x0540
        with self.assertRaisesRegex(ValueError, 'category context'):
            d.space_category_evidence(self.data['rom'], changed, self.selection)

    def test_05_neutral_equality_and_non_equivalence(self):
        for core, hp, flags in [(252, 800, 2), (157, 3000, 3)]:
            self.assertTrue(d.neutral_tail_diagnostic(self.ps1, self.final, core, hp, flags)['conditional_equal'])
        with self.assertRaises(ValueError):
            d.neutral_tail_diagnostic(self.ps1, self.final, 9, 800, 2)
        self.assertNotEqual(self.ps1.ordinary_postcore(252, result_flags=6, hp=800)['stored_primary'],
                            self.final.ordinary_final(core_damage=252, current_hp=800, hit=True, critical=True)['damage_result'])

    def test_06_source_mismatch_refused(self):
        changed = bytearray(self.data['exe']); changed[0x900] ^= 1
        with self.assertRaisesRegex(ValueError, 'hash'):
            self.live.Exe(bytes(changed))

    def test_07_output_refuses_overwrite_alias_and_outside(self):
        with tempfile.NamedTemporaryFile(dir=d.HERE) as existing:
            with self.assertRaises(ValueError):
                d.write_new(existing.name, {})
        with tempfile.TemporaryDirectory() as outside:
            with self.assertRaises(ValueError):
                d.write_new(Path(outside) / 'new.json', {})
        link = d.HERE / 'temporary-test-dangling-link'
        try:
            link.symlink_to(d.HERE / 'missing-output-target')
            with self.assertRaises(ValueError):
                d.write_new(link, {})
        finally:
            link.unlink(missing_ok=True)

    def test_08_single_gm_alternative_remains_unaccepted(self):
        c = compare(self.repo, self.private)
        self.assertEqual(c['conditional_neutral_damage'], [325, 357])
        self.assertFalse(c['native_profile_accepted'])
        self.assertEqual([w['target_mask_intersection'] for w in c['sfc_weapon_eligibility_subset']], [0x38, 0x38])
        self.assertEqual(c['sfc_weapon_eligibility_subset'][1]['ammo_group'], 1)
        self.assertTrue(c['sfc_weapon_eligibility_subset'][1]['incoming_known_en20_attribute'])

    def test_09_inputs_still_identical(self):
        for key, path in self.paths.items():
            self.assertEqual(d.sha(path.read_bytes()), self.hashes[key], key)


if __name__ == '__main__':
    unittest.main()
