# SPDX-License-Identifier: MIT
import unittest
from inspect_startup import design, overlaps, signed16, standalone_design

class StartupContractTests(unittest.TestCase):
    def test_832_reservation_preserves_end(self):
        p = design()
        self.assertEqual((p['heap_base'], p['heap_size'], p['heap_argument_end']),
                         (0x8015e644, 0x999c0, 0x801f8004))
        self.assertEqual(p['heap_base_operand_before_preserved_delay_plus4'], 0x8015e640)
        self.assertEqual(p['known_fixed_copy_distance'], 104)
    def test_large_unsplit_candidate_rejected(self):
        with self.assertRaisesRegex(ValueError, 'fixed copy'):
            design(2336)
    def test_alignment_invalid_rejected(self):
        for n in (0, -16, 820, True, 832.0):
            with self.subTest(n=n), self.assertRaises(ValueError):
                design(n)
    def test_signed_low_half_regression(self):
        self.assertEqual((0x8016 << 16) + signed16(0xe640), 0x8015e640)
        self.assertEqual((0x8016 << 16) + 0xe640, 0x8016e640)
        self.assertEqual(signed16(0x8000), -32768)
        self.assertEqual(signed16(0x7fff), 32767)
    def test_half_open_intervals(self):
        self.assertEqual(overlaps((0, 4), (4, 8)), 0)
        self.assertEqual(overlaps((0, 5), (4, 8)), 1)
    def test_source_budget_is_not_assembly_or_native(self):
        p = design()
        self.assertEqual((p['bootstrap_source_budget_not_assembly'], p['bootstrap_reserved_bytes']), (164, 176))
        self.assertEqual(p['copies_before_original_clear'][2]['source'], [0x8013c8b0, 0x8013cbf0])
        self.assertEqual((p['proposed_file_bytes'] // 2048, p['new_sector_free_bytes']), (603, 1040))
        for key in ('owner_lifetime_proved', 'new_bootstrap_assembled', 'disc_transport_proved', 'native_allowed'):
            self.assertFalse(p[key])
    def test_standalone_reuses_one_sector_without_smap_relocation(self):
        p = standalone_design()
        self.assertEqual(p['resident_owner'], [0x8015d974, 0x8015dcb4])
        self.assertEqual(p['heap_base'] + p['heap_size'], 0x801f8004)
        self.assertEqual(p['known_fixed_copy_distance'], 2552)
        self.assertEqual((p['new_file_bytes'] // 2048, p['iso']['z_smap_lba_unchanged']), (602, 230644))
        self.assertEqual(128 + 832 + p['sector_payload_unused_bytes'], 2048)
        for key in ('new_assembly_host_at_this_address_done', 'native_or_media_created', 'other_owners_excluded', 'cache_metadata_initialization_installed'):
            self.assertFalse(p[key])

if __name__ == '__main__':
    unittest.main()
