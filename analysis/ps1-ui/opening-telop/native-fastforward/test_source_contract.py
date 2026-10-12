# SPDX-License-Identifier: MIT
import contextlib,io,re,unittest
from pathlib import Path
from run_native import parser
HERE=Path(__file__).resolve().parent
class SourceContractTests(unittest.TestCase):
 def test_observers_do_not_control_cpu_or_ram(self):
  for name in ('observe.lua','observe_boot.lua'):
   s=(HERE/name).read_text()
   for pattern in (r'regs\.pc\s*=',r'regs\.GPR[^\n]*=',r'ram\s*\[[^\]]+\]\s*=',r'mem:write',r'PCSX\.setRegisters',r'PCSX\.setPC'):
    self.assertIsNone(re.search(pattern,s),name+': '+pattern)
 def test_cold_boot_never_loads_snapshot_or_installs(self):
  s=(HERE/'observe_boot.lua').read_text()
  for forbidden in ('loadSaveState','createSaveState','fixture_loader','.install('):self.assertNotIn(forbidden,s)
 def test_candidate_only_cli(self):
  with contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit)as e:parser().parse_args(['fresh','--snapshot','fixture','--mode','baseline'])
  self.assertEqual(e.exception.code,2)
if __name__=='__main__':unittest.main()
