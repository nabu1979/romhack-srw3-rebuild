# SPDX-License-Identifier: MIT
"""Recompute published evidence, run synthetic address tests and reject four bad inputs."""
import argparse
import io
import json
import unittest
from pathlib import Path
from inspect_memory_layout import EXPECTED, VerificationError, inspect, require, sha
from test_effective_address import EffectiveAddressTests


def protect_output(output, inputs):
    """Reject path, symlink and hardlink aliases of immutable inputs before reading."""
    if output is None:
        return
    target = Path(output)
    for item in inputs:
        source = Path(item)
        if target.resolve() == source.resolve() or (target.exists() and source.exists() and target.samefile(source)):
            raise ValueError('Refusing to overwrite an input file')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in EXPECTED:
        p.add_argument(name)
    p.add_argument('--evidence', required=True)
    p.add_argument('--output', required=True)
    args = p.parse_args()
    protect_output(args.output, [getattr(args, key) for key in EXPECTED]+[args.evidence])
    paths = [Path(getattr(args, key)) for key in EXPECTED]
    inputs = [path.read_bytes() for path in paths]
    before = [sha(data) for data in inputs]
    calculated = inspect(*inputs)
    require(calculated == json.loads(Path(args.evidence).read_text()), 'Saved evidence differs from recomputation')
    require(calculated == inspect(*inputs), 'Recomputation is not deterministic')
    require(calculated['startup_clear']['bytes'] == 137984, 'BSS-like size regression')
    require(calculated['stack_and_heap']['heap_base_argument'] == '0x8015d974', 'Heap start regression')
    require(calculated['stack_and_heap']['heap_size_argument'] == 632464, 'Heap size regression')
    require(calculated['correction']['actual_pointer_slot'] == '0x8015bd40', 'Store address regression')
    require(calculated['scenario_read']['initial_destination'] == '0x8019141c', 'Initial buffer regression')
    require(calculated['budget_conclusions']['proven_injection_span'] is None, 'Unsafe free-space assertion')
    negatives = []
    for index, label in enumerate(EXPECTED):
        mutated = bytearray(inputs[index])
        mutated[-1] ^= 1
        args_for_test = inputs.copy()
        args_for_test[index] = bytes(mutated)
        try:
            inspect(*args_for_test)
        except VerificationError as error:
            require(str(error) == f'{label}: revision/hash mismatch', 'Unexpected negative-control failure')
            negatives.append(dict(input=label, mutation='last byte XOR 1 in memory only', rejected=True))
        else:
            raise VerificationError('Mutated input was accepted')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(EffectiveAddressTests)
    tests = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    require(tests.wasSuccessful(), 'Effective-address tests failed')
    after = [sha(path.read_bytes()) for path in paths]
    require(before == after, 'Input was modified')
    result = dict(status='passed', deterministic_recomputation=True, saved_evidence_matches=True,
                  input_integrity_unchanged=True, span_gates=len(calculated['gates']),
                  effective_address_tests=tests.testsRun, negative_input_controls=negatives,
                  real_game_or_bios_execution=False, safe_injection_space_proven=False)
    Path(args.output).write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
