-- SPDX-License-Identifier: MIT
-- Existing integrated cache/title owners and actual fixed-OpenBIOS heap arguments.
-- This intentionally does not import the old direct-BOOT CD-LBA schedule.
return function(C)
 local bit=require('bit');local M=C.cfg.integrated;local labels=M.labels
 local g,u8,u16,u32,bytes=C.g,C.u8,C.u16,C.u32,C.bytes
 local A,H,T,END=0x8015d974,0x8015d9b4,0x8015e174,0x8015e304
 local DATA,BIAS,SLOT=0x8015d998,0x8015d400,0x8011d0fc
 local copied=false;local titleCopied=false;local flushed=false;local booted=false;local initialized=false
 local heapEntered=false;local heapReturned=false;local scoped=false;local ended=false;local cleaned=false
 local copyStores=0;local titleStores=0;local fillCount=0;local hitCount=0;local pairReads=0
 local returnHooks={};local fillExpected=nil;local fillPending=false;local rules={}
 for _,r in ipairs(M.access_policy)do local key=r.kind..':'..r.pc;rules[key]=rules[key]or{};rules[key][#rules[key]+1]=r end
 local function p(a)return bit.band(a,0x1fffff)end
 local function pc()return tonumber(C.regs.pc)end
 local function canonical(a)return p(a)+0x80000000 end
 local function allowed(kind,a,n)
  for _,r in ipairs(rules[kind..':'..pc()]or{})do
   if n==r.width and p(a)>=p(r.address)and p(a)+n<=p(r.address)+r.bytes then return true end
  end;return false
 end
 local function integrity()
  if copied then assert(bytes(H,#C.expected_cache_copy)==C.expected_cache_copy,'Existing cache code/padding/tail intact')end
  if titleCopied then assert(bytes(T,#C.expected_title_copy)==C.expected_title_copy,'Existing title code/padding intact')end
  if booted then assert(u32(SLOT)==0xffffffff,'Existing global EFFECT table unchanged')end
  if initialized then assert(u32(A)==M.metadata.magic and u32(A+60)==M.metadata.canary,'Existing cache metadata magic/canary')end
 end
 C.bp(labels.bootstrap_entry,'existing integrated bootstrap',function()
  assert(not booted and not copied,'Single integrated bootstrap');assert(bytes(0x80010000,#C.expected_boot)==C.expected_boot,'Exact loaded patched BOOT before existing bootstrap')
  C.emit('integrated_bootstrap_entry',{sp=g('sp'),ra=g('ra')})
 end)
 C.bp(labels.copy_end,'existing cache copy complete',function()
  assert(copyStores==#C.expected_cache_copy/4 and bytes(H,#C.expected_cache_copy)==C.expected_cache_copy,'Exact existing cache native copy')
  copied=true;C.emit('cache_copy_complete',{stores=copyStores,bytes=#C.expected_cache_copy})
 end)
 C.bp(labels.title_copy_end,'existing title copy complete',function()
  assert(titleStores==#C.expected_title_copy/4 and bytes(T,#C.expected_title_copy)==C.expected_title_copy,'Exact existing title native copy')
  titleCopied=true;C.emit('title_copy_complete',{stores=titleStores,bytes=#C.expected_title_copy})
 end)
 C.bp(labels.flush_return,'existing helper FlushCache return',function()
  assert(copied and titleCopied and not flushed,'Existing helper copy/flush ordering');flushed=true;integrity()
 end)
 for _,kind in ipairs({'Read','Write','Exec'})do
  local k=kind
  C.watch(p(A)-4,k,END-A+4,'existing cache/title '..kind,function(a,n,c)
   local ad=p(a);if c=='DMA channel 6 write'then ad=ad+4 end
   if ad>=p(END)or ad+n<=p(A)then return end
   -- Before the integrated bootstrap arrives, the wrapper only loads the low BOOT.
   if not C.native.has_handoff()then return end
   assert(c=='Lua Breakpoint','DMA overlaps existing permanent cache/title owner')
   if k=='Exec'then
    assert(flushed and ((ad>=p(H)and ad+n<=p(H)+C.cfg.integrated_helper.bytes)or(ad>=p(T)and ad+n<=p(T)+C.cfg.integrated_title.bytes)),'Existing helper execution bounds/flush')
   elseif k=='Write'then
    assert(allowed(k,canonical(a),n),'Existing owner store PC/EA/width policy')
    if ad>=p(H)and ad<p(T)then
     if copied then
      assert(not initialized and pc()==labels.tail_zero and ad>=0x15e134 and ad+n<=0x15e174 and n==4,'Only original init zeroes its already-zero tail')
     else copyStores=copyStores+1 end
    elseif ad>=p(T)then assert(not titleCopied,'Existing immutable title owner changed after copy');titleStores=titleStores+1
    elseif ad>=p(DATA)and ad<p(DATA)+24 then assert(fillCount==0 and not ended,'Published cache pairs rewritten')end
   elseif allowed(k,canonical(a),n)then return
   elseif ad>=p(DATA)and ad+n<=p(DATA)+24 and n==1 and scoped and
    ((pc()>=0x80058ed8 and pc()<=0x80058f1c)or(pc()>=0x800590c4 and pc()<=0x80059108))then pairReads=pairReads+1
   elseif p(pc())==0x2708 then
    assert(n==4 and p(tonumber(C.regs.CP0.r[14]))==ad and bit.band(tonumber(C.regs.CP0.r[13]),0x7c)==0,'Existing helper BIOS EPC-read owner')
   else error('Unclassified existing cache/title owner read')end
  end)
 end
 C.bp(0x8010b130,'actual InitHeap stub entry',function()
  assert(booted and not heapEntered,'Single original InitHeap invocation')
  assert(g('a0')==END and g('a1')==0x97d00 and g('a0')+g('a1')==0x801f6004,'Actual reduced InitHeap arguments')
  assert(u32(0x80124408)==0xa000,'Actual coupled heap operand')
  local head=math.floor((g('a0')+7)/8)*8;local size=math.floor((g('a1')-8+7)/8)*8
  assert(head==0x8015e308 and size==0x97cf8 and head+size==0x801f6000,'Pinned OpenBIOS allocator arithmetic')
  local ra=g('ra');heapEntered=true
  C.emit('heap_arguments',{base=g('a0'),size=g('a1'),argument_end=g('a0')+g('a1'),aligned_head=head,free_size=size,effective_end=head+size,retail_claim=false})
  assert(not returnHooks[ra],'Unique heap return');returnHooks[ra]=true
  C.bp(ra,'actual InitHeap returned',function()
   if heapReturned then return end
   assert(u32(head+4)==size,'Actual OpenBIOS free block header size after InitHeap')
   local marker=u32(head);assert(p(marker)<0x10000 and marker%4==0 and u32(marker)==0 and u32(marker+4)==0,'Actual fixed OpenBIOS free-list marker')
   heapReturned=true;C.emit('heap_returned',{head=head,size=u32(head+4),marker=marker,effective_end=head+u32(head+4)})
  end)
 end)
 C.bp(labels.init_return,'existing cache init returned',function()
  assert(heapEntered and heapReturned and not initialized,'Heap before existing cache metadata init')
  initialized=true;assert(u32(A)==M.metadata.magic and u32(A+4)==0 and u32(A+24)==0 and u32(A+60)==M.metadata.canary,'Existing cache initialized state')
  for off=8,56,4 do assert(u32(A+off)==0,'Existing metadata initial zero')end
  integrity();C.emit('integrated_cache_initialized')
 end)
 C.bp(0x800589bc,'existing source header ready',function()
  if not scoped or g('s5')~=17 or g('s2')~=189 then return end
  assert(not fillPending and fillCount==0 and g('v0')==0 and g('s7')==0x801c0000,'Unique original successful header read')
  fillExpected=bytes(g('s7')+179*8,24);fillPending=true
 end)
 C.bp(labels.fill_return,'existing cache fill returned',function()
  if not fillPending then return end
  assert(bytes(DATA,24)==fillExpected and u32(A+4)==M.metadata.active_state and u32(A+24)==7,'Native fill publishes actual original pairs')
  fillPending=false;fillCount=fillCount+1;C.emit('integrated_cache_filled',{count=fillCount})
 end)
 for _,site in ipairs({{0x80058e04,'s0'},{0x8005904c,'t0'}})do
  local address,register=site[1],site[2]
  C.bp(address,'existing local EFFECT pointer resolved',function()
   if g(register)==BIAS then
    assert(scoped and not ended and initialized and fillCount==1 and u32(A+24)==7,'Existing local cache only in correct lifetime')
    hitCount=hitCount+1;C.emit('integrated_cache_hit',{ordinal=hitCount,pointer=BIAS})
   end
  end)
 end
 local api={}
 function api.resume_verified_prompt()
  assert(C.cfg.execution_mode=='branch'and C.native.has_handoff(),'Cache restore only after verified native branch load')
  assert(not booted and not copied and not initialized,'Fresh host cache observation state')
  assert(bytes(H,#C.expected_cache_copy)==C.expected_cache_copy and bytes(T,#C.expected_title_copy)==C.expected_title_copy,'Restored existing helper immutable owners')
  assert(u32(A)==M.metadata.magic and u32(A+60)==M.metadata.canary and u32(A+4)==M.metadata.ended_state and u32(A+24)==0,'Restored ended cache metadata')
  assert(u32(0x80124408)==0xa000,'Restored heap reservation operand')
  copied=true;titleCopied=true;flushed=true;booted=true;initialized=true;heapEntered=true;heapReturned=true;ended=true;cleaned=true
  -- Counters belong to this restored branch, not to a falsely reexecuted boot.
  integrity();C.emit('existing_cache_restored',{coldboot_reexecuted_here=false,effective_heap_end_from_verified_lineage=0x801f6000})
 end
 function api.boot()
  assert(copied and titleCopied and flushed and not booted,'Existing bootstrap precedes original entry')
  assert(u32(0x80054280)==0x2463d970 and u32(0x800542c8)==0x2484e300,'Original BSS end and integrated heap base unchanged')
  booted=true;integrity();C.emit('integrated_original_entry')
 end
 function api.vm(address)
  if address==0x80010be9 then assert(initialized and heapReturned and not scoped and not ended,'First cache window');scoped=true
  elseif address==0x80010c77 then assert(scoped and fillCount==1 and not fillPending,'Completed existing cache load window');scoped=false;ended=true end
 end
 function api.tick()integrity()end
 function api.cleanup()
  assert(booted and initialized and heapReturned and ended and fillCount==1 and hitCount==3 and pairReads==24 and not fillPending,'Complete finite existing cache/title integration')
  assert(u32(A+4)==M.metadata.ended_state and u32(A+24)==0,'Cache ended state remains invalid')
  integrity();cleaned=true;C.emit('integrated_cache_heap_summary',{heap_base=END,effective_heap_end=0x801f6000,cache_hits=hitCount,cache_pair_reads=pairReads,source_fills=fillCount,old_direct_boot_cd_schedule_imported=false})
 end
 return api
end
