# SPDX-License-Identifier: MIT
import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class EvidenceTests(unittest.TestCase):
 def test_walk_is_contiguous_and_bounded(self):
  d=json.loads((ROOT/'boundary-evidence.json').read_text());rows=d['walk'];self.assertEqual(len(rows),17)
  for a,b in zip(rows,rows[1:]):self.assertEqual(a['next_offset'],b['offset'])
  self.assertEqual(int(rows[-1]['offset'],16)-int(d['entry_offset'],16),52)
  self.assertEqual(rows[-1]['flag_index'],68)
 def test_flag_bit(self):
  self.assertEqual(0xa0+(68>>3),0xa8);self.assertEqual(1<<(7-(68&7)),8)
 def test_runtime(self):
  d=json.loads((ROOT/'../../integration/ps1-flag68-runtime/results/runtime.json').read_text())
  self.assertTrue(d['all_pass']);self.assertEqual(len(d['cases']),6)
  for r in d['cases']:
   self.assertTrue(r['pass']);self.assertTrue(r['other_state_bytes_unchanged'])
   self.assertEqual(r['observed_byte'],r['initial_byte']|(1<<(7-(r['flag_index']&7))))
if __name__=='__main__':unittest.main()
