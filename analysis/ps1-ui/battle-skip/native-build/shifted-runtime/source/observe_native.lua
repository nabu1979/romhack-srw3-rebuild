-- SPDX-License-Identifier: MIT
-- PREPARATION ONLY: this module has not been run against a game.
-- C supplies verified logging/capture/stop adapters and the ACTUAL media manifest.
-- No PC/GPR/RAM writes; no executable injection or save-state restoration.
return function(C)
 local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
 local M,L=assert(C.core_manifest),assert(C.loader_manifest)
 local labels=assert(L.labels);local contract=assert(L.contract)
 local expected=assert(C.expected_core);assert(#expected==4096,'Exact self-authored payload')
 assert(contract.aux_sha256==M.payload_sha256,'Actual media/core manifest identity')
 assert(contract.target_sha256==M.expected_base_boot_sha256,'Actual integrated target; fixture contract forbidden')
 assert(type(C.emit)=='function'and type(C.capture)=='function'and type(C.stop)=='function','Verified host adapters required')
 local B,E,S,CE=M.owner.begin,M.owner.end_exclusive,M.state.begin,M.code.end_exclusive
 local TEMP,TE=0x801e8000,0x801e9000
 local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
 local handles={};local active={};local hooks={};local policies={};local ioActive={};local returnHooks={};local calleeActive={}
 local boot=false;local copied=false;local init=false;local published=false;local handed=false;local stopped=false;local bootContext=nil
 local foreignWriteCaptured=false;local foreignReadCaptured=false;local irqProof=nil
 local biosPolicy=assert(C.cfg.bios_epc_policy,'Fixed BIOS return policy required')
 local flushCount=0;local flushReturned=0;local auxRead=false;local inIrq=false;local combat=false
 local counts={owner_cpu_writes=0,owner_dma_writes=0,owner_reads=0,owner_exec=0,patch_stores=0,
  request=0,consume=0,adapter_success=0,adapter_fallback=0,wrapper_exec_after_handoff=0,
  temporary_game_data_accesses=0,temporary_native_dependencies=0,irq=0,abi_k0_unresolved=0,abi_k0_classified_updates=0,
  commit=0,rand_entry=0,rand_write=0,rand_return=0,srand_entry=0,srand_write=0,srand_return=0}
 local spmin={};local limit=assert(C.event_limit or 2000000);local events=0
 local function g(n)return tonumber(regs.GPR.n[n])end
 local function u(a,n)if n==1 then return tonumber(mem:readU8At(a))elseif n==2 then return tonumber(mem:readU16At(a))else return tonumber(mem:readU32At(a))end end
 local function pc()return tonumber(regs.pc)end
 local function p(a)return bit.band(a,0x1fffffff)end
 local function ov(a,n,b,m)return n>0 and m>0 and a<b+m and b<a+n end
 local function canon(a)return 0x80000000+p(a)end
 local function bytes(a,n)local t={};for i=0,n-1 do t[#t+1]=string.char(u(a+i,1))end;return table.concat(t)end
 local function regsCopy()local t={};for _,n in ipairs(names)do t[n]=g(n)end;t.hi=tonumber(regs.GPR.n.hi);t.lo=tonumber(regs.GPR.n.lo);return t end
 local function emit(k,t)
  events=events+1;if events>limit then error('Finite observer event budget exhausted')end
  t=t or {};t.pc=pc();t.sp=g('sp');t.cycles=tonumber(PCSX.getCPUCycles());t.irq=inIrq
  C.emit(k,t)
 end
 local function fail(why)
  if stopped then return end;stopped=true
  C.emit('native_observer_failed',{reason=tostring(why),pc=pc(),counts=counts})
  C.stop('observer failure: '..tostring(why),4)
 end
 local function safe(fn)if stopped then return end;local ok,err=xpcall(fn,debug.traceback);if not ok then fail(err)end end
 local function watch(a,kind,n,name,fn)
  handles[#handles+1]=PCSX.addBreakpoint(a,kind,n,name,function(ad,wi,ca)
   safe(function()fn(tonumber(ad),tonumber(wi),tostring(ca))end);return true
  end)
 end
 local function bp(a,name,fn)watch(a,'Exec',4,name,function()fn()end)end
 local function sample(label)
  local sp=g('sp');local domain=p(sp)<0x200000 and 'ram'or(p(sp)>=0x1f800000 and p(sp)<=0x1f800400 and 'scratchpad'or'other')
  local key=(inIrq and 'irq:'or'main:')..domain
  spmin[key]=math.min(spmin[key]or sp,sp)
  if p(sp)<0x200000 then assert(not ov(p(sp),1,p(B),E-B),'Observed SP inside permanent owner')end
  emit('stack_sample',{label=label,domain=key,value=sp,all_instruction_highwater=false})
 end
 local function immutable()
  if not copied then return end
  assert(bytes(B,CE-B)==expected:sub(1,CE-B),'Immutable code differs')
  assert(bytes(CE,S-CE)==string.rep('\0',S-CE),'Zero padding differs')
  if init then assert(u(S)==0x53514b31 and u(S+60)==0x51cafe51,'State magic/canary')end
 end
 local function snapshot(name)immutable();C.capture(name,{owner_begin=B,owner_end=E,code_end=CE,state_begin=S});sample(name)end
 local function frameCheck(entry,n)
  local sp=g('sp');assert(sp%8==0 and p(sp)>=n and p(sp)<=0x200000,'Native entry SP bounds/alignment')
  assert(not ov(p(sp)-n,n,p(B),E-B),'Native frame aliases permanent owner')
  assert(not(handed and g('ra')>=TEMP and g('ra')<TE),'Native return depends on released wrapper')
  sample(entry)
 end
 for _,h in ipairs(M.hooks)do hooks[h.entry]=h end
 for _,r in ipairs(M.native_store_policy)do assert(not policies[r.pc],'Duplicate native store PC');policies[r.pc]=r end
 local function nativeStore(w)
  local op=bit.rshift(w,26);if op~=40 and op~=41 and op~=43 then return end
  local rule=assert(policies[pc()],'Unlisted native store instruction')
  local rs=bit.band(bit.rshift(w,21),31);local rt=bit.band(bit.rshift(w,16),31)
  local imm=bit.band(w,65535);if imm>=32768 then imm=imm-65536 end
  local address=(g(names[rs+1])+imm)%4294967296;local n=({[40]=1,[41]=2,[43]=4})[op]
  assert(rule.width==n,'Native store width')
  if rule.address_kind=='bounded'then assert(address>=rule.begin and address+n<=rule.end_exclusive,'Native state-store bounds')
  elseif rule.address_kind=='exact'then assert(address==rule.address,'Native exact-store target')
  elseif rule.address_kind=='current_sp_plus_offset'then
   assert(address==g('sp')+rule.offset and not ov(p(address),n,p(B),E-B),'Native stack store target')
   local top=active[#active];assert(top and address>=top.entry.sp-top.frame and address+n<=top.entry.sp,'Actual matching helper frame')
  else error('Unrecognized native store policy')end
  emit('native_store_pre',{address=address,width=n,value=g(names[rt+1]),owner=rule.owner,committed=false})
 end
 watch(p(B),'Exec',E-B,'permanent owner Exec',function(a,n,c)
  assert(c=='Lua Breakpoint'and copied and flushReturned>=1 and a%4==0 and canon(a)<CE,'Core execution before verified copy/flush or in data')
  local off=p(a)-p(B);local w=u(canon(a));local x1,x2,x3,x4=expected:byte(off+1,off+4)
  assert(w==x1+x2*256+x3*65536+x4*16777216,'Executed core word differs')
  counts.owner_exec=counts.owner_exec+1;nativeStore(w)
  local top=active[#active];if top then top.minimum_sp=math.min(top.minimum_sp,g('sp'))end
 end)
 watch(p(B)-4,'Write',E-B+4,'permanent owner Write',function(a,n,c)
  local address=p(a);if c=='DMA channel 6 write'then address=address+4 end
  if not ov(address,n,p(B),E-B)then return end
  if not boot then emit('owner_pre_wrapper_write',{address=address,width=n,cause=c,claimed_owned=false});return end
  local cpuAllowed=c=='Lua Breakpoint'and pc()>=B and pc()<CE and address>=p(S)and address+n<=p(E)and policies[pc()]~=nil
  local dmaAllowed=c=='DMA channel 3 write'and auxRead and not copied and address>=p(B)and address+n<=p(E)
  if not(cpuAllowed or dmaAllowed)and not foreignWriteCaptured then
   foreignWriteCaptured=true
   local registers=regsCopy();local detail={address=a,physical_address=address,width=n,cause=c,pc=pc(),registers=registers,
    instruction=u(pc()),owner_begin=B,owner_end=E,first_foreign_write=true,writer_allowed=false,
    timing=c=='Lua Breakpoint'and'pre CPU store: instruction not executed'or'channel-specific DMA notification',
    cp0={status=tonumber(regs.CP0.r[12]),cause=tonumber(regs.CP0.r[13]),epc=tonumber(regs.CP0.r[14])},pc_words={},
    decoder={entry=0x80054538,end_exclusive=0x80054830,start_output=u(0x801576c0),start_input=u(0x801576c4),
     last_completed_output_end=u(0x801576c8),last_completed_input_end=u(0x801576cc),last_completed_output_bytes=u(0x801576d0),
     current_input=registers.a0,current_output=registers.a1,backref_next=registers.v1,remaining_after_decrement=registers.a2,leaf_return_pc=registers.ra,
     prior_end_fields_may_be_stale=true}}
   for offset=-16,16,4 do detail.pc_words[tostring(pc()+offset)]=u(pc()+offset)end
   local op=bit.rshift(detail.instruction,26)
   if op==40 or op==41 or op==43 then
    local rs=bit.band(bit.rshift(detail.instruction,21),31);local rt=bit.band(bit.rshift(detail.instruction,16),31);local imm=bit.band(detail.instruction,65535);if imm>=32768 then imm=imm-65536 end
    detail.decoded_store={effective_address=(registers[names[rs+1]]+imm)%4294967296,width=({[40]=1,[41]=2,[43]=4})[op],value=registers[names[rt+1]],base_register=names[rs+1],source_register=names[rt+1]}
   end
   if pc()>=0x80054538 and pc()<0x80054830 then
    detail.decoder.output_produced_before_store=(registers.a1-detail.decoder.start_output)%4294967296
    detail.decoder.input_consumed_before_store=(registers.a0-detail.decoder.start_input)%4294967296
   end
   emit('owner_foreign_attempt',detail);C.capture('owner-foreign-first',detail)
   -- The same original guard below still fails. Capture cannot admit the write.
  end
  if c=='Lua Breakpoint'then
   assert(pc()>=B and pc()<CE and address>=p(S)and address+n<=p(E),'Foreign CPU writer or immutable code/padding store')
   assert(policies[pc()],'Owner CPU writer not in frozen store policy');counts.owner_cpu_writes=counts.owner_cpu_writes+1
  else
   assert(c=='DMA channel 3 write'and auxRead and not copied and address>=p(B)and address+n<=p(E),'Foreign/late/oversized owner DMA')
   counts.owner_dma_writes=counts.owner_dma_writes+1
  end
  emit('owner_write',{address=address,width=n,cause=c,timing=c=='Lua Breakpoint'and'pre CPU store'or'post DMA notification'})
 end)
 watch(p(B),'Read',E-B,'permanent owner Read',function(a,n,c)
  if not boot then return end;counts.owner_reads=counts.owner_reads+1
  assert(c=='Lua Breakpoint','DMA read from dedicated owner')
  local address=canon(a)
  if not init and pc()>=labels.crc32 and pc()<labels.code_end then assert(auxRead and address>=B and address+n<=E,'Aux CRC source');return end
  if pc()>=B and pc()<CE then assert(address>=S and address+n<=E,'Native reads its state only');return end
  if p(pc())==0x2708 then
   assert(inIrq and n==4 and p(tonumber(regs.CP0.r[14]))==p(a) and bit.band(tonumber(regs.CP0.r[13]),0x7c)==0,'Unverified BIOS EPC reader')
   assert(address>=B and address+4<=CE,'BIOS inspected core instruction');emit('bios_epc_read',{address=a,width=n});return
  end
  if not foreignReadCaptured then
   foreignReadCaptured=true
   local registers=regsCopy();local detail={address=a,physical_address=p(a),width=n,cause=c,pc=pc(),registers=registers,
    instruction=u(pc()),owner_begin=B,owner_end=E,first_foreign_read=true,reader_allowed=false,
    timing='pre CPU load: offending instruction has not executed',
    cp0={status=tonumber(regs.CP0.r[12]),cause=tonumber(regs.CP0.r[13]),epc=tonumber(regs.CP0.r[14])},pc_words={},
    decoder_globals={start_output=u(0x801576c0),start_input=u(0x801576c4),last_completed_output_end=u(0x801576c8),
     last_completed_input_end=u(0x801576cc),last_completed_output_bytes=u(0x801576d0),last_completion_not_assumed_without_matching_offline_evidence=true}}
   for offset=-16,16,4 do detail.pc_words[tostring(pc()+offset)]=u(pc()+offset)end
   local op=bit.rshift(detail.instruction,26);local width=({[32]=1,[33]=2,[35]=4,[36]=1,[37]=2})[op]
   if width then
    local rs=bit.band(bit.rshift(detail.instruction,21),31);local rt=bit.band(bit.rshift(detail.instruction,16),31);local imm=bit.band(detail.instruction,65535);if imm>=32768 then imm=imm-65536 end
    local ea=(registers[names[rs+1]]+imm)%4294967296
    detail.decoded_load={effective_address=ea,width=width,base_register=names[rs+1],destination_register=names[rt+1],
     destination_before_instruction=registers[names[rt+1]],memory_unsigned_before_instruction=u(ea,width)}
   end
   emit('owner_foreign_read_attempt',detail);C.capture('owner-foreign-read-first',detail)
  end
  -- Capture changes no admission rule and cannot let this unknown load execute.
  error('Unclassified foreign owner reader '..string.format('%08x',pc()))
 end)
 for _,kind in ipairs({'Read','Write','Exec'})do
  local k=kind
  watch(p(TEMP),k,TE-TEMP,'temporary owner '..k,function(a,n,c)
   if not handed then return end
   if k=='Exec'then counts.wrapper_exec_after_handoff=counts.wrapper_exec_after_handoff+1;error('Execution in released wrapper interval requires separate game-code ownership proof')end
   if pc()>=B and pc()<CE then counts.temporary_native_dependencies=counts.temporary_native_dependencies+1;error('Native dependency on released wrapper data')end
   counts.temporary_game_data_accesses=counts.temporary_game_data_accesses+1
   -- The address has been returned to the game. Data reuse is not a wrapper reference violation.
   if counts.temporary_game_data_accesses<=32 then emit('temporary_address_game_reuse',{kind=k,address=a,width=n,cause=c,classification='game data reuse; inspect owner if unexpected'})end
  end)
 end
 bp(labels.entry,'wrapper entry',function()
  assert(not boot,'Wrapper reentry');boot=true
  assert(PCSX.settings.emulator.Debug.Debug and not PCSX.settings.emulator.Dynarec and not PCSX.settings.emulator['8Megs'],'Fixed debug interpreter/2MB')
  assert(not PCSX.settings.emulator.FastBoot and not PCSX.settings.emulator.Debug.PCdrv,'Natural boot/PCdrv off')
  bootContext=regsCopy();bootContext.sr=tonumber(regs.CP0.r[12]);emit('wrapper_entered',{registers=bootContext});sample('wrapper_entry')
 end)
 for _,stage in ipairs({'header_crc_begin','header_crc_end','body_crc_begin','body_crc_end','target_preimage_begin','target_preimage_verified','aux_crc_begin','aux_crc_end','target_valid','aux_validated','preimage_verified','publication_done','handoff_jump'})do
  local s=stage;if labels[s]then bp(labels[s],s,function()emit('loader_stage',{name=s});sample(s)end)end
 end
 for _,kind in ipairs({'open','read','close','flush'})do
  local k=kind
  bp(labels[k],'loader '..k,function()
   if not boot or handed then return end
   local ret=g('ra');assert(not ioActive[ret],'Overlapping loader I/O return')
   local e={kind=k,ra=ret,a0=g('a0'),a1=g('a1'),a2=g('a2')};ioActive[ret]=e
   if k=='read'and e.a1==B then assert(e.a2==4096 and not copied,'Exact full aux read');auxRead=true end
   if k=='flush'then flushCount=flushCount+1 end
   emit('loader_call',e)
   if not returnHooks['io:'..ret]then
    returnHooks['io:'..ret]=true
    bp(ret,'loader return',function()
     local call=ioActive[ret];if not call then return end;ioActive[ret]=nil
     emit('loader_return',{call=call,result=g('v0'),cd_dma_chcr=u(0x1f8010b8)})
     if call.kind=='flush'then flushReturned=flushReturned+1 end
     if call.kind=='read'and call.a1==B then assert(g('v0')==4096 and bit.band(u(0x1f8010b8),0x01000000)==0,'Full aux read returned DMA idle')end
    end)
   end
  end)
 end
 bp(labels.aux_validated,'aux exact payload',function()
  assert(auxRead and bytes(B,E-B)==expected,'Loaded complete payload including zero padding/state');copied=true;snapshot('aux-validated')
 end)
 -- state_init is also FlushCache's return PC. Its dynamic return callback may
 -- run before or after static callbacks at that address. Check at the called
 -- core's entry instead, after every callback at the return PC has completed.
 bp(M.entries.init_entry,'init prerequisites',function()assert(copied and flushReturned==1 and bit.band(tonumber(regs.CP0.r[12]),0x401)==0,'One completed FlushCache and critical section before init')end)
 bp(labels.preimage_verified,'preimages before publication',function()
  for _,change in ipairs(contract.patches)do assert(u(change[1])==change[2],'Original patch preimage changed')end
  assert(C.preserved_words and C.preserved_words[0x80069d30],'Existing cache hook words required')
  for address,word in pairs(C.preserved_words)do assert(u(address)==word,'Existing hook preservation')end
 end)
 for _,change in ipairs(contract.patches)do
  local address=change[1]
  watch(address,'Write',4,'loader patch publication',function(a,n,c)
   if not copied then return end
   assert(c=='Lua Breakpoint'and n==4 and canon(a)==address and pc()==(labels.publication_store or labels.publish+16) and init and not published,'Exact loader publication store')
   counts.patch_stores=counts.patch_stores+1
  end)
 end
 bp(labels.state_init_done,'init returned',function()
  assert(not init,'Repeated state init');for i=0,15 do
   local want=({[0]=0x53514b31,[3]=1,[15]=0x51cafe51})[i]or 0
   assert(u(S+4*i)==want,'Exact immediate initialized state')
  end
  init=true;snapshot('init-returned')
 end)
 bp(labels.publication_done,'all hooks published',function()
  assert(init,'Publication before init');for _,h in ipairs(M.hooks)do for i,w in ipairs(h.words)do assert(u(h.site+4*(i-1))==w,'Native hook word')end end
  assert(u(0x80124408)==0x0000a000 and counts.patch_stores==11,'Requested heap operand and exactly eleven publication stores')
  published=true;snapshot('hooks-published')
 end)
 bp(contract.entry,'integrated target entry',function()
  assert(published and flushReturned==2 and not next(ioActive),'Completed native install and final FlushCache')
  for _,r in ipairs({'ra','gp','a0','a1','s0','s1','s2','s3','s4','s5','s6','s7','s8','sp'})do assert(g(r)==bootContext[r],'Wrapper restored original entry '..r)end
  assert(tonumber(regs.CP0.r[12])==bootContext.sr,'Wrapper restored full incoming CP0 SR')
  handed=true;snapshot('target-handoff')
 end)
 for name,address in pairs(M.entries)do
  local entry=name
  if entry~='fault_stop'then
   bp(address,entry,function()
    assert(entry=='init_entry'or(init and published and handed),'Core hook before initialized handoff')
    local frame=entry=='adapter_entry'and 128 or 64;frameCheck(entry,frame)
    local t={name=entry,entry=regsCopy(),frame=frame,minimum_sp=g('sp'),request=u(S+20),phase=u(S+4),irq_seen=false,parameter=u(0x8013bf78)}
    active[#active+1]=t;emit('native_entry',{name=entry,registers=t.entry,state_phase=t.phase})
   end)
  end
 end
 local function leave(entry)
  local t=active[#active];if not t or t.name~=entry then return end
  local expectedRegs={};for k,v in pairs(t.entry)do expectedRegs[k]=v end
  if t.bios_k0~=nil then expectedRegs.k0=t.bios_k0 end
  if entry=='input_entry'then
   local delta=u(S+20)-t.request;assert(delta==0 or delta==1,'One accepted decision at most')
   if delta==1 then expectedRegs.s0=bit.bor(expectedRegs.s0,0x20);counts.request=counts.request+1 end
   assert(u(0x8013c06c,2)==0,'Original synthetic input cleared')
  elseif entry=='dispatch_entry'then expectedRegs.v0=u(t.entry.gp+0x28c)
  elseif entry=='return_entry'then expectedRegs.a0=bit.arshift(t.entry.v1,12)%4294967296
  elseif entry=='reset_entry'then expectedRegs.v0=u(0x80010614)
  elseif entry=='adapter_entry'then
   if pc()==0x800d4708 then expectedRegs.v0=0x6001;counts.adapter_success=counts.adapter_success+1;counts.consume=counts.consume+1
   else expectedRegs.a2=0x801606ac;counts.adapter_fallback=counts.adapter_fallback+1 end
   assert(u(0x8013bf78)==t.parameter,'Original VM argument restored')
  end
  local now=regsCopy();local mismatch={}
  for n,want in pairs(expectedRegs)do if now[n]~=want then
   mismatch[n]={expected=want,actual=now[n]}
   if n=='k0'then counts.abi_k0_unresolved=counts.abi_k0_unresolved+1 end
   error('Native ABI mismatch '..entry..' '..n)
  end end
  emit('native_return',{name=entry,registers=now,mismatch=mismatch,bios_k0_classified=t.bios_k0,irq_seen=t.irq_seen,minimum_sp_native_instructions=t.minimum_sp,nested_highwater_complete=false})
  active[#active]=nil
 end
 for entry,h in pairs(hooks)do for _,r in ipairs(h.resume)do local name=entry;bp(r,name..' resume',function()leave(name)end)end end
 bp(labels.state_init_done,'init ABI',function()leave('init_entry')end)
 -- Default breakpoint pauses before BREAK even if the logging adapter fails.
 handles[#handles+1]=PCSX.addBreakpoint(M.entries.fault_stop,'Exec',4,'native diagnostic BREAK must not execute')
 bp(M.entries.fault_stop,'fault marker',function()error('Native post-consumption diagnostic fault')end)
 for name,address in pairs(M.external_callees)do
  local label=name;bp(address,'original callee '..label,function()
   if not combat and #active==0 then return end
   local ra=g('ra');sample('original_callee:'..label)
   emit('original_callee_entry',{name=label,registers=regsCopy(),native_owner=#active>0})
   if #active>0 then
    assert(not calleeActive[ra],'Original callee reentry at same native return');calleeActive[ra]=label
    if not returnHooks['callee:'..ra]then
     returnHooks['callee:'..ra]=true
     bp(ra,'original callee returned',function()
      local owner=calleeActive[ra];if not owner then return end;calleeActive[ra]=nil
      assert(#active>0,'Original callee lost its native call owner');sample('original_return:'..owner);emit('original_callee_return',{name=owner,registers=regsCopy()})
     end)
    end
   end
  end)
 end
 bp(0x80,'IRQ entry',function()
  if not boot then return end;assert(not inIrq,'Nested/unfinished exception requires explicit analysis')
  inIrq=true;counts.irq=counts.irq+1;for _,t in ipairs(active)do t.irq_seen=true end
  sample('exception_entry');emit('exception',{cause=tonumber(regs.CP0.r[13]),epc=tonumber(regs.CP0.r[14])})
 end)
 -- Same fixed handler/TCB/load/jr-RFE proof used by the existing cache
 -- observer. Only captured active calls receive the proved BIOS-owned k0 value.
 local function pinnedBios(name)
  local address=assert(biosPolicy[name..'_address']);local words=assert(biosPolicy[name..'_words'])
  assert((name=='handler'and address==0x26ac and #words==32)or(name=='return'and address==0x28dc and #words==45)or(name=='card_fast'and address==0x35b4 and #words==13),'Fixed BIOS policy geometry')
  for i,w in ipairs(words)do assert(u(address+4*(i-1))==w,'Pinned BIOS '..name..' sequence')end
 end
 local function ramPointer(a,n)
  assert((a>=0 and a<0x200000)or(a>=0x80000000 and a<0x80200000)or(a>=0xa0000000 and a<0xa0200000),'Bounded BIOS RAM alias')
  assert(p(a)+n<=0x200000,'Bounded BIOS saved context');return a
 end
 bp(0x26cc,'BIOS native IRQ handler',function()
  if not boot then return end
  local epc=tonumber(regs.CP0.r[14]);local inside=epc>=B and epc+4<=CE
  if #active==0 and not inside then return end
  assert(inIrq and not irqProof and epc%4==0 and bit.band(tonumber(regs.CP0.r[13]),0x7c)==0,'Individually observed nonnested native IRQ')
  local expectedWord
  if inside then local off=epc-B;local a,b,c,d=expected:byte(off+1,off+4);expectedWord=a+256*b+65536*c+16777216*d
  else
   assert(epc>=0x80010000 and epc+4<=0x80010000+#C.expected_boot,'Active original callee EPC in pinned BOOT')
   local off=epc-0x80010000;local a,b,c,d=C.expected_boot:byte(off+1,off+4);expectedWord=a+256*b+65536*c+16777216*d
  end
  assert(u(epc)==expectedWord and bit.band(bit.rshift(expectedWord,24),0xfe)~=0x4a,'Pinned EPC needs no COP2 resume adjustment')
  local owners={};for i,t in ipairs(active)do owners[i]=t end
  irqProof={stage='entered',epc=epc,cause=tonumber(regs.CP0.r[13]),owners=owners};emit('native_bios_irq_proof_entry',{epc=epc,active_calls=#owners})
 end)
 bp(0x2708,'BIOS native EPC inspected',function()
  if not irqProof then assert(#active==0,'Active helper BIOS read lacks handler proof');return end
  assert(irqProof.stage=='entered'and g('v1')==irqProof.epc and tonumber(regs.CP0.r[14])==irqProof.epc and tonumber(regs.CP0.r[13])==irqProof.cause,'Exact BIOS EPC source')
  pinnedBios('handler');local process=ramPointer(u(0x108),4);local context=ramPointer(u(process)+8,0x94)
  assert(g('k0')==context,'Exact BIOS saved TCB context');irqProof.context=context;irqProof.stage='read'
  emit('native_bios_epc_proved',{epc=irqProof.epc,context=context})
 end)
 local function proveLoad(path)
  if not irqProof then assert(#active==0,'Active helper BIOS return lacks IRQ proof');return end
  assert(irqProof.stage=='read','One BIOS EPC read before return load');pinnedBios(path=='normal'and'return'or'card_fast')
  if path=='normal'then assert(g('k1')==irqProof.context and u(g('k1')+0x80)==irqProof.epc,'Normal BIOS TCB EPC load')
  else assert(g('k0')+8==irqProof.context and u(g('k0')+0x88)==irqProof.epc,'Card fast BIOS TCB EPC load')end
  irqProof.stage='resume_loaded';irqProof.path=path;emit('native_bios_resume_load',{epc=irqProof.epc,context=irqProof.context,return_path=path})
 end
 bp(0x2900,'BIOS normal native EPC load',function()proveLoad('normal')end)
 bp(0x35d8,'BIOS card native EPC load',function()proveLoad('card_fast')end)
 for _,pair in ipairs({{0x2988,'normal'},{0x35e0,'card_fast'}})do local address,path=pair[1],pair[2]
  bp(address,'BIOS exception resume',function()
   if inIrq then
    if irqProof then
     assert(irqProof.stage=='resume_loaded'and irqProof.path==path and g('k0')==irqProof.epc and u(address)==0x03400008 and u(address+4)==0x42000010,'Exact observed BIOS jr k0/RFE')
     assert(#active==#irqProof.owners,'Same active native calls through BIOS exception')
     for i,t in ipairs(irqProof.owners)do assert(active[i]==t,'Same individually captured native call');t.bios_k0=irqProof.epc;counts.abi_k0_classified_updates=counts.abi_k0_classified_updates+1 end
     emit('native_bios_k0_classified',{resume_pc=irqProof.epc,return_path=path,active_calls=#irqProof.owners});irqProof=nil
    else assert(#active==0,'Unproved BIOS k0 update during active native call')end
    sample('exception_resume');emit('exception_return',{resume_pc=g('k0')});inIrq=false
   end
  end)
 end
 bp(0x800957a8,'original commit',function()if combat then counts.commit=counts.commit+1;emit('commit_command',{ordinal=counts.commit})end end)
 local api={}
 function api.begin_combat()
  assert(handed and not combat,'Combat boundary after real native boot');combat=true;snapshot('prompt-neutral');emit('combat_window_started')
 end
 function api.resume_verified_prompt(lineage)
  -- The consuming runner verifies a newly captured native coldboot lineage and
  -- snapshot SHA before restoring it. This module never restores a snapshot.
  assert(not boot and not combat and C.verify_native_lineage and C.verify_native_lineage(lineage),'Verified new-native snapshot lineage required')
  assert(type(lineage.snapshot_sha256)=='string'and #lineage.snapshot_sha256==64,'Snapshot identity')
  assert(type(lineage.coldboot_evidence_sha256)=='string'and #lineage.coldboot_evidence_sha256==64,'Coldboot evidence identity')
  assert(bytes(B,CE-B)==expected:sub(1,CE-B)and bytes(CE,S-CE)==string.rep('\0',S-CE),'Restored native code and padding')
  for _,h in ipairs(M.hooks)do for i,w in ipairs(h.words)do assert(u(h.site+4*(i-1))==w,'Restored installed native hook')end end
  for address,word in pairs(C.preserved_words)do assert(u(address)==word,'Restored preserved original cache hook')end
  assert(u(0x80124408)==0xa000 and u(S)==0x53514b31 and u(S+60)==0x51cafe51,'Restored native reservation/state')
  assert(u(0x8013bf78)==0x80011d56 and u(0x8013bf7c)==0x51 and u(0x8013bf98)==6,'Restored prompt identity')
  boot=true;copied=true;init=true;published=true;handed=true;flushCount=2;flushReturned=2
  emit('verified_native_snapshot_window',{lineage=lineage,coldboot_reexecuted_here=false})
 end
 function api.boundary(name)safe(function()snapshot(name)end)end
 function api.finish()
  safe(function()
   assert(handed and not next(ioActive)and not next(calleeActive)and #active==0 and not irqProof,'Finite stop has no loader/helper call pending')
   immutable();emit('native_observer_summary',{counts=counts,stack_minimum_samples=spmin,
    all_instruction_stack_highwater=false,nested_original_callee_highwater_complete=false,
    abi_complete=counts.abi_k0_unresolved==0,owner_lifetime='wrapper entry through this finite boundary',
    temporary_data_reuse_allowed=true,host_ram_or_gpr_writes=0,game_safety_certified=false})
  end)
 end
 api.handles=handles;api.counts=counts
 function api.has_handoff()return handed end
 function api.allow_aux_dma(address,n)return auxRead and not copied and address>=p(B)and address+n<=p(E)end
 return api
end
