#!/usr/bin/env python3
from pathlib import Path
import importlib.util,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parent
spec=importlib.util.spec_from_file_location('profile_prepare',HERE/'prepare_profile.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
SOURCE=ROOT/'private/psxrecomp-bullseye';BOOT=ROOT/'private/project/disc/SLPS_025.30';GENERATED=ROOT/'private/project/generated'
INCLUDE='#include "visual_cpu_profile.h" /* SRW host CPU profile */\n'
class PrepareTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.base=p.base.prepare(SOURCE,BOOT,GENERATED);cls.out=p.prepare(SOURCE,BOOT,GENERATED)
 def unwrap(self,text,signature,body_signature):
  start=text.index(body_signature+';\n');end=text.index(body_signature+' {\n',start)+len(body_signature+' {\n')
  return text[:start]+signature+' {\n'+text[end:]
 def test_restore_all_original_component_bodies(self):
  for name in ['gpu.c','spu.c','cdrom.c','timers.c']:
   text=self.out['runtime/src/'+name].decode();self.assertTrue(text.startswith(INCLUDE));text=text[len(INCLUDE):]
   if name=='gpu.c':
    text=text.replace('    const uint64_t srw_profile_ticket = srw_visual_profile_active ?\n        srw_visual_profile_enter(SRW_PROFILE_GPU) : 0;\n','')
    text=text.replace('    if (srw_profile_ticket) srw_visual_profile_leave(srw_profile_ticket);\n','')
    text=text.replace('    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_GPUSTAT_READ);\n','')
   elif name=='spu.c':
    text=text.replace('    const uint64_t srw_profile_ticket = srw_visual_profile_active ?\n        srw_visual_profile_enter(SRW_PROFILE_SPU) : 0;\n','')
    text=text.replace('    if (srw_profile_ticket) srw_visual_profile_leave(srw_profile_ticket);\n','')
   elif name=='cdrom.c':text=self.unwrap(text,'void cdrom_advance(uint32_t cycles)','static void srw_profile_cdrom_advance_body(uint32_t cycles)')
   else:text=text.replace('    if (srw_visual_profile_active) srw_visual_profile_count(SRW_PROFILE_TIMER_READ);\n','')
   self.assertEqual(text,(SOURCE/'runtime/src'/name).read_text(),name)
 def test_restore_host(self):
  text=self.out['runtime/src/main.cpp'].decode();self.assertTrue(text.startswith(INCLUDE));text=text[len(INCLUDE):]
  text=self.unwrap(text,'static void sdl_audio_pump(bool discard_output = false)','static void srw_profile_audio_pump_body(bool discard_output)')
  self.assertEqual(text,self.base['runtime/src/main.cpp'].decode())
  host=self.out['runtime/src/srw_visual_skip_runtime_host.inc'].decode()
  host=host.replace('        if (!value) srw_visual_profile_boundary(0);\n','').replace('        if (value) srw_visual_profile_boundary(1);\n','')
  self.assertEqual(host,self.base['runtime/src/srw_visual_skip_runtime_host.inc'].decode())
 def test_only_expected_changes(self):
  changed={n for n in self.out if n in self.base and self.out[n]!=self.base[n]}
  self.assertEqual(changed,{'runtime/src/main.cpp','runtime/src/srw_visual_skip_runtime_host.inc','runtime/runtime.cmake'})
  self.assertEqual(self.out['generated/SLPS_025.30_full_172.c'],self.base['generated/SLPS_025.30_full_172.c'])
  for n in ['runtime/src/interrupts.c','runtime/src/wait_runtime.cpp','runtime/src/memory.c','runtime/src/psx_cycles.c']:
   self.assertEqual(self.out[n],self.base[n],n)
 def test_bad_component_pin_rejected(self):
  # Fail before preparation/writes; no original fixture edit.
  old=p.PINS.copy()
  try:
   p.PINS['runtime/src/gpu.c']='0'*64
   with self.assertRaises(Exception):p.prepare(SOURCE,BOOT,GENERATED)
  finally:p.PINS=old
 def test_anchor_rejected_and_authored_no_guest_interface(self):
  with self.assertRaises(Exception):p.wrapped('','bad','body','body()','cat')
  authored=(HERE/'visual_cpu_profile.cpp').read_text()+(HERE/'profile_core.h').read_text()
  for banned in ['CPUState','psx_read_','psx_write_','memory_get_ram','debug_guest','psx_dispatch','printf("%p']:
   self.assertNotIn(banned,authored)
 def test_no_existing_output_overwrite(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'private') as d:
   with self.assertRaises(Exception):p.materialize(SOURCE,BOOT,GENERATED,Path(d),ROOT/'private',True)
if __name__=='__main__':unittest.main()
