"""Conditional HOST owner checks, not observed script sequences or game inputs."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import unittest

import flag_semantics as flag


def saved_chain():
    root = Path(os.environ.get('SFC_REPO', Path(__file__).resolve().parents[4]))
    path = root / 'analysis/sfc-ps1-rules/integration/sfc-resource-chain/resource_chain.py'
    if sha256(path.read_bytes()).hexdigest() != '1fa92959e382e8d27b07853acfe7d96822bca7f6f94a3c232ec8e0da0b26d908':
        raise ValueError('Saved resource model differs')
    spec = importlib.util.spec_from_file_location('saved_sfc_resource_chain', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ConnectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chain = saved_chain()

    def test_saved_source_pins(self):
        root = Path(os.environ.get('SFC_REPO', Path(__file__).resolve().parents[4]))
        rows = json.loads(Path(__file__).with_name('source-pins.json').read_text())['sources']
        self.assertGreaterEqual(len(rows), 9)
        for row in rows:
            self.assertEqual(sha256((root / row['path']).read_bytes()).hexdigest(), row['sha256'])

    def test_own_weapon_property_charges_its_target_not_shooter(self):
        # Artificial successful incoming hit; counter base0 is a model input,
        # not an identified natural counterpart or a second weapon record.
        produced = flag.flag_produced(hit=True, weapon_flags=0x20,
            defender_ability_byte=0x80, defender_en=30)
        costs = self.chain.flag_cost_pair(5, 0, 0x20 if produced else 0, 0)
        self.assertEqual(costs, dict(primary_cost=5, counter_cost=20, returned_early=False))

    def test_shooter_cost25_requires_reverse_incoming_hit_flag(self):
        # Assume completed preparation then surcharge; actual VM order unknown.
        reverse = flag.flag_produced(hit=True, weapon_flags=0x20,
            defender_ability_byte=0x80, defender_en=30)
        costs = self.chain.flag_cost_pair(5, 0, 0, 0x20 if reverse else 0)
        self.assertEqual(costs, dict(primary_cost=25, counter_cost=0, returned_early=False))
        absent = self.chain.flag_cost_pair(5, 0, 0, 0)
        self.assertEqual(absent['primary_cost'], 5)

    def test_early_gate_keeps_the_counter_surcharge(self):
        # Synthetic combined flags only; reachability is not claimed.
        costs = self.chain.flag_cost_pair(5, 5, 0x21, 0x20)
        self.assertEqual(costs, dict(primary_cost=5, counter_cost=25, returned_early=True))

    def test_separate_local_gates_do_not_prove_affordable_natural_total(self):
        for current in range(20, 25):
            self.assertGreaterEqual(current, 5)
            self.assertTrue(flag.flag_produced(hit=True, weapon_flags=0x20,
                defender_ability_byte=0x80, defender_en=current))
            # Isolated debit after hypothetical combined25; no natural claim.
            self.assertEqual(self.chain.consume_en(0xA500 | current, 25), 0xA500)


if __name__ == '__main__':
    unittest.main()
