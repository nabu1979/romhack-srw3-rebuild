#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise the exact observer with fake events; real Redux guest cycles stay zero."""
import json,subprocess
import run_bench as r
for capture in [False,True]:
 work=r.HERE/('fixture-on' if capture else 'fixture-off');work.mkdir()
 (work/'game-audio.f32le').write_bytes(b'')
 cfg={'capture':capture,'first_frame':3,'frame_bound':20,'code_words':{0x80054274:0}}
 (work/'config.lua').write_text('return '+r.lua(cfg)+'\n')
 src=work/'fixture.lua'
 src.write_text('''local realPCSX=PCSX
assert(tonumber(realPCSX.getCPUCycles())==0)
local hooks={};local listener=nil;local f=0;local c=0;local q=nil;local shots=0
local reg={GPR={n={v0=0,a0=0,a1=0}}}
local ram={readU32At=function(self,a)if a==0x8013bf78 then return 0x80010d03 else return 0 end end,readU16At=function()return 0 end}
local pad={setOverride=function()end,clearOverride=function()end}
PCSX={getCPUCycles=function()return c end,getMemoryAsFile=function()return ram end,getRegisters=function()return reg end,
 settings={spu={Speed=1,UseNullSync=false,Mute=false,Streaming=true}},
 SIO0={slots={{pads={pad}}}},CONSTS={PAD={BUTTON={START=1,CIRCLE=2,R1=4}}},
 addBreakpoint=function(a,t,n,name,fn)hooks[a]=fn;return {}end,
 Events={createEventListener=function(name,fn)assert(name=='GPU::Vsync');listener=fn;return {}end},
 GPU={takeScreenShot=function()shots=shots+1;local b=Support.File.buffer();b:write('ab');b:rSeek(0);local s=b:readToSlice(2);b:close();return {width=1,height=1,bpp=0,data=s}end},
 quit=function(code)q=code end}
dofile('''+r.lua(str(r.HERE/'observer.lua'))+''')
assert(listener and q==nil);hooks[0x80054274]()
for i=1,11 do
 f=i;c=i*564398;listener()
 if i==8 then reg.GPR.n.v0=0x80010c87;hooks[0x80069d30]()end
 if i==9 then reg.GPR.n.v0=0x80010c8c;hooks[0x80069d30]()end
 if i==10 then hooks[0x8008881c]()end
end
assert(q==0,'Normal terminal')
assert(shots=='''+('9' if capture else '0')+''','Exactly one screenshot per VSync')
local oldshots=shots;listener();hooks[0x8008881c]();assert(shots==oldshots,'No activity after stop')
PCSX=realPCSX;assert(tonumber(PCSX.getCPUCycles())==0)
print('OBSERVER_FIXTURE_PASS actual_guest_cycles=0 shots='..shots);PCSX.quit(0)
''')
 cmd=r.command(work,src)
 with (work/'runtime.log').open('xb') as log:
  out=subprocess.run(cmd,cwd=work,env=r.environment(work,'dummy'),stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=30)
 log=(work/'runtime.log').read_text(errors='replace');print(log)
 r.need(out.returncode==0 and 'OBSERVER_FIXTURE_PASS actual_guest_cycles=0' in log,'Mock-only observer fixture')
 stop=json.loads((work/'stop.json').read_text());r.need(stop['code']==0 and stop['vsync']==11,'Fixture terminal')
 r.need(stop['shot_count']==(9 if capture else 0),'Fixture count')
 if capture:r.need((work/'frames.raw').read_bytes()==b'ab'*9,'Async raw closed/readback exact')
 r.dump(work/'fixture-result.json',{'passed':True,'actual_guest_cycles':0,'simulated_vsyncs':11,'capture':capture,'observer_sha256':r.sha(r.HERE/'observer.lua'),'raw_bytes':18 if capture else 0})
