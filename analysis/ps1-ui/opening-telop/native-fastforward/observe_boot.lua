-- SPDX-License-Identifier: MIT
-- Read-only cold-disc observer. Only scheduled pad overrides change external input. No snapshot restore, RAM install, CPU register write, or PC write.
local root=assert(os.getenv('PS1_TELOP_ROOT'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters()
local ram=ffi.cast('uint8_t*',PCSX.getMemPtr());local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local logical=0;local inner=0;local skip_active=false;local draw_calls=0;local frame=0;local tick=0;local seq=0;local ready=true;local scoped=false;local finished=false;local patched=false;local registered=false;local cleared=nil;local voices=0;local input_hits=0
local states=assert(io.open(root..'/logical.bin','wb'));local objects=assert(io.open(root..'/objects.bin','wb'));local draws=assert(io.open(root..'/draws.bin','wb'));local flows=assert(io.open(root..'/flow.bin','wb'));local consumers={};local base=cfg.base;local events=assert(io.open(root..'/events.jsonl','w'));local visual=assert(io.open(root..'/visual.bin','wb'))
telop_bps={};telop_listeners={}
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function g(n)return tonumber(regs.GPR.n[n])end
local callee_names={'s0','s1','s2','s3','s4','s5','s6','s7','gp','sp','s8','ra'}
local entry=nil;local starts=0;local returns={};local cold_fast_started=false;local cold_fast_released=false;local exe_loaded=false
local function preserved()local r={};for _,n in ipairs(callee_names)do r[n]=g(n)end;return r end
local function encode(v)
 if type(v)=='number' then return string.format('%.0f',v) end
 if type(v)=='boolean' then return tostring(v) end
 if type(v)=='string' then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"' end
 if type(v)=='table' then local out={};for k,x in pairs(v)do out[#out+1]=encode(tostring(k))..':'..encode(x)end;table.sort(out);return '{'..table.concat(out,',')..'}'end
 return 'null'
end
local function bgm()return {bank=u8(0x801565f8),state=u8(0x801565fb),sequence=u16(0x801565fc),soundbank=u16(0x801565fe),left=u16(0x801565f4),right=u16(0x801565f6)}end
local function emit(kind,extra)
 seq=seq+1;local obj={seq=seq,frame=frame,tick=tick,logical=logical,inner=inner,kind=kind,cycles=tonumber(PCSX.getCPUCycles()),cpu_pc=tonumber(regs.pc),vm_argument=u32(0x8013bf78),vm_opcode=u32(0x8013bf7c),vm_depth=u32(0x8013bf98),sp=g('sp'),task15=u32(0x8015bd6c),pad_pressed=u16(0x801557e2),pad_held=u16(0x801557e4),queue_count=u8(0x801565f9),cd_state=u32(0x80150d50),cd_pending=u32(0x80150d54),bgm=bgm()}
 if extra then for k,v in pairs(extra)do obj[k]=v end end
 events:write(encode(obj)..'\n');events:flush()
end
local function savebytes(name,data)local f=assert(io.open(root..'/'..name,'wb'));f:write(data);f:close()end
local function capture(name,snapshot)
 local ss=PCSX.GPU.takeScreenShot();savebytes(name..'.pixels',tostring(ss.data));savebytes(name..'.json',encode({frame=frame,tick=tick,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp)})..'\n')
 assert(not snapshot,'Cold observer never creates or loads snapshots')
end
local function guard_scene(apply)
 assert(not apply,'Cold boot must not install')
 for a,w in pairs(cfg.gates)do if a<cfg.code_start or a>=cfg.code_start+#cfg.native_code then assert(u32(a)==w,'Unmodified code gate')end end
 for i,v in ipairs(cfg.expected)do assert(u8(base+cfg.begin+i-1)==v,'Naturally loaded scenario window mismatch')end
 for i,v in ipairs(cfg.native_code)do assert(u8(cfg.code_start+i-1)==v,'Naturally loaded native callback mismatch')end
 savebytes('loaded-scene-block.bin',ffi.string(ram+bit.band(base+cfg.scene_block_begin,0x1fffff),cfg.scene_block_length))
 emit('boot_image_verified',{code_bytes=#cfg.native_code,scenario_window_bytes=#cfg.expected,scene_block_bytes=cfg.scene_block_length,cpu_register_writes=0,ram_writes=0})
 patched=true
end
local function finish(reason,code)
 if finished then return end;finished=true
 local ok,err=pcall(function()
  capture('final',false);savebytes('final.ram',ffi.string(ram,0x200000));visual:close();states:close();objects:close();draws:close();flows:close()
  emit('complete',{reason=reason,patched=patched,voice_requests=voices,input_hits=input_hits,logical_steps=logical,draw_calls=draw_calls,input_consumers=consumers});events:close()
 end)
 if not ok then print('TELOP FINISH ERROR '..tostring(err));PCSX.quit(3)else PCSX.quit(code or 0)end
end
local function safe(cb)local ok,err=pcall(cb);if not ok then print('TELOP ERROR '..tostring(err));if not finished then emit('observer_error',{error=tostring(err)});finish('observer_error',3)end end end
local function bp(a,name,cb)telop_bps[#telop_bps+1]=PCSX.addBreakpoint(a,'Exec',4,name,function()if ready and not finished then safe(cb)end;return true end)end
bp(0x80069d30,'bounded scene fetch',function()
 local p=g('v0')
 if p==base+0x3251 and not scoped then scoped=true;guard_scene(false);emit('opening_entry')end
 if not scoped then return end
 if (p>=base+0x3284 and p<=base+0x32b8) or p==base+0x3254 or p==base+0x3262 then emit('vm_fetch',{fetch=p,opcode=u8(p)})end
end)
bp(0x80069758,'task15 registration',function()
 if scoped and g('a0')==15 then
  emit(cleared and 'post_task15_registration' or 'task15_registration',{callback=g('a1'),ra=g('ra')})
  if not cleared and g('a1')==0x800e97ac then registered=true end
  if registered and not cleared and g('a1')==0 then cleared=frame end
 end
end)
bp(0x800e97ac,'opening display tick',function()if scoped and not cleared then
 if entry then error('Previous callback did not return')end
 tick=tick+1;inner=0;starts=0;entry=preserved()
 if entry.gp~=0x8013bcf0 or u32(entry.gp+0x370)~=u32(0x8013c060)then error('GP absolute alias contract')end
 emit('native_entry',{preserved=entry})
 if not returns[entry.ra]then local address=entry.ra;returns[address]=true;bp(address,'native caller return',function()
  if entry then local now=preserved();for _,n in ipairs(callee_names)do if now[n]~=entry[n]then error('Native saved register '..n)end end
   emit('native_return',{preserved=now,update_entries=starts});entry=nil
  end
 end)end
end end)
bp(cfg.labels.update_begin,'native update entry',function()if entry and not cleared then
 starts=starts+1;if starts>2 then error('Native update entry bound')end
 if g('sp')~=entry.sp-32 or u32(g('sp')+24)~=entry.ra or u32(g('sp')+28)~=entry.s2 then error('Native frame lifetime')end
 emit('native_update_entry',{entry_index=starts,used=g('s2'),saved_ra=u32(g('sp')+24),saved_s2=u32(g('sp')+28)})
end end)
bp(0x800eaee4,'opening signal writer',function()if scoped and not cleared then emit('signal_write',{signal=g('v0'),visual_pointer=g('v1'),subthread_record=u32(0x8013c058)})end end)
bp(0x800ef868,'opening signal reader',function()if scoped and not cleared then local p=g('v1');local s=u32(p+0xa28);if s~=0 then emit('signal_read',{signal=s})end end end)
bp(0x800ea778,'opening input match',function()
 if scoped and not cleared and g('a0')==0x820 and bit.band(g('v0'),0x820)~=0 then input_hits=input_hits+1;skip_active=true;emit('input_match',{effective_input=g('v0'),mask=g('a0')})end
end)
bp(0x800dcf28,'voice handler',function()if scoped then emit('voice_handler')end end)
bp(0x800dd070,'voice stop handler',function()if scoped then emit('voice_stop_handler')end end)
bp(0x80055410,'sound enqueue',function()
 if scoped then local c=g('a0');if c>=0x0d017a01 and c<=0x0d017a06 then voices=voices+1 end;emit('sound_enqueue',{command=c,ra=g('ra')})end
end)
bp(0x80069d60,'shared original return branch',function()
 if scoped then local p=u32(0x8013bf78);for i=0,5 do if p==base+0x328a+8*i then emit('case_return',{clip=i+1,branch_argument=p,ra=g('ra')})end end end
end)
bp(0x80069af4,'local handler return',function()
 if scoped then local p=u32(0x8013bf78)
  if (p>=base+0x3285 and p<=base+0x32b7) or (p==base+0x3269 and g('v0')~=0) then emit('vm_handler_return',{value=g('v0')})end
 end
end)
bp(0x80055d20,'sequence play',function()if scoped then emit('sequence_play',{a0=g('a0'),a1=g('a1'),a2=g('a2')})end end)
bp(0x80055dc4,'sequence volume',function()if scoped then emit('sequence_volume',{a0=g('a0'),a1=g('a1'),a2=g('a2'),a3=g('a3')})end end)

local function packed32(v) return string.char(bit.band(v,255),bit.band(bit.rshift(v,8),255),bit.band(bit.rshift(v,16),255),bit.band(bit.rshift(v,24),255))end
local function bytes(a,n)
 if a<0x80000000 or a+n>0x80200000 then error('Bounded capture address')end
 return ffi.string(ram+bit.band(a,0x1fffff),n)
end
local function input_consumer(op,mask,source)
 local vp=u32(0x8013c064);local rec=u32(0x8013c058);local thread=(rec-vp-4)/16
 local key=op..':'..thread..':'..mask..':'..source
 consumers[key]=(consumers[key] or 0)+1
end
bp(0x800ea5c4,'subvm input opcode2',function()if scoped and not cleared then input_consumer(2,g('v1'),'pressed')end end)
bp(0x800ea778,'subvm input opcode6',function()if scoped and not cleared then input_consumer(6,g('a0'),'pressed')end end)
bp(0x800ea818,'subvm input opcode10',function()if scoped and not cleared then input_consumer(10,g('a0'),'held')end end)
bp(0x800ea390,'bounded subvm flow',function()
 if scoped and not cleared then local vp=u32(0x8013c064);local r=u32(0x8013c058);local th=(r-vp-4)/16
 flows:write(packed32(logical+1)..packed32(th)..packed32(u32(r))..packed32(u32(r+12)))end
end)
bp(cfg.labels.update_end,'bounded inner-update endpoint',function()
 if not scoped or cleared then return end
 inner=inner+1;logical=logical+1
 if inner>2 then error('More than two inner updates in one display callback')end
 local vp=u32(0x8013c064);local rp=u32(0x8013c004);local count=u32(rp+0x24);local op=u32(rp+0x2c)
 if count>256 then error('Object count bound')end
 local signal=u32(vp+0xa28)
 local hold=u16(0x801557e4);local press=u16(0x801557e2)
 local extra=cfg.mode=='candidate' and inner==1 and bit.band(hold,8)~=0 and signal==0 and not skip_active and bit.band(bit.bor(hold,press),0x820)==0
 states:write(packed32(frame)..packed32(tick)..packed32(logical)..packed32(inner)..bytes(vp,0xa2c))
 objects:write(packed32(logical)..packed32(count)..bytes(rp+0x30,0x80)..bytes(op,count*48))
 emit('logical_step',{thread15_pc=u32(vp+0xf4),native_used=g('s2'),signal=signal,extra_update=extra,object_count=count,render_pointer=rp,skip_active=skip_active})
 -- Decision above is an oracle prediction only. Native MIPS alone controls re-entry.
end)
bp(cfg.labels.render+4,'single renderer call',function()
 if scoped and not cleared then draw_calls=draw_calls+1;emit('renderer_call')end
end)
bp(0x800ee318,'visible renderer object',function()
 if scoped and not cleared and u32(0x8015bd6c)==0x800e97ac then
  draws:write(packed32(frame)..packed32(tick)..packed32(logical)..packed32(g('s2'))..bytes(g('s0'),48))
 end
end)
bp(0x80054274,'natural EXE entry',function()
 if exe_loaded then error('Repeated original EXE entry')end;exe_loaded=true
 savebytes('loaded-exe.payload',bytes(0x80010000,cfg.exe_payload_bytes))
 emit('executable_load_observed',{payload_bytes=cfg.exe_payload_bytes,entry=0x80054274})
end)
telop_listeners[#telop_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()if finished then return end;safe(function()
 assert(ready,'Cold observer must be ready without snapshot')
 frame=frame+1
 if scoped and registered and not cleared and tick>=30 and not cold_fast_started then
  cold_fast_started=true;pad.setOverride(B.R1);emit('controller',{button='R1',button_constant=tonumber(B.R1),down=true,action_basis='opening callback',scheduled_value=30})
 end
 if cleared and cold_fast_started and not cold_fast_released then
  cold_fast_released=true;pad.clearOverride(B.R1);emit('controller',{button='R1',button_constant=tonumber(B.R1),down=false,action_basis='first Vsync after opening clear'})
 end
 if not scoped and frame%600==0 then emit('boot_progress')end
 for _,a in ipairs(cfg.actions)do if not a.fired and ((cfg.action_basis=='tick' and tick==a.frame) or (cfg.action_basis~='tick' and frame==a.frame)) then a.fired=true;if a.down then pad.setOverride(B[a.button])else pad.clearOverride(B[a.button])end;emit('controller',{button=a.button,button_constant=tonumber(B[a.button]),down=a.down,scheduled_value=a.frame,action_basis=cfg.action_basis or 'frame'})end end
 if scoped then
  if (cfg.mode=='bootstrap' and frame%120==0) or (cfg.mode~='bootstrap' and tick%120==0 and tick~=telop_last_captured_tick and not cleared) then telop_last_captured_tick=tick;capture(string.format('frame-%05d',frame),false)end
  local vp=u32(0x8013c064)
  emit('frame_state',{visual_pointer=vp,signal=vp>=0x80000000 and vp<0x801ff000 and u32(vp+0xa28) or -1})
  if registered and not cleared then
   if vp<0x80000000 or vp+0xa2c>0x80200000 then error('Visual state bound')end
   visual:write(string.char(bit.band(frame,255),bit.band(bit.rshift(frame,8),255),bit.band(bit.rshift(frame,16),255),bit.band(bit.rshift(frame,24),255)))
   visual:write(ffi.string(ram+bit.band(vp,0x1fffff),0xa2c))
  end
  if cleared and frame>=cleared+600 and (not cfg.actions[#cfg.actions] or frame>cfg.actions[#cfg.actions].frame) then finish('task15 cleared and 600 frames of episode introduction');return end
 end
 if frame>=cfg.frames then finish('frame bound reached without completion',2)end
end)end)
emit('observer_armed',{mode=cfg.mode,start_constant=tonumber(B.START),circle_constant=tonumber(B.CIRCLE),r1_constant=tonumber(B.R1),cross_constant=tonumber(B.CROSS),square_constant=tonumber(B.SQUARE)})
