-- SPDX-License-Identifier: MIT
-- This program writes only this process's self-authored fixture RAM/registers.
local root=assert(os.getenv('FIXTURE_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit')
local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile();local ptr=PCSX.getMemPtr()
local initial_state={pc=tonumber(regs.pc),cycles=tonumber(PCSX.getCPUCycles())}
local handles={};fixture_handles=handles
local function json(v)
 if type(v)=='table' then local a={};for k,x in pairs(v)do a[#a+1]=json(tostring(k))..':'..json(x)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 if type(v)=='string'then return '"'..v:gsub('[%z\1-\31\\"]',function(c)return string.format('\\u%04x',c:byte())end)..'"'end
 if type(v)=='number'then return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 return 'null'
end
local function dump(name,data)local f=assert(io.open(root..'/'..name,'wb'));f:write(type(data)=='string'and data or json(data)..'\n');f:close()end
local function bytes(a,n)return ffi.string(ptr+a,n)end
local function u32(a)return tonumber(mem:readU32At(a))end
local function snapshot()
 return {pc=tonumber(regs.pc),chcr=u32(cfg.mode=='gpu_native_pause'and 0x1f8010a8 or 0x1f8010e8),madr=u32(cfg.mode=='gpu_native_pause'and 0x1f8010a0 or 0x1f8010e0),bcr=u32(cfg.mode=='gpu_native_pause'and 0x1f8010a4 or 0x1f8010e4),dpcr=u32(0x1f8010f0),marker=u32(0x80000000+cfg.marker),cycles=tonumber(PCSX.getCPUCycles())}
end
assert(PCSX.settings.emulator.Debug.Debug and not PCSX.settings.emulator.Dynarec and not PCSX.settings.emulator['8Megs'])
assert(not PCSX.settings.emulator.Debug.PCdrv and not PCSX.settings.emulator.FastBoot)
if cfg.mode=='events' then
 local events={};local registered={}
 for _,name in ipairs({'ExecutionFlow::Pause','ExecutionFlow::Reset','ExecutionFlow::Run','ExecutionFlow::SaveStateLoaded','ExecutionFlow::ShellReached'})do
  local ok,h=pcall(PCSX.Events.createEventListener,name,function()events[#events+1]={name=name,pc=tonumber(regs.pc),cycles=tonumber(PCSX.getCPUCycles())}end)
  registered[name]=ok;if ok then handles[#handles+1]=h end
 end
 PCSX.pauseEmulator();local initial_pause_events=#events;PCSX.softResetEmulator();PCSX.hardResetEmulator();PCSX.resumeEmulator();PCSX.pauseEmulator()
 PCSX.nextTick(function()dump('result.json',{initial_state=initial_state,initial_pause_events=initial_pause_events,registered=registered,events=events,final_pc=tonumber(regs.pc),final_cycles=tonumber(PCSX.getCPUCycles()),guest_instructions_executed=0});PCSX.quit(0)end)
 return
end
PCSX.pauseEmulator()
ffi.fill(ptr+cfg.target,cfg.length,0xa5);ffi.fill(ptr+cfg.marker,4,0)
for i,w in ipairs(cfg.code)do ffi.cast('uint32_t*',ptr+bit.band(cfg.base,0x1fffff))[i-1]=w end
for i=0,33 do regs.GPR.r[i]=0 end
regs.CP0.r[12]=0;regs.pc=cfg.base
if cfg.mode=='gpu_native_pause' then
 local p=ffi.cast('uint32_t*',ptr+cfg.target);p[0]=0x020000ff;p[1]=0;p[2]=0x00010010
end
if cfg.mode=='range_exec' then
 ffi.fill(ptr+cfg.target-4,cfg.length+16,0)
 ffi.cast('uint32_t*',ptr+cfg.target+cfg.length)[0]=16*2^21+8 -- jr s0
end
local initial=bytes(cfg.target,cfg.length);dump('before.ram',initial)
if cfg.mode:find('pause')then dump('before.fullram',bytes(0,2097152))end
local result={initial_state=initial_state,mode=cfg.mode,callback_count=0,settings={debug=PCSX.settings.emulator.Debug.Debug,dynarec=PCSX.settings.emulator.Dynarec,ram8mb=PCSX.settings.emulator['8Megs'],fastboot=PCSX.settings.emulator.FastBoot,pcdrv=PCSX.settings.emulator.Debug.PCdrv}}
if cfg.mode=='range_data' or cfg.mode=='range_exec' then
 local expected={};for _,r in ipairs(cfg.expected)do assert(not expected[r.pc]);expected[r.pc]=r end
 local seen={};local events={};local mismatches={};local count=0
 local function check(kind,a,w,cause)
  local pc=tonumber(regs.pc);local r=expected[pc];count=count+1
  local e={pc=pc,kind=kind,address=tonumber(a),width=tonumber(w),cause=tostring(cause)};events[#events+1]=e
  if not r or r.kind~=kind or r.address~=tonumber(a) or r.width~=tonumber(w) or cause~='Lua Breakpoint' or seen[pc]then mismatches[#mismatches+1]=e end
  seen[pc]=true;return true
 end
 for _,kind in ipairs(cfg.mode=='range_data' and {'Read','Write'}or{'Exec'})do
  handles[#handles+1]=PCSX.addBreakpoint(cfg.target,kind,cfg.length,'range '..kind,function(a,w,cause)return check(kind,a,w,cause)end)
 end
 handles[#handles+1]=PCSX.addBreakpoint(cfg.end_pc,'Exec',4,'range end',function()
  PCSX.pauseEmulator()
  PCSX.nextTick(function()
   local missing={};for pc,r in pairs(expected)do if not seen[pc]then missing[#missing+1]=r end end
   result.callback_count=count;result.expected_count=#cfg.expected;result.actual_count=count;result.missing=missing;result.mismatches=mismatches;result.negative_access_count=#cfg.negative
   result.pass=count==#cfg.expected and #missing==0 and #mismatches==0;result.final_pc=tonumber(regs.pc)
   result.handles_enabled=true;for _,h in ipairs(handles)do result.handles_enabled=result.handles_enabled and h:isEnabled()end
   local f=assert(io.open(root..'/accesses.jsonl','wb'));for _,e in ipairs(events)do f:write(json(e)..'\n')end;f:close()
   dump('after.ram',bytes(cfg.target,cfg.length));dump('result.json',result);PCSX.quit(result.pass and 0 or 8)
  end);return true
 end)
 dump('armed.json',{pc=tonumber(regs.pc),expected_count=#cfg.expected,settings=result.settings})
 collectgarbage('collect');PCSX.resumeEmulator();return
end
local stopped=false
local function stop(a,w,cause)
 if stopped then return true end;stopped=true;result.callback_count=result.callback_count+1
 result.callback={address=tonumber(a),width=tonumber(w),cause=tostring(cause),state=snapshot()}
 dump('callback.ram',bytes(cfg.target,cfg.length));dump('callback.fullram',bytes(0,2097152))
 if cfg.mode=='gpu_native_pause' then dump('callback.vram',tostring(PCSX.GPU.getVRAM()))end
 PCSX.pauseEmulator()
 PCSX.nextTick(function()
  result.after=snapshot()
  if cfg.mode=='gpu_native_pause' then dump('after.vram',tostring(PCSX.GPU.getVRAM()))end
  result.handles_enabled=true;for _,h in ipairs(handles)do result.handles_enabled=result.handles_enabled and h:isEnabled()end
  dump('after.ram',bytes(cfg.target,cfg.length));dump('after.fullram',bytes(0,2097152))
  result.target_unchanged=bytes(cfg.target,cfg.length)==initial
  result.marker_unchanged=result.after.marker==0
  result.pc_stable=result.after.pc==result.callback.state.pc
  dump('result.json',result);print('FIXTURE_DONE '..cfg.mode);PCSX.quit(0)
 end)
 return true
end
if cfg.mode=='chcr_pre_pause'then
 handles[#handles+1]=PCSX.addBreakpoint(0x1f8010e8,'Write',4,'CHCR pre-SW fixture',stop)
elseif cfg.mode=='otc_native_pause'then
 handles[#handles+1]=PCSX.addBreakpoint(cfg.target-4,'Write',cfg.length+4,'OTC callback fixture',stop)
elseif cfg.mode=='gpu_native_pause'then
 dump('before.vram',tostring(PCSX.GPU.getVRAM()))
 handles[#handles+1]=PCSX.addBreakpoint(cfg.target,'Read',12,'GPU pretransfer native callback',stop)
else error('unsupported mode')end
handles[#handles+1]=PCSX.addBreakpoint(cfg.end_pc,'Exec',4,'unexpected end',function()PCSX.pauseEmulator();dump('unexpected-end.json',snapshot());PCSX.quit(7);return true end)
dump('armed.json',{pc=tonumber(regs.pc),start_pc=cfg.start_pc,settings=result.settings,no_disc=true})

collectgarbage('collect');PCSX.resumeEmulator()
