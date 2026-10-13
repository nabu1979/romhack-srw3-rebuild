-- SPDX-License-Identifier: MIT
-- Self-authored API-only fixtures. Never launches an emulator/game.
local base=assert(os.getenv('PHASE76_SOURCE'))
local checks,cases=0,0
local function check(v,m)checks=checks+1;assert(v,m or'fixture assertion')end
local function scenario(mode)
 cases=cases+1
 local e={files={},events={},hooks={},inputs=0,resumes=0,pauses=0,quits=0,activations=0,owner_map=0,native_checks=0,resource_checks=0,cycles=0}
 local regs={pc=mode=='bad_pc' and 0 or 0xBFC00000,GPR={n={v0=0}}}
 local native={summary=function()if mode=='summary_exception' then error('summary fault')end;return {ok=true}end,
  check_complete=function()e.native_checks=e.native_checks+1;if mode=='native_gate' then error('native gate')end;return true end}
 local resource={summary=function()return {ok=true}end,activate=function()e.activations=e.activations+1;if mode=='activate_error' then error('activation fault')end;return true end,vsync=function()end,
  check_complete=function()e.resource_checks=e.resource_checks+1;if mode=='resource_gate' then error('resource gate')end;return true end}
 local owner={summary=function()return {ok=true}end,is_stopped=function()return mode=='owner_stop'end,
  checkpoint=function(name,gate)e.owner_map=e.owner_map+1;check(name=='map' and gate.native_pass and gate.resource_pass and gate.phase_pass,'complete owner gate');return mode~='owner_gate'end}
 local mem={readU8At=function(_,a)return a==0x8019BB49 and 7 or 0 end,readU16At=function(_,a)
  return ({[0x8019AD4C]=mode=='wrong_hp' and 574 or 575,[0x8019AED2]=443,[0x8019AD4E]=80,[0x8019AED4]=91})[a] or 0
 end,readU32At=function()return 0 end}
 local env;local real={getRegisters=function()return regs end,getMemoryAsFile=function()return mem end,getCPUCycles=function()return mode=='bad_cycles' and 1 or e.cycles end,
  pauseEmulator=function()e.pauses=e.pauses+1;if mode=='pause_exception' then error('pause fault')end;for _,fn in ipairs(e.events['ExecutionFlow::Pause']or{})do fn()end end,
  quit=function(code)e.quits=e.quits+1;e.exitcode=code;if mode=='quit_exception' then error('quit fault')end end,
  resumeEmulator=function()e.resumes=e.resumes+1;for _,fn in ipairs(e.events['ExecutionFlow::Run']or{})do fn()end end,
  createSaveState=function()return 'terminal-only'end,
  GPU={takeScreenShot=function()if mode=='screenshot_exception' then error('screenshot fault')end;return{data='pixels',width=2,height=2,bpp=16}end},
  SIO0={slots={{pads={{setOverride=function()e.inputs=e.inputs+1 end,clearOverride=function()e.inputs=e.inputs+1 end}}}}},CONSTS={PAD={BUTTON={CIRCLE=1}}},Events={}}
 function real.addBreakpoint(pc,kind,width,label,fn)e.hooks[pc]=e.hooks[pc]or{};table.insert(e.hooks[pc],fn);if mode=='missing_watch' then return nil end;return {isEnabled=function()return true end}end
 function real.Events.createEventListener(event,fn)e.events[event]=e.events[event]or{};table.insert(e.events[event],fn);return{event=event}end
 local function event(name)for _,fn in ipairs(e.events[name]or{})do fn()end end
 local iofake={open=function(path,mode0)
  if path:find('reference')then return{read=function()return mode=='pixel_mismatch' and 'wrong' or 'pixels'end,close=function()return true end}end
  if mode=='io_failure' then error('io unavailable')end
  if mode0=='rb'then return nil end
  return{write=function(_,s)if s:find('"kind":"owner_dma_register"',1,true)then e.raw_dma_record=true end;e.files[path]=mode0=='ab' and 'written' or s;return true end,close=function()return true end}
 end}
 env=setmetatable({PCSX=real,io=iofake,os={getenv=function()return nil end}},{__index=_G});env._G=env
 env.dofile=function(path)
  if path=='owner_manifest' then return{version=1}end
  if path=='native' then return{install=function(cfg,emit,stop)return native end}end
  if path=='resource' then return{install=function(cfg,emit,stop)return resource end}end
  if path=='owner' then return{install=function(cfg,emit,stop)
   env.PCSX.addBreakpoint(123,'Exec',4,'fixture_owner',function()
    if mode=='dma_aggregation' or mode=='dma_then_fault' then
     for _=1,100000 do emit('owner_dma_register',{channel=2,pending_chcr=0x01000401,epoch=true,stage='live',madr=123});emit('owner_dma_admitted',{channel=2,chcr=0x01000401,epoch=true,stage='live',madr=123})end
     if mode=='dma_then_fault' then error('post-DMA fault')end
    end
    if mode=='dma_group_cap' then for i=1,257 do emit('owner_dma_register',{channel=2,pending_chcr=i,epoch=true,stage='live'});emit('owner_dma_admitted',{channel=2,chcr=i,epoch=true,stage='live'})end end
    if mode=='dma_reject_raw' then emit('owner_dma_register',{channel=1,pending_chcr=0x01000200,epoch=true,stage='live',madr=123});emit('owner_reject',{reason='unsupported_dma'});error('unsupported DMA')end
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
  rows={},actions={},owner_manifest='owner_manifest',owner_module='owner',native_module='native',resource_module='resource',native={code_words={}},resource={}}
 for i=1,49 do cfg.rows[i]={index=i,label='row'..i,end_frame=i==49 and 36900 or i*700,reference_pixels='reference'}end
 for i=1,224 do cfg.actions[i]={frame=i,local_frame=i,row=1,button='CIRCLE',down=i%2==1}end
 local M=assert(loadfile(base..'/continuous_glue.lua','t',env))();local h=M.install(cfg)
 if mode=='dma_aggregation' then for _,fn in ipairs(e.hooks[123]or{})do fn()end end
 if mode=='reload' then event('ExecutionFlow::SaveStateLoaded')
 elseif mode=='reset' then event('ExecutionFlow::Reset')
 elseif mode=='forbidden_reload_api' then pcall(env.PCSX.loadSaveState)
 elseif mode=='dma_reject_raw' or mode=='dma_group_cap' or mode=='dma_then_fault' or mode=='unknown_callback' or mode=='event_cap' or mode=='byte_cap' or mode=='summary_exception' or mode=='pause_exception' or mode=='quit_exception' then
  for _,fn in ipairs(e.hooks[123]or{})do fn()end
 else
  for _=1,36900 do event('GPU::Vsync');if h.is_stopped()then break end end
 end
 if mode=='positive' or mode=='dma_aggregation' then
  if mode=='dma_aggregation' then local d=h.summary().dma_logging;check(d.total_observed==200000 and d.total_register==100000 and d.total_admitted==100000 and d.aggregate_lines==2,'200k validated DMA log calls in 2 records')end
  check(h.is_finished() and not h.is_stopped(),'complete one process');check(e.resumes==1 and e.pauses==1 and e.exitcode==0,'one resume normal terminal pause')
  check(e.inputs==224 and e.activations==1 and e.owner_map==1 and e.native_checks==1 and e.resource_checks==1,'all input and gates')
  check(e.files['fixture/final.snapshot']=='terminal-only','terminal snapshot only');check(e.files['fixture/complete.json']~=nil,'complete marker')
  check(#env.phase76_continuous_handles.breakpoints==5 and #env.phase76_continuous_handles.listeners==3,'strong references for every registered object')
 else
  check(h.is_stopped(),'failed scenario must latch stop: '..mode);check(e.quits>=1,'quit attempted despite fault: '..mode);check(e.pauses>=1,'pause attempted: '..mode)
  local inputs=e.inputs;event('GPU::Vsync');event('ExecutionFlow::Run');for _,fn in ipairs(e.hooks[123]or{})do fn()end
  check(e.inputs==inputs,'no inputs/callback execution after stop: '..mode)
  check(e.files['fixture/complete.json']==nil,'no false complete: '..mode)
  if mode=='dma_reject_raw' then check(e.raw_dma_record and h.summary().dma_logging.aggregate_lines==0,'rejected DMA remains an individual raw event')end
  if mode=='dma_then_fault' then check(e.files['fixture/stop.json']:find('200000',1,true)~=nil and e.files['fixture/stop.json']:find('dma_pending',1,true)~=nil,'pending DMA details survive stop')end
 end
 return e
end
for _,mode in ipairs({'positive','dma_aggregation','dma_then_fault','dma_group_cap','dma_reject_raw','native_gate','resource_gate','owner_gate','owner_stop','wrong_hp','bad_pc','bad_cycles','activate_error','pixel_mismatch','screenshot_exception','missing_watch','io_failure','reload','reset','forbidden_reload_api','unknown_callback','event_cap','byte_cap','summary_exception','pause_exception','quit_exception'})do scenario(mode)end
print(string.format('continuous glue mocks: %d scenarios, %d checks passed; no native/game execution',cases,checks))
