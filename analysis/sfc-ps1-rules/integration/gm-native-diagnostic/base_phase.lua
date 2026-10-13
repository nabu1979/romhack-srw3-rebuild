-- SPDX-License-Identifier: MIT
-- Natural boot or deferred restoration of its private snapshot. No RAM/register writes.
local root=assert(os.getenv('PS1_PHASE_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
local frame=0;local ready=cfg.natural or false;local seq=0;local groups={};local pointCounts={};local vm={count=0,min=0xffffffff,max=0,buffer_count=0};local captures=0
phase_bps={};phase_listeners={};local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local ranges={{'pointer_unit',0x8013bd28,4},{'pointer_state',0x8013bd3c,4},{'pointer_scenario',0x8013bd40,4},{'main_pool',0x8019141c,0x2ebe4},{'save_input',0x801c0000,0x1e80},{'save_output',0x801c6000,0x1e80},{'result_side0_d4',0x8013c114,2},{'result_side1_d4',0x8013c10c,2},{'result_special',0x80157428,4}}
local function q(s)return '"'..tostring(s):gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"' end
local function emit(kind,fields)
 seq=seq+1;local p=tonumber(mem:readU32At(0x8013bd3c));local selector=-1
 if p>=0x80000000 and p<0x80200000 then selector=tonumber(mem:readU8At(p+0x12)) end
 local f=assert(io.open(root..'/events.jsonl','a'));f:write(string.format('{"seq":%d,"frame":%d,"cycles":%.0f,"kind":%s,"pc":%u,"state_pointer":%u,"scenario_pointer":%u,"selector":%d%s}\n',seq,frame,tonumber(PCSX.getCPUCycles()),q(kind),tonumber(regs.pc),p,tonumber(mem:readU32At(0x8013bd40)),selector,fields or ''));f:close()
end
local function capture(name,save)
 local ss=PCSX.GPU.takeScreenShot();local f=assert(io.open(root..'/'..name..'.pixels','wb'));f:write(tostring(ss.data));f:close()
 f=assert(io.open(root..'/'..name..'.json','w'));f:write(string.format('{"width":%d,"height":%d,"bpp":%d,"frame":%d,"pc":%u}\n',tonumber(ss.width),tonumber(ss.height),tonumber(ss.bpp),frame,tonumber(regs.pc)));f:close()
 for _,r in ipairs(ranges) do f=assert(io.open(root..'/'..name..'-'..r[1]..'.range','wb'));f:write(ffi.string(PCSX.getMemPtr()+bit.band(r[2],0x1fffff),r[3]));f:close() end
 if save then f=assert(io.open(root..'/'..name..'.snapshot','wb'));f:write(tostring(PCSX.createSaveState()));f:close() end
end
local function finish()
 capture('final',true);local f=assert(io.open(root..'/writers.jsonl','w'))
 for _,g in pairs(groups) do f:write(string.format('{"region":%s,"cause":%s,"pc":%u,"ra":%u,"first_sample_u32":%u,"last_sample_u32":%u,"width":%u,"count":%u,"first_address":%u,"last_address":%u,"min_address":%u,"max_address":%u,"first_frame":%d,"last_frame":%d}\n',q(g.name),q(g.cause),g.pc,g.ra,g.value,g.lastvalue,g.width,g.count,g.first,g.last,g.min,g.max,g.ff,g.lf)) end;f:close()
 f=assert(io.open(root..'/vm-summary.json','w'));f:write(string.format('{"count":%u,"min_script_pc":%u,"max_script_pc":%u,"buffer_range_count":%u}\n',vm.count,vm.min,vm.max,vm.buffer_count));f:close();emit('slice_complete');PCSX.quit(0)
end
for _,r in ipairs(ranges) do
 phase_bps[#phase_bps+1]=PCSX.addBreakpoint(r[2],'Write',r[3],r[1],function(addr,width,cause)
  if not ready then return true end
  local pc=tonumber(regs.pc);local ra=tonumber(regs.GPR.n.ra);local value=tonumber(mem:readU32At(r[2]));local k=r[1]..'|'..cause..'|'..pc..'|'..width..'|'..ra;local g=groups[k]
  if not g then g={name=r[1],cause=cause,pc=pc,ra=ra,value=value,lastvalue=value,width=width,count=0,first=addr,last=addr,min=addr,max=addr,ff=frame,lf=frame};groups[k]=g end
  g.count=g.count+1;g.lastvalue=value;g.last=addr;g.min=math.min(g.min,addr);g.max=math.max(g.max,addr+width-1);g.lf=frame
  return true
 end)
end
for _,p in ipairs({{0x80054274,'original_entry'},{0x800688d0,'main_entry'},{0x80068934,'main_clear'},{0x800b2198,'scenario_read'},{0x800c2ff8,'state_reset'},{0x8006c9c0,'save_pack'},{0x8006c1bc,'load_read'},{0x8006c5a4,'unpack'}}) do
 phase_bps[#phase_bps+1]=PCSX.addBreakpoint(p[1],'Exec',4,p[2],function()
  if ready then pointCounts[p[2]]=(pointCounts[p[2]] or 0)+1;if pointCounts[p[2]]<=30 then emit(p[2],string.format(',"a0":%u,"ra":%u',tonumber(regs.GPR.n.a0),tonumber(regs.GPR.n.ra))) end end
  return true
 end)
end
phase_bps[#phase_bps+1]=PCSX.addBreakpoint(0x80069d30,'Exec',4,'script PC range only',function()
 if ready then local p=tonumber(regs.GPR.n.v0);vm.count=vm.count+1;vm.min=math.min(vm.min,p);vm.max=math.max(vm.max,p);if p>=0x8019141c and p<0x801c0000 then vm.buffer_count=vm.buffer_count+1 end end
 return true
end)
phase_listeners[#phase_listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()ready=true;frame=0;emit('snapshot_restored');capture('initial',false)end)
phase_listeners[#phase_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if not ready then if not phase_load_requested then phase_load_requested=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ')) end;return end;frame=frame+1
 for _,a in ipairs(cfg.actions) do if frame==a.frame then if a.down then pad.setOverride(B[a.button]) else pad.clearOverride(B[a.button]) end;emit('controller',',"button":'..q(a.button)..',"down":'..tostring(a.down)) end end
 if frame%300==0 then emit('sample');capture(string.format('frame-%04d',frame),false) end
 if frame>=cfg.frames then finish() end
end)
emit('observer_armed')
