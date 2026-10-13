-- SPDX-License-Identifier: MIT
-- Fresh no-disc process, self-authored MIPS/RAM only. No game files loaded.
local root=assert(os.getenv('FIXTURE_RUN'));local src=assert(os.getenv('FIXTURE_SOURCE'))
local cfg=dofile(root..'/config.lua');local Gate=dofile(src..'/fifo_gate.lua')
local ffi=require('ffi');local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile();local ptr=PCSX.getMemPtr()
local handles={};phase77_fixture_handles=handles
local function json(v)
 if type(v)=='table'then local a={};for k,x in pairs(v)do a[#a+1]=json(tostring(k))..':'..json(x)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 if type(v)=='string'then return '"'..v:gsub('[%z\1-\31\\"]',function(c)return string.format('\\u%04x',c:byte())end)..'"'end
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 return 'null'
end
local function dump(n,v)local f=assert(io.open(root..'/'..n,'wb'));f:write(type(v)=='string'and v or json(v)..'\n');f:close()end
local function u32(a)return tonumber(mem:readU32At(a))end
local function ram()return ffi.string(ptr,2097152)end
local function vram()return tostring(PCSX.GPU.getVRAM())end
local function state()
 local s={pc=tonumber(regs.pc),cycles=tonumber(PCSX.getCPUCycles()),gpr={},cp0={},chcr=u32(0x1f8010a8),bcr=u32(0x1f8010a4),madr=u32(0x1f8010a0),dpcr=u32(0x1f8010f0),marker=u32(0x80000000+cfg.marker)}
 for i=0,33 do s.gpr[tostring(i)]=tonumber(regs.GPR.r[i])end
 for i=0,31 do s.cp0[tostring(i)]=tonumber(regs.CP0.r[i])end
 return s
end
local function getfifo()
 if cfg.build_kind~='getter'then return {ok=false,unavailable=true}end
 local ok,value=pcall(PCSX.GPU.getReadFifoSize)
 return {ok=ok,value=ok and tonumber(value)or nil,error=not ok and tostring(value)or nil}
end
local result={schema='phase77-fifo-fixture-v1',initial=state(),build_kind=cfg.build_kind,name=cfg.name,reads={},native_dma_writes={}}
assert(PCSX.settings.emulator.Debug.Debug and not PCSX.settings.emulator.Dynarec and not PCSX.settings.emulator['8Megs'])
assert(not PCSX.settings.emulator.Debug.PCdrv and not PCSX.settings.emulator.FastBoot)
PCSX.pauseEmulator();ffi.fill(ptr,2097152,0xa5);ffi.fill(ptr+cfg.marker,4,0)
for i,w in ipairs(cfg.code)do ffi.cast('uint32_t*',ptr+bit.band(cfg.base,0x1fffff))[i-1]=w end
for i=0,33 do regs.GPR.r[i]=0 end
regs.CP0.r[12]=0;regs.pc=cfg.base
local guard=PCSX.addBreakpoint(0x60000,'Read',4,'required guard',function()return true end);handles[#handles+1]=guard
if cfg.disable_handle then guard:disable()end
local finished=false
local function finish(where)
 if finished then error('duplicate finish')end;finished=true;PCSX.pauseEmulator();result.stop=where;result.stop_state=state();result.stop_fifo=getfifo()
 dump('stop.fullram',ram());dump('stop.vram',vram())
 PCSX.nextTick(function()
  result.after=state();result.after_fifo=getfifo();result.primary_handles_enabled=true
  for i,h in ipairs(handles)do if h~=guard then result.primary_handles_enabled=result.primary_handles_enabled and h:isEnabled()end end
  result.guard_enabled=guard:isEnabled();dump('after.fullram',ram());dump('after.vram',vram());dump('result.json',result);PCSX.quit(0)
 end)
end
handles[#handles+1]=PCSX.addBreakpoint(cfg.probe_pc,'Exec',4,'getter non-destructive probe',function()
 result.probe_before=state();dump('probe-before.fullram',ram());dump('probe-before.vram',vram())
 result.getter_values={};for i=1,cfg.repeat_getter do result.getter_values[i]=getfifo()end
 result.probe_after=state();dump('probe-after.fullram',ram());dump('probe-after.vram',vram());return true
end)
for i,pc in ipairs(cfg.read_points)do
 handles[#handles+1]=PCSX.addBreakpoint(pc,'Exec',4,'ordered GP0 result',function()
  result.reads[i]={pc=tonumber(regs.pc),cycles=tonumber(PCSX.getCPUCycles()),word=tonumber(regs.GPR.r[22]),fifo=getfifo()};return true
 end)
end
if cfg.kind=='dma'then
 handles[#handles+1]=PCSX.addBreakpoint(0x1f8010a8,'Write',4,'readback starting SW gate',function(a,w,cause)
  result.pre=state();result.live_status_before=tonumber(regs.GPR.r[20]);result.live_status_after=tonumber(regs.GPR.r[21]);dump('pre.fullram',ram());dump('pre.vram',vram())
  local token=tostring(regs.pc)..':'..tostring(PCSX.getCPUCycles())
  local f1=getfifo();local f2=getfifo();local fifo={ok=f1.ok and f2.ok,value=f1.value,confirm=f2.value,token=token,confirm_token=token}
  if cfg.build_kind~='getter'then
   -- Trusted only for a self-authored, finite control fixture. Never production F evidence.
   fifo={ok=true,value=cfg.fifo_bytes,confirm=cfg.fifo_bytes,token=token,confirm_token=token};result.fifo_source='fixture_expected_only'
  else result.fifo_source='native_readonly_getter'end
  result.natural_fifo=f1;result.natural_fifo_confirm=f2
  if cfg.injection=='unknown'then fifo=nil elseif cfg.injection=='error'then fifo.ok=false elseif cfg.injection=='stale'then fifo.token='artificial_old'elseif cfg.injection=='changed'then fifo.confirm=fifo.value+4 end
  local obs={enabled=guard:isEnabled(),width=tonumber(w),address=tonumber(a),cause=tostring(cause),opcode=u32(regs.pc),pending=tonumber(regs.GPR.r[9]),dpcr_enabled=bit.band(u32(0x1f8010f0),0x800)~=0,mode_ok=true,bcr=u32(0x1f8010a4),madr=u32(0x1f8010a0),fifo=fifo,token=token,protected=cfg.protected}
  local ok,decision=Gate.check(obs);result.observation=obs;result.allowed=ok;result.decision=decision
  -- Out-of-band fixture safety fuse: never start any planned rejection even if gate regresses.
  if ok~=cfg.expected_allow then result.gate_expectation_mismatch=true;finish('safety_fuse');return true end
  if not ok then finish('pre_sw');return true end
  return true
 end)
 handles[#handles+1]=PCSX.addBreakpoint(0,'Write',2097152,'DMA full RAM audit',function(a,w,cause)
  if cause=='DMA channel 2 write'then result.native_dma_writes[#result.native_dma_writes+1]={address=tonumber(a),width=tonumber(w),cause=cause,pc=tonumber(regs.pc)}end
  return true
 end)
end
handles[#handles+1]=PCSX.addBreakpoint(cfg.end_pc,'Exec',4,'fixture end before marker',function()
 result.live_status_before=tonumber(regs.GPR.r[20]);result.live_status_after=tonumber(regs.GPR.r[21]);finish('end');return true
end)
dump('armed.json',{initial_pc=tonumber(regs.pc),initial_cycles=tonumber(PCSX.getCPUCycles()),no_disc=true,all_self_authored=true})
collectgarbage('collect');PCSX.resumeEmulator()
