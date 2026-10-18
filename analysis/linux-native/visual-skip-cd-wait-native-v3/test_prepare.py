from pathlib import Path
import unittest
import prepare as p
class T(unittest.TestCase):
 def test_reversal(self):
  raw=(p.ROOT/p.SOURCE).read_bytes();out=p.prepare(raw)
  self.assertEqual(out.decode().replace(p.NEW,p.OLD).encode(),raw)
  with self.assertRaises(ValueError):p.prepare(raw+b' ')
if __name__=='__main__':unittest.main()
