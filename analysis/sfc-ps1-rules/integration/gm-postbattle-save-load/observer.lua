-- SPDX-License-Identifier: MIT
-- Read-only postbattle resource/code observation and fail-stop wrapper.
-- Controller replay/snapshot continuity use the existing phase trace unchanged.
local root=assert(os.getenv('PS1_PHASE_RUN'));local cfg=dofile(root..'/config.lua')
local regs,mem=PCSX.getRegisters(),PCSX.getMemoryAsFile()
local frame,ready,stopped=0,cfg.natural,false
local counts={damage_entries=0,prediction_entries=0,actual_entries=0,commit_entries=0}
local handles={breakpoints={},listeners={}};postbattle_handles=handles
local function json(x)
 if type(x)=='table' then local a={};for k,v in pairs(x)do a[#a+1]=json(tostring(k))..':'..json(v)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 if type(x)=='string'then return '"'..x:gsub('[%z\1-\31\\"]',function(c)if c=='\\'then return '\\\\'elseif c=='"'then return '\\"'else return string.format('\\u%04x',c:byte())end end)..'"'end
 if type(x)=='number'then return string.format('%.0f',x)end
 if type(x)=='boolean'then return tostring(x)end
 return 'null'
end
local function write(name,x)local f=assert(io.open(root..'/'..name,'w'));f:write(json(x)..'\n');f:close()end
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function read_state()
 local out={frame=frame,pc=tonumber(regs.pc),counts=counts,units=u32(0x8013BD28),raw=u32(0x8013BD34),state=u32(0x8013BD3C),fixed={}}
 if out.units==0x8019A218 and out.raw==0x8019AC28 and out.state==0x8019B9C0 then
  for _,unit in ipairs({7,62})do local ri=u8(out.units+16*unit+2);local a=out.raw+30*ri;out.fixed[tostring(unit)]={unit_index=unit,raw_index=ri,robot_id=u16(a),hp=u16(a+22),en=u16(a+24)}end
  out.fixed['7'].ammo=u8(out.state+266+7*18+1)
 end
 local n=0;for pc,v in pairs(cfg.code_words)do if u32(pc)~=v then n=n+1 end end
 out.code_mismatch_count=n;return out
end
local function capture(name)
 write(name..'-resources.json',read_state())
 local f=assert(io.open(root..'/'..name..'.ram','wb'));f:write(tostring(mem:readAt(2097152,0x80000000)));f:close()
end
local function stop(reason)
 if stopped then return end;stopped=true;PCSX.pauseEmulator()
 write('stop.json',{reason=reason,frame=frame,pc=tonumber(regs.pc),before_instruction=true,counts=counts})
 capture('stop');local ss=PCSX.GPU.takeScreenShot();local f=assert(io.open(root..'/stop.pixels','wb'));f:write(tostring(ss.data));f:close()
 write('stop.screen.json',{width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),frame=frame})
 PCSX.quit(71)
end
local function hook(pc,name,fn)handles.breakpoints[#handles.breakpoints+1]=PCSX.addBreakpoint(pc,'Exec',4,name,function()if ready and not stopped then fn()end;return true end)end
hook(0x8007B598,'phase67_damage_entry',function()
 counts.damage_entries=counts.damage_entries+1
 if tonumber(regs.GPR.n.ra)==0x80095284 then counts.actual_entries=counts.actual_entries+1;stop('new_actual_damage_outside_scope')
 else counts.prediction_entries=counts.prediction_entries+1 end
end)
hook(0x800957A8,'phase67_commit_entry',function()counts.commit_entries=counts.commit_entries+1;stop('new_combat_commit_outside_scope')end)
hook(0x800688D0,'phase67_loaded_code',function()if read_state().code_mismatch_count~=0 then stop('guest_code_identity_mismatch')end end)
handles.listeners[#handles.listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()
 ready=true;frame=0;capture('initial');if read_state().code_mismatch_count~=0 then stop('snapshot_guest_code_identity_mismatch')end
end)
handles.listeners[#handles.listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if not ready or stopped then return end;frame=frame+1
 if frame>=cfg.frames then capture('final')end
end)
dofile(assert(cfg.base_observer))
