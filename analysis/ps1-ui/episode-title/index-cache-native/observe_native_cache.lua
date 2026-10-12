-- SPDX-License-Identifier: MIT
-- Read-only native-cache observer. Native instructions alone install, initialize,
-- fill and invalidate the cache. The separately pinned display observer owns its
-- existing six geometry bytes and scoped fade patches equally in both runs.
return function(C)
 local bit=require('bit');local regs=C.regs
 local g,u8,u16,u32,bytes=C.g,C.u8,C.u16,C.u32,C.bytes
 local M=dofile(assert(os.getenv('PS1_NATIVE_CACHE_MANIFEST')))
 local biosPolicy=assert(M.bios_epc_policy);assert(biosPolicy.handler_address==0x26ac and #biosPolicy.handler_words==32 and biosPolicy.return_address==0x28dc and #biosPolicy.return_words==45,'Pinned private BIOS observation metadata')
 assert(biosPolicy.card_fast_address==0x35b4 and #biosPolicy.card_fast_words==13,'Pinned private card fast-return metadata')
 local candidate=C.cfg.native_cache_candidate
 local ARENA,N,SLOT=0x8015d974,2048,0x8011d0fc
 local HELPER,TAIL,DATA,BIAS=0x8015d9b4,0x8015e134,0x8015d998,0x8015d400
 local ORIGIN,LENGTH=0x80150dd6,0x80150e58
 local bootstrapSP=nil;local bootstrapRA=nil
 local expectedCopy=C.expectedExe:sub(0x12c000+128+1,0x12c800)
 local expectedHelper=C.expectedExe:sub(0x12c000+128+1,0x12c000+128+M.helper.bytes)
 local ready=false;local loaded=false;local initialized=false;local heapEntered=false;local heapReturned=false
 local scoped=false;local ended=false;local cleaned=false;local sourcePairs=nil;local filled=0
 local copied=false;local flushed=false;local bootstrapSeen=false;local tableWrites=0
 local helperInstructions=0;local helperReads=0;local helperWrites=0;local pairReads=0;local hits=0;local attempts=0
 local active={};local handles={};local decodes={};local dynamic={};local policy={};local metrics={};local calls={}
 local arenaCounts={Read=0,Write=0,Exec=0};local arenaOwners={};local bootMarkers={};local copyStores=0
 local tailSnapshot=nil;local fillExpected=nil;local pendingFill=false
 local cdStats={cdDmaBytes=0,cdDmaStarts=0,cdExactBytes=0,cdUnverifiedUpper=0,cdUnverifiedStarts=0,sdkPrefixBytes=0,sdkPrefixStarts=0,cdPayloadBytes=0,cdPayloadSectors=0}
 local dmaCounts={};local dmaNodes=0;local dmaMaximumNodes=0;local dmaPhases={};local cdCommands={};local cdParameters={};local cdCommandPhases={}
 local mdecEpoch=0;local epochUploads=0;local epochCompleted=0
 local mdecCommand=0;local mdecReset=false;local mdecUploads=0;local mdecCompleted=0;local mdecPending=false;local mdecArmed=false
 local biosSeek=nil;local biosRead=nil;local biosReturns={};local biosSystemReads=0;local biosHeaderReads=0;local biosPayloadReads=0
 local cdLocation=nil;local cdStream=nil;local cdTailStarts=0;local cdMode=nil

 local sdkRequest=nil;local sdkPair=nil;
 local expectedSystem=M.system_cnf_hex:gsub('..',function(h)return string.char(tonumber(h,16))end)
 local completeBiosRead=nil
 local checkMdecComplete=nil
 local helperIrq=nil
 local registerNames={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
 local function unsigned(x)if x<0 then return x+4294967296 end;return x end
 local function phys(a)return bit.band(a,0x1fffff)end
 local function overlap(a,n,b,m)return n>0 and m>0 and a<b+m and b<a+n end
 local function canonicalRam(a,n)
  local base=nil
  for _,segment in ipairs({0,0x80000000,0xa0000000})do if a>=segment and a<segment+0x200000 then base=segment;break end end
  assert(base and n>=0 and a-base+n<=0x200000,'Legal bounded BIOS RAM alias')
  return 0x80000000+a-base
 end
 local function cycles()return tonumber(PCSX.getCPUCycles())end
 local function emit(k,x)C.emit('cache_'..k,x)end
 local function phase()return not ready and 'boot_media'or(not heapReturned and 'bootstrap_startup'or(scoped and 'load_window'or(ended and 'after_window'or'before_window')))end
 local function hazardous(a,n)
  local p=phys(a);assert(n>0 and n<=0x200000 and p+n<=0x200000,'DMA wrapped or invalid range')
  return (candidate and overlap(p,n,phys(ARENA),N))or overlap(p,n,phys(SLOT),4)
 end
 local function watch(a,kind,n,fn)
  handles[#handles+1]=PCSX.addBreakpoint(a,kind,n,'native cache '..kind,function(addr,width,cause)
   C.safe(function()if not cleaned then fn(tonumber(addr),tonumber(width),tostring(cause))end end);return true
  end)
 end
 local function bp(a,fn)watch(a,'Exec',4,function()fn()end)end
 local function settings()
  assert(PCSX.settings.emulator.Debug.Debug and not PCSX.settings.emulator.Dynarec and not PCSX.settings.emulator['8Megs'],'Interpreter/debug/2MB contract')
  assert(not PCSX.settings.emulator.FastBoot and not PCSX.settings.emulator.Debug.PCdrv,'Natural boot and PCdrv disabled')
 end
 local function integrity()
  if not ready then return end
  assert(u32(SLOT)==0xffffffff,'Global EFFECT table changed')
  if candidate and copied then assert(bytes(HELPER,M.helper.copy_bytes)==expectedCopy,'Copied native helper and padding changed')end
  if candidate and initialized then
   assert(u32(ARENA)==M.metadata.magic and u32(ARENA+60)==M.metadata.canary,'Native metadata canary')
   assert(bytes(TAIL,64)==tailSnapshot,'Native tail guard changed')
   if sourcePairs then assert(bytes(DATA,24)==sourcePairs,'Published native pairs changed')end
  end
 end
 local function top()return active[#active]end
 for _,rule in ipairs(M.access_policy)do
  local key=rule.kind..':'..rule.pc;policy[key]=policy[key]or{};policy[key][#policy[key]+1]=rule
 end
 local function allowedAccess(pc,kind,p,n)
  for _,rule in ipairs(policy[kind..':'..pc]or{})do
   if n==rule.width and p>=phys(rule.address)and p+n<=phys(rule.address)+rule.bytes then return true end
  end
  return false
 end
 if candidate then
  -- MIPS-I GPR destinations: the fixed native helper may never write k0.
  for off=0,#expectedHelper-4,4 do
   local a,b,c,d=expectedHelper:byte(off+1,off+4);local w=a+b*256+c*65536+d*16777216
   local op=bit.rshift(w,26);local rt=bit.band(bit.rshift(w,16),31);local rd=bit.band(bit.rshift(w,11),31);local fn=bit.band(w,63);local rs=bit.band(bit.rshift(w,21),31)
   local specialNoWrite=fn==8 or fn==12 or fn==13 or fn==17 or fn==19 or(fn>=24 and fn<=27)
   local writesK0=(op==0 and not specialNoWrite and rd==26)or(rt==26 and((op>=8 and op<=15)or(op>=32 and op<=38)or((op==16 or op==18)and(rs==0 or rs==2))))
   assert(not writesK0,'Fixed native helper must never write k0')
  end
 end
 bp(0x26cc,function()
  if not candidate or not ready then return end
  assert(not helperIrq,'No intermediate/nested helper BIOS exception')
  local epc,cause=tonumber(regs.CP0.r[14]),tonumber(regs.CP0.r[13])
  local inside=epc>=HELPER and epc+4<=HELPER+M.helper.bytes and epc%4==0
  if not inside and not next(calls)then return end
  assert(inside and bit.band(cause,0x7c)==0,'Active helper IRQ must use exact helper EPC path')
  local owners={};for name,t in pairs(calls)do owners[name]=t end
  helperIrq={stage='entered',epc=epc,cause=cause,owners=owners}
  emit('helper_bios_irq_entry',{epc=epc,cause=cause,active_helper=next(calls)~=nil})
 end)
 local function biosEpcRead(a,n,pc)
  local epc,cause,v1=tonumber(regs.CP0.r[14]),tonumber(regs.CP0.r[13]),g('v1')
  local activeNames={};for name in pairs(calls)do activeNames[#activeNames+1]=name end;table.sort(activeNames)
  local entryName=nil;for _,f in ipairs(M.functions)do if epc==f.entry then entryName=f.name end end
  emit('bios_epc_read_observed',{address=a,width=n,reader_pc=pc,reader_word=u32(pc),live_v1=v1,cp0_cause=cause,cp0_epc=epc,instruction_word=u32(a),active_helpers=activeNames,matches_helper_entry=entryName,matching_entry_callback_active=entryName and calls[entryName]~=nil or false})
  assert(pc==0x2708 and n==4,'Exact BIOS EPC reader PC/width')
  assert(copied and flushed and bit.band(cause,0x7c)==0,'BIOS EPC reader is interrupt after native copy/flush')
  assert(a==v1 and v1==epc and epc%4==0 and epc>=HELPER and epc+4<=HELPER+M.helper.bytes,'BIOS EPC reader is aligned helper instruction only')
  assert(helperIrq and helperIrq.stage=='entered'and helperIrq.epc==epc and helperIrq.cause==cause,'BIOS EPC read follows individually observed handler entry')
  -- Pinned OpenBIOS vectors.s getCop0CauseAndEPC through the resume-PC store.
  for i,word in ipairs(biosPolicy.handler_words)do assert(u32(biosPolicy.handler_address+(i-1)*4)==word,'Pinned BIOS EPC inspection sequence')end
  local off=epc-HELPER;local a1,b1,c1,d1=expectedHelper:byte(off+1,off+4)
  assert(u32(epc)==a1+b1*256+c1*65536+d1*16777216,'BIOS EPC inspected helper word identity')
  assert(bit.band(bit.rshift(u32(epc),24),0xfe)~=0x4a,'Native helper EPC requires no COP2 resume adjustment')
  local process=canonicalRam(u32(0x108),4);local context=u32(process)+8;canonicalRam(context,0x94)
  assert(g('k0')==context,'BIOS EPC reader saved-context identity');helperIrq.context=context;helperIrq.stage='read'
  emit('bios_epc_read_admitted',{width=4,active_helper_count=#activeNames,matches_helper_entry=entryName,matching_entry_callback_active=entryName and calls[entryName]~=nil or false})
 end
 bp(0x2900,function()
  if not helperIrq then assert(not next(calls),'Unobserved BIOS return during active helper');return end
  assert(helperIrq.stage=='read'and g('k1')==helperIrq.context and u32(g('k1')+0x80)==helperIrq.epc,'Observed BIOS resume-PC load matches inspected EPC/context')
  for i,word in ipairs(biosPolicy.return_words)do assert(u32(biosPolicy.return_address+(i-1)*4)==word,'Pinned BIOS exception return sequence')end
  helperIrq.stage='resume_loaded';helperIrq.return_path='normal';emit('helper_bios_resume_load',{epc=helperIrq.epc,context=helperIrq.context,resume_pc=u32(g('k1')+0x80),return_path='normal'})
 end)
 local function completeBiosReturn()
  local count=0;for name,t in pairs(helperIrq.owners)do
   assert(calls[name]==t,'Same active helper across individually observed BIOS exception')
   t.registers.k0=helperIrq.epc;metrics[name].bios_k0_updates=metrics[name].bios_k0_updates+1;count=count+1
  end
  emit('helper_bios_k0_update',{resume_pc=helperIrq.epc,updated_active_helpers=count,return_path=helperIrq.return_path});helperIrq=nil
 end
 bp(0x2988,function()
  if not helperIrq then assert(not next(calls),'Unobserved BIOS jump during active helper');return end
  assert(helperIrq.stage=='resume_loaded'and helperIrq.return_path=='normal'and u32(0x2988)==0x03400008 and u32(0x298c)==0x42000010 and g('k0')==helperIrq.epc,'Observed BIOS jr k0 agrees with loaded resume PC')
  completeBiosReturn()
 end)
 bp(0x35d8,function()
  if not helperIrq then assert(not next(calls),'Unobserved card fast return during active helper');return end
  assert(helperIrq.stage=='read'and g('k0')+8==helperIrq.context and u32(g('k0')+0x88)==helperIrq.epc,'Observed card fast resume-PC load matches inspected EPC/TCB')
  for i,word in ipairs(biosPolicy.card_fast_words)do assert(u32(biosPolicy.card_fast_address+(i-1)*4)==word,'Pinned 52-byte card fast-return tail')end
  helperIrq.stage='resume_loaded';helperIrq.return_path='card_fast';emit('helper_bios_resume_load',{epc=helperIrq.epc,context=helperIrq.context,resume_pc=u32(g('k0')+0x88),return_path='card_fast'})
 end)
 bp(0x35e0,function()
  if not helperIrq then assert(not next(calls),'Unobserved card fast jump during active helper');return end
  assert(helperIrq.stage=='resume_loaded'and helperIrq.return_path=='card_fast'and u32(0x35e0)==0x03400008 and u32(0x35e4)==0x42000010 and g('k0')==helperIrq.epc,'Observed card fast jr k0 agrees with loaded resume PC')
  completeBiosReturn()
 end)
 local function arenaAccess(a,n,cause,kind)
  if not ready then return end
  local p=phys(a);if cause=='DMA channel 6 write'then p=p+4 end
  if not overlap(p,n,phys(ARENA),N)then return end
  arenaCounts[kind]=arenaCounts[kind]+1
  local pc=tonumber(regs.pc);local owner=kind..':'..pc..':'..cause
  arenaOwners[owner]=(arenaOwners[owner]or 0)+1
  if not candidate then return end -- This is the original control heap, not a reservation.
  assert(cause=='Lua Breakpoint','Foreign DMA native arena access '..cause)
  if kind=='Exec'then
   assert(copied and flushed and p>=phys(HELPER)and p+4<=phys(HELPER)+M.helper.bytes and n==4,'Execution outside copied/flushed helper')
   local off=p-phys(HELPER);local a1,b1,c1,d1=expectedHelper:byte(off+1,off+4)
   assert(u32(pc)==a1+b1*256+c1*65536+d1*16777216,'Executed helper instruction identity')
   helperInstructions=helperInstructions+1
   for _,t in pairs(calls)do
    local depth=t.sp-g('sp');assert(depth>=0 and depth<=t.contract.max_stack_bytes,'Native extra stack bound '..t.contract.name)
    if depth>t.maximum_stack_bytes then t.maximum_stack_bytes=depth end;t.minimum_sp=math.min(t.minimum_sp,g('sp'))
   end
   return
  end
  if kind=='Read'then
   local w=top()
   if w and w.used and n==1 and p>=phys(DATA)+(w.index-179)*8 and p<phys(DATA)+(w.index-178)*8 and
    ((w.kind=='async'and pc>=0x80058ed8 and pc<=0x80058f1c)or(w.kind=='sync'and pc>=0x800590c4 and pc<=0x80059108))then pairReads=pairReads+1;return end
   if allowedAccess(pc,kind,p,n)then helperReads=helperReads+1;return end
   biosEpcRead(a,n,pc);return
  end
  assert(allowedAccess(pc,kind,p,n),'Unlisted native arena writer '..pc)
  if overlap(p,n,phys(HELPER),M.helper.copy_bytes)then
   assert(not copied and bootstrapSeen and pc>=0x8013c000 and pc<0x8013c080,'Helper writer outside bootstrap copy');copyStores=copyStores+1
  else
   assert(pc>=HELPER and pc<HELPER+M.helper.bytes,'Metadata writer outside native helper')
   if overlap(p,n,phys(DATA),24)then assert(not sourcePairs,'Native pair rewritten after publication')end
   if overlap(p,n,phys(TAIL),64)then assert(not initialized,'Tail guard rewritten after initialization')end
   helperWrites=helperWrites+1
  end
 end
 watch(phys(ARENA),'Read',N,function(a,n,c)arenaAccess(a,n,c,'Read')end)
 watch(phys(ARENA)-4,'Write',N+4,function(a,n,c)arenaAccess(a,n,c,'Write')end)
 watch(phys(ARENA),'Exec',N,function(a,n,c)arenaAccess(a,n,c,'Exec')end)
 watch(phys(SLOT)-4,'Write',8,function(a,n,c)
  local p=phys(a);if c=='DMA channel 6 write'then p=p+4 end
  if ready and overlap(p,n,phys(SLOT),4)then tableWrites=tableWrites+1;error('Global EFFECT table writer after EXE entry')end
 end)
 watch(phys(SLOT),'Exec',4,function()if ready then error('Unexpected table execution')end end)
 for _,address in ipairs({ORIGIN,LENGTH})do watch(phys(address),'Write',4,function()
  if ready and sourcePairs and scoped then error('Directory identity writer during native cache lifetime')end
 end)end
 bp(0x80000080,function()if next(calls)then emit('irq_during_helper',{active_helper=true})end end)
 local function mark(name)
  assert(not bootMarkers[name],'Duplicate bootstrap stage '..name);bootMarkers[name]=cycles();emit('native_'..name,{guest_cycles=bootMarkers[name]})
 end
 if candidate then
  bp(M.labels.bootstrap_entry,function()
   assert(not bootstrapSeen and not ready,'Native bootstrap reentry');completeBiosRead();settings()
   assert(bytes(0x80010000,#C.expectedExe)==C.expectedExe,'Whole native EXE at bootstrap entry')
   bootstrapSP=g('sp');bootstrapRA=g('ra');bootstrapSeen=true;ready=true;mark('bootstrap_entry');emit('bootstrap_context',{sp=bootstrapSP,ra=bootstrapRA});C.save('native-bootstrap-loaded.payload',bytes(0x80010000,#C.expectedExe))
  end)
  bp(M.labels.copy_begin,function()if not bootMarkers.copy_begin then assert(bootstrapSeen,'Copy before bootstrap');mark('copy_begin')end end)
  bp(M.labels.copy_end,function()
   assert(bootstrapSeen and not copied and bootMarkers.copy_begin,'Native copy stage')
   assert(bytes(HELPER,M.helper.copy_bytes)==expectedCopy,'Complete helper and padding copy matches media')
   assert(copyStores==M.helper.copy_bytes/4,'One native SW per helper word')
   copied=true;C.save('native-helper-copied.bin',bytes(HELPER,M.helper.bytes));mark('copy_end')
  end)
  bp(M.labels.flush_call,function()
   assert(copied and not flushed,'Flush after completed copy');mark('flush_call')
  end)
  bp(0x8010b140,function()if bootstrapSeen and not loaded then assert(copied and bootMarkers.flush_call and not flushed and g('ra')==M.labels.flush_return,'Original FlushCache call order');mark('flush_stub')end end)
  bp(M.labels.flush_return,function()assert(copied and bootMarkers.flush_stub and not flushed,'FlushCache return order');flushed=true;mark('flush_return')end)
 end
 local function finishFill()
  if not pendingFill then return end
  pendingFill=false
  if candidate then
   assert(u32(ARENA+4)==M.metadata.active_state and u32(ARENA+24)==7,'Native fill publishes valid only in active window')
   assert(u32(ARENA+8)==212756 and u32(ARENA+12)==3008393 and u32(ARENA+16)==17 and u32(ARENA+20)==179+3*65536 and u32(ARENA+28)==0x00561847,'Native archive identity metadata')
   assert(bytes(DATA,24)==fillExpected,'Native copy equals original header pairs')
   local checksum=0;for i=0,5 do checksum=unsigned(bit.bxor(checksum,u32(DATA+i*4)))end
   assert(u32(ARENA+32)==checksum,'Native pair checksum');sourcePairs=bytes(DATA,24)
  end
  filled=filled+1;assert(filled==1,'Single fill opportunity');emit('filled',{index=189,source=0x801c0000,bytes=24,native_published=candidate})
 end
 for _,fn in ipairs(M.functions)do
  local f=fn;metrics[f.name]={calls=0,guest_cycles=0,maximum_guest_cycles=0,maximum_stack_bytes=0,observed_stack_ranges={},bios_k0_updates=0}
  if candidate then
   bp(f.entry,function()
    assert(ready and copied and flushed and not calls[f.name]and not helperIrq,'Unknown helper reentry or pending BIOS exception '..f.name)
    local snapshot={};for _,n in ipairs(registerNames)do snapshot[n]=g(n)end;snapshot.hi=g('hi');snapshot.lo=g('lo')
    local rawScopeV1=nil
    if f.name=='scope'then
     rawScopeV1=snapshot.v1;assert(C.valid(snapshot.v0,1),'Scope delayed opcode source RAM')
     snapshot.v1=u8(snapshot.v0)
     local m=metrics[f.name];m.pending_load_samples=m.pending_load_samples or{};m.raw_entry_v1_last=rawScopeV1;m.expected_opcode_last=snapshot.v1
     if #m.pending_load_samples<32 then m.pending_load_samples[#m.pending_load_samples+1]={raw_entry_v1=rawScopeV1,fetched_opcode=snapshot.v1,fetch_address=snapshot.v0}end
    end
    calls[f.name]={contract=f,cycles=cycles(),sp=g('sp'),registers=snapshot,maximum_stack_bytes=0,minimum_sp=g('sp'),raw_scope_v1=rawScopeV1}
   end)
   for _,a in ipairs(f.returns)do local destination=a;bp(destination,function()
    local t=calls[f.name];if not t then return end
    assert(not helperIrq,'Helper return before complete observed BIOS exception path')
    local allowed={};for _,n in ipairs(f.allowed_registers or{})do allowed[n]=true end
    if f.name=='scope'then assert(g('v1')==t.registers.v1,'Scope delayed opcode mismatch: raw '..tostring(t.raw_scope_v1)..', expected '..tostring(t.registers.v1)..', actual '..tostring(g('v1')))end
    for _,n in ipairs(registerNames)do if not allowed[n]then assert(g(n)==t.registers[n],'Helper register preservation '..f.name..' '..n)end end
    assert(g('hi')==t.registers.hi and g('lo')==t.registers.lo,'Helper HI/LO preservation '..f.name)
    assert(g('sp')==t.sp,'Helper balanced SP '..f.name)
    local delta=cycles()-t.cycles;assert(delta>=0,'Helper monotonic cycles');local m=metrics[f.name]
    m.calls=m.calls+1;m.guest_cycles=m.guest_cycles+delta;m.maximum_guest_cycles=math.max(m.maximum_guest_cycles,delta);m.maximum_stack_bytes=math.max(m.maximum_stack_bytes,t.maximum_stack_bytes);m.minimum_sp=m.minimum_sp and math.min(m.minimum_sp,t.minimum_sp)or t.minimum_sp
    if t.minimum_sp<t.sp then local key=t.minimum_sp..':'..t.sp;local range=m.observed_stack_ranges[key]or{first=t.minimum_sp,last_exclusive=t.sp,calls=0};range.calls=range.calls+1;m.observed_stack_ranges[key]=range end
    calls[f.name]=nil
    if f.name=='init'then
     assert(heapEntered and not initialized,'Native post-heap init ordering')
     assert(u32(ARENA)==M.metadata.magic and u32(ARENA+4)==0 and u32(ARENA+24)==0 and u32(ARENA+60)==M.metadata.canary,'Initial metadata validity')
     for off=8,56,4 do assert(u32(ARENA+off)==0,'Initial metadata zeros')end
     assert(bytes(TAIL,64)==string.rep(string.char(0),64),'Native zero tail guard');tailSnapshot=bytes(TAIL,64);initialized=true;heapReturned=true
     assert(bytes(HELPER,M.helper.bytes)==expectedHelper,'Helper retained after original BSS clear and heap init')
     C.save('native-helper-after-bss.bin',bytes(HELPER,M.helper.bytes));C.save('native-arena-after-init.bin',bytes(ARENA,N));mark('init_return')
    elseif f.name=='fill'then finishFill()
    elseif f.name=='scope'and scoped then assert(u32(ARENA+4)==M.metadata.active_state,'Native scope arm committed')
    elseif f.name=='scope'and ended then assert(u32(ARENA+4)==M.metadata.ended_state and u32(ARENA+24)==0,'Native permanent invalidation committed')end
   end)end
  end
 end
 if candidate then bp(M.labels.init_entry,function()mark('init_entry')end)end
 local function enter(kind)
  if not ready then return end
  assert(#active==0,'Unknown wrapper nesting/reentry')
  local w={kind=kind,mode=g('a0'),index=g('a2'),sp=g('sp'),return_pc=g('ra'),used=false}
  active[#active+1]=w
  if scoped then emit('wrapper_enter',{wrapper=kind,mode=w.mode,index=w.index,table=u32(SLOT),return_pc=w.return_pc})end
 end
 local function leave(kind)
  if not ready then return end
  local w=top();assert(w and w.kind==kind and g('sp')==w.sp,'Wrapper return identity')
  assert(u32(SLOT)==0xffffffff,'Global pointer unchanged across native wrapper')
  if scoped then emit('wrapper_return',{wrapper=kind,mode=w.mode,index=w.index,result=g('v0'),used_cache=w.used,offset=w.offset,size=w.size})end
  if w.used then assert(g('v0')~=0xffffffff,'Cached job failed');hits=hits+1 end
  active[#active]=nil
 end
 local function resolved(kind,reg)
  if not ready then return end
  local w=top();assert(w and w.kind==kind,'Original wrapper activation')
  if bit.band(w.mode,255)~=17 then return end
  local ptr=g(reg);assert(u32(SLOT)==0xffffffff,'Global pointer remains original')
  if ptr==BIAS then
   assert(candidate and scoped and not ended and initialized and sourcePairs and w.mode==17 and w.index>=179 and w.index<=181,'Unexpected native local cache pointer')
   assert(u32(ARENA+24)==7 and u32(ARENA+4)==M.metadata.active_state,'Native hit valid/state');w.used=true;attempts=attempts+1
   emit('local_pointer_selected',{wrapper=kind,index=w.index,pointer=ptr,global_table=u32(SLOT)})
  else assert(ptr==0xffffffff,'Unexpected original EFFECT table result')end
 end
 bp(0x80058d8c,function()enter('async')end);bp(0x80058fe8,function()enter('sync')end)
 bp(0x80058fe0,function()leave('async')end);bp(0x8005915c,function()leave('sync')end)
 bp(0x80058e04,function()resolved('async','s0')end);bp(0x8005904c,function()resolved('sync','t0')end)
 bp(0x80058f90,function()local w=top();if w and w.kind=='async'and scoped then w.offset=g('s3');w.size=g('s0');emit('async_job_values',{index=w.index,mode=w.mode,job=g('v0'),offset=w.offset,size=w.size,used_cache=w.used})end end)
 bp(0x800589bc,function()
  if not ready or not scoped or g('s5')~=17 or g('s2')~=189 then return end
  assert(filled==0 and not pendingFill,'Duplicate header fill opportunity')
  assert(g('v0')==0 and g('s3')==0xffffffff and g('s6')==3 and g('s4')==3 and g('s7')==0x801c0000,'Original sync189 successful header identity')
  checkMdecComplete();assert(mdecEpoch==2 and epochUploads==2 and epochCompleted==2 and mdecCompleted==mdecUploads and not mdecPending and not mdecArmed,'Exactly two complete MDEC epochs before fill')
  assert(u32(SLOT)==0xffffffff and u32(LENGTH)==3008393 and bytes(ORIGIN,4)==string.char(0x47,0x18,0x56,0),'Original EFFECT archive identity')
  fillExpected=bytes(g('s7')+179*8,24)
  local expected={{2263351,24587},{2287938,15178},{2303116,3909}}
  for i=0,2 do
   local p=g('s7')+(179+i)*8;local first,second=u32(p),u32(p+4)
   local off,size=(179+i)*8+first,second-first+4
   assert(second>=first and size>0 and off+size<=3008393 and size<=0x7fffffff,'Source pair archive bounds')
   assert(off==expected[i+1][1]and size==expected[i+1][2],'Independently resolved payload identity')
  end
  pendingFill=true;if not candidate then finishFill()end
 end)
 bp(0x8010b130,function()
  if not ready then return end
  assert(not heapEntered,'Heap reinitialization outside bounded run')
  local base=candidate and ARENA+N or ARENA;local size=candidate and 0x99e90 or 0x9a690
  assert(g('a0')==base and g('a1')==size and g('a0')+g('a1')==0x801f8004,'Actual native/original heap contract')
  heapEntered=true;emit('heap_arguments',{base=g('a0'),size=g('a1'),reserved_bytes=candidate and N or 0})
 end)
 bp(0x80054308,function()
  if not ready then return end
  assert(heapEntered and not heapReturned,'Original heap return boundary')
  if not candidate then heapReturned=true;emit('heap_returned',{native_reservation=false})end
 end)
 local function boot()
  assert(not loaded,'EXE reentry');completeBiosRead();settings();loaded=true
  if candidate then assert(ready and bootstrapSeen and copied and flushed,'Media bootstrap/copy/flush precede original entry');assert(g('sp')==bootstrapSP and g('ra')==bootstrapRA,'Bootstrap preserves actual incoming SP/RA');mark('original_entry')
  else assert(not ready and u32(0x800542c8)==0x2484d970,'Unmodified control startup');ready=true;mark('original_entry')end
  assert(u32(0x80054280)==0x2463d970,'Original BSS clear end')
  assert(u32(0x800542c8)==(candidate and 0x2484e170 or 0x2484d970),'Heap instruction delivered by media')
  assert(u32(SLOT)==0xffffffff,'Original table at EXE entry')
  emit('native_media_verified',{candidate=candidate,loaded_bytes=#C.expectedExe,host_cache_writes=0,bootstrap_verified=candidate})
 end
 local function vm(p)
  if p==0x80010be9 then
   assert(ready and heapReturned and not scoped and not ended,'Single load window entry');assert(not sdkRequest and not sdkPair and not biosRead,'No unfinished observed request/prefix at window entry');integrity()
   local st=u32(0x8013bd3c);assert(C.valid(st,0x20)and u8(st+0x12)==1 and u8(st+0x10)==255,'First selector/pre-map window')
   scoped=true;emit('window_start')
  elseif p==0x80010c77 then
   assert(scoped and not ended and filled==1 and not sdkRequest and not sdkPair,'Single completed load window end');local st=u32(0x8013bd3c);assert(st==0x8019b9c0 and u8(st+0x10)==1 and u8(st+0x12)==1,'Loaded first-map window end');integrity();emit('window_end',{successful_cache_jobs=hits,attempts=attempts,filled=filled,pair_reads=pairReads});scoped=false;ended=true
  end
 end
 local function tick()completeBiosRead();if ready then integrity();checkMdecComplete()end end
 local function cleanup()
  if cleaned then return end
  integrity();checkMdecComplete()
  assert(loaded and heapReturned and ended and filled==1,'Completed native/control observation boundary')
  assert(not biosRead and biosSystemReads==1 and biosHeaderReads==1 and biosPayloadReads==1,'Exact natural BIOS SYSTEM/header/payload reads')
  assert(cdTailStarts==(candidate and 1 or 0),'Exact authorized BIOS selected tail stream')
  assert(not pendingFill and not next(calls)and #active==0 and #decodes==0 and not sdkRequest and not sdkPair,'No pending native/CD operation at cleanup')
  assert(mdecEpoch==2 and mdecUploads==mdecCompleted and mdecUploads==4 and epochUploads==epochCompleted and epochUploads==2 and not mdecPending and not mdecArmed,'Exactly two completed bounded MDEC transactions')
  assert(tableWrites==0,'No global table stores')
  if candidate then
   assert(initialized and u32(ARENA+4)==M.metadata.ended_state and u32(ARENA+24)==0,'Ended native one-shot state')
   assert(hits==3 and attempts==3 and pairReads==24,'Three native async hits and exact original pair reads')
   C.save('native-arena-final.bin',bytes(ARENA,N))
  else assert(hits==0 and attempts==0 and pairReads==0,'Original control has no cache hits')end
  cleaned=true
  emit('summary',{candidate=candidate,host_word_writes=0,filled=filled,successful_cache_jobs=hits,attempts=attempts,pair_reads=pairReads,arena_access_counts=arenaCounts,arena_owner_counts=arenaOwners,global_table_writes=tableWrites,helper_instruction_fetches=helperInstructions,helper_reads=helperReads,helper_writes=helperWrites,bootstrap_copy_word_stores=copyStores,helper_metrics=metrics,bios_system_reads=biosSystemReads,bios_header_reads=biosHeaderReads,bios_payload_reads=biosPayloadReads,selected_tail_streams=cdTailStarts,bootstrap_markers=bootMarkers,helper_bytes=M.helper.bytes,bootstrap_bytes=M.bootstrap.bytes,dma_counts=dmaCounts,dma_phases=dmaPhases,cd_dma_requested_byte_upper_bound=cdStats.cdDmaBytes,cd_dma_verified_exact_bytes=cdStats.cdExactBytes,cd_dma_unverified_requested_byte_upper_bound=cdStats.cdUnverifiedUpper,cd_dma_unverified_starts=cdStats.cdUnverifiedStarts,non_target_stream_progression_verified=false,cd_dma_starts=cdStats.cdDmaStarts,cd_payload_bytes=cdStats.cdPayloadBytes,cd_payload_sectors=cdStats.cdPayloadSectors,sdk_prefix_bytes=cdStats.sdkPrefixBytes,sdk_prefix_starts=cdStats.sdkPrefixStarts,cd_commands=cdCommands,cd_command_phases=cdCommandPhases,dma_chain_nodes=dmaNodes,dma_maximum_chain_nodes=dmaMaximumNodes,mdec_epochs=mdecEpoch,mdec_epoch_uploads=epochUploads,mdec_epoch_completions=epochCompleted,mdec_table_uploads=mdecUploads,mdec_table_completions=mdecCompleted,mdec_pending_at_cleanup=mdecPending,mdec_armed_at_cleanup=mdecArmed,window_ended=ended,helper_intact=candidate and copied or false,tail_guard_intact=candidate and initialized or false,control_region_is_original_heap=not candidate})
 end
 -- Pinned OpenBIOS syscall ABI: A0:78 seekL, A0:7E read sectors.
 -- Sector ownership is checked at request time and again against actual bytes.
 local function bcd(v)assert(bit.band(v,15)<10 and bit.rshift(v,4)<10,'CD MSF BCD');return bit.rshift(v,4)*10+bit.band(v,15)end
 local function msf(a,b,c)local m,s,f=bcd(a),bcd(b),bcd(c);assert(s<60 and f<75,'Canonical CD MSF seconds/frames');return (m*60+s)*75+f-150 end
 local function mediaRange(lba,count,origin)
  assert(lba>=0 and count>0 and count<=232605 and lba+count<=232605,'Bounded data-track sector request')
  if overlap(lba,count,232455,150)then
   assert(candidate and not ready and origin=='BIOS'and lba==232455 and count==1,'Unexpected selected/tail sector read')
  end
  if candidate and overlap(lba,count,230643,1)then
   assert(not ready and origin=='BIOS'and lba==230043 and count==601,'Old SYSTEM extent used outside native BOOT payload')
  end
 end
 completeBiosRead=function()
  local t=biosRead
  if not t or not t.accepted or t.transferred~=t.sectors or bit.band(u32(0x1f8010b8),0x01000000)~=0 then return end
  if t.lba==(candidate and 232455 or 230643)and t.sectors==1 then
   assert(not ready and bytes(t.destination,#expectedSystem)==expectedSystem,'Unchanged SYSTEM.CNF bytes loaded naturally');biosSystemReads=biosSystemReads+1
   C.save('bios-loaded-system.cnf',bytes(t.destination,#expectedSystem));emit('bios_system_verified',{lba=t.lba,bytes=#expectedSystem})
  elseif t.lba==230042 and t.sectors==1 then
   assert(not ready and bytes(t.destination,8)=='PS-X EXE','Natural BOOT header sector');biosHeaderReads=biosHeaderReads+1;emit('bios_boot_header_verified',{lba=t.lba})
  elseif t.lba==230043 and t.sectors==(candidate and 601 or 600)then
   assert(not ready and t.destination==0x80010000 and bytes(t.destination,#C.expectedExe)==C.expectedExe,'Whole native/control BOOT payload from explicit media range');biosPayloadReads=biosPayloadReads+1
   emit('bios_boot_payload_verified',{lba=t.lba,sectors=t.sectors,destination=t.destination,bytes=#C.expectedExe})
  end
  emit('bios_cd_complete',{lba=t.lba,sectors=t.sectors,destination=t.destination,transferred_sectors=t.transferred});biosRead=nil
 end
 bp(0xa0,function()
  completeBiosRead();local fn=bit.band(g('t1'),255)
  if fn==0x78 then
   assert(not biosRead,'Previous BIOS data request must complete before seek')
   local p=canonicalRam(g('a0'),3);biosSeek=msf(u8(p),u8(p+1),u8(p+2));emit('bios_seek',{lba=biosSeek,phase=phase()})
  elseif fn==0x7e then
   assert(biosSeek and not biosRead,'BIOS read has one explicit seek and no nesting')
   local count,rawBuffer,mode=g('a0'),g('a1'),g('a2');mediaRange(biosSeek,count,'BIOS');local buffer=canonicalRam(rawBuffer,count*2048)
   assert(mode==0x80 and C.valid(buffer,count*2048),'Pinned BIOS read mode/buffer')
   biosRead={lba=biosSeek,sectors=count,destination=buffer,raw_destination=rawBuffer,mode=mode,ra=g('ra'),sp=g('sp'),phase=phase(),transferred=0,accepted=false};biosSeek=nil
   emit('bios_cd_read',biosRead)
   local returnPC=biosRead.ra
   if not biosReturns[returnPC]then biosReturns[returnPC]=true;bp(returnPC,function()
    local t=biosRead;if not t or t.accepted or t.ra~=returnPC or t.sp~=g('sp')then return end
    assert(g('v0')~=0 and g('v0')~=0xffffffff,'BIOS CD read admission failed; no silent retries')
    t.accepted=true;emit('bios_cd_admitted',{lba=t.lba,sectors=t.sectors,destination=t.destination,result=g('v0')});completeBiosRead()
   end)end
  end
 end)
 -- CD command/FIFO observation includes the BIOS cold loader. This records
 -- real read/seek command issue counts; DMA bytes separately count transfers.
 local function cdStore(a,n,c)
  assert(c=='Lua Breakpoint'and n==1,'CD register byte store ownership')
  local code=u32(tonumber(regs.pc));assert(bit.rshift(code,26)==40,'CD byte store opcode')
  local rs=bit.band(bit.rshift(code,21),31);local rt=bit.band(bit.rshift(code,16),31)
  local imm=bit.band(code,65535);if imm>=32768 then imm=imm-65536 end
  assert(bit.band((g(registerNames[rs+1])+imm)%4294967296,0x1fffffff)==bit.band(a,0x1fffffff),'CD store effective address')
  return bit.band(g(registerNames[rt+1]),255)
 end
 -- This bounded boot/game path admits DMA payload transfers only. A CPU/PIO
 -- data-FIFO consumer would bypass request/DMA ownership accounting and fails.
 watch(0x1f801802,'Read',1,function(a,n,c)error('Unadmitted CPU/PIO CD data FIFO read '..c)end)
 watch(0x1f801802,'Write',1,function(a,n,c)
  if bit.band(u8(0x1f801800),3)==0 then cdParameters[#cdParameters+1]=cdStore(a,n,c);assert(#cdParameters<=16,'CD parameter FIFO bound')end
 end)
 watch(0x1f801803,'Write',1,function(a,n,c)
  if bit.band(u8(0x1f801800),3)==1 and bit.band(cdStore(a,n,c),0x40)~=0 then cdParameters={}end
 end)
 watch(0x1f801801,'Write',1,function(a,n,c)
  if bit.band(u8(0x1f801800),3)~=0 then return end
  local command=cdStore(a,n,c);local key=tostring(command);local ph=phase()
  cdCommands[key]=(cdCommands[key]or 0)+1;cdCommandPhases[ph]=cdCommandPhases[ph]or{};cdCommandPhases[ph][key]=(cdCommandPhases[ph][key]or 0)+1
  if sdkPair then
   local changes={[2]=true,[3]=true,[4]=true,[5]=true,[6]=true,[7]=true,[8]=true,[9]=true,[10]=true,[14]=true,[18]=true,[21]=true,[22]=true,[27]=true,[28]=true,[30]=true}
   assert(not changes[command],'CD stream change during SDK prefix/payload pair')
  end
  if command==14 then assert(#cdParameters==1,'Setmode one byte');cdMode=cdParameters[1]end
  if command==2 then assert(#cdParameters==3,'Setloc three MSF bytes');cdLocation=msf(cdParameters[1],cdParameters[2],cdParameters[3])end
  if command==6 or command==0x1b then
   assert(cdLocation,'CD stream starts with explicit Setloc')
   if overlap(cdLocation,1,232455,150)then
    assert(candidate and not ready and biosRead and biosRead.lba==232455 and biosRead.sectors==1 and cdLocation==232455,'Unaccounted selected/tail direct CD stream');cdTailStarts=cdTailStarts+1
   end
   if candidate and cdLocation==230643 then error('Direct old SYSTEM sector read is not the contiguous BOOT payload')end
   if biosRead then assert(cdMode==0x80 and biosRead.lba==cdLocation,'BIOS2048 stream mode/location')
   elseif scoped then assert(sdkRequest and sdkRequest.strict and cdMode==0xa0 and sdkRequest.lba==cdLocation and sdkRequest.completed==0,'Target synchronous SDK2340 stream mode/location')
   else mediaRange(cdLocation,1,'non-target controller start')end
   cdStream={lba=cdLocation,ordinal=0,bios=biosRead,sdk=biosRead and nil or sdkRequest,mode=cdMode,strict=scoped}
  end
  emit('cd_command',{command=command,parameters=cdParameters,phase=ph,selected_lba=cdLocation});cdParameters={}
 end)
 bp(0x801005e4,function()
  if not scoped and not sdkPair then return end
  local t=sdkPair;assert(t and t.stage=='prefix_started'and t.stream==cdStream,'SDK prefix return order')
  assert(bit.band(u32(0x1f8010b8),0x01000000)==0 and g('sp')==t.stub_sp+24,'SDK prefix DMA complete and callback stack restored')
  assert(bit.band(u32(0x801255b4),1)==0 and u32(0x80125980)==512,'Original synchronous512-word SDK path')
  local address=t.prefix_destination;local actual=msf(u8(address),u8(address+1),u8(address+2))
  assert(actual==t.lba and actual==u32(0x80125990),'SDK actual prefix MSF matches stream and expected LBA')
  assert(u8(address+3)==2 and bytes(address+4,4)==bytes(address+8,4)and bit.band(u8(address+6),0x20)==0,'SDK prefix Mode2 duplicated Form1 metadata')
  assert(u32(0x80125984)==t.remaining and u32(0x80125978)==t.payload_destination,'SDK prefix preserves remaining/destination')
  t.stage='prefix_verified';emit('sdk_prefix_verified',{lba=actual,bytes=12,remaining=t.remaining})
 end)
 bp(0x8010066c,function()
  if not scoped and not sdkPair then return end
  local t=sdkPair;assert(t and t.stage=='payload_started'and t.stream==cdStream,'SDK payload return order')
  assert(bit.band(u32(0x1f8010b8),0x01000000)==0 and g('sp')==t.stub_sp+24,'SDK payload DMA complete and callback stack restored')
  assert(u32(0x80125984)==t.remaining and u32(0x80125990)==t.lba and u32(0x80125978)==t.payload_destination,'Original progress globals unchanged until payload return')
  t.stage='payload_returned'
 end)
 bp(0x801006ac,function()
  if sdkRequest and not sdkRequest.strict then
   assert(not sdkPair,'Non-target completion cannot erase a strict prefix')
   local remaining=u32(0x80125984)
   assert(remaining<=sdkRequest.sectors,'Original non-target SDK remaining count')
   if remaining==0 then emit('sdk_non_target_read_complete',{lba=sdkRequest.lba,sectors=sdkRequest.sectors,destination=sdkRequest.destination,evidence='Original SDK completion remaining==0 at801006AC'});sdkRequest=nil end
   return
  end
  if not sdkPair then return end
  local t=sdkPair;assert(t.stage=='payload_returned'and t.stream==cdStream and sdkRequest==t.request,'SDK post-payload progress order')
  assert(u32(0x80125984)==t.remaining-1 and u32(0x80125990)==t.lba+1 and u32(0x80125978)==t.payload_destination+2048,'Original remaining/destination/LBA increment committed')
  t.request.completed=t.request.completed+1;t.stream.ordinal=t.stream.ordinal+1;sdkPair=nil
  if t.request.completed==t.request.sectors then emit('sdk_read_complete',{lba=t.request.lba,sectors=t.request.sectors,destination=t.request.destination});sdkRequest=nil end
 end)
 -- DMA guards are added below before any guest execution starts.
 local function instructionAccess(a,n,c,op)
  assert(c=='Lua Breakpoint' and n==4 and a%4==0,'Non-SW DMA register access')
  local code=u32(tonumber(regs.pc));assert(bit.rshift(code,26)==op,'Unexpected access opcode')
  local rs=bit.band(bit.rshift(code,21),31);local rt=bit.band(bit.rshift(code,16),31)
  local imm=bit.band(code,65535);if imm>=32768 then imm=imm-65536 end
  local ea=(g(registerNames[rs+1])+imm)%4294967296
  assert(bit.band(ea,0x1fffffff)==bit.band(a,0x1fffffff),'Access effective address')
  return g(registerNames[rt+1])
 end
 local function checkLinear(a,n,label)
  assert(n>0 and n<=0x200000,'DMA count '..label)
  if ready then assert(not hazardous(a,n),'DMA arena/table overlap '..label)end
 end
 local function chainWalk(start)
  local seen={};local p=phys(start);local nodes=0
  while true do
   assert(p%4==0 and not seen[p],'DMA chain loop/alignment');seen[p]=true;nodes=nodes+1
   assert(nodes<=16384,'DMA linked-list node cap')
   checkLinear(p,4,'chain header');local tag=u32(0x80000000+p)
   local count=bit.rshift(tag,24);checkLinear(p,4*(1+count),'chain payload')
   local nextp=bit.band(tag,0xffffff)
   if bit.band(nextp,0x800000)~=0 then break end
   p=phys(bit.band(nextp,0x7ffffc))
  end
  dmaNodes=dmaNodes+nodes;if nodes>dmaMaximumNodes then dmaMaximumNodes=nodes end
 end
 checkMdecComplete=function()
  if mdecPending and bit.band(u32(0x1f801088),0x01000000)==0 then
   mdecPending=false;mdecCompleted=mdecCompleted+1;epochCompleted=epochCompleted+1
   emit('mdec_table_completed',{completed=mdecCompleted,epoch=mdecEpoch,epoch_completed=epochCompleted})
  end
  assert(bit.band(u32(0x1f801098),0x01000000)==0,'No pending MDEC DMA1')
 end
 watch(0x1f801820,'Write',4,function(a,n,c)
  local command=instructionAccess(a,n,c,43)
  if not ready then mdecCommand=command;return end -- No pre-EXE DMA0/1 is admitted.
  assert(ready and mdecReset and tonumber(regs.pc)==0x80109d48,'MDEC command only at original table upload store')
  local expected=epochUploads==0 and 0x40000001 or(epochUploads==1 and 0x60000000 or nil)
  assert(expected and command==expected,'Decode/unknown/repeated MDEC command excluded')
  mdecCommand=command
 end)
 watch(0x1f801824,'Write',4,function(a,n,c)
  local value=instructionAccess(a,n,c,43)
  if not ready then if bit.band(value,0x80000000)~=0 then mdecCommand=0 end;return end
  assert(ready and not scoped and not ended,'MDEC status/reset outside startup')
  local pc=tonumber(regs.pc)
  if pc==0x80109c20 and value==0x80000000 then
   checkMdecComplete()
   assert(filled==0 and(not candidate or(initialized and u32(ARENA+24)==0))and not scoped and not ended,'MDEC reset only before cache lifetime')
   assert(not mdecArmed and not mdecPending and bit.band(u32(0x1f801088),0x01000000)==0 and bit.band(u32(0x1f801098),0x01000000)==0,'MDEC reset requires fully idle DMA')
   assert(mdecEpoch==0 or(epochUploads==2 and epochCompleted==2 and mdecUploads==mdecCompleted),'Prior MDEC transaction must be complete')
   assert(u32(g('sp')+0x10)==0x80109954 and u32(g('sp')+0x2c)==0x800694c8,'MDEC reset only from original display initializer')
   mdecEpoch=mdecEpoch+1;assert(mdecEpoch<=2,'Only two known display-reset epochs');epochUploads=0;epochCompleted=0;mdecReset=true;mdecCommand=0
   emit('mdec_epoch_started',{epoch=mdecEpoch})
  else assert(pc==0x80109c58 and value==0x60000000 and mdecReset and epochUploads==0,'Unknown MDEC control write')end
 end)
 bp(0x80109d5c,function()if mdecArmed then mdecArmed=false;mdecPending=true;checkMdecComplete()end end)
 for channel=0,6 do
  local ch=channel;local address=0x1f801088+ch*16
  watch(address,'Write',4,function(a,n,c)
   if ch==3 then
    local opcode=u32(tonumber(regs.pc));local rt=bit.band(bit.rshift(opcode,16),31)
    emit('cd_dma_observed',{bcr=u32(address-4),madr=u32(address-8),old_chcr=u32(address),pending_chcr=g(registerNames[rt+1]),return_pc=g('ra'),sp=g('sp'),saved_caller=u32(g('sp')+16),sdk_flags=u32(0x801255b4),sdk_words=u32(0x80125980),sdk_remaining=u32(0x80125984),sdk_expected_lba=u32(0x80125990),sdk_destination=u32(0x80125978)})
   end
   local command=instructionAccess(a,n,c,43)
   if bit.band(command,0x01000000)==0 then return end
   local dpcr=u32(0x1f8010f0)
   if bit.band(dpcr,bit.lshift(8,ch*4))==0 then return end
   if ch==3 then
    assert(command==0x11000000,'Unknown boot/game CD DMA mode')
    local bcr=u32(address-4);local nbytes=4*bit.band(bcr,65535);local rawDest=u32(address-8);local dest=bit.band(rawDest,0x7ffffc)
    assert(nbytes>0 and nbytes<=0x200000 and rawDest%4==0 and dest+nbytes<=0x200000,'CD DMA zero/wrap/alignment range')
    assert(cdStream and cdLocation~=nil,'CD DMA has an observed controller stream/Setloc')
    local exact=cdStream.bios~=nil or scoped;local actualLba=exact and(cdStream.lba+cdStream.ordinal)or nil;local transferKind=nil
    if exact then
     assert(cdMode==cdStream.mode,'Verified CD DMA belongs to unchanged explicit stream')
     if overlap(actualLba,1,232455,150)then assert(candidate and not ready and actualLba==232455 and cdStream.ordinal==0 and cdStream.bios and cdStream.bios.lba==232455 and cdStream.bios.sectors==1,'Unaccounted verified tail DMA sector')end
     if candidate and actualLba==230643 then assert(not ready and cdStream.bios and cdStream.bios.lba==230043 and cdStream.bios.sectors==601,'Old SYSTEM DMA sector only inside native BOOT text')end
    end
    if not exact then
     assert(not sdkPair,'Non-target DMA cannot erase unfinished strict prefix');transferKind='unverified_non_target';cdStats.cdUnverifiedUpper=cdStats.cdUnverifiedUpper+nbytes;cdStats.cdUnverifiedStarts=cdStats.cdUnverifiedStarts+1
    elseif cdStream.bios then
     local request=cdStream.bios;assert(not ready and not sdkPair and request==biosRead and request.transferred<request.sectors,'DMA belongs to live BIOS request')
     assert(cdMode==0x80 and bcr==0x10200 and nbytes==2048,'Exact BIOS2048 DMA mode/length')
     assert(actualLba==request.lba+request.transferred and dest==phys(request.destination)+request.transferred*2048,'BIOS DMA LBA/destination progression')
     request.transferred=request.transferred+1;cdStream.ordinal=cdStream.ordinal+1;transferKind='bios_payload'
    else
     local request=sdkRequest;local caller=u32(g('sp')+16)
     assert(ready and scoped and request and request.strict and request==cdStream.sdk and cdMode==0xa0 and bit.band(u32(0x801255b4),1)==0,'Exact synchronous SDK2340 FIFO owner')
     assert(tonumber(regs.pc)==0x800ff97c and g('ra')==0x800fe248 and g('a1')==bcr and phys(g('a0'))==dest,'Original SDK DMA instruction/stub/arguments')
     assert(request.completed<request.sectors and actualLba==request.lba+request.completed,'SDK finite request progression')
     local remaining=request.sectors-request.completed;local payload=request.destination+request.completed*2048
     assert(u32(0x80125980)==512 and u32(0x80125984)==remaining and u32(0x80125990)==actualLba and u32(0x80125978)==payload,'SDK words/remaining/LBA/destination globals')
     if nbytes==12 then
      assert(not sdkPair and bcr==0x10003 and caller==0x801005e4 and dest==phys(g('sp')+0x28),'Exact SDK prefix12 first/caller/stack destination')
      sdkPair={stage='prefix_started',stream=cdStream,request=request,lba=actualLba,remaining=remaining,stub_sp=g('sp'),prefix_destination=canonicalRam(g('sp')+0x28,12),payload_destination=payload};transferKind='sdk_prefix'
      cdStats.sdkPrefixBytes=cdStats.sdkPrefixBytes+12;cdStats.sdkPrefixStarts=cdStats.sdkPrefixStarts+1
     else
      assert(nbytes==2048 and bcr==0x10200 and caller==0x8010066c,'Exact SDK payload2048 caller/length')
      assert(sdkPair and sdkPair.stage=='prefix_verified'and sdkPair.stream==cdStream and sdkPair.request==request and sdkPair.stub_sp==g('sp')and sdkPair.lba==actualLba,'SDK payload follows one verified prefix without stream change')
      assert(dest==phys(sdkPair.payload_destination),'SDK payload destination progression');sdkPair.stage='payload_started';transferKind='sdk_payload'
     end
    end
    cdStats.cdDmaStarts=cdStats.cdDmaStarts+1;cdStats.cdDmaBytes=cdStats.cdDmaBytes+nbytes
    local ph=phase();dmaPhases[ph]=dmaPhases[ph]or{starts=0,requested_byte_upper_bound=0,verified_exact_bytes=0,verified_payload_sectors=0,prefix_bytes=0};local phaseCounts=dmaPhases[ph];phaseCounts.starts=phaseCounts.starts+1;phaseCounts.requested_byte_upper_bound=phaseCounts.requested_byte_upper_bound+nbytes
    if exact then
     cdStats.cdExactBytes=cdStats.cdExactBytes+nbytes;phaseCounts.verified_exact_bytes=phaseCounts.verified_exact_bytes+nbytes
     if transferKind=='sdk_prefix'then phaseCounts.prefix_bytes=phaseCounts.prefix_bytes+12
     else cdStats.cdPayloadBytes=cdStats.cdPayloadBytes+2048;cdStats.cdPayloadSectors=cdStats.cdPayloadSectors+1;phaseCounts.verified_payload_sectors=phaseCounts.verified_payload_sectors+1 end
    end
    emit('cd_dma',{destination=0x80000000+dest,bytes=exact and nbytes or nil,requested_byte_upper_bound=nbytes,actual_byte_count_verified=exact,phase=ph,command=command,transfer_kind=transferKind,inferred_stream_lba=actualLba,last_observed_setloc_lba=cdLocation,lba_evidence=not exact and 'Non-target stream continuation unverified'or(cdStream.bios and 'BIOS request plus consecutive payload sectors'or'Setloc plus target SDK actual prefix MSF and payload progression')})
   end
   assert(ch~=1,'MDEC DMA1 excluded from complete cold-boot interval')
   if ch==0 then
    assert(ready and mdecReset and not scoped and not ended,'MDEC0 only in verified startup initialization')
    assert(command==0x01000201 and tonumber(regs.pc)==0x80109d58,'Exact MDEC0 DMA store')
    checkMdecComplete();assert(not mdecPending and not mdecArmed and bit.band(u32(0x1f801088),0x01000000)==0,'Previous MDEC table DMA not complete')
    assert(epochUploads<2,'Only two table uploads per display-reset epoch')
    local i=epochUploads+1;local source=i==1 and 0x8012ab14 or 0x8012ab98
    local cmd=i==1 and 0x40000001 or 0x60000000
    local ret=i==1 and 0x80109c5c or 0x80109c6c
    assert(mdecCommand==cmd and g('s1')==source-4 and u32(source-4)==cmd,'Exact MDEC table command/source')
    assert(u32(g('sp')+24)==ret and g('s0')==0x10020,'Original reset caller and BCR calculation')
    assert(u32(address-4)==0x10020 and bit.band(u32(address-8),0x7ffffc)==phys(source),'Exact MDEC MADR/BCR')
    assert(bytes(source,128)==C.expectedExe:sub(source-0x80010000+1,source-0x80010000+128),'Pinned full MDEC table bytes')
    checkLinear(source,128,'MDEC synchronous constant table')
    epochUploads=i;mdecUploads=mdecUploads+1;mdecArmed=true;dmaCounts['0']=(dmaCounts['0']or 0)+1
    emit('mdec_table_admitted',{epoch=mdecEpoch,ordinal=i,command=cmd,source=source,bytes=128})
    return
   end
   if not ready then return end -- Before natural EXE entry only MDEC exclusion is needed.
   assert(ch~=5,'PIO DMA outside experiment')
   local madr=bit.band(u32(address-8),0x7ffffc);local bcr=u32(address-4)
   dmaCounts[tostring(ch)]=(dmaCounts[tostring(ch)]or 0)+1
   if ch==2 then
    if command==0x01000401 then chainWalk(madr)
    else assert(command==0x01000200 or command==0x01000201,'Unknown GPU DMA mode');checkLinear(madr,4*bit.rshift(bcr,16)*bit.band(bcr,65535),'GPU')end
   elseif ch==3 then
    assert(command==0x11000000,'Unknown CD DMA mode');checkLinear(madr,4*bit.band(bcr,65535),'CD requested')
   elseif ch==4 then
    assert(command==0x01000200 or command==0x01000201,'Unknown SPU DMA mode');checkLinear(madr,4*bit.rshift(bcr,16)*bit.band(bcr,65535),'SPU')
   elseif ch==6 then
    assert(command==0x11000002 and bcr>0 and bcr<=0x80000,'OTC mode/count')
    local last=phys(madr);local first=last-bcr*4+4;assert(first>=0,'OTC underflow');checkLinear(first,bcr*4,'OTC actual')
   else error('Unknown DMA channel')end
  end)
 end
 for _,kind in ipairs({'Read','Write'})do
  local accessKind=kind
  watch(0x1f802080,accessKind,0x24,function(a,n,c)
   assert(c=='Lua Breakpoint','Unexpected debug-MMIO owner')
   local address=bit.band(a,0x1fffffff);local op=bit.rshift(u32(tonumber(regs.pc)),26)
   local allowed=accessKind=='Write'and address==0x1f802080 and n==1 and op==40
   if accessKind=='Read'then
    allowed=(n==1 and(op==32 or op==36)and address>=0x1f802080 and address<=0x1f802083)or
     (n==2 and(op==33 or op==37)and(address==0x1f802080 or address==0x1f802082))or
     (n==4 and op==35 and address==0x1f802080)
   end
   assert(allowed,'Unsafe/unknown emulator debug-MMIO access')
  end)
 end
 local function tty(a)
  local fn=bit.band(g('t1'),255)
  local writeFn=a==0xa0 and 3 or 0x35;local putsFn=a==0xa0 and 0x3e or 0x3f
  local function checkTtyRange(pointer,n)
   local p=bit.band(pointer,0x1fffffff)
   if p<0x800000 then checkLinear(pointer,n,'BIOS TTY RAM')
   else assert(p>=0x1fc00000 and p+n<=0x1fc80000,'BIOS TTY source region')end
  end
  if fn==writeFn and g('a0')==1 then
   local n=g('a2');if n>0 then checkTtyRange(g('a1'),n)end
  elseif fn==putsFn then
   local base=g('a0');local n=0
   repeat n=n+1;assert(n<=16384,'BIOS TTY string bound');checkTtyRange(base,n)until u8(base+n-1)==0
  end
 end
 bp(0xa0,function()tty(0xa0)end);bp(0xb0,function()tty(0xb0)end)
 -- Read-only load metrics use actual guest calls and return PCs.
 local decodeNumber=0
 bp(0x80100c10,function()
  if not ready then return end
  local a=0x80150d74;local m,s,f=u8(a),u8(a+1),u8(a+2)
  local ra,count,destination,mode=g('ra'),g('a0'),g('a1'),g('a2')
  emit('sdk_read_observed',{phase=phase(),return_pc=ra,sectors=count,destination=destination,mode=mode,setloc_lba=cdLocation,cached_msf_minute=m,cached_msf_second=s,cached_msf_frame=f,cached_sector_offset=u32(0x80150d7c)})
  assert(cdLocation~=nil,'SDK read requires an actual observed Setloc')
  local lba=cdLocation
  local fileWrapper=ra==0x800589b0 or ra==0x80058b3c or ra==0x8005a504 or ra==0x8005a560
  if fileWrapper then assert(msf(m,s,f)==lba,'Target file-wrapper cached MSF disagrees with actual Setloc')end
  mediaRange(lba,count,'game SDK')
  assert(not sdkRequest and not sdkPair,'No unfinished observed SDK request at next request')
  assert(mode>=0 and mode<=255,'SDK mode byte bound')
  if scoped then assert(mode==0x80 and bit.band(u32(0x801255b4),1)==0,'Target synchronous SDK mode80 request')end
  local requestSpan=(scoped or mode==0x80)and count*2048 or 1
  sdkRequest={lba=lba,sectors=count,destination=canonicalRam(destination,requestSpan),completed=0,strict=scoped}
  emit(scoped and 'cd_read'or'outside_window_cd_read',{phase=phase(),return_pc=ra,sectors=count,destination=destination,mode=mode,lba=lba,sector_offset=u32(0x80150d7c),lba_source='observed Setloc',file_wrapper_msf_checked=fileWrapper})
 end)
 bp(0x80054538,function()
  if not scoped then return end
  decodeNumber=decodeNumber+1;assert(decodeNumber<=64,'Decode capture bound')
  local x={id=decodeNumber,source=g('a0'),destination=g('a1'),sp=g('sp'),ra=g('ra')};decodes[#decodes+1]=x
  if not dynamic[x.ra]then local a=x.ra;dynamic[a]=true;bp(a,function()
   local t=decodes[#decodes];if not t or t.ra~=a or t.sp~=g('sp')then return end
   local n=g('v0');assert(n>0 and C.valid(t.destination,n),'Decode output bound')
   C.save(string.format('decode-%02d.bin',t.id),bytes(t.destination,n));emit('decode_complete',{id=t.id,source=t.source,destination=t.destination,output_bytes=n,input_bytes=u32(0x801576cc)-t.source})
   decodes[#decodes]=nil
  end)end
 end)
 return {boot=boot,vm=vm,tick=tick,cleanup=cleanup,handles=handles}
end
