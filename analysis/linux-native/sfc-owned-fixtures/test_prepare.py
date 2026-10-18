# SPDX-License-Identifier: MIT
import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import prepare
class TestFixtures(unittest.TestCase):
 def test_expected_literal(self):
  for name,damages,hp,pointer in [('ordinary_hits',[325,357],[575,443],8),('both_critical',[650,714],[250,86],8),('both_miss',[0,0],[900,800],4)]:
   result=prepare.expected(prepare.fixture(name))
   self.assertEqual([x['damage'] for x in result],damages)
   self.assertEqual([x['result_hp'] for x in result],hp)
   self.assertEqual(result[-1]['pointer_after'],pointer)
 def test_unknown(self):
  with self.assertRaises(ValueError):prepare.fixture('product')
 def test_output_and_preservation(self):
  with tempfile.TemporaryDirectory() as temp:
   out=Path(temp)/'new';cmd=[sys.executable,str(Path(__file__).with_name('prepare.py')),str(out)]
   result=subprocess.run(cmd,capture_output=True);self.assertEqual(result.returncode,0)
   files={p.name:p.read_bytes() for p in out.iterdir()}
   manifest=json.loads(files['manifest.json']);self.assertIs(manifest['production_seed'],False)
   for f in manifest['fixtures']:
    self.assertEqual(len(files[f['file']]),160)
    self.assertEqual(hashlib.sha256(files[f['file']]).hexdigest(),f['sha256'])
   self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
   self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},files)
if __name__=='__main__':unittest.main()
