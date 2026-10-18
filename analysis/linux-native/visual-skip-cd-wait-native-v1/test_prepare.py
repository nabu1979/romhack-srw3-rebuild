#!/usr/bin/env python3
import unittest
from pathlib import Path
import prepare_native as m
class Tests(unittest.TestCase):
 def test_identity_roundtrip(self):
  root=m.HERE.parents[1];src=root/'private/psxrecomp-visual-wait-v3';gen=root/'private/project/generated'
  out=m.prepare(src,root/'private/project/disc/SLPS_025.30',gen)
  # Strip only the explicit authored additions, never original statements.
  plain=dict(out)
  t=plain['runtime/src/interrupts.c'].decode();t=t.replace('#include "cd_wait_runtime.h" /* SRW CD wait boundary */\n','',1);t=t.replace('        srw_cd_wait_irq_note(cpu, s_compiled_interrupt_resume_pc, safe); /* SRW CD wait boundary */\n','',1);plain['runtime/src/interrupts.c']=t.encode()
  apiout=m.api.prepare(src)
  for n,b in apiout.items():self.assertEqual(plain[n],b)
  t=out['runtime/src/wait_runtime.cpp'].decode();t=t.replace('#include "cd_wait_runtime.h" /* SRW CD wait lifecycle */\n','',1).replace('srw_cd_wait_reset();reset_evidence();','reset_evidence();',1).replace('\n    srw_cd_wait_boundary(active); /* SRW CD wait lifecycle */','',1);self.assertEqual(t.encode(),(src/'runtime/src/wait_runtime.cpp').read_bytes())
  t=out['runtime/src/load_accel.c'].decode().replace('\nint srw_cd_wait_vsync_hle_configured(void) { return s_cfg_func != 0; } /* SRW CD wait HLE gate */','',1);self.assertEqual(t.encode(),(src/'runtime/src/load_accel.c').read_bytes())
  t=out['runtime/src/debug_server.c'].decode().replace((m.HERE/'debug_observer_guard.inc').read_text()+'\n','',1);self.assertEqual(t.encode(),(src/'runtime/src/debug_server.c').read_bytes())
  t=out['generated/SLPS_025.30_full_173.c'].decode();self.assertEqual(t.count('srw_cd_wait_native_backedge(cpu);'),1)
  t=t.replace('#include "cd_wait_runtime.h" /* SRW CD wait native backedge */\n','',1).replace('\n        srw_cd_wait_native_backedge(cpu); /* SRW CD wait native backedge */','',1);self.assertEqual(t.encode(),(gen/'SLPS_025.30_full_173.c').read_bytes())
  self.assertNotIn('generated/SLPS_025.30_full_172.c',out)
  self.assertEqual(len([n for n in out if n.endswith(('.c','.cpp'))]),12)
  for n,b in out.items():p=m.HERE/'.build'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 def test_fail_closed(self):
  with self.assertRaises(ValueError):m.once('a a','a','b')
  with self.assertRaises(ValueError):m.require(False,'required')
  self.assertTrue(m.AUTHOR_PINS)
if __name__=='__main__':unittest.main()
