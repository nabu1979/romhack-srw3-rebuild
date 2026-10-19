"""Source-only recipe checks. No game execution or generated-source upload."""
import unittest
import prepare
class RecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.outputs,cls.report=prepare.build()
    def test_exact_shards(self):
        self.assertEqual(set(self.report['input_pins']),{'115','122','123','137','148'})
        self.assertTrue(self.report['original_bytes_recoverable'])
    def test_only_owned_branch(self):
        text=self.outputs['SLPS_025.30_full_148.c'].decode()
        self.assertEqual(text.count('if (srw_native_skip_branch(cpu) == 1) _bc_800B9EFC = 0;'),1)
        self.assertNotIn('srw_visual_game_',text)
    def test_separate_confirm_abis(self):
        text=self.outputs['SLPS_025.30_full_123.c'].decode()
        self.assertEqual(text.count('if (srw_native_skip_player_confirm(cpu) == 1) cpu->gpr[4] |= 0x0020u;'),1)
        self.assertEqual(text.count('if (srw_native_skip_confirm(cpu, cpu->gpr[2]) == 1) cpu->gpr[16] |= 0x0020u;'),1)
    def test_no_animation_or_wait_splice(self):
        self.assertNotIn('158',self.report['input_pins'])
        self.assertNotIn('172',self.report['input_pins'])
        self.assertFalse(self.report['runtime_tested'])
    def test_content_hashes(self):
        self.assertEqual({n:prepare.sha(b) for n,b in self.outputs.items()},self.report['outputs'])
if __name__=='__main__':unittest.main()
