-- SPDX-License-Identifier: MIT
-- Native-skip read-only host wiring. Loading this file does not start the guest.
local root=assert(os.getenv('PS1_NATIVE_SKIP_RUN'))
local cfg=dofile(root..'/config.lua');local ffi=require('ffi');local bit=require('bit')
assert(cfg.execution_mode=='reach'or cfg.execution_mode=='branch','Explicit reach or branch mode')
cfg.runtime_authorized=not cfg.preflight and os.getenv('PS1_NATIVE_SKIP_RUNTIME_AUTHORIZATION')==cfg.runtime_authorization_token and type(cfg.runtime_authorization_token)=='string'
ffi.cdef('void _exit(int);')
local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile();local ram=ffi.cast('const uint8_t*',PCSX.getMemPtr())
local handles={};local listeners={};local frame=0;local seq=0;local finished=false;local stage='boot';local stageStart=0;local stageIndex=0;local neutral=0;local promptSeen=false
local lastCycles=0;local placements=0;local placementCommits=0
local entryFrame=nil;local branchLoadPending=false;local branchLoaded=false;local branchRestoreCount=0
local emergency_stop;local aggregate_status=function()return{}end
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local events=assert(io.open(root..'/events.jsonl','wb'));local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local function json(v)
 if type(v)=='number'then assert(v==v and math.abs(v)<math.huge,'Finite JSON number');return string.format('%.0f',v)end
 if type(v)=='boolean'then return tostring(v)end
 if type(v)=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r'):gsub('\t','\\t')..'"'end
 if type(v)=='table'then
  local array=true;local max,count=0,0;for k in pairs(v)do count=count+1;if type(k)~='number'or k%1~=0 or k<1 then array=false else max=math.max(max,k)end end
  if count==0 then array=false end;array=array and max==count
  local out={};if array then for i=1,max do out[#out+1]=json(v[i])end;return '['..table.concat(out,',')..']'end
  for k,x in pairs(v)do out[#out+1]=json(tostring(k))..':'..json(x)end;table.sort(out);return '{'..table.concat(out,',')..'}'
 end
 return 'null'
end
local function save(name,data)
 assert(not name:find('..',1,true)and not name:find('/',1,true),'Private flat output name')
 local f=assert(io.open(root..'/'..name,'wb'));assert(f:write(data));assert(f:close())
end
local function read(name)local f=assert(io.open(root..'/'..name,'rb'));local b=f:read('*a');f:close();return b end
local function g(n)return tonumber(regs.GPR.n[n])end
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function valid(a,n)return a>=0x80000000 and n>=0 and a+n<=0x80200000 end
local function bytes(a,n)assert(valid(a,n),'Bounded RAM read');return ffi.string(ram+bit.band(a,0x1fffff),n)end
local function gprs()local out={};for _,n in ipairs(names)do out[n]=g(n)end;out.hi=g('hi');out.lo=g('lo');return out end
local function state()
 local st=u32(0x8013bd3c);local d=u32(0x8013bf98)
 if not valid(st,0x20)or d>16 then return {initialized=false}end
 local menu=u8(0x8013c12c);local row=u8(0x80156168+menu);local prefix={};for i=0,d-1 do prefix[#prefix+1]=u32(0x80150d08+i*4)end
 return {initialized=true,parameter=u32(0x8013bf78),opcode=u32(0x8013bf7c),depth=d,prefix=prefix,menu=menu,row=row,choice=u8(0x80152660+row),
  vm_argument=u32(0x8013bf78),vm_opcode=u32(0x8013bf7c),vm_depth=d,vm_stack=prefix,state_pointer=st,selector=u8(st+0x12),map=u8(st+0x10),
  raw_pointer=u32(0x8013bd34),unit_pointer=u32(0x8013bd28),scenario_pointer=u32(0x8013bd40),continuation=u32(0x80156488),event_continuation=u32(0x80156488),
  map_flags=u32(0x801503d8),overlay_enable0=bit.band(u8(0x80157b23),1),overlay_enable1=bit.band(u8(0x80157c4f),1),cd_pending=u32(0x80150d54),cd_state=u32(0x80150d50)}
end
local function emit(kind,data)
 if finished then return end
 if seq>=cfg.event_limit then emergency_stop('finite host event budget exhausted',2);return end
 seq=seq+1
 local cycle=tonumber(PCSX.getCPUCycles());assert(cycle>=lastCycles and cycle<9007199254740992,'Pinned uint64 cycle API must be monotonic/exact in Lua number');lastCycles=cycle
 if kind=='generated_placement'or kind=='existing_placement'then
  placements=placements+1;local want=assert(cfg.expected_placements[placements],'Extra initial placement')
  assert(want.kind==kind and want.slot==data.slot and want.value==data.value,'Original initial placement sequence/value changed')
 elseif kind=='placement_committed'then placementCommits=placementCommits+1 end
 local e={seq=seq,kind=kind,frame=frame,cycles=cycle,cpu_pc=tonumber(regs.pc)}
 for k,v in pairs(data or{})do if k=='kind'then e.detail_kind=v else e[k]=v end end;events:write(json(e)..'\n');events:flush()
end
local function release()
 for _,name in ipairs({'START','SELECT','CIRCLE','CROSS','SQUARE','TRIANGLE','UP','DOWN','LEFT','RIGHT','L1','L2','R1','R2'})do if B[name]~=nil then pad.clearOverride(B[name])end end
end
-- This path never calls emit, safe, capture or stop. Even an output/close error
-- cannot recurse into the exhausted logger or let a guest callback return.
emergency_stop=function(reason,code)
 finished=true
 local status={passed=code==0,reason=reason,code=code,frame=frame,cycles=tonumber(PCSX.getCPUCycles()),stage=stage,seq=seq,preflight=cfg.preflight,
  execution_mode=cfg.execution_mode,case=cfg.case,snapshot_restores=branchRestoreCount,host_ram_or_register_writes=0,all_time_stack_highwater_proven=false,
  media_manifest_sha256=cfg.actual_media_manifest_sha256,disc_sha256=cfg.actual_candidate_disc_sha256,direct_terminal_no_logging_reentry=true}
 pcall(release)
 pcall(function()status.dma_nonowner_aggregate=aggregate_status();save('host-status.json',json(status)..'\n')end)
 pcall(function()events:write(json({kind='host_terminal_direct',seq=seq+1,frame=frame,cycles=status.cycles,exit_code=code,reason=reason,synchronous_exit_before_callback_return=true})..'\n');events:flush()end)
 pcall(function()events:close()end);pcall(function()io.stdout:flush();io.stderr:flush()end);ffi.C._exit(code)
end
local function capture_owner_bytes(reader)
 return reader(cfg.core.owner.begin,cfg.core.owner.bytes)
end
local function capture(name,detail)
 if cfg.execution_mode=='branch'and name=='animation-return-1'then assert(u32(cfg.core.state.begin+48)==0,'No pending square request at original animation return')end
 local s=state();local info={frame=frame,cycles=tonumber(PCSX.getCPUCycles()),pc=tonumber(regs.pc),state=s,detail=detail,owner_range=cfg.core.owner}
 save(name..'.ram',bytes(0x80000000,0x200000));save(name..'.owner',capture_owner_bytes(bytes))
 if not cfg.preflight then
  local ss=PCSX.GPU.takeScreenShot();save(name..'.pixels',tostring(ss.data));info.width=tonumber(ss.width);info.height=tonumber(ss.height);info.bpp=tonumber(ss.bpp)
 end
 if name=='prompt-native'then
  assert(s.parameter==0x80011d56 and s.opcode==0x51 and neutral>=2,'New prompt snapshot after neutral observations')
  save(name..'.snapshot',tostring(PCSX.createSaveState()));info.native_coldboot=true;info.observer_state_not_part_of_snapshot=true
 end
 save(name..'.json',json(info)..'\n');emit('capture',{name=name,state=s})
end
local function stop(reason,code)
 if finished then return end;release();emit('host_stop',{reason=reason,exit_code=code,stage=stage,state=state(),synchronous_exit_before_callback_return=true})
 emergency_stop(reason,code)
end
local function safe(fn)
 if finished then return end;local ok,err=xpcall(fn,debug.traceback)
 if not ok then emit('observer_error',{error=tostring(err),registers=gprs(),state=state()});stop(tostring(err),4)end
end
local function watch(a,kind,n,name,fn)
 handles[#handles+1]=PCSX.addBreakpoint(a,kind,n,name,function(ad,wi,ca)safe(function()fn(tonumber(ad),tonumber(wi),tostring(ca))end);return true end)
end
local function bp(a,name,fn)watch(a,'Exec',4,name,function()fn()end)end
local C={cfg=cfg,regs=regs,mem=mem,g=g,u8=u8,u16=u16,u32=u32,valid=valid,bytes=bytes,gprs=gprs,state=state,
 save=save,emit=emit,capture=capture,stop=stop,safe=safe,watch=watch,bp=bp,event_limit=cfg.event_limit,
 core_manifest=cfg.core,loader_manifest=cfg.loader,preserved_words=cfg.preserved_words,
 expected_core=read('expected-core.bin'),expected_boot=read('expected-boot.payload'),expected_job=read('expected-job.bin'),expected_atlas=read('expected-atlas.bin'),
 expected_cache_copy=read('expected-cache-copy.bin'),expected_title_copy=read('expected-title-copy.bin'),expected_maps={},bios_identity_verified=true}
-- Breakpoint tables own finalizable wrappers. Retain them after this chunk
-- returns; callback cycles alone do not establish LuaJIT lifetime.
assert(_G.NATIVE_SKIP_OBSERVER==nil,'One observer root per fresh process')
local lifetime={context=C,host_handles=handles,listeners=listeners,modules={}}
_G.NATIVE_SKIP_OBSERVER=lifetime
C.address_map_schema=dofile(cfg.source_directory..'/validate_address_maps.lua')(cfg,C.expected_boot)
for address,name in pairs(cfg.records)do C.expected_maps[address]=read(name)end
C.native=dofile(cfg.source_directory..'/observe_native.lua')(C)
C.allow_aux_dma=function(a,n)return C.native.allow_aux_dma(a,n)end
local dma=dofile(cfg.source_directory..'/observe_dma.lua')(C)
aggregate_status=dma.summary
C.cache=dofile(cfg.source_directory..'/observe_cache_heap.lua')(C)
C.on_first_map=function(s)
 assert(stage=='boot'and s.parameter==0x80010d03 and s.selector==1 and s.map==1 and s.depth==0,'Verified first-map semantic gate')
 assert(placements==25 and placementCommits==25,'All original initial placements observed and committed')
 release();stage='bridge';stageStart=frame;C.native.boundary('first-map');emit('route_stage',{stage=stage})
end
local integrated=dofile(root..'/observe_integrated.lua')(C)
local random=dofile(cfg.source_directory..'/observe_random.lua')(C)
C.on_outer_return=function(s,counts)
 assert(cfg.execution_mode=='branch'and branchLoaded,'Only restored one-battle branch can finish here')
 local n=C.native.counts;local S=cfg.core.state.begin
 assert(n.commit==1 and counts.commit==1 and n.abi_k0_unresolved==0,'One commit and no unresolved native ABI discrepancy')
 assert(u32(S+48)==0 and u32(S+52)==0,'No pending square request or diagnostic fault')
 if cfg.case=='circle'then assert(n.request==0 and n.consume==0 and n.adapter_success==0 and n.adapter_fallback==1,'Circle uses original animation without square token')
 elseif n.request==1 and n.consume==0 and n.adapter_success==0 and n.adapter_fallback==1 then
  random.finish();C.native.finish();capture('unsupported-fallback',s);emit('square_supported_pair_not_observed',{native_counts=n});stop('square request fell back; supported skip comparison is inconclusive',2)
 else assert(n.request==1 and n.consume==1 and n.adapter_success==1 and n.adapter_fallback==0,'One supported square request and consumption')end
 random.finish();C.native.finish();capture('completed-battle',s);emit('one_battle_complete',{case=cfg.case,native_counts=n,battle_counts=counts});stop('original outer battle return',0)
end
local battle=dofile(cfg.source_directory..'/observe_battle_boundaries.lua')(C)
lifetime.modules={native=C.native,dma=dma,cache=C.cache,integrated=integrated,random=random,battle=battle}
local function matches(want)
 local actual=state();if not actual.initialized then return false end
 for _,k in ipairs({'parameter','opcode','depth','menu','row','choice','state_pointer','selector','map','raw_pointer','continuation'})do if actual[k]~=want[k]then return false end end
 if #actual.prefix~=#want.prefix then return false end;for i,v in ipairs(want.prefix)do if actual.prefix[i]~=v then return false end end
 return true
end
local function action(a)
 assert(B[a.button]~=nil,'Known controller enum');if a.down then pad.setOverride(B[a.button])else pad.clearOverride(B[a.button])end
 emit('controller',{button=a.button,down=a.down,stage=stage,stage_index=stageIndex})
end
bp(0x8006a72c,'finite known prompt input boundary',function()
 if cfg.execution_mode~='reach'then return end
 if not C.native.has_handoff()or not matches(cfg.replay.target)then return end
 assert(stage=='battle'and stageIndex>=22,'Prompt occurred outside expected route')
 release();promptSeen=true
 if u16(0x801557e2)==0 and u16(0x801557e4)==0 and u16(0x801557f2)==0 and u16(0x801557f4)==0 and u16(0x8013c06c)==0 then neutral=neutral+1 else neutral=0 end
 if neutral>=2 then
  assert(u16(0x80011d56)==1,'Original counter sub/mode bytes')
  for i=0,15 do assert(u16(0x80156010+2*i)==0xffff-2^i,'Identity controller mapping')end
  C.native.boundary('prompt-reached');capture('prompt-native',{neutral_observations=neutral});C.native.finish();stop('fresh native coldboot reached known neutral counter prompt',0)
 end
end)
bp(cfg.input_time_anchor.pc,'original bootstrap input-clock anchor',function()
 if cfg.execution_mode~='reach'then return end
 assert(entryFrame==nil,'Single coldboot input-clock anchor');entryFrame=frame
 emit('input_clock_anchor',{original_frame=cfg.input_time_anchor.original_frame,new_frame=entryFrame,offset=entryFrame-cfg.input_time_anchor.original_frame})
end)
C.verify_native_lineage=function(lineage)
 return cfg.execution_mode=='branch'and branchLoadPending and lineage==cfg.lineage and lineage.media_manifest_sha256==cfg.actual_media_manifest_sha256 and lineage.disc_sha256==cfg.actual_candidate_disc_sha256
  and lineage.core_payload_sha256==cfg.core.payload_sha256 and lineage.native_owner.begin==cfg.core.owner.begin
  and lineage.native_owner.end_exclusive==cfg.core.owner.end_exclusive and lineage.native_owner.bytes==cfg.core.owner.bytes
end
listeners[#listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()
 safe(function()
  if cfg.execution_mode~='branch'then error('Coldboot reachability harness prohibits snapshot restoration')end
  assert(branchLoadPending and not branchLoaded and branchRestoreCount==0,'Exactly one explicitly requested branch snapshot load')
  assert(cfg.runtime_authorized==true and not cfg.preflight,'No snapshot load in host preflight')
  assert(tonumber(regs.pc)==0x8006a72c and matches(cfg.replay.target),'Restored exact original neutral prompt/owner signature')
  assert(bytes(cfg.core.owner.begin,cfg.core.owner.bytes)==read('expected-prompt-owner.bin'),'Restored complete code/padding/current state matches verified new snapshot')
  local restored=state();for key,value in pairs(cfg.lineage.owner_pointers)do assert(restored[key]==value,'Restored live owner pointer '..key)end
  for _,range in ipairs(cfg.lineage.owner_ranges)do assert(valid(range.begin,range.bytes),'Restored owner range inside 2 MiB')end
  for _,a in ipairs({0x801557e2,0x801557e4,0x801557f2,0x801557f4,0x8013c06c})do assert(u16(a)==0,'Restored released raw/mapped input')end
  for i=0,15 do assert(u16(0x80156010+2*i)==0xffff-2^i,'Restored identity controller mapping')end
  local S=cfg.core.state.begin
  assert(u32(S+4)==1 and u32(S+8)==1 and u32(S+20)==0 and u32(S+48)==0 and u32(S+52)==0 and u32(S+56)==0,'Fresh released prompt state has no prior accepted square token')
  assert(u32(S+12)>0 and u32(S+16)==u32(S+12),'Prompt owner generation')
  for i,v in ipairs(cfg.replay.target.prefix)do assert(u32(S+24+4*(i-1))==v,'Native prompt owner prefix')end
  C.native.resume_verified_prompt(cfg.lineage);C.cache.resume_verified_prompt()
  branchRestoreCount=1;branchLoaded=true;branchLoadPending=false;frame=0;stage='branch';stageStart=0;release()
  C.native.begin_combat();random.begin();battle.begin();capture('branch-loaded',{lineage=cfg.lineage});emit('branch_ready',{case=cfg.case})
 end)
end)
listeners[#listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 safe(function()
  assert(cfg.execution_mode~='branch'or branchLoaded,'Branch guest execution cannot precede verified restore')
  frame=frame+1;integrated.tick(frame)
  if frame%600==0 then dma.flush_aggregates('periodic cumulative evidence')end
  if frame>=cfg.frames then stop('finite prompt-arrival frame budget exhausted',2)end
  if stage=='branch'then
   if frame==30 then action({button=cfg.case=='circle'and'CIRCLE'or'SQUARE',down=true})elseif frame==32 then action({button=cfg.case=='circle'and'CIRCLE'or'SQUARE',down=false})end
  elseif stage=='boot'then
   assert(frame<=cfg.replay.finite_budgets.first_map,'Finite first-map budget exhausted')
   if entryFrame==nil then return end
   local oldFrame=frame-entryFrame+cfg.input_time_anchor.original_frame
   for _,a in ipairs(cfg.replay.integrated_prelude.actions)do if a.frame==oldFrame then action(a)end end
   local pulse=cfg.replay.integrated_prelude.circle_pulses
   if oldFrame>=pulse.begin then if oldFrame%pulse.period==pulse.down_remainder then action({button='CIRCLE',down=true})elseif oldFrame%pulse.period==pulse.up_remainder then action({button='CIRCLE',down=false})end end
  elseif stage=='bridge'then
   local elapsed=frame-stageStart
   for _,a in ipairs(cfg.replay.proposed_bridge.actions)do if a.frame==elapsed then action(a)end end
   if elapsed>=300 and matches(cfg.replay.proposed_bridge.target)then
    capture('bridge-loaded-menu');stage='battle';stageIndex=1;stageStart=frame;emit('route_stage',{stage=stage,index=stageIndex,label=cfg.replay.battle[stageIndex].label})
   elseif elapsed>=cfg.replay.proposed_bridge.budget then capture('bridge-mismatch');stop('first-map to loaded-menu bridge did not match',2)end
  elseif stage=='battle'and not promptSeen then
   local s=cfg.replay.battle[stageIndex];local elapsed=frame-stageStart
   for _,a in ipairs(s.actions)do if a.frame==elapsed then action(a)end end
   if elapsed>=s.frames and matches(s.final)then
    release();capture('route-'..s.label);stageIndex=stageIndex+1;stageStart=frame
    assert(stageIndex<=#cfg.replay.battle,'Final prompt interval ended without neutral prompt hook')
    emit('route_stage',{stage=stage,index=stageIndex,label=cfg.replay.battle[stageIndex].label})
   elseif elapsed>=s.frames+cfg.replay.finite_budgets.per_stage_extension then capture('route-mismatch-'..s.label);stop('recorded route endpoint mismatch',2)end
  end
 end)
end)
emit('host_observers_armed',{preflight=cfg.preflight,execution_mode=cfg.execution_mode,case=cfg.case,host_ram_or_gpr_writes=0,snapshot_restore=cfg.execution_mode=='branch',
 native_breakpoints=#C.native.handles,host_breakpoints=#handles,dma_breakpoints=#dma.handles,random_breakpoints=#random.handles,battle_breakpoints=#battle.handles})
local function registration_state()
 local out={groups={},total=0,listeners=#listeners}
 local groups={host=handles,native=C.native.handles,dma=dma.handles,integrated=integrated.handles,random=random.handles,battle=battle.handles}
 for name,list in pairs(groups)do
  local enabled=0
  for _,handle in ipairs(list)do
   assert(type(handle.isEnabled)=='function','Fixed Redux live breakpoint query')
   assert(handle:isEnabled(),'Every retained breakpoint is still enabled: '..name)
   enabled=enabled+1
  end
  out.groups[name]={registered=#list,enabled=enabled};out.total=out.total+#list
 end
 assert(out.total>0 and out.listeners==2,'Actual registered breakpoint/listener counts')
 return out
end
lifetime.registration_before_return=registration_state()
local function live_after_return()
 assert(_G.NATIVE_SKIP_OBSERVER==lifetime and lifetime.context==C,'Explicit global context root survived GC')
 assert(lifetime.driver_gc_collections==2,'Driver forced GC after dofile returned')
 local registration=registration_state()
 assert(json(registration)==json(lifetime.registration_before_return),'Same live breakpoint registrations after forced GC')
 return registration
end
lifetime.runtime_after_return=function()
 assert(not cfg.preflight and cfg.runtime_authorized==true,'Reviewed runtime launch only')
 assert(tonumber(PCSX.getCPUCycles())==0,'Guest must not start before successful observer setup')
 live_after_return();release()
 if cfg.execution_mode=='branch'then
  assert(type(cfg.snapshot)=='string'and cfg.lineage,'Verified private snapshot path and lineage required')
  branchLoadPending=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ'))
  assert(branchLoaded and branchRestoreCount==1 and not branchLoadPending,'Synchronous single restore validation completed before run')
  live_after_return()
 end
 save('runtime-setup-ready.json',json({passed=true,execution_mode=cfg.execution_mode,cycles=tonumber(PCSX.getCPUCycles()),snapshot_restores=branchRestoreCount,live_registration=registration_state()})..'\n')
end
lifetime.host_preflight_after_return=function()
 assert(cfg.preflight and lifetime.chunk_return_expected,'Host preflight called only after registration chunk return')
 local registration=live_after_return()
 assert(tonumber(PCSX.getCPUCycles())==0,'Host-only preflight must have zero guest cycles')
 local originalOwner=cfg.core.owner;local captureLayoutCases=0
 -- Self-authored address-adapter test of the exact capture reader. No debugger
 -- address, guest bytes, manifest file or registered handle is modified.
 for _,begin in ipairs({0x801f6004,0x801f6180})do
  cfg.core.owner={begin=begin,end_exclusive=begin+4096,bytes=4096}
  local observed=capture_owner_bytes(function(a,n)assert(a==begin and n==4096,'Capture selects manifest owner');return tostring(a)..':'..n end)
  assert(observed==tostring(begin)..':4096','Capture adapter result');captureLayoutCases=captureLayoutCases+1
 end
 cfg.core.owner=originalOwner
 capture('host-zero-capture',{host_only=true,not_game_evidence=true})
 save('host-zero-capture.snapshot',tostring(PCSX.createSaveState()))
 save('host-api-check.json',json({jit=jit.version,guest_cycles_before=0,guest_cycles_after=tonumber(PCSX.getCPUCycles()),registers=gprs(),
  registration_before_return=lifetime.registration_before_return,registration_after_return_and_gc=registration,
  explicit_global_root=true,after_dofile_return=true,forced_gc_collections=lifetime.driver_gc_collections,module_contract_checks=lifetime.module_contract_checks,
  owner_capture_layout_cases=captureLayoutCases,address_map_schema=C.address_map_schema,modules_loaded=6,derived_title_loaded=true,snapshot_creation_api=type(PCSX.createSaveState),read_only_capture_tested=true,snapshot_creation_tested=true,cycle_api_bits=64})..'\n')
 assert(tonumber(PCSX.getCPUCycles())==0,'Guest did not advance during host capture')
 stop('source syntax/live registrations after return and forced GC/read-only capture passed at zero guest cycles',0)
end
if cfg.preflight then lifetime.chunk_return_expected=true;return end
assert(cfg.runtime_authorized==true,'Parent must explicitly authorize this exact prepared runtime before guest start')
print('NATIVE SKIP REACHABILITY OBSERVER READY');io.stdout:flush()
