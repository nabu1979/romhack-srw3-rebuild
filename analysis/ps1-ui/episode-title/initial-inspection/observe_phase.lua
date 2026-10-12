-- SPDX-License-Identifier: MIT
-- Bounded episode-title observation: deferred natural snapshot restore, no writes.
local root=assert(os.getenv('PS1_PHASE_RUN')); local cfg=dofile(root..'/config.lua')
local ffi=require('ffi'); local bit=require('bit'); local regs=PCSX.getRegisters(); local mem=PCSX.getMemoryAsFile()
local ready=false; local frame=0; local seq=0; local groups={}; title_bps={}; title_listeners={}
local function u32(a)return tonumber(mem:readU32At(a))end
local function u8(a)return tonumber(mem:readU8At(a))end
local function emit(kind,fields)
 seq=seq+1;local f=assert(io.open(root..'/events.jsonl','a'))
 f:write(string.format('{"seq":%d,"frame":%d,"cycles":%.0f,"kind":"%s","cpu_pc":%u,"vm_argument_pc":%u,"vm_opcode":%u,"selector":%u,"audio_flag":%u,"audio_state":%u,"audio_pending":%u%s}\n',seq,frame,tonumber(PCSX.getCPUCycles()),kind,tonumber(regs.pc),u32(0x8013bf78),u32(0x8013bf7c),u8(0x8019b9d2),u8(0x801565f9),u32(0x80150d50),u32(0x80150d54),fields or ''));f:close()
end
local function capture(name,save)
 local ss=PCSX.GPU.takeScreenShot();local f=assert(io.open(root..'/'..name..'.pixels','wb'));f:write(tostring(ss.data));f:close()
 f=assert(io.open(root..'/'..name..'.json','w'));f:write(string.format('{"width":%d,"height":%d,"bpp":%d,"frame":%d}\n',tonumber(ss.width),tonumber(ss.height),tonumber(ss.bpp),frame));f:close()
 if save then f=assert(io.open(root..'/'..name..'.snapshot','wb'));f:write(tostring(PCSX.createSaveState()));f:close() end
end
local function group(label)
 local p=u32(0x8013bf78);local k=label..':'..p;local g=groups[k]
 if not g then g={label=label,p=p,first=frame,last=frame,count=0};groups[k]=g;emit(label..'_first') end
 g.count=g.count+1;g.last=frame
end
local function bp(a,name,cb) title_bps[#title_bps+1]=PCSX.addBreakpoint(a,'Exec',4,name,function()if ready then cb()end;return true end)end
bp(0x80069d30,'selected VM fetch',function()
 local p=tonumber(regs.GPR.n.v0)
 if (p>=0x801c1824 and p<=0x801c1836) or p==0x80010c8c or p==0x80010cc8 then emit('selected_vm_fetch',string.format(',"fetch_pc":%u,"fetch_opcode":%u',p,u8(p))) end
end)
bp(0x800dd0d8,'title animation wait',function()if u32(0x8013bf78)>=0x801c1800 and u32(0x8013bf78)<0x801c1840 then group('title_signal_wait')end end)
bp(0x800a5bdc,'selector title voice',function()emit('title_voice_handler')end)
bp(0x80055410,'selected sound enqueue',function()local a=tonumber(regs.GPR.n.a0);if a==0x0d017001 then emit('title_sound_enqueue',string.format(',"command":%u',a))end end)
bp(0x800dcf70,'audio completion wait',function()if u32(0x8013bf78)>=0x801c1800 and u32(0x8013bf78)<0x801c1840 then group('title_audio_wait')end end)
bp(0x800dcfac,'audio wait passes',function()if u32(0x8013bf78)>=0x801c1800 and u32(0x8013bf78)<0x801c1840 then emit('title_audio_wait_pass')end end)
bp(0x80086244,'map loader',function()emit('map_loader')end)
bp(0x800c73ac,'placement builder',function()group('placement_builder')end)
bp(0x800c61ec,'existing placement',function()group('existing_placement')end)
title_listeners[#title_listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()ready=true;frame=0;emit('snapshot_restored');capture('initial',false)end)
title_listeners[#title_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if not ready then if not title_restore_requested then title_restore_requested=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ'))end;return end
 frame=frame+1
 if frame==60 or frame==120 or frame==180 or frame==240 or frame==300 or frame==450 or frame==600 or frame==900 then capture(string.format('frame-%04d',frame),false)end
 if frame>=cfg.frames then
  capture('final',true);for _,g in pairs(groups)do emit('exec_summary',string.format(',"label":"%s","argument_pc":%u,"first_frame":%d,"last_frame":%d,"count":%d',g.label,g.p,g.first,g.last,g.count))end
  emit('complete');PCSX.quit(0)
 end
end)
