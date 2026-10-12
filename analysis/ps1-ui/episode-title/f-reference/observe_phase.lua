-- SPDX-License-Identifier: MIT
-- F-specific bounded natural observation. Only reads game state; controller actions explicit.
local root=assert(os.getenv('PS1_PHASE_RUN'));local cfg=dofile(root..'/config.lua')
local bit=require('bit');local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON;local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
local stop_pending=false;local ready=cfg.natural;local frame=0;local seq=0;local groups={};local lastkey='';f_bps={};f_listeners={}
local function u32(a)return tonumber(mem:readU32At(a))end
local function u8(a)return tonumber(mem:readU8At(a))end
local function emit(kind,fields)
 seq=seq+1;if seq>150000 then PCSX.quit(2);return end
 local st=u32(0x801451d8);local sel=0;local map=0;if st>=0x80010000 and st<0x80200000 then sel=u8(st+0x12);map=u8(st+0x10)end
 local f=assert(io.open(root..'/events.jsonl','a'));f:write(string.format('{"seq":%d,"frame":%d,"kind":"%s","cpu_pc":%u,"vm_argument_pc":%u,"vm_opcode":%u,"selector":%u,"map":%u%s}\n',seq,frame,kind,tonumber(regs.pc),u32(0x80145410),u32(0x80145414),sel,map,string.format(',"map_flags":%u,"event_continuation":%u',u32(0x8014a610),u32(0x801476f8))..(fields or '')));f:close()
end
local function capture(name,save)
 local ss=PCSX.GPU.takeScreenShot();local f=assert(io.open(root..'/'..name..'.pixels','wb'));f:write(tostring(ss.data));f:close()
 f=assert(io.open(root..'/'..name..'.json','w'));f:write(string.format('{"width":%d,"height":%d,"bpp":%d,"frame":%d}\n',tonumber(ss.width),tonumber(ss.height),tonumber(ss.bpp),frame));f:close()
 if save then f=assert(io.open(root..'/'..name..'.snapshot','wb'));f:write(tostring(PCSX.createSaveState()));f:close()end
end
local function bp(a,name,cb)f_bps[#f_bps+1]=PCSX.addBreakpoint(a,'Exec',4,name,function()if ready then cb()end;return true end)end
bp(0x80068374,'F VM dispatch',function()
 local p=u32(0x80145410);local op=u32(0x80145414);local key=p..':'..op
 if p==0x80010a56 then stop_pending=true;emit('first_map_command_loop')end
 if key~=lastkey then lastkey=key;emit('vm_dispatch',string.format(',"a0_byte":%u,"a1_byte":%u,"a2_byte":%u,"a3_byte":%u',u8(p),u8(p+1),u8(p+2),u8(p+3)))end
end)
for _,x in ipairs({{0x80085330,'map_load'},{0x800c7590,'scenario_yield'},{0x800c8c68,'save_event_continuation'},{0x800680f0,'root_script_start'},{0x800b7680,'common_script_call'}})do
 bp(x[1],x[2],function()emit(x[2],string.format(',"a0":%u,"a1":%u,"a2":%u,"a3":%u',tonumber(regs.GPR.n.a0),tonumber(regs.GPR.n.a1),tonumber(regs.GPR.n.a2),tonumber(regs.GPR.n.a3)))end)
end
f_listeners[#f_listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()ready=true;frame=0;emit('snapshot_restored');capture('initial',false)end)
f_listeners[#f_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 if not ready then if not f_restore then f_restore=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ'))end;return end
 frame=frame+1
 for _,a in ipairs(cfg.actions or {})do if a.frame==frame then if a.down then pad.setOverride(B[a.button]) else pad.clearOverride(B[a.button])end;emit('controller',string.format(',"button":"%s","down":%s',a.button,tostring(a.down)))end end
 if frame%150==0 then capture(string.format('frame-%04d',frame),false)end
 if frame>=cfg.frames or stop_pending then capture('final',true);emit('complete');PCSX.quit(0)end
end)
