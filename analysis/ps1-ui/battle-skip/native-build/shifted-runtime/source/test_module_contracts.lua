-- SPDX-License-Identifier: MIT
-- Fixed-Redux host-only module adapters. These mutate Lua tables, never guest RAM.
return function(cfg)
 local realPCSX=PCSX;local bit=require('bit');local checks={};local context
 local function read(name)local f=assert(io.open(cfg.directory..'/'..name,'rb'));local b=f:read('*a');f:close();return b end
 local function layout(begin)
  -- Address-only adapters, not relocated executable proof.
  local M={};for k,v in pairs(cfg.core)do M[k]=v end
  for _,key in ipairs({'owner','code','state'})do M[key]={};for k,v in pairs(cfg.core[key])do M[key][k]=v end end
  local delta=begin-cfg.core.owner.begin
  for _,key in ipairs({'owner','code','state'})do for _,field in ipairs({'begin','end_exclusive'})do M[key][field]=M[key][field]+delta end end
  return M
 end
 local function mock(core)
  local data={};local hooks={};local regs={pc=0,GPR={n={},r={}},CP0={r={}}}
  for _,name in ipairs({'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra','hi','lo'})do regs.GPR.n[name]=0 end
  regs.GPR.n.sp=0x801fff00;regs.CP0.r[12]=0
  local function p(a)return bit.band(a,0x1fffffff)end
  local function put(a,b)for i=1,#b do data[p(a)+i-1]=b:byte(i)end end
  local function word(a,w)for i=0,3 do data[p(a)+i]=math.floor(w/2^(8*i))%256 end end
  local function u8(a)return data[p(a)]or 0 end
  local function u16(a)return u8(a)+256*u8(a+1)end
  local function u32(a)return u16(a)+65536*u16(a+2)end
  local function bytes(a,n)local out={};for i=0,n-1 do out[i+1]=string.char(u8(a+i))end;return table.concat(out)end
  local mem={readU8At=function(_,a)return u8(a)end,readU16At=function(_,a)return u16(a)end,readU32At=function(_,a)return u32(a)end}
  local function watch(a,k,n,name,fn)local h={a=a,k=k,n=n,name=name,fn=fn,isEnabled=function()return true end};hooks[#hooks+1]=h;return h end
  local function fire(name,a,pc,width)
   local found=false;regs.pc=pc or a
   for _,h in ipairs(hooks)do if h.name==name and(a==nil or h.a==a)then found=true;h.fn(h.a,width or h.n,'Lua Breakpoint')end end
   assert(found,'Mock callback exists: '..name)
  end
  PCSX={getRegisters=function()return regs end,getMemoryAsFile=function()return mem end,getCPUCycles=function()return 0 end,
   addBreakpoint=watch,settings={emulator={Debug={Debug=true,PCdrv=false},Dynarec=false,FastBoot=false,['8Megs']=false}}}
  local C={cfg=cfg,regs=regs,mem=mem,g=function(n)return regs.GPR.n[n]end,u8=u8,u16=u16,u32=u32,bytes=bytes,
   expected_core=read('expected-core.bin'),expected_boot=read('expected-boot.payload'),expected_cache_copy=read('expected-cache-copy.bin'),expected_title_copy=read('expected-title-copy.bin'),
   core_manifest=core or cfg.core,loader_manifest=cfg.loader,preserved_words=cfg.preserved_words,event_limit=2000000,
   emit=function()end,capture=function()end,stop=function(reason)error(reason)end,safe=function(f)f()end}
  C.watch=function(a,k,n,name,fn)return watch(a,k,n,name,fn)end;C.bp=function(a,name,fn)return watch(a,'Exec',4,name,fn)end
  context={C=C,regs=regs,put=put,word=word,fire=fire,hooks=hooks,read=bytes}
  return context
 end
 local function native_orders(return_first,abi_first,omit_return)
  local x=mock();local C=x.C;local L=cfg.loader.labels;local M=cfg.core;local S=M.state.begin
  local api=dofile(cfg.source_directory..'/observe_native.lua')(C)
  x.fire('wrapper entry',L.entry)
  x.regs.GPR.n.a1=M.owner.begin;x.regs.GPR.n.a2=4096;x.regs.GPR.n.ra=0x801e8ff0
  x.fire('loader read',L.read);x.put(M.owner.begin,C.expected_core);x.regs.GPR.n.v0=4096;x.fire('loader return',0x801e8ff0)
  x.fire('aux exact payload',L.aux_validated)
  x.regs.GPR.n.ra=L.state_init;x.fire('loader flush',L.flush)
  -- An unrelated same-PC static callback must neither commit nor require the
  -- pending flush; dispatch in both orders before reaching core init_entry.
  local marker=function()checks.flush_return_static_observations=(checks.flush_return_static_observations or 0)+1 end
  if omit_return then
   local ok,err=pcall(function()x.fire('init prerequisites',M.entries.init_entry)end)
   assert(not ok and tostring(err):find('One completed FlushCache',1,true),'Missing flush cannot be accepted');checks.missing_flush_rejected=true;return
  elseif return_first then x.fire('loader return',L.state_init);marker()else marker();x.fire('loader return',L.state_init)end
  x.regs.GPR.n.ra=L.state_init_done
  x.fire('init prerequisites',M.entries.init_entry);x.fire('init_entry',M.entries.init_entry)
  x.word(S,0x53514b31);x.word(S+12,1);x.word(S+60,0x51cafe51)
  if abi_first then x.fire('init ABI',L.state_init_done);x.fire('init returned',L.state_init_done)
  else x.fire('init returned',L.state_init_done);x.fire('init ABI',L.state_init_done)end
  checks.init_callback_order_cases=(checks.init_callback_order_cases or 0)+1
 end
 local function cache_fill()
  local x=mock();local C=x.C;local L=cfg.integrated.labels;local A,H,T,DATA=0x8015d974,0x8015d9b4,0x8015e174,0x8015d998
  C.native={has_handoff=function()return true end};local api=dofile(cfg.source_directory..'/observe_cache_heap.lua')(C)
  x.put(0x80010000,C.expected_boot);x.fire('existing integrated bootstrap',L.bootstrap_entry)
  local function ownerwrite(a,pc)
   x.regs.pc=pc
   for _,h in ipairs(x.hooks)do if h.name=='existing cache/title Write'then h.fn(a,4,'Lua Breakpoint')end end
  end
  for i=0,#C.expected_cache_copy-4,4 do ownerwrite(H+i,L.copy_begin+8)end
  x.put(H,C.expected_cache_copy);x.fire('existing cache copy complete',L.copy_end)
  for i=0,#C.expected_title_copy-4,4 do ownerwrite(T+i,L.title_copy_begin+8)end
  x.put(T,C.expected_title_copy);x.fire('existing title copy complete',L.title_copy_end)
  x.fire('existing helper FlushCache return',L.flush_return)
  x.word(0x8011d0fc,0xffffffff);api.boot()
  x.regs.GPR.n.a0=0x8015e304;x.regs.GPR.n.a1=0x97d00;x.regs.GPR.n.ra=0x80011110
  x.fire('actual InitHeap stub entry',0x8010b130)
  x.word(0x8015e308,0x80008000);x.word(0x8015e30c,0x97cf8);x.fire('actual InitHeap returned',0x80011110)
  x.word(A,cfg.integrated.metadata.magic);x.word(A+60,cfg.integrated.metadata.canary)
  x.fire('existing cache init returned',L.init_return);api.vm(0x80010be9)
  x.regs.GPR.n.s5=17;x.regs.GPR.n.s2=189;x.regs.GPR.n.v0=0;x.regs.GPR.n.s7=0x801c0000
  local pairs=string.rep('abcdef',4);x.put(0x801c0000+179*8,pairs);x.fire('existing source header ready',0x800589bc)
  local store
  for _,rule in ipairs(cfg.integrated.access_policy)do if rule.kind=='Write'and rule.address==DATA and rule.bytes==24 then store=rule.pc;break end end
  assert(store,'Original pair-store policy')
  for i=0,20,4 do ownerwrite(DATA+i,store)end
  x.put(DATA,pairs);x.word(A+4,cfg.integrated.metadata.active_state);x.word(A+24,7)
  x.fire('existing cache fill returned',L.fill_return)
  local ok,err=pcall(function()ownerwrite(DATA,store)end)
  assert(not ok and tostring(err):find('Published cache pairs rewritten',1,true),'Published rewrite is rejected')
  checks.initial_pair_store_bytes=24;checks.published_rewrite_rejected=true
 end
 local function address_schema()
  local validate=dofile(cfg.source_directory..'/validate_address_maps.lua');local boot=read('expected-boot.payload')
  local report=validate(cfg,boot);assert(report.records==69 and report.preserved_words==2)
  local maps={};for a,name in pairs(cfg.records)do maps[a]=read(name)end
  assert(type(maps[0x8004ea2b])=='string'and maps[0x8004ea2b]==read('expected-map-16.bin'),'Representative unaligned original alias record resolves by numeric address')
  local function changed(field,key,value)
   local c={};for k,v in pairs(cfg)do c[k]=v end
   c[field]={};for k,v in pairs(cfg[field])do c[field][k]=v end;c[field][key]=value
   local ok=pcall(function()validate(c,boot)end);assert(not ok,'Bad address schema must fail before guest');return true
  end
  checks.lua_unknown_key_rejected=changed('records',0x80040000,'expected-map-0.bin')
  checks.lua_string_numeric_alias_rejected=changed('preserved_words',tostring(0x80069d30),cfg.preserved_words[0x80069d30])
  checks.lua_wrong_preserved_word_rejected=changed('preserved_words',0x80069d30,cfg.preserved_words[0x80069d30]+1)
  checks.numeric_expected_map_lookup=true;checks.numeric_preserved_words=2;checks.numeric_records=69
 end
 local function native_preimage(wrong_word)
  local x=mock();local C=x.C;dofile(cfg.source_directory..'/observe_native.lua')(C)
  x.put(0x80010000,C.expected_boot)
  for _,change in ipairs(cfg.loader.contract.patches)do x.word(change[1],change[2])end
  if wrong_word then x.word(0x80069d30,bit.bxor(cfg.preserved_words[0x80069d30],1)%4294967296)end
  local ok,err=pcall(function()x.fire('preimages before publication',cfg.loader.labels.preimage_verified)end)
  if wrong_word then assert(not ok and tostring(err):find('Existing hook preservation',1,true),'Wrong actual preserved cache word must fail');checks.actual_wrong_cache_word_rejected=true
  else assert(ok,err);checks.actual_preimage_predicate_passed=true end
 end
 local function dma_aggregation(core)
  local x=mock(core);local C=x.C;local messages={};C.emit=function(name,data)messages[#messages+1]={name=name,data=data}end
  C.allow_aux_dma=function()return false end;local api=dofile(cfg.source_directory..'/observe_dma.lua')(C)
  local pc,chcr=0x80020000,0x1f8010a8
  x.word(pc,0xac220000);x.regs.GPR.r[1]=chcr;x.regs.GPR.r[2]=0x01000201
  x.word(0x1f8010f0,0x800);x.word(chcr-8,0x40000);x.word(chcr-4,0x10004)
  for i=1,1000 do x.fire('native owner DMA start',chcr,pc,4)end
  assert(#messages==2 and messages[1].name=='dma_nonowner_sample','Only two first success samples')
  local s=api.summary();assert(s.observations==1000 and s.classes['2:Read:01000201'].count==1000 and s.classes['2:Read:01000201'].requested_bytes_sum==16000,'Every successful DMA is counted after its guards')
  x.word(chcr-4,0);local ok=pcall(function()x.fire('native owner DMA start',chcr,pc,4)end);assert(not ok,'Invalid DMA length still rejected after suppression')
  x.word(chcr-4,0x10004);x.word(chcr-8,bit.band(C.core_manifest.owner.begin,0x1fffff));ok=pcall(function()x.fire('native owner DMA start',chcr,pc,4)end);assert(not ok,'Owner alias still rejected after suppression')
  assert(api.summary().observations==1000 and messages[3].name=='dma_rejected_span'and messages[4].name=='dma_rejected_owner_overlap','Rejected details retained; no success counter admitted')
  api.flush_aggregates('host adapter test');assert(messages[5].name=='dma_nonowner_summary')
  -- The half-open end and the preceding aligned word are not owner bytes.
  for _,a in ipairs({C.core_manifest.owner.begin-4,C.core_manifest.owner.end_exclusive})do
   x.word(chcr-8,bit.band(a,0x1fffff));x.word(chcr-4,0x10001);x.fire('native owner DMA start',chcr,pc,4)
  end
  assert(api.summary().observations==1002,'Adjacent ranges admitted without suppressing guards')
  x.regs.GPR.r[1]=0x1f8010f0;x.regs.GPR.r[2]=0x800;x.word(0x1f8010f0,0);x.word(chcr,0)
  x.fire('DPCR enable guard',0x1f8010f0,pc,4)
  x.word(chcr,0x01000201);ok=pcall(function()x.fire('DPCR enable guard',0x1f8010f0,pc,4)end)
  assert(not ok,'DPCR cannot enable an already armed unclassified channel')
  checks.dma_dpcr_armed_rejected=true;checks.dma_layout_cases=(checks.dma_layout_cases or 0)+1
  checks.dma_success_predicates_tested=1000;checks.dma_success_detail_samples=2;checks.dma_invalid_range_rejected=true;checks.dma_owner_overlap_rejected=true
 end
 local function foreign_owner_capture_before_reject(core)
  local x=mock(core);local C=x.C;local M=C.core_manifest;local captured=nil;local order={}
  C.capture=function(name,detail)captured={name=name,detail=detail};order[#order+1]='capture'end
  C.stop=function(reason)order[#order+1]='stop';error(reason)end
  dofile(cfg.source_directory..'/observe_native.lua')(C);x.fire('wrapper entry',cfg.loader.labels.entry)
  x.put(M.owner.begin,C.expected_core);x.regs.pc=0x8005476c;x.word(x.regs.pc,0xa0a20000);x.regs.GPR.n.a1=M.owner.begin;x.regs.GPR.n.v0=0x5a
  x.word(0x801576c0,0x801c0000);x.word(0x801576c4,0x801b0000)
  local before=x.read(M.owner.begin,4096)
  local ok=pcall(function()for _,h in ipairs(x.hooks)do if h.name=='permanent owner Write'then h.fn(M.owner.begin,1,'Lua Breakpoint')end end end)
  assert(not ok and captured and captured.name=='owner-foreign-first','First foreign writer is captured then rejected')
  assert(captured.detail.decoded_store.effective_address==M.owner.begin and captured.detail.decoded_store.width==1 and captured.detail.decoded_store.value==0x5a,'Exact proposed CPU store evidence')
  assert(order[#order-1]=='capture'and order[#order]=='stop'and x.read(M.owner.begin,4096)==before,'No admitted write; diagnostic precedes terminal rejection')
  checks.foreign_owner_layout_cases=(checks.foreign_owner_layout_cases or 0)+1;checks.foreign_owner_capture_precedes_rejection=true;checks.foreign_owner_memory_unchanged_in_adapter=true
 end
 local function owner_read_layout(core)
  local x=mock(core);local C=x.C;local M=C.core_manifest;dofile(cfg.source_directory..'/observe_native.lua')(C)
  x.fire('wrapper entry',cfg.loader.labels.entry)
  local reader=nil
  for _,h in ipairs(x.hooks)do if h.name=='permanent owner Read'then reader=h end end
  assert(reader and reader.a==bit.band(M.owner.begin,0x1fffffff)and reader.n==M.owner.bytes,'Continuous read watch uses manifest range')
  x.regs.pc=M.owner.begin;reader.fn(M.state.begin,4,'Lua Breakpoint')
  x.regs.pc=0x80020000
  local ok=pcall(function()reader.fn(M.state.begin,4,'Lua Breakpoint')end);assert(not ok,'Foreign owner reader rejected for either layout')
  checks.owner_read_layout_cases=(checks.owner_read_layout_cases or 0)+1
 end
 local function foreign_read_capture_before_reject(core)
  local x=mock(core);local C=x.C;local M=C.core_manifest;local captured=nil;local order={}
  C.capture=function(name,detail)captured={name=name,detail=detail};order[#order+1]='capture'end
  C.stop=function(reason)order[#order+1]='stop';error(reason)end
  dofile(cfg.source_directory..'/observe_native.lua')(C);x.fire('wrapper entry',cfg.loader.labels.entry)
  x.put(M.owner.begin,C.expected_core);x.word(0x80107ad8,0x8e030000);x.regs.pc=0x80107ad8;x.regs.GPR.n.s0=M.owner.begin;x.regs.GPR.n.v1=0x12345678
  local before=x.read(M.owner.begin,4096);local ok=pcall(function()for _,h in ipairs(x.hooks)do if h.name=='permanent owner Read'then h.fn(M.owner.begin,4,'Lua Breakpoint')end end end)
  assert(not ok and captured and captured.name=='owner-foreign-read-first','Unknown reader captured before same rejection')
  local load=captured.detail.decoded_load;assert(load.effective_address==M.owner.begin and load.width==4 and load.destination_register=='v1'and load.destination_before_instruction==0x12345678,'Pre-load EA and unchanged destination evidence')
  assert(order[#order-1]=='capture'and order[#order]=='stop'and x.read(M.owner.begin,4096)==before and x.regs.GPR.n.v1==0x12345678,'No guest load or memory change admitted')
  checks.foreign_read_capture_layout_cases=(checks.foreign_read_capture_layout_cases or 0)+1;checks.foreign_read_destination_unmodified=true
 end
 local function irq_return_case(path,original_epc,bad)
  local x=mock();local C=x.C;local M=cfg.core;local L=cfg.loader.labels;local returns=0
  C.emit=function(name,data)if name=='native_return'then assert(next(data.mismatch)==nil,'Strict post-IRQ ABI equality');returns=returns+1 end end
  local api=dofile(cfg.source_directory..'/observe_native.lua')(C);x.fire('wrapper entry',L.entry)
  x.regs.GPR.n.a1=M.owner.begin;x.regs.GPR.n.a2=4096;x.regs.GPR.n.ra=0x801e8ff0
  x.fire('loader read',L.read);x.put(M.owner.begin,C.expected_core);x.regs.GPR.n.v0=4096;x.fire('loader return',0x801e8ff0);x.fire('aux exact payload',L.aux_validated)
  x.regs.GPR.n.ra=L.state_init;x.fire('loader flush',L.flush);x.fire('loader return',L.state_init)
  for _,name in ipairs({'handler','return','card_fast'})do
   for i,w in ipairs(cfg.bios_epc_policy[name..'_words'])do x.word(cfg.bios_epc_policy[name..'_address']+4*(i-1),w)end
  end
  local epc=original_epc and 0x80069b00 or M.owner.begin
  if original_epc then local off=epc-0x80010000;x.put(epc,C.expected_boot:sub(off+1,off+4))end
  local saved={};for k,v in pairs(x.regs.GPR.n)do saved[k]=v end
  x.fire('init_entry',M.entries.init_entry)
  local function flow()
   if bad=='no_irq_k0'then x.regs.GPR.n.k0=1;x.fire('init ABI',L.state_init_done);return end
   x.regs.CP0.r[13]=1024;x.regs.CP0.r[14]=epc;x.fire('IRQ entry',0x80)
   if bad~='missing_handler'then x.fire('BIOS native IRQ handler',0x26cc)end
   local context=0x80010108;x.word(0x108,0x80010000);x.word(0x80010000,context-8);x.word(context+0x80,epc)
   x.regs.GPR.n.v1=epc;x.regs.GPR.n.k0=context
   if bad=='wrong_context'then x.regs.GPR.n.k0=context+4 end
   x.fire('BIOS native EPC inspected',0x2708)
   if bad=='wrong_saved_epc'then x.word(context+0x80,epc+4)end
   if bad=='changed_bios_tail'then local at=path=='normal'and 0x2900 or 0x35d8;x.word(at,0)end
   if bad~='missing_load'then
    if path=='normal'then x.regs.GPR.n.k1=context;x.fire('BIOS normal native EPC load',0x2900)
    else x.regs.GPR.n.k0=context-8;x.fire('BIOS card native EPC load',0x35d8)end
   end
   for k,v in pairs(saved)do x.regs.GPR.n[k]=v end;x.regs.GPR.n.k0=epc
   if bad=='wrong_resume'then x.regs.GPR.n.k0=epc+4 end
   x.fire('BIOS exception resume',path=='normal'and 0x2988 or 0x35e0)
   if bad=='other_gpr'then x.regs.GPR.n.t0=saved.t0+1 end
   if bad=='late_k0'then x.regs.GPR.n.k0=epc+4 end
   x.fire('init ABI',L.state_init_done)
  end
  local ok,err=pcall(flow)
  if bad then assert(not ok,'IRQ negative control must reject: '..bad);checks.irq_negative_cases=(checks.irq_negative_cases or 0)+1
  else assert(ok,err);assert(returns==1 and api.counts.abi_k0_classified_updates==1 and api.counts.abi_k0_unresolved==0,'One proved IRQ k0 update, no ABI waiver');checks.irq_positive_cases=(checks.irq_positive_cases or 0)+1 end
 end
 local ok,err=xpcall(function()
  address_schema();native_preimage(false);native_preimage(true)
  for _,a in ipairs({false,true})do for _,b in ipairs({false,true})do native_orders(a,b)end end
  native_orders(false,false,true);cache_fill()
  for _,path in ipairs({'normal','card_fast'})do
   irq_return_case(path,false);irq_return_case(path,true)
   for _,bad in ipairs({'missing_handler','wrong_context','wrong_saved_epc','changed_bios_tail','missing_load','wrong_resume','other_gpr','late_k0','no_irq_k0'})do irq_return_case(path,false,bad)end
  end
  for _,begin in ipairs({0x801f6004,0x801f6180})do local core=layout(begin);dma_aggregation(core);foreign_owner_capture_before_reject(core);owner_read_layout(core);foreign_read_capture_before_reject(core)end
 end,debug.traceback)
 PCSX=realPCSX
 assert(ok,err);assert(tonumber(PCSX.getCPUCycles())==0,'Adapters did not execute guest')
 checks.passed=true;checks.guest_cycles=0;checks.real_guest_ram_or_register_writes=0
 return checks
end
