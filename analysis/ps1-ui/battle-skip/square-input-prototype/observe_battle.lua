-- SPDX-License-Identifier: MIT
-- Bounded host-controlled original-consumer prototype for one ordinary exchange. Not a native patch.
local root=assert(os.getenv('PS1_PHASE_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
local adapter=nil;local adapterFinished=false;local adapterCalls=0;local hostRegisterWrites=0;local hostMemoryWrites=0
local requestContext
local Input=dofile(assert(os.getenv('PS1_SQUARE_SOURCE_DIR'))..'/input_contract.lua');local request=Input.new();local inputCall=nil;local inputCallNumber=0;local inputLocalWrites=0
local frame=0;local ready=false;local seq=0;local writes=0;local pointCounts={};local pending={};local afterHooks={};local watchedRaw=nil
battle_bps={};battle_listeners={};local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local function json(x)
 if type(x)=='table' then local a={};for k,v in pairs(x) do a[#a+1]=json(tostring(k))..':'..json(v) end;table.sort(a);return '{'..table.concat(a,',')..'}' end
 if type(x)=='string' then return '"'..x:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r')..'"' end
 if type(x)=='number' then return string.format('%.0f',x) end
 if type(x)=='boolean' then return tostring(x) end
 return 'null'
end
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function valid(a,n)return a>=0x80000000 and a+n<=0x80200000 end
local function gprs()local out={};for _,n in ipairs(names) do out[n]=tonumber(regs.GPR.n[n]) end;return out end
local function small(a,n)local out={};for i=0,math.min(n,8)-1 do out[tostring(i)]=u8(a+i) end;return out end
local function state()
 local out={raw_pointer=u32(0x8013bd34),state_pointer=u32(0x8013bd3c),queue=u16(0x80157428),side_flag=u32(0x80151450),queue_n=u8(0x8015742e),queue_done=u8(0x80157431)}
 for side=0,1 do local p=side==0 and 0x8013c110 or 0x8013c108;out['result'..side]={base=p,flags=u16(p),d2=u16(p+2),d4=u16(p+4),tail=u16(p+6)} end
 out.descriptor_hp={};for _,p in ipairs({0x8015a428,0x801557c0,0x8015d948,0x80156278}) do out.descriptor_hp[string.format('%08x',p)]={hp=u16(p+14),max_hp=u16(p+16)} end
 if valid(out.state_pointer,0x13) then out.selector=u8(out.state_pointer+0x12) end
 out.script_parameter=u32(0x8013bf78);out.opcode=u32(0x8013bf7c);out.menu_id=u8(0x8013c12c)
 out.menu_row=u8(0x80156168+out.menu_id);out.semantic_choice=u8(0x80152660+out.menu_row)
 out.pad_raw_edge=u16(0x801557e2);out.pad_raw_held=u16(0x801557e4)
 out.pad_mapped_edge=u16(0x801557f2);out.pad_mapped_held=u16(0x801557f4)
 out.synthetic_input=u16(0x8013c06c);out.loop_flags=u32(0x80155800);out.other_flags=u32(0x80156cb8)
 out.rng_seed=u32(0x80008464);out.vm_depth=u32(0x8013bf98);out.vm_stack={};for i=0,math.min(out.vm_depth,16)-1 do out.vm_stack[tostring(i)]=u32(0x80150d08+i*4)end
 out.event_continuation=u32(0x80156488);out.sound_queue_count=u8(0x801565f9);out.cd_pending=u32(0x80150d54);out.cd_state=u32(0x80150d50);out.bgm={bank=u8(0x801565f8),state=u8(0x801565fb),sequence=u16(0x801565fc),soundbank=u16(0x801565fe),left=u16(0x801565f4),right=u16(0x801565f6)}
 out.raw_release_repeat=u16(0x801557e6);out.mapped_release_repeat=u16(0x801557f6)
 out.raw_hp0=u16(0x8019ad4c);out.raw_hp1=u16(0x8019aed2)
 return out
end
local function emit(kind,data)
 seq=seq+1;data=data or {};data.kind=kind;data.seq=seq;data.frame=frame;data.cycles=tonumber(PCSX.getCPUCycles());data.pc=tonumber(regs.pc);data.ra=tonumber(regs.GPR.n.ra)
 local f=assert(io.open(root..'/events.jsonl','a'));f:write(json(data)..'\n');f:close();return seq
end
local function isBranch(w)
 local op=bit.rshift(w,26);local fn=bit.band(w,63)
 return op==1 or (op>=2 and op<=7) or (op==0 and (fn==8 or fn==9)) or (op>=16 and op<=19 and bit.band(bit.rshift(w,21),31)==8)
end
local knownDelayAfter={[0x800d0ce0]=0x800d0ce8}
local function postHook(pc)
 if afterHooks[pc] then return end
 afterHooks[pc]=true;battle_bps[#battle_bps+1]=PCSX.addBreakpoint(pc,'Exec',4,'store after',function()
  if ready and pending[pc] then
   for _,p in ipairs(pending[pc]) do emit('post_store',{write_seq=p.seq,address=p.addr,width=p.width,bytes=small(p.addr,p.width),state=state(),timing='after store at validated successor PC before its instruction'}) end
   pending[pc]=nil
  end;return true
 end)
end
local function recordWrite(label,addr,width,cause)
 if not ready then return true end
 writes=writes+1
 if writes>20000 then emit('observation_limit',{writes=writes});PCSX.quit(3);return true end
 local pc=tonumber(regs.pc);local cpu=tostring(cause)=='Lua Breakpoint'
 local d={label=label,address=addr,width=width,cause=tostring(cause),state=state(),gpr=gprs(),bytes=small(addr,width),timing=cpu and 'pre-CPU-store' or 'notification timing depends on cause'}
 if valid(pc,4) then d.instruction=u32(pc);d.previous_instruction=u32(pc-4);d.possible_delay_slot=isBranch(d.previous_instruction) end
 local id=emit('write',d)
 if cpu and valid(pc,4) and (not d.possible_delay_slot or knownDelayAfter[pc]) then local nextpc=knownDelayAfter[pc] or pc+4;pending[nextpc]=pending[nextpc] or {};pending[nextpc][#pending[nextpc]+1]={seq=id,addr=addr,width=width};postHook(nextpc) end
 return true
end
local function watch(a,n,label,filter)
 battle_bps[#battle_bps+1]=PCSX.addBreakpoint(a,'Write',n,label,function(addr,width,cause)
  if filter and not filter(addr,width) then return true end
  return recordWrite(label,addr,width,cause)
 end)
end
local function watchRaw()
 local p=u32(0x8013bd34)
 if p==watchedRaw then return end
 if valid(p,256*0x1e) then
  watchedRaw=p;emit('raw_watch_contract',{base=p,rows=256,stride=30,hp_offset=22,scope='byte index candidate domain, not allocation size proof'})
  watch(p,256*0x1e,'raw_hp_candidate',function(a,n)
   a=bit.band(a,0x1fffff)+0x80000000
   if not ready then return false end
   for i=math.max(0,math.floor((a-p)/30)),math.min(255,math.floor((a+n-1-p)/30)) do
    local hp=p+i*30+22;if a<hp+2 and a+n>hp then return true end
   end;return false
  end)
 end
end
local function capture(name,save)
 local ss=PCSX.GPU.takeScreenShot();local f=assert(io.open(root..'/'..name..'.pixels','wb'));f:write(tostring(ss.data));f:close()
 f=assert(io.open(root..'/'..name..'.json','w'));f:write(json({width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),frame=frame,pc=tonumber(regs.pc),state=state()})..'\n');f:close()
 if save then
  f=assert(io.open(root..'/'..name..'.snapshot','wb'));f:write(tostring(PCSX.createSaveState()));f:close()
  f=assert(io.open(root..'/'..name..'.ram','wb'));f:write(ffi.string(PCSX.getMemPtr(),0x200000));f:close()
 end
end
watch(0x8013c108,16,'result_records');watch(0x80157428,12,'display_queue');watch(0x80151450,2,'side_flag')
watch(0x8013bd34,4,'raw_pointer')
for _,p in ipairs({0x8015a428,0x801557c0,0x8015d948,0x80156278}) do watch(p+0x0e,4,'display_descriptor_hp_'..string.format('%08x',p)) end
local points={{0x8006a72c,'prompt_input_entry'},{0x8006ae70,'prompt_input_return'},{0x8006b64c,'button_filter_entry'},{0x8006b7d0,'button_filter_return'},{0x80069850,'system_reset_entry'},{0x8009426c,'calculate_command_entry'},{0x8009510c,'producer_entry'},{0x800957a8,'commit_command_entry'},{0x80094e14,'descriptor_initial_hp_copy'},{0x80094e20,'descriptor_initial_maxhp_copy'},{0x80095758,'calculation_store'},{0x8009598c,'commit_damage_read'},{0x80095a38,'raw_index_read'},{0x80095a64,'raw_hp_store'},
 {0x80064578,'normal_enqueue_entry'},{0x800645fc,'enqueue_result1_decrement'},{0x80064650,'enqueue_result0_decrement'},
 {0x80064668,'normal_queue_add'},{0x8006468c,'normal_enqueue_return'},{0x800d0c50,'display_step_entry'},{0x800d0c84,'display_queue_consume'},{0x800d0ce0,'display_hp_store'},{0x800d0ce4,'display_hp_floor'},{0x80095e04,'kill_hp_zero'},{0x800dbc5c,'absorption_enqueue'}}
for _,v in ipairs(points) do
 battle_bps[#battle_bps+1]=PCSX.addBreakpoint(v[1],'Exec',4,v[2],function()
  if ready then pointCounts[v[2]]=(pointCounts[v[2]] or 0)+1
   if pointCounts[v[2]]<=20000 then local d={label=v[2],ordinal=pointCounts[v[2]],state=state(),gpr=gprs()};local source=tonumber(regs.GPR.n.s3);if (v[1]==0x80094e14 or v[1]==0x80094e20) and valid(source,0x1c) then d.calculation_source_hp=u16(source+0x16);d.calculation_source_maxhp=u16(source+0x1a) end;if v[1]==0x80095a38 then local a=tonumber(regs.GPR.n.sp)+tonumber(regs.GPR.n.s3)+0x1d0;if valid(a,1) then d.raw_index_address=a;d.raw_index_byte=u8(a) end end;emit('point',d) end
  end;return true
 end)
end
local function bp(a,n,cb)
 battle_bps[#battle_bps+1]=PCSX.addBreakpoint(a,'Exec',4,n,function()if ready then local ok,err=xpcall(cb,debug.traceback);if not ok then emit('observer_error',{error=tostring(err),state=state()});PCSX.quit(4)end end;return true end)
end
local function boundary(name)
 emit('boundary',{name=name,state=state()})
 local f=assert(io.open(root..'/'..name..'.ram','wb'));f:write(ffi.string(PCSX.getMemPtr(),0x200000));f:close()
end
requestContext=function(synthetic)
 local d=u32(0x8013bf98);local c={parameter=u32(0x8013bf78),opcode=u32(0x8013bf7c),depth=d,stack={},menu=u8(0x8013c12c),identity=true,
  raw={u16(0x801557e2),u16(0x801557e4),u16(0x801557e6)},mapped={u16(0x801557f2),u16(0x801557f4),u16(0x801557f6)},synthetic=synthetic or u16(0x8013c06c)}
 assert(d<=16,'VM depth bound');for i=1,d do c.stack[i]=u32(0x80150d08+(i-1)*4)end
 if valid(c.parameter,2)then c.sub=u8(c.parameter);c.mode=u8(c.parameter+1)end
 c.row=u8(0x80156168+c.menu);c.choice=u8(0x80152660+c.row)
 for i=0,15 do if u16(0x80156010+i*2)~=0xffff-2^i then c.identity=false end end
 return c
end
local function requestTransition(before,where)
 if before~=request.phase then emit('request_transition',{where=where,before=before,after=request.phase,reason=request.last_reason,accepted=request.accepted,consumed=request.consumed,completed=request.completed,epoch=request.epoch})end
end
bp(0x80069ad4,'request scope at VM dispatch',function()
 local before=request.phase;request:dispatch(requestContext());requestTransition(before,'vm dispatch')
end)
bp(0x8006a72c,'capture input owner before synthetic clear',function()
 inputCallNumber=inputCallNumber+1;local c=requestContext();local before=request.phase
 request:prompt(c);requestTransition(before,'prompt entry')
 inputCall={id=inputCallNumber,epoch=request.epoch,context=c,entry=gprs(),patched=false}
 emit('prompt_admission_sample',{call=inputCallNumber,armed=request.armed,eligible=Input.eligible(c),context=c,epoch=request.epoch})
end)
bp(0x8006a7ac,'scoped local square decision',function()
 assert(inputCall and inputCall.epoch==request.epoch,'Matching input call epoch')
 local c=requestContext(inputCall.context.synthetic)
 assert(u16(0x8013c06c)==0,'Original one-shot synthetic consumer completed')
 local before=request.phase
 if request:admit(c,inputCall.id)then
  local old=tonumber(regs.GPR.n.s0);assert(old==0x80,'Only lone original square local value')
  inputLocalWrites=inputLocalWrites+1;regs.GPR.n.s0=bit.bor(old,0x20);inputCall.patched=true
  assert(u16(0x801557e2)==0x80 and u16(0x801557e4)==0x80 and u16(0x801557f2)==0x80 and u16(0x801557f4)==0x80 and u16(0x8013c06c)==0,'Pad/synthetic memory remains original square')
  emit('input_local_write',{call=inputCall.id,register='s0',before=old,after=tonumber(regs.GPR.n.s0),ordinal=inputLocalWrites,request_id=request.accepted,context=c,state=state()})
 end
 requestTransition(before,'local admission')
end)
bp(0x8006ae88,'prompt callee-saved restoration',function()
 if inputCall and inputCall.patched then
  for _,n in ipairs({'s0','s1','s2','s3','sp','ra'})do assert(tonumber(regs.GPR.n[n])==inputCall.entry[n],'Prompt epilogue restored '..n)end
  emit('input_original_return',{call=inputCall.id,value=tonumber(regs.GPR.n.v0),restored=true,state=state()})
 end
end)
bp(0x80069850,'clear request on original reset',function()
 local interrupted=adapter~=nil;adapter=nil;request:restore();inputCall=nil;emit('input_epoch_reset',{epoch=request.epoch,reason='system reset',empty=request:empty(),interrupted_adapter=interrupted});if interrupted then emit('observer_error',{error='System reset interrupted adapter; discarded old host state'});PCSX.quit(4)end
end)
local fetchCounts={};local selected={[0x80011e4f]='before-calculate',[0x80011e5c]='before-animation',[0x80011e61]='animation-return',[0x8001385e]='map-rebuild-entry',[0x80011e64]='map-rebuild-return',[0x80011eee]='before-commit',[0x80011ef0]='after-commit',[0x80018460]='cleanup-entry',[0x80018462]='cleanup-return'}
bp(0x80069d30,'VM fetch',function()
 local p=tonumber(regs.GPR.n.v0);if not valid(p,2)then error('Invalid VM fetch pointer')end
 fetchCounts[p]=(fetchCounts[p]or 0)+1
 emit('vm_fetch',{fetch_pc=p,opcode=u8(p),subcode=u8(p+1),ordinal=fetchCounts[p],state=state()})
 if selected[p]then boundary(selected[p]..'-'..fetchCounts[p])end
 if p==0x80011e61 then assert(request:empty()and adapter==nil,'No request at animation return');emit('request_empty_at_animation_return',{empty=true,accepted=request.accepted,consumed=request.consumed,completed=request.completed})end
 if p==0x800173b1 then assert(adapter==nil and request:empty(),'No outstanding request or adapter at outer return');if cfg.case=='square'then assert(adapterFinished and request.accepted==1 and request.consumed==1 and request.completed==1 and inputLocalWrites==1,'Square one-shot completion')else assert(not adapterFinished and request.accepted==0 and adapterCalls==0 and hostRegisterWrites==0 and hostMemoryWrites==0 and inputLocalWrites==0,'Circle original path must have zero host writes')end;emit('input_case_complete',{case=cfg.case,accepted=request.accepted,consumed=request.consumed,completed=request.completed,input_local_writes=inputLocalWrites,empty=request:empty(),adapter_calls=adapterCalls,host_register_writes=hostRegisterWrites,host_memory_writes=hostMemoryWrites});assert(pointCounts.commit_command_entry==1,'Expected exactly one original commit');capture('final',true);emit('slice_complete',{reason='first outer battle call return before next parent command',stop_fetch=p,state=state(),writes=writes,point_counts=pointCounts,pending_after=pending});PCSX.quit(0)end
end)
bp(0x80069af4,'VM handler return',function()
 local r=tonumber(regs.GPR.n.v0);if r~=0 then local before=request.phase;request:vm_return(u32(0x8013bf78),u32(0x8013bf7c),r,requestContext(),inputCall and inputCall.id);requestTransition(before,'vm return');emit('vm_return',{value=r,state=state()})end
end)
local randPending={};local randHooks={};local randCount=0
bp(0xbfc062fc,'OpenBIOS rand entry',function()
 randCount=randCount+1;local ra=tonumber(regs.GPR.n.ra)
 local e={ordinal=randCount,seed_before=u32(0x80008464),return_pc=ra,game_stub=tonumber(regs.GPR.n.t1),state=state()}
 assert(not randPending[ra],'Nested rand at same return PC');randPending[ra]=e;emit('rng_entry',e)
 if not randHooks[ra]then randHooks[ra]=true;bp(ra,'rand caller return',function()
  if randPending[ra]then local e=randPending[ra];randPending[ra]=nil;emit('rng_return',{ordinal=e.ordinal,return_pc=ra,seed_before=e.seed_before,seed_after=u32(0x80008464),value=tonumber(regs.GPR.n.v0),state=state()})end
 end)end
end)
bp(0xbfc06328,'OpenBIOS srand entry',function()emit('srand_entry',{argument=tonumber(regs.GPR.n.a0),seed_before=u32(0x80008464),state=state()})end)
bp(0x80055410,'sound enqueue',function()emit('sound_enqueue',{command=tonumber(regs.GPR.n.a0),a1=tonumber(regs.GPR.n.a1),state=state()})end)
for _,v in ipairs({{0x80055d20,'bgm_play'},{0x80055dc4,'bgm_volume'},{0x800d3b50,'script_random_selector'},{0x80086244,'map_loader'},{0x80087898,'map_visibility'}})do bp(v[1],v[2],function()emit(v[2],{gpr=gprs(),state=state()})end)end
local function g(n)return tonumber(regs.GPR.n[n])end
local function setreg(n,v)
 local old=g(n);regs.GPR.n[n]=v;hostRegisterWrites=hostRegisterWrites+1
 emit('host_gpr_write',{register=n,before=old,after=g(n),ordinal=hostRegisterWrites})
end
local function setpc(v)
 local old=tonumber(regs.pc);regs.pc=v;hostRegisterWrites=hostRegisterWrites+1
 emit('host_pc_write',{before=old,after=tonumber(regs.pc),ordinal=hostRegisterWrites})
end
local function setargument(v)
 local old=u32(0x8013bf78);mem:writeU32At(v,0x8013bf78);hostMemoryWrites=hostMemoryWrites+1
 assert(u32(0x8013bf78)==v,'VM argument write readback')
 emit('host_vm_argument_write',{address=0x8013bf78,before=old,after=v,ordinal=hostMemoryWrites})
end
local function qzero()return u16(0x80157428)==0 and u16(0x8015742a)==0 and u16(0x8015742c)==0 end
local savedNames={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra','hi','lo'}
local calleeSaved={'s0','s1','s2','s3','s4','s5','s6','s7','gp','sp','s8'}
local function checkProtected()
 assert(u16(0x8019ad4c)==adapter.raw0 and u16(0x8019aed2)==adapter.raw1,'Adapter must not alter raw HP')
 assert(u16(0x8013c112)==adapter.damage0 and u16(0x8013c10a)==adapter.damage1,'Adapter must preserve commit results')
 assert(u16(0x8013c110)==3 and u16(0x8013c108)==2,'Only guarded ordinary pair')
 assert(u32(0x8013bf98)==adapter.depth,'No VM stack surgery')
end
local function callOriginal(address,name)
 adapterCalls=adapterCalls+1;assert(adapterCalls<=128,'Bounded original consumer count')
 adapter.last=name;adapter.calleeSaved={};for _,n in ipairs(calleeSaved)do adapter.calleeSaved[n]=g(n)end
 emit('adapter_call',{ordinal=adapterCalls,name=name,target=address,side=adapter.side,state=state(),gpr=gprs()})
 setreg('ra',0x800d5660);setpc(address)
end
local function startSide()
 local p=adapter.side==0 and 0x801606db or 0x801636db
 assert(u8(p-1)==0x70 and u8(p)==0x0e and u8(p+1)==1 and u8(p+2)==1,'Original loaded limit operands')
 assert(qzero()and u8(0x8015742e)==0 and u8(0x8015742f)==0 and u8(0x80157430)==0,'Clean initial queues/counters')
 assert(u32(0x80151450)==(adapter.side==0 and 1 or 3),'Original side at side start')
 setargument(p);callOriginal(0x800d700c,'limits')
end
bp(0x800d5660,'bounded animation consumer adapter',function()
 if not adapter then
  local supported=u16(0x8013c110)==3 and u16(0x8013c108)==2
  if not request:consume(requestContext(),supported)then emit('adapter_passthrough',{request_phase=request.phase,reason=request.last_reason,state=state()});return end
  emit('request_consumed',{accepted=request.accepted,consumed=request.consumed,epoch=request.epoch,state=state()})
  assert(not adapterFinished,'Adapter cannot start twice')
  assert(u32(0x8013bf78)==0x8001845f and u32(0x8013bf7c)==0x70,'Only root 70/05')
  assert(u16(0x8013c110)==3 and u16(0x8013c108)==2,'Ordinary live pair only')
  assert(u32(0x80153554)==0,'Original 70/05 signal init preserved')
  for i=0,15 do assert(u16(0x801574e2+i*2)==0,'Original 70/05 table init preserved')end
  assert(g('ra')==0x800d4708,'Original subdispatcher return')
  adapter={side=0,depth=u32(0x8013bf98),argument=u32(0x8013bf78),raw0=u16(0x8019ad4c),raw1=u16(0x8019aed2),damage0=u16(0x8013c112),damage1=u16(0x8013c10a),registers={},drains=0}
  for _,n in ipairs(savedNames)do adapter.registers[n]=g(n)end
  boundary('adapter-entry');emit('adapter_start',{state=state(),gpr=gprs(),hi=g('hi'),lo=g('lo')});startSide();return
 end
 checkProtected();for _,n in ipairs(calleeSaved)do assert(g(n)==adapter.calleeSaved[n],'Original consumer callee-saved register '..n)end
 emit('adapter_return',{ordinal=adapterCalls,name=adapter.last,side=adapter.side,value=g('v0'),state=state(),gpr=gprs()})
 local last=adapter.last
 if last=='limits'then assert(g('v0')==0x6003 and u8(0x80157431)==1 and u8(0x80157432)==1,'Limit owner');callOriginal(0x800d716c,'phase-toggle')
 elseif last=='phase-toggle'then assert(g('v0')==0x6001 and u32(0x80151450)==(adapter.side==0 and 5 or 7),'Phase owner');callOriginal(0x80064694,'attacker-en')
 elseif last=='attacker-en'then callOriginal(0x8006450c,'defender-en')
 elseif last=='defender-en'then callOriginal(0x80064578,'hp-enqueue')
 elseif last=='hp-enqueue'or last=='drain'then
  if qzero()then
   assert(u8(0x8015742e)==255 and u8(0x8015742f)==255 and u8(0x80157430)==255,'All enqueue consumers completed')
   assert(u16(adapter.side==0 and 0x8013c114 or 0x8013c10c)==0,'Selected display result consumed')
   callOriginal(0x800d7b60,'side-end')
  else adapter.drains=adapter.drains+1;assert(adapter.drains<=96,'Drain bound');callOriginal(0x800d0b98,'drain')end
 elseif last=='side-end'then
  assert(qzero()and u8(0x8015742e)==0 and u8(0x8015742f)==0 and u8(0x80157430)==0,'Side cleanup zeros')
  assert(g('v0')==(adapter.side==0 and 0x500b or 0x5001),'Only observed normal counter dispatch')
  if adapter.side==0 then adapter.side=1;startSide()
  else
   assert(u32(0x80151450)==7,'Second side final phase');checkProtected();boundary('adapter-complete')
   setargument(adapter.argument)
   for _,n in ipairs(savedNames)do setreg(n,adapter.registers[n])end
   setreg('v0',0x6001);setpc(adapter.registers.ra)
   for _,n in ipairs(savedNames)do assert(g(n)==(n=='v0'and 0x6001 or adapter.registers[n]),'Restored original GPR/HI/LO '..n)end
   emit('adapter_finished',{original_calls=adapterCalls,drain_calls=adapter.drains,host_register_writes=hostRegisterWrites,host_memory_writes=hostMemoryWrites,return_value=0x6001,return_pc=adapter.registers.ra,vm_depth=u32(0x8013bf98),state=state(),gpr=gprs()})
   adapterFinished=true;adapter=nil;request:complete();emit('request_completed',{completed=request.completed,empty=request:empty(),state=state()})
  end
 else error('Unknown adapter stage')end
end)
battle_listeners[#battle_listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()local ok,err=xpcall(function()
 local interrupted=adapter~=nil;adapter=nil;request:restore();inputCall=nil;if interrupted then emit('observer_error',{error='Snapshot restored during adapter; discarded old host state',empty=request:empty()});PCSX.quit(4);return end;ready=true;frame=0;emit('input_epoch_reset',{epoch=request.epoch,reason='snapshot restore',empty=request:empty()});emit('snapshot_restored',{state=state()});watchRaw();capture('initial',true);if cfg.case=='preheld'then pad.setOverride(B.SQUARE);emit('controller',{button='SQUARE',down=true,reason='held before first restored prompt poll'})end
end,debug.traceback);if not ok then request:clear('restore callback error');adapter=nil;inputCall=nil;emit('observer_error',{error=tostring(err)});PCSX.quit(4)end end)
battle_listeners[#battle_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()local ok,err=xpcall(function()
 if not ready then if not battle_load_requested then battle_load_requested=true;PCSX.loadSaveState(Support.File.open(cfg.snapshot,'READ')) end;return end
 frame=frame+1;watchRaw()
 for _,a in ipairs(cfg.actions) do if frame==a.frame then if a.down then pad.setOverride(B[a.button]) else pad.clearOverride(B[a.button]) end;emit('controller',{button=a.button,down=a.down}) end end
 if frame%300==0 then emit('sample',{state=state()});capture(string.format('frame-%04d',frame),false) end
 if frame>=cfg.frames then if cfg.case=='preheld'or cfg.case=='chord'then assert(request.accepted==0 and request.consumed==0 and adapterCalls==0 and inputLocalWrites==0 and hostRegisterWrites==0 and hostMemoryWrites==0,'Negative case must not mutate or start adapter');request:clear('negative observation ended');emit('input_case_complete',{case=cfg.case,accepted=request.accepted,consumed=request.consumed,completed=request.completed,input_local_writes=inputLocalWrites,empty=request:empty(),adapter_calls=adapterCalls,host_register_writes=hostRegisterWrites,host_memory_writes=hostMemoryWrites})else error('Full exchange did not reach normal outer return')end;capture('final',true);emit('slice_complete',{state=state(),writes=writes,point_counts=pointCounts,pending_after=pending});PCSX.quit(0) end
end,debug.traceback);if not ok then emit('observer_error',{error=tostring(err),state=state()});PCSX.quit(4)end end)
emit('observer_armed',{snapshot_required=true})
