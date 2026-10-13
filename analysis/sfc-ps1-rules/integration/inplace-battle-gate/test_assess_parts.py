# SPDX-License-Identifier: MIT
"""Measured-part and fail-closed tests; host only, no instruction execution."""
import ast
from pathlib import Path
import unittest
import tempfile
import assess_parts


class PartTests(unittest.TestCase):
    def test_actual_encoded_sizes(self):
        r = assess_parts.assess()
        self.assertEqual((r['span_bytes'], r['core_active_bytes'], r['core_padding_bytes'], r['final_bytes']), (312, 208, 104, 116))
        self.assertEqual(r['core_plus_final_bytes_before_glue'], 324)
        self.assertEqual(r['core_plus_final_overflow_before_glue'], 12)
        self.assertEqual(r['verbatim_original_plus_core_bytes_before_glue'], 520)

    def test_exact_existing_self_authored_identities(self):
        r = assess_parts.assess()
        self.assertEqual(r['core_sha256'], '37b1eed12f7b0a7a138acb3cd7c5047c4c7052e60b92e6c578da7242e7cbd1df')
        self.assertEqual(r['final_sha256'], '41d9d2cf097643f16dea0c730268027887c2eb8b367c0e4b82a96794f5daa0df')

    def test_existing_abi_audit_still_passes(self):
        r = assess_parts.assess()
        self.assertEqual(r['load_delay'], 'pass')
        self.assertEqual(r['hilo_spacing'], 'pass')
        self.assertEqual(r['memory_writes'], 0)

    def test_no_component_sum_misrepresented_as_candidate(self):
        r = assess_parts.assess()
        self.assertIsNone(r['complete_guarded_candidate_bytes'])
        self.assertIs(r['native_output_emitted'], False)
        self.assertIs(r['size_impossibility_proven'], False)

    def test_native_output_refused(self):
        with self.assertRaisesRegex(ValueError, 'No accepted run46 profile'):
            assess_parts.require_native_candidate()

    def test_refusal_survives_optimized_python(self):
        tree = ast.parse(Path(assess_parts.__file__).read_text())
        self.assertFalse(any(isinstance(node, ast.Assert) for node in ast.walk(tree)))

    def test_changed_dependency_rejected_before_import(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'changed.py'
            p.write_text('raise RuntimeError("must not execute")\n')
            with self.assertRaisesRegex(ValueError, 'source identity differs'):
                assess_parts.verify_source(p, next(iter(assess_parts.SOURCE_PINS.values())))


if __name__ == '__main__':
    unittest.main()
