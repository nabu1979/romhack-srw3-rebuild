-- SPDX-License-Identifier: MIT
-- Host observation and fail-stop glue. No emulated-memory/register edits.
local root=assert(os.getenv('PHASE66_RUN'))
local cfg=dofile(root..'/native-config.lua')
local regs,mem=PCSX.getRegisters(),PCSX.getMemoryAsFile()
local frame,seq,ready,stopped=0,0,cfg.natural,false
local handles={breakpoints={},listeners={}};phase66_glue_handles=handles
local function json(x)
 if type(x)=='table' then local a={};for k,v in pairs(x)do a[#a+1]=json(tostring(k))..':'..json(v)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 if type(x)=='string'then return '"'..x:gsub('[%z\1-\31\\"]',function(c)if c=='\\'then return '\\\\'elseif c=='"'then return '\\"'else return string.format('\\u%04x',c:byte())end end)..'"'end
 if type(x)=='number'then assert(x==x and x~=math.huge and x~=-math.huge);return string.format('%.0f',x)end
 if type(x)=='boolean'then return tostring(x)end
 return 'null'
end
local function write_json(name,data)local f=assert(io.open(root..'/'..name,'w'));f:write(json(data)..'\n');f:close()end
local function emit(kind,data)
 seq=seq+1;data=data or {};data.kind=kind;data.seq=seq;data.frame=frame;data.pc=tonumber(regs.pc);data.cycles=tonumber(PCSX.getCPUCycles())
 local f=assert(io.open(root..'/native-events.jsonl','a'));f:write(json(data)..'\n');f:close()
end
local native
local function state()return native and native.summary()or{}end
local function stop(reason,detail)
 if stopped then return end
 stopped=true;PCSX.pauseEmulator()
 emit('diagnostic_stop',{reason=reason,detail=detail or{},state=state(),before_instruction=true})
 write_json('stop.json',{reason=reason,detail=detail or{},state=state(),pc=tonumber(regs.pc),frame=frame})
 local f=assert(io.open(root..'/stop.ram','wb'));f:write(tostring(mem:readAt(2097152,0x80000000)));f:close()
 local ss=PCSX.GPU.takeScreenShot();f=assert(io.open(root..'/stop.pixels','wb'));f:write(tostring(ss.data));f:close()
 write_json('stop.screen.json',{width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),frame=frame})
 PCSX.quit(71)
end
native=dofile(assert(cfg.module_path)).install(cfg,emit,stop)
handles.listeners[#handles.listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()
 ready=true;frame=0
end)
local display_count=0
local function display_state()
 local out={};for _,a in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278})do
  out[string.format('%08X',a)]={hp=tonumber(mem:readU16At(a+14)),max_hp=tonumber(mem:readU16At(a+16))}
 end
 out.queue=tonumber(mem:readU16At(0x80157428));out.result0_remaining=tonumber(mem:readU16At(0x8013C114));out.result1_remaining=tonumber(mem:readU16At(0x8013C10C));return out
end
if cfg.stage=='resource' then
 for _,spec in ipairs({{0x80064578,'enqueue_entry'},{0x8006468C,'enqueue_return'},{0x800D0CE0,'display_hp_store_before'},{0x800D0CE8,'display_hp_store_after'}})do
  local pc,label=spec[1],spec[2]
  handles.breakpoints[#handles.breakpoints+1]=PCSX.addBreakpoint(pc,'Exec',4,'phase66_'..label,function()
   if not ready or stopped then return true end
   local ok,err=pcall(function()
    assert(tonumber(mem:readU32At(pc))==cfg.code_words[pc],'display_opcode_mismatch')
    display_count=display_count+1;assert(display_count<=10000,'display_event_cap')
    emit('display_point',{label=label,display=display_state()})
   end)
   if not ok then stop('display_observer_error',{error=tostring(err)})end
   return true
  end)
 end
end
handles.listeners[#handles.listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if not ready or stopped then return end
 frame=frame+1
 if frame>=cfg.frames then write_json('observer-state.json',state());emit('native_slice_complete',{state=state(),display=cfg.stage=='resource'and display_state()or nil})end
end)
emit('native_observer_armed',{natural=cfg.natural,stage=cfg.stage,previous_state=cfg.previous_state or{}})
dofile(assert(cfg.base_observer))
