-- SPDX-License-Identifier: MIT
-- Full real-module installation against a mock PCSX API; zero guest instructions.
local root=assert(os.getenv('PHASE76_SOURCE'))
local cfg=dofile(root..'/prepared-01/config.lua')
local checks=0
local function check(ok,why)checks=checks+1;assert(ok,why)end
local regs={pc=0xBFC00000,GPR={n={},r={}},CP0={r={}}}
for _,n in ipairs({'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'})do regs.GPR.n[n]=0 end
for i=0,33 do regs.GPR.r[i]=0 end;for i=0,31 do regs.CP0.r[i]=0 end
local events,handles,files={},{},{}
local resumes,pauses,quits,inputs=0,0,0,0
local function fire(event)for _,fn in ipairs(events[event]or{})do fn()end end
local real={settings={emulator={Debug={Debug=true,PCdrv=false},Dynarec=false,['8Megs']=false,FastBoot=false}},
 getRegisters=function()return regs end,getCPUCycles=function()return 0 end,
 getMemoryAsFile=function()return{readU8At=function()return 0 end,readU16At=function()return 0 end,readU32At=function()return 0 end,readAtToSlice=function(_,n)return string.rep('r',n)end}end,
 addBreakpoint=function(pc,kind,width,label,fn)local h={pc=pc,kind=kind,width=width,callback=fn,isEnabled=function()return true end};handles[#handles+1]=h;return h end,
 pauseEmulator=function()pauses=pauses+1;fire('ExecutionFlow::Pause')end,
 resumeEmulator=function()resumes=resumes+1;fire('ExecutionFlow::Run')end,
 quit=function()quits=quits+1 end,
 GPU={getReadFifoSize=function()return 0 end,takeScreenShot=function()return{data='mockpixels',width=1,height=1,bpp=16}end},
 Events={createEventListener=function(event,fn)events[event]=events[event]or{};table.insert(events[event],fn);return{callback=fn}end},
 SIO0={slots={{pads={{setOverride=function()inputs=inputs+1 end,clearOverride=function()inputs=inputs+1 end}}}}},
 CONSTS={PAD={BUTTON={START=1,CIRCLE=2,CROSS=3,UP=4,DOWN=5,LEFT=6,RIGHT=7}}}}
local env=setmetatable({PCSX=real,os={getenv=function()return nil end,rename=function(a,b)files[b]=assert(files[a]);files[a]=nil;return true end},io={open=function(path,mode)return{write=function(_,s)files[path]=s;return true end,close=function()return true end}end}},{__index=_G});env._G=env
function env.dofile(path)return assert(loadfile(path,'t',env))()end
local M=env.dofile(root..'/continuous_glue.lua');local h=M.install(cfg)
check(not h.is_stopped(),'combined install rejected');check(resumes==1,'exactly one first resume');check(inputs==0,'no controller input at install')
local s=h.summary();check(s.armed and s.owner.armed and s.owner.started,'owner live before initial resume');check(s.native.entry_count==0 and s.resource.ready==false,'battle observers wait naturally')
check(#env.phase76_continuous_handles.breakpoints==#handles and #handles>70,'all real observer handles retained')
fire('GPU::Vsync');check(h.summary().frame==1 and not h.is_stopped(),'first VSync owner integrity + replay')
fire('ExecutionFlow::Reset');check(h.is_stopped() and pauses>=1 and quits>=1,'reset stops combined observers')
local frame=h.summary().frame;fire('GPU::Vsync');check(h.summary().frame==frame and inputs==0,'no continuation after combined stop')
check(files[cfg.output..'/complete.json']==nil,'never marks incomplete coldboot complete')
print(string.format('combined real-module installation mock: %d checks passed; zero guest instructions, no emulator/game process',checks))
