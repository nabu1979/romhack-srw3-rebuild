-- SPDX-License-Identifier: MIT
-- One coldboot, one immutable 49-row replay. Observation-only guest access.
local M={}
function M.install(cfg)
 local real=PCSX
 local regs,mem=real.getRegisters(),real.getMemoryAsFile()
 local frame,seq,bytes,boundary=0,0,0,0
 local stopped,finished,armed=false,false,false
 local modules,held={},{}
 local dma={groups={},group_count=0,total_observed=0,total_register=0,total_admitted=0,aggregate_lines=0}
 local function copy(v)if type(v)~='table'then return v end;local o={};for k,x in pairs(v)do o[k]=copy(x)end;return o end
 local handles={breakpoints={},listeners={}};_G.phase76_continuous_handles=handles
 local function json(v)
  if type(v)=='table' then local r={};for k,x in pairs(v) do r[#r+1]=json(tostring(k))..':'..json(x) end;table.sort(r);return '{'..table.concat(r,',')..'}' end
  if type(v)=='string' then return '"'..v:gsub('[%z\1-\31\\"]',function(c) return string.format('\\u%04x',c:byte()) end)..'"' end
  if type(v)=='number' then assert(v==v and v~=math.huge and v~=-math.huge);return string.format('%.0f',v) end
  if type(v)=='boolean' then return tostring(v) end
  return 'null'
 end
 local function write(name,data)
  local f=assert(io.open(cfg.output..'/'..name,'wb'));assert(f:write(data));assert(f:close())
 end
 local function summary()
  local s={frame=frame,boundaries=boundary,stopped=stopped,finished=finished,armed=armed,dma_logging=copy(dma)}
  for k,v in pairs(modules) do s[k]=v.summary() end
  return s
 end
 local function raw_emit(kind,data)
  assert(not stopped,'emit_after_stop')
  seq=seq+1;assert(seq<=cfg.event_cap,'global_event_cap')
  local d=copy(data or {});if d.kind~=nil then d.access_kind=d.kind end;d.kind=kind;d.seq=seq;d.frame=frame;d.pc=tonumber(regs.pc);d.cycles=tonumber(real.getCPUCycles())
  local line=json(d)..'\n';bytes=bytes+#line;assert(bytes<=cfg.log_byte_cap,'global_log_byte_cap')
  local f=assert(io.open(cfg.output..'/events.jsonl','ab'));assert(f:write(line));assert(f:close())
 end
 local function flush_pending_dma()
  if dma.pending_register then
   local p=dma.pending_register;local d=copy(p.data);d.observed_context={frame=p.frame,pc=p.pc,cycles=p.cycles}
   raw_emit('owner_dma_register',d);dma.pending_register=nil
  end
 end
 local function aggregate_dma(kind,observed)
  local data=observed.data;local mode=data.pending_chcr or data.chcr
  local key=kind..':'..tostring(data.channel)..':'..tostring(mode)..':'..tostring(data.epoch)..':'..tostring(data.stage)
  local group=dma.groups[key]
  if not group then
   dma.group_count=dma.group_count+1;assert(dma.group_count<=256,'dma_log_group_cap')
   group={event_kind=kind,channel=data.channel,mode=mode,epoch=data.epoch,stage=data.stage,count=0,first=observed};dma.groups[key]=group
  end
  group.count=group.count+1;group.last=observed
 end
 local function emit(kind,data)
  -- This single known event belongs inside an unadmitted CH2 register pair.
  -- All other intervening events retain the original flush/fail-closed rule.
  if kind=='owner_gpu_readback_preflight' then
   local p=dma.pending_register
   assert(p and p.data.channel==2 and p.data.pending_chcr==0x01000200 and p.data.madr==data.madr and data.pre_start==true,'unpaired_gpu_readback_preflight_log')
   assert(not p.readback_preflight,'duplicate_gpu_readback_preflight_log')
   p.readback_preflight=copy(data);return raw_emit(kind,data)
  end
  if kind~='owner_dma_register' and kind~='owner_dma_admitted' then flush_pending_dma();return raw_emit(kind,data) end
  assert(not stopped,'dma_log_after_stop')
  local mode=data.pending_chcr or data.chcr
  assert(type(data.channel)=='number' and type(mode)=='number','dma_log_fields')
  local observed={data=copy(data),frame=frame,pc=tonumber(regs.pc),cycles=tonumber(real.getCPUCycles())}
  dma.total_observed=dma.total_observed+1
  if kind=='owner_dma_register' then
   flush_pending_dma();dma.total_register=dma.total_register+1;dma.pending_register=observed;dma.last_register=copy(observed)
   return
  end
  dma.total_admitted=dma.total_admitted+1
  local p=dma.pending_register
  assert(p and p.data.channel==data.channel and p.data.pending_chcr==data.chcr and p.data.madr==data.madr and p.data.bcr==data.bcr,'unpaired_dma_admission_log')
  assert((data.channel==2 and data.chcr==0x01000200)==(p.readback_preflight~=nil),'missing_or_unexpected_gpu_readback_preflight_log')
  -- Aggregate only after the owner module has completed every range/mode check.
  aggregate_dma('owner_dma_register',p);aggregate_dma('owner_dma_admitted',observed);dma.pending_register=nil
 end
 local function flush_dma()
  flush_pending_dma()
  local keys={};for k in pairs(dma.groups)do keys[#keys+1]=k end;table.sort(keys)
  for _,k in ipairs(keys)do raw_emit('owner_dma_log_aggregate',dma.groups[k]);dma.aggregate_lines=dma.aggregate_lines+1 end
  dma.groups={};dma.group_count=0
 end
 -- Failure evidence only: no savestate, GPU freeze, write, reload or resume.
 local function capture_stopped(pause_ok,pause_error)
  local evidence={pause_call_ok=pause_ok,pause_error=pause_ok and nil or tostring(pause_error),no_resume=true}
  local function attempt(name,fn)
   local ok,value=pcall(fn);evidence[name]={ok=ok}
   if ok then evidence[name].result=value else evidence[name].error=tostring(value) end
  end
  if pause_ok then
   attempt('before',function()return {pc=tonumber(regs.pc),cycles=tonumber(real.getCPUCycles())}end)
   attempt('registers',function()
    local s={pc=tonumber(regs.pc),cycles=tonumber(real.getCPUCycles()),gpr={},cp0={}}
    for i=0,33 do s.gpr[tostring(i)]=assert(tonumber(regs.GPR.r[i]),'missing_gpr') end
    for i=0,31 do s.cp0[tostring(i)]=assert(tonumber(regs.CP0.r[i]),'missing_cp0') end
    write('stop.registers.json',json(s)..'\n');return {file='stop.registers.json',gpr_count=34,cp0_count=32}
   end)
   attempt('ch2',function()return {madr=tonumber(mem:readU32At(0x1F8010A0)),bcr=tonumber(mem:readU32At(0x1F8010A4)),chcr=tonumber(mem:readU32At(0x1F8010A8))}end)
   attempt('ram',function()
    local ram=tostring(mem:readAtToSlice(2097152,0x80000000));assert(#ram==2097152,'terminal_ram_length')
    write('stop.ram',ram);return {file='stop.ram',address=0x80000000,bytes=#ram}
   end)
   attempt('after',function()return {pc=tonumber(regs.pc),cycles=tonumber(real.getCPUCycles())}end)
   if evidence.before.ok and evidence.after.ok then
    evidence.stable_pc_cycles=evidence.before.result.pc==evidence.after.result.pc and evidence.before.result.cycles==evidence.after.result.cycles
   end
  else evidence.skipped='pause_call_failed' end
  pcall(function()write('stop.capture.json',json(evidence)..'\n')end)
  return evidence
 end
 local function stop(reason,detail)
  if not stopped then
   stopped=true
   -- Capture while paused before publishing the host's terminal marker.
   -- A failed capture/logger/pause never permits a second resume.
   local pause_ok,pause_error=pcall(real.pauseEmulator)
   local capture_ok,captured=pcall(capture_stopped,pause_ok,pause_error)
   pcall(function()local ss=real.GPU.takeScreenShot();write('stop.pixels',tostring(ss.data))end)
   pcall(function()
    local ok,result=pcall(summary)
    write('stop.json.pending',json({reason=tostring(reason),detail=detail,state=ok and result or {summary_error=tostring(result)},dma_pending=copy(dma),stop_requested=true,terminal_capture=capture_ok and captured or {error=tostring(captured)}})..'\n')
    assert(os.rename(cfg.output..'/stop.json.pending',cfg.output..'/stop.json'))
   end)
   pcall(real.quit,71)
  end
  error('continuous_stop:'..tostring(reason),0)
 end
 local function safe(label,fn)
  return function(...)
   if stopped or finished then return true end
   local args={...}
   local ok,why=pcall(function() return fn((table.unpack or unpack)(args)) end)
   if not ok then pcall(stop,'callback_exception',{label=label,error=tostring(why)}) end
   return true
  end
 end
 -- Every installed callback is centrally guarded, including module exceptions.
 local proxy=setmetatable({}, {__index=real})
 proxy.addBreakpoint=function(pc,kind,width,label,fn)
  local h=real.addBreakpoint(pc,kind,width,label,safe(label,fn));assert(h~=nil,'missing_watch_handle');handles.breakpoints[#handles.breakpoints+1]=h;return h
 end
 proxy.Events=setmetatable({createEventListener=function(event,fn)
  local h=real.Events.createEventListener(event,safe(event,fn));assert(h~=nil,'missing_listener_handle');handles.listeners[#handles.listeners+1]=h;return h
 end},{__index=real.Events})
 -- No reset, reload, injection, or secondary input owner can use this proxy.
 for _,name in ipairs({'loadSaveState','softResetEmulator','hardResetEmulator','resumeEmulator','jumpToPC','invalidateCache','rewindState'}) do
  proxy[name]=function() stop('forbidden_session_operation',{operation=name}) end
 end
 _G.PCSX=proxy
 local function verify_session()
  assert(not stopped and not finished and cfg.coldboot==true and cfg.frames==36900,'invalid_continuous_session')
  assert(cfg.no_guest_mutation==true and cfg.fixed_launch_verified==true,'unverified_fixed_session')
  assert(frame>=0 and frame<=36900 and boundary<=49,'session_scope')
  for _,h in ipairs(handles.breakpoints)do assert(h:isEnabled(),'continuous_watch_handle_disabled')end
  return true
 end
 local function state()
  local function u8(a)return tonumber(mem:readU8At(a))end
  local function u16(a)return tonumber(mem:readU16At(a))end
  local function u32(a)return tonumber(mem:readU32At(a))end
  local p=u32(0x8013BD3C)
  local s={raw_pointer=u32(0x8013BD34),state_pointer=p,queue=u16(0x80157428),side_flag=u32(0x80151450),queue_n=u8(0x8015742E),queue_done=u8(0x80157431)}
  if p>=0x80000000 and p<0x801FFFF0 then s.selector=u8(p+0x12) end
  for side=0,1 do local p=side==0 and 0x8013C110 or 0x8013C108;s['result'..side]={flags=u16(p),damage=u16(p+2),remaining=u16(p+4)} end
  s.gm_hp=u16(0x8019AD4C);s.enemy_hp=u16(0x8019AED2);s.gm_en=u16(0x8019AD4E);s.enemy_en=u16(0x8019AED4);s.gm_ammo=u8(0x8019BB49)
  return s
 end
 local last_boundary_result
 local function capture(row)
  local ss=real.GPU.takeScreenShot();local pixels=tostring(ss.data)
  write(row.label..'.pixels',pixels)
  local d={frame=frame,row=row.index,label=row.label,width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),pc=tonumber(regs.pc),state=state()}
  local gate=dofile(cfg.state_route_module);local selected={}
  assert(type(row.reference_pixels)=='string','missing_route_image_reference')
  local f=assert(io.open(row.reference_pixels,'rb'));local expected=f:read('*a');assert(f:close())
  do
   assert(type(row.reference_state_dir)=='string','missing_route_state_reference')
   for i,r in ipairs(gate.selected_ranges())do
    local f=assert(io.open(row.reference_state_dir..'/final-'..r.name..'.range','rb'));local reference=f:read('*a');assert(f:close())
    local actual=tostring(mem:readAtToSlice(r.bytes,r.address))
    write(row.label..'-'..r.name..'.range',actual)
    selected[i]={name=r.name,address=r.address,bytes=r.bytes,actual=actual,reference=reference}
   end
  end
  local result=gate.evaluate(row,frame,{width=d.width,height=d.height,bpp=d.bpp},pixels,expected,selected,function(a,n)
   if n==1 then return tonumber(mem:readU8At(a))elseif n==2 then return tonumber(mem:readU16At(a))else return tonumber(mem:readU32At(a))end
  end,cfg.native)
  write(row.label..'.state-route-gate.json',json(result)..'\n');emit('state_route_gate',result)
  assert(result.accepted,'route_boundary_state_gate_rejected:'..row.label..':'..result.reason)
  d.reference_equal=result.reference_equal;d.state_route_gate_pass=true;d.state_required=result.state_required
  d.hard_state_all_equal=result.hard_state_all_equal;d.stage_fields=result.stage_fields;d.selected_state_all_equal=result.selected_state_all_equal;d.selected_state_checked=result.selected_state_checked
  d.different_pixels=result.different_pixels;d.different_bytes=result.different_bytes;d.difference_bbox=result.difference_bbox
  last_boundary_result=result
  write(row.label..'.json',json(d)..'\n');emit('route_boundary',d)
 end
 local function finish()
  verify_session()
  assert(boundary==49 and frame==36900,'incomplete_replay_route')
  for _ in pairs(held) do error('held_button_at_terminal',0) end
  assert(modules.native.check_complete(),'native_final_gate')
  assert(modules.resource.check_complete(),'resource_final_gate')
  local s=state()
  assert(s.gm_hp==575 and s.enemy_hp==443 and s.gm_en==80 and s.enemy_en==91 and s.gm_ammo==7,'fixed_final_resource_values')
  assert(s.queue==0,'display_queue_not_consumed')
  assert(modules.owner.checkpoint('map',{native_pass=true,resource_pass=true,phase_pass=true}),'owner_map_checkpoint')
  assert(not modules.owner.is_stopped(),'owner_stop_at_map');real.pauseEmulator()
  assert(last_boundary_result and last_boundary_result.row==49 and last_boundary_result.accepted and last_boundary_result.hard_state_all_equal==true and last_boundary_result.stage_fields.accepted==true,'missing_final_state_route_receipt')
  emit('continuous_complete',{state=summary(),final_values=s,reference_map_equal=last_boundary_result.reference_equal,reference_map_different_pixels=last_boundary_result.different_pixels,reference_map_different_bytes=last_boundary_result.different_bytes,reference_map_difference_bbox=last_boundary_result.difference_bbox})
  -- Observation-only terminal snapshot; there is no reload path.
  write('final.snapshot',tostring(real.createSaveState()))
  write('observer-state.json',json(summary())..'\n')
  finished=true;write('complete.json',json(summary())..'\n');real.quit(0)
 end
 local ok,why=pcall(function()
  assert(cfg.coldboot==true and cfg.snapshot==nil and cfg.frames==36900,'single_coldboot_config_required')
  assert(tonumber(regs.pc)==0xBFC00000 and tonumber(real.getCPUCycles())==0,'not_paused_coldboot_reset_vector')
  assert(type(cfg.rows)=='table' and #cfg.rows==49,'fixed_49_boundaries_required')
  assert(type(cfg.actions)=='table' and #cfg.actions==224,'fixed_224_actions_required')
  assert(cfg.event_cap==100000 and cfg.log_byte_cap==67108864,'fixed_logging_caps_required')
  proxy.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()stop('snapshot_reload_forbidden')end)
  proxy.Events.createEventListener('ExecutionFlow::Reset',function()stop('reset_during_owner_epoch')end)
  local owner_cfg=dofile(cfg.owner_manifest)
  owner_cfg.verify_session=verify_session
  modules.owner=dofile(cfg.owner_module).install(owner_cfg,emit,stop)
  modules.native=dofile(cfg.native_module).install(cfg.native,emit,stop)
  modules.resource=dofile(cfg.resource_module).install(cfg.resource,emit,stop)
  local display_count=0
  local function display_state()
   local out={};for _,a in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278})do
    out[string.format('%08X',a)]={hp=tonumber(mem:readU16At(a+14)),max_hp=tonumber(mem:readU16At(a+16))}
   end
   out.queue=tonumber(mem:readU16At(0x80157428));out.result0_remaining=tonumber(mem:readU16At(0x8013C114));out.result1_remaining=tonumber(mem:readU16At(0x8013C10C));return out
  end
  for _,spec in ipairs({{0x80064578,'enqueue_entry'},{0x8006468C,'enqueue_return'},{0x800D0CE0,'display_hp_store_before'},{0x800D0CE8,'display_hp_store_after'}})do
   local pc,label=spec[1],spec[2]
   proxy.addBreakpoint(pc,'Exec',4,'phase76_'..label,function()
    if frame<34500 then return true end
    assert(tonumber(mem:readU32At(pc))==cfg.native.code_words[pc],'display_opcode_mismatch')
    display_count=display_count+1;assert(display_count<=10000,'display_event_cap')
    emit('display_point',{label=label,display=display_state()});return true
   end)
  end
  local pad=real.SIO0.slots[1].pads[1];local B=real.CONSTS.PAD.BUTTON
  for _,a in ipairs(cfg.actions) do assert(B[a.button]~=nil and a.frame>=1 and a.frame<=36900,'bad_fixed_action') end
  local action_index=1
  proxy.Events.createEventListener('GPU::Vsync',function()
   verify_session();frame=frame+1
   assert(frame<=36900,'frame_limit')
   modules.resource.vsync()
   while action_index<=#cfg.actions and cfg.actions[action_index].frame==frame do
    local a=cfg.actions[action_index]
    if a.down then assert(not held[a.button],'duplicate_button_down');pad.setOverride(B[a.button]);held[a.button]=true
    else assert(held[a.button],'release_unheld_button');pad.clearOverride(B[a.button]);held[a.button]=nil end
    emit('controller',{button=a.button,down=a.down,row=a.row,local_frame=a.local_frame});action_index=action_index+1
   end
   local row=cfg.rows[boundary+1]
   if row and frame==row.end_frame then
    for _ in pairs(held) do error('button_crosses_original_process_boundary',0) end
    flush_dma();capture(row);boundary=boundary+1
    if boundary==41 then assert(modules.resource.activate(),'resource_activation') end
    if boundary==49 then assert(action_index==225,'incomplete_fixed_input_sequence');finish() end
   end
  end)
  armed=true;emit('continuous_armed',{frames=36900,rows=49,actions=224,coldboot=true,snapshot_load=false,owner_armed_before_resume=true})
  write('armed.json',json({armed=true,pc=tonumber(regs.pc),cycles=tonumber(real.getCPUCycles())})..'\n')
  real.resumeEmulator()
 end)
 if not ok then pcall(stop,'initialization_failure',{error=tostring(why)}) end
 local h={summary=summary,is_stopped=function()return stopped end,is_finished=function()return finished end,stop=stop,verify_session=verify_session}
 handles.owner=h
 return h
end
if os.getenv('PHASE82_RUN') then
 local cfg=dofile(os.getenv('PHASE82_RUN')..'/config.lua')
 M.install(cfg)
end
return M
