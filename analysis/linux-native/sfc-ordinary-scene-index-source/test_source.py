#!/usr/bin/env python3
# Private authored source verification; no new license grant.
"""Evaluate original save/apply copies using invented RAM, never saved game input."""
import hashlib,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
from concrete_source import Machine,boot_source

def run_to(m,entry,end,registers=None):
 m.r=[0]*32;m.r[28]=0x8013bcf0;m.r[29]=0x801ff000
 for r,v in (registers or {}).items():m.r[r]=v
 m.pending=None;m.stores=[];m.steps=0;pc=entry
 while pc!=end:
  if m.steps>1000:raise ValueError('finite original-instruction budget')
  target=m.instruction(pc)
  if target is None:pc+=4
  else:m.instruction(pc+4,True);pc=target
 if m.pending:raise ValueError('unconsumed original load')
 return m
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  for name,digest in json.loads((HERE/'source-pins.json').read_text())['files'].items():
   if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise ValueError('source identity '+name)
  cls.boot=boot_source()
 def test_original_apply_progress_block(self):
  for scene in (0,1,9,253):
   m=Machine(self.boot,((0x8006c5f0,0x8006c64c),))
   progress=0x8018a000;m.put(0x8013bd3c,progress)
   source=bytes((i*29+11)&255 for i in range(0x10c))
   m.mem[0x1c0208:0x1c0314]=source;m.put(0x801c021a,scene,1)
   m.mem[progress-0x80000000:progress-0x80000000+0x10c]=bytes([0xcc])*0x10c
   m.put(0x80150391,9,1)
   run_to(m,0x8006c5f0,0x8006c64c)
   self.assertEqual(m.mem[progress-0x80000000:progress-0x80000000+0x10c],m.mem[0x1c0208:0x1c0314])
   self.assertEqual(m.get(progress+0x12,1),scene)
   self.assertEqual(m.get(0x80150391,1),9)
   self.assertEqual({a for _,a,n in m.stores},set(range(progress,progress+0x10c,4)))
   self.assertTrue(all(n==4 for _,a,n in m.stores))
 def test_original_serializer_inverse(self):
  for scene in (0,1,9,253):
   m=Machine(self.boot,((0x8006ccd8,0x8006cd2c),))
   progress=0x8018a000;m.put(0x8013bd3c,progress)
   m.mem[progress-0x80000000:progress-0x80000000+0x10c]=bytes((i*17+31)&255 for i in range(0x10c))
   m.put(progress+0x12,scene,1)
   run_to(m,0x8006ccd8,0x8006cd2c,{20:0x801c6000})
   self.assertEqual(m.mem[0x1c6208:0x1c6314],m.mem[progress-0x80000000:progress-0x80000000+0x10c])
   self.assertEqual(m.get(0x801c621a,1),scene)
   self.assertEqual({a for _,a,n in m.stores},set(range(0x801c6208,0x801c6314,4)))
 def test_original_loader_selector_is_progress_scene(self):
  for scene in (0,1,9,253):
   m=Machine(self.boot,((0x800ba2b0,0x800ba2cc),))
   m.put(0x8013bd3c,0x8018a000);m.put(0x8018a012,scene,1);m.put(0x80150391,9,1)
   run_to(m,0x800ba2b0,0x800b2198)
   self.assertEqual(m.r[4],scene)
   self.assertEqual(m.r[31],0x800ba2cc)
   self.assertEqual(m.get(0x80150391,1),9)
if __name__=='__main__':unittest.main()
