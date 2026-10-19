#!/usr/bin/env python3
# Private authored offline source tests; no new license grant.
import sys,unittest,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'public/sfc-normal-move-effects-source'))
sys.path.insert(0,str(ROOT/'public/sfc-normal-dispatch-contract-v3'))
from concrete_source import Machine,boot_source
from source_model import Model
sys.path.insert(0,str(ROOT/'public/sfc-scenario1-event11-source'))
from read_source import read_scenario
import hashlib
_, resource=read_scenario(ROOT/'private/decoded/SRW3_UI_20261013.bin')
if hashlib.sha256(resource).hexdigest()!='64a4bbc15bf793802a1228bba4fb3a64ddbd46a00a8dfcbff0b0df2c2e563db5':raise ValueError('resource identity')
SCENE=resource[0x23bc:0x4e3c]
class SceneModel(Model):
 def raw(self,a,n):
  if 0x8019141c<=a<=0x8019141c+len(SCENE)-n:return SCENE[a-0x8019141c:a-0x8019141c+n]
  return super().raw(a,n)
# Expected graph is independently checked against original handlers, their
# primary/subdispatch and the original main continuation. Helpers remain opaque.
STEPS=((0x11d89,0x6002,0x11d8c),(0x11d8c,0xf000,0x11d80),
 (0x11d80,0x6001,0x11d83),(0x11d83,0xd002,0x11d86),
 (0x11d86,0xf000,0x11d45),(0x11d45,0x6001,0x11d48),
 (0x11d48,0x6001,0x11d4b),(0x11d4b,0xd002,0x11d4e),
 (0x11d4e,0x6003,0x11d52),(0x11d52,0xd002,0x11d55),
 (0x11d52,0,0x11d52),(0x11d55,0,0x11d55),
 (0x11d55,0x5002,0x11d5e),(0x11d5e,0x5001,0x11dfb),
 (0x11dfb,0x6002,0x11dfe),(0x11dfe,0x6002,0x11e01),
 (0x11e01,0x6001,0x11e04),(0x11e04,0xd002,0x11e07),
 (0x11e07,0xd002,0x11e0a),(0x11e0a,0xf000,0x11e31),
 (0x11e31,0xf000,0x12779),(0x12779,0x5001,0x12790),
 (0x12779,0x5003,0x12790),(0x12779,0x5007,0x12790),
 (0x12779,0x5009,0x12790),(0x12779,0x500b,0x12790),(0x12779,0x500d,0x12790),(0x12779,0x500f,0x12790),
 (0x12790,0xf000,0x11e34),(0x11e34,0xf000,0x1700a),
 (0x1700a,0x6001,0x1700c),(0x1700c,0x6002,0x1700f),
 (0x1700f,0xf000,0x192844),
 (0x192844,0x6005,0x19284a),(0x19284a,0x6002,0x19284e),
 (0x19284e,0x6005,0x192854),(0x192854,0x6002,0x192858),
 (0x192858,0x6005,0x19285e),(0x19285e,0x6002,0x192862),
 (0x192862,0xf000,0x17012),
 (0x17012,0x6001,0x17015),(0x17015,0x6001,0x17017),
 (0x17017,0x6001,0x17019),(0x17019,0xf000,0x11e39),
 (0x11e39,0x6003,0x11e3d),(0x11e3d,0x6002,0x11e41),
 (0x11e41,0x5004,0x11e48),(0x11e48,0x5004,0x11e4f))
def cases():
 m=SceneModel(boot_source());out=[]
 for low,raw,target in STEPS:
  script=0x80000000+low;known={};follow=[]
  if low==0x11d5e:known={(0x8013c12c,1):0,(0x80156168,1):0,(0x80152660,1):0}
  if low==0x11d80:known={(0x8015c668,4):0x8009b248};follow=[0x8009b248]
  if low==0x11d48:known={(0x8015c66c,4):0x8009b76c};follow=[0x8009b76c]
  if low==0x12779:known={(0x8013c048,1):(raw&0xfff)>>1}
  if low==0x12790:known={(0x8013bf98,4):7,(0x80150d20,4):0x80011e34}
  if low==0x1700c:known={(0x8013bd3c,4):0x80187000,(0x80187012,1):1,(0x8013bd40,4):0x8019141c};follow=[0x800697bc]
  if low==0x1700f:known={(0x8013bf98,4):7,(0x80156488,4):0x80192844}
  if low==0x192862:known={(0x8013bf98,4):8,(0x80150d24,4):0x80017012}
  if low in (0x19284a,0x192854,0x19285e):known={(0x801564ac,4):0x100}
  if low==0x17019:known={(0x8013bf98,4):7,(0x80150d20,4):0x80011e39}
  if low==0x11e3d:known={(0x801564ac,4):0x100}
  h=m.word(0x8011dc08+4*m.raw(script,1)[0])
  r=m.evaluate(h,script,known=known,follow=follow)
  if r['unknown_return'] or r['unresolved'] or hex(raw) not in r['returns']:raise ValueError(('handler',hex(script),r))
  terminals=[t for t in r['terminals'] if hex(raw) in t['raw']]
  offsets=set()
  for term in terminals:
   if term['operand'] is None:raise ValueError('unknown operand')
   for word in term['operand']:
    post=int(word,16);offsets.add(post-script-1)
    q=m.evaluate(0x80069af4,script,known={(0x8013bf78,4):post},entry_regs={2:raw,16:0x80010490,17:0x8011dc08},stops=(0x80069ad4,0x80069d48))
    expected=0x80000000+target+1
    if q['unresolved'] or q['opaque_calls'] or {tuple(t['operand'] or []) for t in q['terminals']}!={(hex(expected),)}:raise ValueError(('continuation',hex(script),q))
  if len(offsets)!=1:raise ValueError('ambiguous delta')
  out.append((script,raw,next(iter(offsets))&0xffffffff))
 return out
class Source(unittest.TestCase):
 def test_all_nodes_and_original_continuation(self):self.assertEqual(len(cases()),48)
 def test_real_writer_and_start_mapper(self):
  b=boot_source();m=Machine(b,((0x80093bc4,0x80093c88),(0x8006ae90,0x8006aec8)))
  m.put(0x8013bf78,0x80011d8a);m.put(0x8013c0b8,0x80184000)
  m.put(0x80184004,2,1);m.put(0x80184005,4,1);m.put(0x8013bd74,0x80183000)
  m.put(0x8013c12c,2,1);m.put(0x801575a2,2,1);m.put(0x8015616a,3,1)
  for slot in (0,1,17,255):
   m.put(0x80183016,2*slot+1,2);m.put(0x8013c0ac,7,1);m.put(0x8013c0ad,254,1)
   self.assertEqual(m.call(0x80093bc4),0x6002)
   self.assertEqual(m.get(0x8013c0ac,1),7);self.assertEqual(m.get(0x8013c0ad,1),slot)
  for choice in range(4):
   m.put(0x80152663,choice,1)
   self.assertEqual(m.call(0x8006ae90),0x5001+2*choice)
 def test_callbacks_are_actual_constructor_targets(self):
  m=Model(boot_source())
  self.assertEqual(m.word(0x80087394)&65535,0xb248)
  self.assertEqual(m.word(0x800873a0)&65535,0xb76c)
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='--feed':
  rows=cases();payload=SCENE+struct.pack('<I',len(rows))+b''.join(struct.pack('<III',*row) for row in rows)
  raise SystemExit(subprocess.run(sys.argv[2:],input=payload).returncode)
 unittest.main()
