-- SPDX-License-Identifier: MIT
-- Self-authored API-only fixtures. Never launches an emulator/game.
local base=assert(os.getenv('PHASE76_SOURCE'))
local checks,cases=0,0
local gate=dofile(base..'/state_route_gate.lua')
local sourcecfg=dofile(base..'/../phase80-state-route-gate/prepared-01/config.lua').native
local ranges=gate.selected_ranges();local by_address,by_name={},{}
for _,r in ipairs(ranges)do by_address[r.address]=r;by_name[r.name]=r end
local baseline=string.rep('\0',148480)
local tall=string.rep('\0',153600)
local boundaries=gate.boundaries()
local function row_at_tick(tick)for _,r in ipairs(boundaries)do if r.end_frame==tick then return r end end end
local function change(p,x,y)local i=(y*320+x)*2+1;return p:sub(1,i-1)..'\1\2'..p:sub(i+2)end
local function check(v,m)checks=checks+1;assert(v,m or'fixture assertion')end
local function scenario(mode)
 cases=cases+1
 local e={tick=0,state_reads=0,files={},events={},hooks={},inputs=0,resumes=0,pauses=0,quits=0,activations=0,owner_map=0,native_checks=0,resource_checks=0,cycles=0,ram_reads=0,register_captures=0}
 local regs={pc=mode=='bad_pc' and 0 or 0xBFC00000,GPR={n={v0=0},r={}},CP0={r={}}}
 for i=0,33 do regs.GPR.r[i]=i end;for i=0,31 do regs.CP0.r[i]=i+100 end
 if mode=='register_exception' then regs.CP0=nil end
 local native={summary=function()if mode=='summary_exception' then error('summary fault')end;return {ok=true}end,
  check_complete=function()e.native_checks=e.native_checks+1;if mode=='native_gate' then error('native gate')end;return true end}
 local resource={summary=function()return {ok=true}end,activate=function()e.activations=e.activations+1;if mode=='activate_error' then error('activation fault')end;return true end,vsync=function()end,
  check_complete=function()e.resource_checks=e.resource_checks+1;if mode=='resource_gate' then error('resource gate')end;return true end}
 local owner={summary=function()return {ok=true}end,is_stopped=function()return mode=='owner_stop'end,
  checkpoint=function(name,gate)e.owner_map=e.owner_map+1;check(name=='map' and gate.native_pass and gate.resource_pass and gate.phase_pass,'complete owner gate');return mode~='owner_gate'end}
 local cached_frame,stage_memory
 local function field_read(a,n)
  if cached_frame~=e.tick then
   cached_frame=e.tick;stage_memory={}
   local index=e.tick==34500 and 41 or e.tick==36900 and 49 or nil
   if index then for _,f in ipairs(gate.stage_fields(index,sourcecfg))do for j=0,f.bytes-1 do stage_memory[f.address+j]=math.floor(f.expected/(256^j))%256 end end end
   if mode=='readiness_hp' and index==41 then stage_memory[0x8019AD4C]=0 end
   if mode=='readiness_late_flags' and index==41 then stage_memory[0x8013C110]=3 end
   if mode=='current_table' and index==41 then stage_memory[0x8015DC80]=0 end
   if mode=='wrong_hp' and index==49 then stage_memory[0x8019AD4C]=62 end
  end
  if stage_memory[a]~=nil then local v=0;for j=0,n-1 do v=v+(stage_memory[a+j]or 0)*256^j end;return v end
  return ({[0x8019BB49]=7,[0x8019AD4C]=575,[0x8019AED2]=443,[0x8019AD4E]=80,[0x8019AED4]=91})[a]or 0
 end
 local mem={readU8At=function(_,a)return field_read(a,1)end,readU16At=function(_,a)return field_read(a,2)end,readU32At=function(_,a)if mode=='ch2_exception' and a==0x1F8010A0 then error('CH2 read fault')end;return field_read(a,4)end,
 readAtToSlice=function(_,n,a)if by_address[a]then local r=by_address[a];check(n==r.bytes and e.pauses==0,'only the selected boundary spans before any pause');e.state_reads=e.state_reads+1;local data=string.rep('s',n);if (mode=='bad_state' and r.name=='pointer_unit')or(mode=='broad_difference' and r.name=='main_pool')then data='x'..data:sub(2)end;return data end;check(e.pauses==1,'RAM read only after one pause');check(n==2097152 and a==0x80000000,'exact full RAM span');e.ram_reads=e.ram_reads+1;if mode=='ram_exception'then error('RAM read fault')end;return string.rep('r',mode=='ram_short' and 42 or n)end}
 local env;local real={getRegisters=function()return regs end,getMemoryAsFile=function()return mem end,getCPUCycles=function()return mode=='bad_cycles' and 1 or e.cycles end,
  pauseEmulator=function()e.pauses=e.pauses+1;if mode=='pause_exception' then error('pause fault')end;for _,fn in ipairs(e.events['ExecutionFlow::Pause']or{})do fn()end end,
  quit=function(code)e.quits=e.quits+1;e.exitcode=code;if mode=='quit_exception' then error('quit fault')end end,
  resumeEmulator=function()e.resumes=e.resumes+1;for _,fn in ipairs(e.events['ExecutionFlow::Run']or{})do fn()end end,
  createSaveState=function()return 'terminal-only'end,
  GPU={takeScreenShot=function()if mode=='screenshot_exception' then error('screenshot fault')end;local row=row_at_tick(e.tick);local pixels=(row and row.height==240) and tall or baseline;if e.tick==36900 and mode=='visual_terminal'then pixels=change(pixels,319,231)end;if e.tick==34800 and mode=='visual_animation'then pixels=change(pixels,0,239)end;if e.tick==13800 and (mode=='visual_corner' or mode=='bad_state')then pixels=change(pixels,240,0)end;if e.tick==13800 and mode=='visual_outside'then pixels=change(pixels,239,0)end;if e.tick==13800 and mode=='bad_size'then pixels=pixels:sub(2)end;if e.tick==14400 and mode=='visual_next'then pixels=change(pixels,240,0)end;return{data=pixels,width=e.tick==13800 and mode=='bad_width' and 319 or 320,height=row and row.height or 232,bpp=e.tick==13800 and mode=='bad_bpp' and 16 or 0}end},
  SIO0={slots={{pads={{setOverride=function()e.inputs=e.inputs+1 end,clearOverride=function()e.inputs=e.inputs+1 end}}}}},CONSTS={PAD={BUTTON={CIRCLE=1}}},Events={}}
 function real.addBreakpoint(pc,kind,width,label,fn)e.hooks[pc]=e.hooks[pc]or{};table.insert(e.hooks[pc],fn);if mode=='missing_watch' then return nil end;return {isEnabled=function()return true end}end
 function real.Events.createEventListener(event,fn)e.events[event]=e.events[event]or{};table.insert(e.events[event],fn);return{event=event}end
 local function event(name)if name=='GPU::Vsync'then e.tick=e.tick+1 end;for _,fn in ipairs(e.events[name]or{})do fn()end end
 local iofake={open=function(path,mode0)
  if path:find('reference-ranges',1,true)then local name=assert(path:match('/final%-(.+)%.range$'));return{read=function()return string.rep('s',assert(by_name[name]).bytes)end,close=function()return true end}end
  if path:find('reference')then return{read=function()local row=row_at_tick(e.tick);return mode=='pixel_mismatch' and 'wrong' or ((row and row.height==240) and tall or baseline)end,close=function()return true end}end
  if mode=='io_failure' or (mode=='capture_write_failure' and path:find('stop.ram',1,true)) then error('io unavailable')end
  if mode0=='rb'then return nil end
  return{write=function(_,s)if s:find('"kind":"continuous_complete"',1,true)then e.complete_record=s end;if s:find('"kind":"owner_gpu_readback_preflight"',1,true)then e.preflight_records=(e.preflight_records or 0)+1 end;if s:find('"kind":"owner_dma_register"',1,true)then e.raw_dma_record=true end;if s:find('\"kind\":\"owner_access\"',1,true)then e.access_record=s end;e.files[path]=mode0=='ab' and 'written' or s;return true end,close=function()return true end}
 end}
 env=setmetatable({PCSX=real,io=iofake,os={getenv=function()return nil end,rename=function(a,b)e.files[b]=assert(e.files[a]);e.files[a]=nil;return true end}},{__index=_G});env._G=env
 env.dofile=function(path)
  if path=='state-gate'then return gate end
  if path=='owner_manifest' then return{version=1}end
  if path=='native' then return{install=function(cfg,emit,stop)return native end}end
  if path=='resource' then return{install=function(cfg,emit,stop)return resource end}end
  if path=='owner' then return{install=function(cfg,emit,stop)
   env.PCSX.addBreakpoint(123,'Exec',4,'fixture_owner',function()
    if mode:find('readback_',1,true)==1 then
     local register={channel=mode=='readback_wrong_channel' and 3 or 2,pending_chcr=mode=='readback_wrong_mode' and 0x01000201 or 0x01000200,epoch=true,stage='live',madr=123,bcr=0x10001}
     local preflight={madr=mode=='readback_wrong_madr' and 124 or 123,words=1,bytes_upper_bound=4,fifo_bytes=4,pre_start=true}
     if mode~='readback_no_register' then emit('owner_dma_register',register)end
     if mode=='readback_unknown_event' then emit('unknown_intervening_event',{})
     elseif mode~='readback_missing_preflight' then emit('owner_gpu_readback_preflight',preflight)end
     if mode=='readback_duplicate' then emit('owner_gpu_readback_preflight',preflight)end
     if mode=='readback_then_reject' then emit('owner_reject',{reason='post_preflight_fault'});error('post preflight fault')end
     emit('owner_dma_admitted',{channel=register.channel,chcr=register.pending_chcr,madr=123,bcr=0x10001,bytes_upper_bound=4,epoch=true,stage='live'})
    end
    if mode=='dma_aggregation' or mode=='dma_then_fault' then
     for _=1,100000 do emit('owner_dma_register',{channel=2,pending_chcr=0x01000401,epoch=true,stage='live',madr=123});emit('owner_dma_admitted',{channel=2,chcr=0x01000401,epoch=true,stage='live',madr=123})end
     if mode=='dma_then_fault' then error('post-DMA fault')end
    end
    if mode=='dma_group_cap' then for i=1,257 do emit('owner_dma_register',{channel=2,pending_chcr=i,epoch=true,stage='live'});emit('owner_dma_admitted',{channel=2,chcr=i,epoch=true,stage='live'})end end
    if mode=='readback_unknown_event' or mode=='readback_then_reject' then check(e.raw_dma_record and h.summary().dma_logging.aggregate_lines==0,'unknown/rejected intervening event preserves unadmitted raw register')end
  if mode=='dma_reject_raw' then emit('owner_dma_register',{channel=1,pending_chcr=0x01000200,epoch=true,stage='live',madr=123});emit('owner_reject',{reason='unsupported_dma'});error('unsupported DMA')end
    if mode=='access_kind' then local payload={kind='Write',address=123};emit('owner_access',payload);check(payload.kind=='Write' and payload.seq==nil,'logger never overwrites caller data');stop('fixture_stop')end
    if mode=='ram_exception' or mode=='ram_short' or mode=='register_exception' or mode=='ch2_exception' or mode=='capture_write_failure' then stop('fixture_stop')end
    if mode=='unknown_callback' then error('unexpected callback')end
    if mode=='event_cap' then for _=1,100001 do emit('cap_test',{})end end
    if mode=='byte_cap' then emit('cap_test',{data=string.rep('x',67108865)})end
    if mode=='summary_exception' or mode=='pause_exception' or mode=='quit_exception' then stop('fixture_stop')end
   end)
   return owner
  end}end
  error('Unexpected source load '..path)
 end
 local cfg={output='fixture',coldboot=true,frames=36900,no_guest_mutation=true,fixed_launch_verified=true,event_cap=100000,log_byte_cap=67108864,
  rows={},actions={},owner_manifest='owner_manifest',owner_module='owner',native_module='native',resource_module='resource',native=sourcecfg,resource={},state_route_module='state-gate'}
 for i,r in ipairs(boundaries)do cfg.rows[i]={index=i,label=r.label,end_frame=r.end_frame,reference_pixels='reference',reference_state_dir='reference-ranges'}end
 for i=1,224 do cfg.actions[i]={frame=i,local_frame=i,row=1,button='CIRCLE',down=i%2==1}end
 local M=assert(loadfile(base..'/continuous_glue.lua','t',env))();local h=M.install(cfg)
 if mode=='dma_aggregation' or mode=='readback_positive' then for _,fn in ipairs(e.hooks[123]or{})do fn()end end
 if mode=='reload' then event('ExecutionFlow::SaveStateLoaded')
 elseif mode=='reset' then event('ExecutionFlow::Reset')
 elseif mode=='forbidden_reload_api' then pcall(env.PCSX.loadSaveState)
 elseif (mode:find('readback_',1,true)==1 and mode~='readback_positive') or mode=='access_kind' or mode=='ram_exception' or mode=='ram_short' or mode=='register_exception' or mode=='ch2_exception' or mode=='capture_write_failure' or mode=='dma_reject_raw' or mode=='dma_group_cap' or mode=='dma_then_fault' or mode=='unknown_callback' or mode=='event_cap' or mode=='byte_cap' or mode=='summary_exception' or mode=='pause_exception' or mode=='quit_exception' then
  for _,fn in ipairs(e.hooks[123]or{})do fn()end
 else
  for _=1,36900 do event('GPU::Vsync');if h.is_stopped()then break end end
 end
 if mode=='positive' or mode=='broad_difference' or mode:find('visual_',1,true)==1 or mode=='dma_aggregation' or mode=='readback_positive' then
  check(e.state_reads==49*9,'all 49 boundaries capture nine state spans')
  for _,r in ipairs(boundaries)do
   check(e.files['fixture/'..r.label..'.pixels']~=nil and e.files['fixture/'..r.label..'.state-route-gate.json']~=nil,'all 49 images and measurement receipts retained')
   for _,span in ipairs(ranges)do check((e.files['fixture/'..r.label..'-'..span.name..'.range']~=nil)==true,'all nine spans retained for every row')end
  end
  if mode=='visual_corner' or mode=='visual_outside' or mode=='visual_next' or mode=='visual_terminal' or mode=='visual_animation'then
   local idx=mode=='visual_next' and 6 or mode=='visual_terminal' and 49 or mode=='visual_animation' and 42 or 5
   local receipt=assert(e.files['fixture/'..boundaries[idx].label..'.state-route-gate.json'])
   check(receipt:find('"accepted":true',1,true)~=nil and receipt:find('"different_pixels":1',1,true)~=nil and receipt:find('"reference_equal":false',1,true)~=nil,'image differences measured truthfully without state rejection')
  end
  check(e.complete_record:find('"reference_map_equal":'..tostring(mode~='visual_terminal'),1,true)~=nil,'terminal map equality is the actual measured result')
  if mode=='readback_positive' then local d=h.summary().dma_logging;check(d.total_register==1 and d.total_admitted==1 and d.aggregate_lines==2 and e.preflight_records==1,'register/preflight/admitted remain one paired DMA plus raw preflight')end
  if mode=='dma_aggregation' then local d=h.summary().dma_logging;check(d.total_observed==200000 and d.total_register==100000 and d.total_admitted==100000 and d.aggregate_lines==2,'200k validated DMA log calls in 2 records')end
  check(h.is_finished() and not h.is_stopped(),'complete one process');check(e.resumes==1 and e.pauses==1 and e.exitcode==0,'one resume normal terminal pause')
  check(e.inputs==224 and e.activations==1 and e.owner_map==1 and e.native_checks==1 and e.resource_checks==1,'all input and gates')
  check(e.files['fixture/final.snapshot']=='terminal-only','terminal snapshot only');check(e.files['fixture/complete.json']~=nil,'complete marker')
  check(#env.phase76_continuous_handles.breakpoints==5 and #env.phase76_continuous_handles.listeners==3,'strong references for every registered object')
 else
  check(h.is_stopped(),'failed scenario must latch stop: '..mode);check(e.quits>=1,'quit attempted despite fault: '..mode);check(e.pauses>=1,'pause attempted: '..mode)
  local inputs,resumes,ram_reads=e.inputs,e.resumes,e.ram_reads;event('GPU::Vsync');event('ExecutionFlow::Run');for _,fn in ipairs(e.hooks[123]or{})do fn()end
  check(e.inputs==inputs and e.resumes==resumes and e.ram_reads==ram_reads,'no inputs/resume/recapture after stop: '..mode)
  check(e.resumes<=1,'never second resume')
  if mode=='pause_exception' then check(e.ram_reads==0 and e.files['fixture/stop.ram']==nil,'pause failure skips unverified capture')
  elseif mode~='io_failure' then
   check(e.files['fixture/stop.capture.json']~=nil,'capture receipt persisted')
   if mode~='ram_exception' and mode~='ram_short' and mode~='capture_write_failure' then check(#e.files['fixture/stop.ram']==2097152,'full RAM preserved')end
   check(e.files['fixture/stop.capture.json']:find('\"stable_pc_cycles\":true',1,true)~=nil,'capture never changes PC/cycles')
   if mode=='ram_exception' or mode=='ram_short' or mode=='register_exception' or mode=='ch2_exception' or mode=='capture_write_failure' then check(e.files['fixture/stop.capture.json']:find('\"ok\":false',1,true)~=nil,'capture fault explicitly recorded')end
  end
  if mode=='access_kind' then check(e.access_record:find('\"access_kind\":\"Write\"',1,true)~=nil,'owner access direction preserved')end
  check(e.files['fixture/complete.json']==nil,'no false complete: '..mode)
  if mode=='readiness_hp' or mode=='readiness_late_flags' or mode=='current_table' then check(h.summary().frame==34500 and e.activations==0,'readiness failure blocks resource activation and battle')end
  if mode=='bad_state' or mode=='bad_size' or mode=='bad_width' or mode=='bad_bpp' then
   local label=mode=='bad_state' and boundaries[1].label or boundaries[5].label
   check(e.files['fixture/'..label..'.json']==nil,'failed gate cannot publish successful boundary')
   local receipt=assert(e.files['fixture/'..label..'.state-route-gate.json']);check(receipt:find('"accepted":false',1,true)~=nil,'failed receipt retained')
  end
  if mode=='readback_unknown_event' or mode=='readback_then_reject' then check(e.raw_dma_record and h.summary().dma_logging.aggregate_lines==0,'unknown/rejected intervening event preserves unadmitted raw register')end
  if mode=='dma_reject_raw' then check(e.raw_dma_record and h.summary().dma_logging.aggregate_lines==0,'rejected DMA remains an individual raw event')end
  if mode=='dma_then_fault' then check(e.files['fixture/stop.json']:find('200000',1,true)~=nil and e.files['fixture/stop.json']:find('dma_pending',1,true)~=nil,'pending DMA details survive stop')end
 end
 return e
end
for _,mode in ipairs({'readiness_hp','readiness_late_flags','current_table','broad_difference','visual_terminal','visual_animation','visual_corner','visual_outside','bad_state','bad_size','bad_width','bad_bpp','visual_next','readback_positive','readback_no_register','readback_wrong_channel','readback_wrong_mode','readback_wrong_madr','readback_duplicate','readback_missing_preflight','readback_then_reject','readback_unknown_event','access_kind','ram_exception','ram_short','register_exception','ch2_exception','capture_write_failure','positive','dma_aggregation','dma_then_fault','dma_group_cap','dma_reject_raw','native_gate','resource_gate','owner_gate','owner_stop','wrong_hp','bad_pc','bad_cycles','activate_error','pixel_mismatch','screenshot_exception','missing_watch','io_failure','reload','reset','forbidden_reload_api','unknown_callback','event_cap','byte_cap','summary_exception','pause_exception','quit_exception'})do scenario(mode)end
print(string.format('continuous glue mocks: %d scenarios, %d checks passed; no native/game execution',cases,checks))
