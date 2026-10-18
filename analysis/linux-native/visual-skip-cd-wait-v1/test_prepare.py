#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,re,unittest
import prepare_api as p
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
SOURCE=ROOT/'private/psxrecomp-visual-wait-v3'
def function(text,name):
    start=text.index('uint32_t '+name+'(void) {');pos=text.index('{',start);level=0
    pattern=re.compile(r'/\*.*?\*/|//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[{}]',re.S)
    for m in pattern.finditer(text,pos):
        if m.group()=='{':level+=1
        elif m.group()=='}':
            level-=1
            if level==0:return text[start:m.end()]+'\n'
    raise ValueError('unterminated function')
class Prepare(unittest.TestCase):
 def test_roundtrip(self):
    out=p.prepare(SOURCE)
    for n in p.PINS:
      t=out[n].decode();t=t.replace('#include "srw_cd_wait_api.h" /* SRW CD wait API */\n','',1)
      tag={'cdrom.c':'cd','sio.c':'sio','gpu.c':'gpu','timers.c':'timer','psx_cycles.c':'clock','interrupts.c':'irq'}[Path(n).name]
      self.assertEqual(t.count((HERE/(tag+'_api.inc')).read_text()),1)
      t=t.replace((HERE/(tag+'_api.inc')).read_text(),'')
      self.assertEqual(t.encode(),(SOURCE/n).read_bytes())
 def test_changed_source_refuses(self):
    class Bad:
      def __truediv__(self,n):
       class File:
        def read_bytes(self):return b'changed'
       return File()
    with self.assertRaises(ValueError):p.prepare(Bad())
 def test_originals_unchanged(self):
    for n,h in p.PINS.items():self.assertEqual(p.sha((SOURCE/n).read_bytes()),h)
 def test_apis_unconnected(self):
    out=p.prepare(SOURCE)
    self.assertEqual(set(out),set(p.PINS)|{'runtime/include/srw_cd_wait_api.h'})
    self.assertNotIn('generated/SLPS_025.30_full_173.c',out)
if __name__=='__main__':
    out=p.prepare(SOURCE);build=HERE/'.build';build.mkdir(exist_ok=True)
    for n,b in out.items():
      if n.endswith('timers.c'):(build/'runtime_timers.inc').write_bytes(b)
      if n.endswith('psx_cycles.c'):(build/'runtime_cycles.inc').write_bytes(b)
      if n.endswith('cdrom.c'):(build/'runtime_cd.inc').write_bytes(b)
      if n.endswith('sio.c'):(build/'runtime_sio.inc').write_bytes(b)
    (build/'gpu_original.inc').write_text(function((SOURCE/'runtime/src/gpu.c').read_text(),'gpu_read_gpustat'))
    unittest.main()
