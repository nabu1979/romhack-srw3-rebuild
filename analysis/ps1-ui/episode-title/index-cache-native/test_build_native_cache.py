# SPDX-License-Identifier: MIT
"""Read-only patch-bound and signed layout tests; no media output or emulator."""
import struct,unittest
import native_cache as n
import build_native_cache as b
class BuildTests(unittest.TestCase):
 def test_fixed_budget(self):
  x=n.generate();self.assertLessEqual(len(x['helper']),1920);self.assertLessEqual(len(x['bootstrap']),128);self.assertEqual(len(x['carrier']),2048)
  self.assertEqual(x['carrier'][128:128+len(x['helper'])],x['helper']);self.assertEqual(n.HELPER+1920,n.ARENA+1984)
 def test_heap_bss_bounds(self):
  self.assertEqual(0x80140000+(-0x4190),0x8013be70)
  self.assertLess(0x8013c800,0x8015d970);self.assertLess(0x8015d970,n.ARENA)
  self.assertEqual(0x8015d974+0x9a690,0x8015e174+0x99e90)
 def test_owner_policies(self):
  x=n.generate();rows={r['pc']:r['word']for r in x['rows']+x['bootstrap_rows']}
  for p in x['access_policy']:
   self.assertGreaterEqual(p['address'],n.ARENA);self.assertLessEqual(p['address']+p['bytes'],n.ARENA+2048)
   self.assertEqual(rows[p['pc']]>>26,43 if p['kind']=='Write' else 35)
 def test_actual_exe_patch(self):
  p=b.paths()['exe']
  if not p.exists():self.skipTest('Private accepted title input is required')
  old=p.read_bytes();self.assertEqual(b.sha(old),b.PIN['exe']);x=n.generate();new,patches,changed=b.patch_exe(old,x)
  self.assertEqual(len(new)-len(old),2048);self.assertEqual(new[-2048:],x['carrier']);self.assertEqual(len(changed),44)
  self.assertEqual(struct.unpack_from('<I',new,0x10)[0],n.CARRIER);self.assertEqual(struct.unpack_from('<I',new,0x1c)[0],0x12c800)
  sectors={230042+i//2048 for i in changed};self.assertEqual(sectors,{230042,230179,230188,230189,230222})
  for off in [0x18,0x30]:self.assertEqual(new[off:off+4],old[off:off+4])
  bad=bytearray(old);bad[0x800589c0-0x8000f800]^=1
  with self.assertRaises(ValueError):b.patch_exe(bytes(bad),x)
if __name__=='__main__':unittest.main()
