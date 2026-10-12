# SPDX-License-Identifier: MIT
"""Self-authored guest sentinel plus forced-GC handle-lifetime controls."""
import importlib.util,json,sys,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;WORK=HERE.parents[1]/'private/comparison/handle-proof'
sys.path.insert(0,str(HERE.parent/'v2'));from fixture import Asm,exe,make_disc,sha
spec=importlib.util.spec_from_file_location('fixed_runner',HERE/'run_boot.py');runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
BASE=0x80010000;ENTRY=BASE+0x100;SENTINEL=BASE+0x300;VALUE=0x12345678

def fixture():
 a=Asm(BASE);a.li('t0',SENTINEL);a.li('t1',VALUE);a.sw('t1',0,'t0');a.jump(ENTRY)
 while a.pc<ENTRY:a.nop()
 a.sw('zero',0,'t0');a.jump(ENTRY+4)
 target=exe(a.finish().ljust(4096,b'\0'),BASE,BASE);files={'TARGET.EXE':target,'SYSTEM.CNF':b'BOOT = cdrom:\\TARGET.EXE;1\r\nTCB = 4\r\nEVENT = 10\r\nSTACK = 801fff00\r\n'};disc,_=make_disc(files);return target,disc

def make_run(name,source,baseline=False):
 out=WORK/name;out.mkdir();target,disc=fixture();(out/'fixture.bin').write_bytes(disc);(out/'fixture.cue').write_text('FILE "fixture.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n');expected=bytearray(target[2048:]);expected[0x300:0x304]=VALUE.to_bytes(4,'little');(out/'expected-body.bin').write_bytes(expected)
 m=dict(case=name,baseline=True,labels={},contract=dict(entry=ENTRY,load=BASE,size=4096),proof_t0_expected=SENTINEL,disc_path=str(out/'fixture.bin'),cue_path=str(out/'fixture.cue'),disc_sha256=sha(disc),cue_sha256=sha((out/'fixture.cue').read_bytes()))
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');return out

def main():
 WORK.mkdir();target,disc=fixture()
 # The production observer, global handles, forced GC, and complete body check:
 out=make_run('retained-production-positive',None);r=runner.run(out,35);assert r['returncode']==0 and r['observer']['passed'];assert int.from_bytes((out/'entry-body.bin').read_bytes()[0x300:0x304],'little')==VALUE
 print('production retained handles + forced GC: first SW unexecuted PASS',flush=True)
 # Negative control has a deliberately unretained early-return entry handle,
 # but an independently rooted AFTER-entry guard bounds the self-authored guest.
 out=make_run('unretained-negative-control',None)
 source='''local root=os.getenv('PS1_BOOT_GUARD');local ffi=require('ffi');ffi.cdef[[void _exit(int);]];local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters();local hit=false
_G.PS1_BOOT_GUARD_HANDLES={}
local function exit(ok,reason)local f=assert(io.open(root..'/observed.json','w'));f:write('{"passed":'..tostring(ok)..',"reason":"'..reason..'","stop_pc":'..tonumber(regs.pc)..',"sentinel":'..tonumber(mem:readU32At(SENTINEL))..'}');f:close();ffi.C._exit(ok and 0 or 3)end
local function install_ephemeral()local handles={};handles[1]=PCSX.addBreakpoint(ENTRY,'Exec',4,'deliberately unretained',function()hit=true;exit(false,'Unretained callback unexpectedly survived forced GC');return true end);return end
install_ephemeral()
_G.PS1_BOOT_GUARD_HANDLES[1]=PCSX.addBreakpoint(AFTER,'Exec',4,'rooted negative-control bound',function()exit(not hit and tonumber(mem:readU32At(SENTINEL))==0,'Unretained entry callback collected; one self-authored sentinel store observed');return true end)
'''.replace('SENTINEL',str(SENTINEL)).replace('ENTRY',str(ENTRY)).replace('AFTER',str(ENTRY+4))
 # A separate runner module points at this negative source without modifying
 # the frozen production observer or its successful run.
 negative_dir=WORK/'negative-runner';negative_dir.mkdir();(negative_dir/'observe_boot.lua').write_text(source);old=runner.HERE;runner.HERE=negative_dir
 try:r=runner.run(out,35)
 finally:runner.HERE=old
 assert r['returncode']==0 and r['observer']['passed'];print('unretained handles + forced GC: loss reproduced and bounded PASS',flush=True)
 result=dict(passed=True,production_observer_sha256=sha((HERE/'observe_boot.lua').read_bytes()),runner_sha256=sha((HERE/'run_boot.py').read_bytes()),retained_stops_before_first_guest_store=True,unretained_negative_loses_entry_callback=True,forced_gc_after_observer_return=True,game_inputs=False,guest_host_ram_or_register_writes=0)
 (WORK/'result.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
