-- SPDX-License-Identifier: MIT
-- Host-script-only, bounded reversible partial-index experiment.
-- The original wrappers execute every job/payload/decode instruction themselves.
return function(C)
 local bit=require('bit');local mem=C.mem;local regs=C.regs
 local g,u8,u16,u32,bytes=C.g,C.u8,C.u16,C.u32,C.bytes
 local ARENA,N,SLOT=0x8015d974,64,0x8011d0fc
 local DATA=ARENA+36;local BIAS=DATA-179*8
 local ORIGIN,LENGTH=0x80150dd6,0x80150e58
 local MAGIC,CANARY=0x43495831,0x5ac3a53c
 local candidate=C.cfg.cache_candidate
 local ready=false;local heapEntered=false;local heapReturned=false;local scoped=false;local ended=false
 local epoch=0;local originalArena=nil;local expectedArena=nil;local sourcePairs=nil;local sourceOrigin=nil
 local lease=nil;local active={};local wrappers={};local decodes={};local dynamic={};local handles={}
 local writes=0;local filled=0;local hits=0;local attempts=0;local guestReads=0;local guestWrites=0
 local fallback={};local dmaCounts={};local dmaNodes=0;local dmaMaximumNodes=0
 local callbackEvents=0;local cleaned=false;local patch=false
 local mdecEpoch=0;local epochUploads=0;local epochCompleted=0
 local mdecCommand=0;local mdecReset=false;local mdecUploads=0;local mdecCompleted=0;local mdecPending=false;local mdecArmed=false
 local checkMdecComplete=nil
 local registerNames={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
 local function unsigned(x)if x<0 then return x+4294967296 end;return x end
 local function phys(a)return bit.band(a,0x1fffff)end
 local function overlap(a,n,b,m)return n>0 and m>0 and a<b+m and b<a+n end
 local function hazardous(a,n)
  local p=phys(a);assert(n>0 and n<=0x200000 and p+n<=0x200000,'DMA wrapped or invalid range')
  return overlap(p,n,phys(ARENA),N)or overlap(p,n,phys(SLOT),4)
 end
 local function emit(k,x)C.emit('cache_'..k,x)end
 local function watch(a,kind,n,fn)
  handles[#handles+1]=PCSX.addBreakpoint(a,kind,n,'bounded cache '..kind,function(addr,width,cause)
   C.safe(function()if not cleaned then fn(tonumber(addr),tonumber(width),tostring(cause))end end);return true
  end)
 end
 local function bp(a,fn)watch(a,'Exec',4,function()fn()end)end
 local function write(a,v,label)
  assert((a>=ARENA and a+4<=ARENA+N and a%4==0)or a==SLOT or a==0x800542c8,'Host write whitelist')
  mem:writeU32At(v,a);writes=writes+1;assert(u32(a)==v,'Host write readback '..label)
 end
 local function remember()expectedArena=bytes(ARENA,N)end
 local function integrity()
  if not ready then return end
  assert(bytes(ARENA,N)==expectedArena,'Reserved arena changed outside host ledger')
  assert(u32(ARENA)==MAGIC and u32(ARENA+60)==CANARY,'Arena canary')
 end
 local function restore(reason)
  if not lease then return end
  local old=lease
  assert(u32(SLOT)==BIAS,'Foreign mutation during pointer lease')
  write(SLOT,old.saved,'pointer restore');lease=nil
  emit('pointer_restored',{wrapper=old.kind,index=old.index,reason=reason,original=old.saved})
 end
 local function invalidate(reason)
  if not ready then return end
  restore(reason);write(ARENA+24,0,'invalidate');remember();sourcePairs=nil
  emit('invalidated',{reason=reason,epoch=epoch})
 end
 local function fall(reason)fallback[reason]=(fallback[reason]or 0)+1;return false end
 local function top()return active[#active]end
 local function guard(w)
  integrity()
  if not candidate then return fall('control')end
  if not(heapReturned and scoped and not ended)then return fall('outside-window')end
  if u32(ARENA+24)~=7 or not sourcePairs then return fall('invalid')end
  if u32(ARENA+4)~=epoch then return fall('generation')end
  if #active~=1 or lease then return fall('reentry')end
  if w.mode~=17 or w.index<179 or w.index>181 then return fall('file-index-format')end
  if u32(SLOT)~=0xffffffff then return fall('existing-full-index')end
  if bytes(ORIGIN,4)~=sourceOrigin or u32(LENGTH)~=3008393 then invalidate('directory changed');return fall('archive-identity')end
  assert(bytes(DATA,24)==sourcePairs,'Pair bytes mismatch')
  local a=BIAS+w.index*8;assert(a>=DATA and a+8<=DATA+24,'Biased pointer bound')
  return true
 end
 local function enter(kind)
  if not ready then return end
  if lease then restore('nested wrapper');error('Nested wrapper during lease')end
  local w={kind=kind,mode=g('a0'),index=g('a2'),sp=g('sp'),return_pc=g('ra'),used=false,offset=nil,size=nil}
  active[#active+1]=w;assert(#active<12,'Wrapper recursion bound')
  if scoped then emit('wrapper_enter',{wrapper=kind,mode=w.mode,index=w.index,table=u32(SLOT),return_pc=w.return_pc})end
 end
 local function leave(kind,frameSize)
  if not ready then return end
  local w=top();assert(w and w.kind==kind and g('sp')==w.sp,'Wrapper return identity')
  restore('wrapper return');assert(u32(SLOT)~=BIAS,'Pointer leaked across wrapper return')
  if scoped then emit('wrapper_return',{wrapper=kind,mode=w.mode,index=w.index,result=g('v0'),used_cache=w.used,offset=w.offset,size=w.size})end
  if w.used and g('v0')~=0xffffffff then hits=hits+1 end
  active[#active]=nil
 end
 local function tableLoad(kind)
  if not ready then return end
  local w=top();assert(w and w.kind==kind,'Missing wrapper activation')
  if kind=='async'then assert(g('s1')==w.mode and g('s4')==w.index,'Async arguments changed')
  else assert(g('a0')==w.mode and g('a2')==w.index,'Sync arguments changed')end
  if bit.band(w.mode,255)~=17 then return end
  assert(g('v1')==SLOT,'File17 table slot')
  if not guard(w)then return end
  assert(not lease,'Active lease');attempts=attempts+1;assert(attempts<=8,'Bounded cache attempts')
  local saved=u32(SLOT);assert(saved==u32(ARENA+28),'Saved slot identity')
  lease={kind=kind,index=w.index,saved=saved,load_pc=tonumber(regs.pc),w=w}
  write(SLOT,BIAS,'pointer publish');w.used=true
  emit('pointer_published',{wrapper=kind,index=w.index,pointer=BIAS})
 end
 local function fill()
  if not ready or not scoped then return end
  if g('s5')~=17 or g('s2')~=189 then return end
  assert(filled==0,'Duplicate first header fill')
  if g('v0')~=0 then invalidate('header wait failure');return end
  checkMdecComplete();assert(mdecEpoch>0 and epochUploads==2 and epochCompleted==2 and mdecCompleted==mdecUploads and not mdecPending and not mdecArmed,'MDEC tables completed before fill')
  assert(heapReturned and g('s3')==0xffffffff and g('s6')==3 and g('s4')==3 and g('s7')==0x801c0000,'Header completion identity')
  assert(u32(SLOT)==0xffffffff and u32(LENGTH)==3008393,'Header directory identity')
  sourceOrigin=bytes(ORIGIN,4)
  local function bcd(v)assert(bit.band(v,15)<10 and bit.rshift(v,4)<10,'MSF BCD');return bit.rshift(v,4)*10+bit.band(v,15)end
  assert((bcd(u8(ORIGIN))*60+bcd(u8(ORIGIN+1)))*75+bcd(u8(ORIGIN+2))-150==212756,'EFFECT LBA')
  sourcePairs=bytes(g('s7')+179*8,24)
  local checksum=0;local expected={{2263351,24587},{2287938,15178},{2303116,3909}}
  for i=0,2 do
   local p=g('s7')+(179+i)*8;local first,second=u32(p),u32(p+4)
   local off,size=(179+i)*8+first,second-first+4
   assert(second>=first and size>0 and off+size<=3008393 and size<=0x7fffffff,'Source pair archive bounds')
   assert(off==expected[i+1][1]and size==expected[i+1][2],'Independently resolved payload identity')
   write(DATA+i*8,first,'pair first');write(DATA+i*8+4,second,'pair second')
   checksum=unsigned(bit.bxor(checksum,first,second))
  end
  write(ARENA+8,212756,'archive LBA');write(ARENA+12,3008393,'archive bytes')
  write(ARENA+16,17,'file format');write(ARENA+20,179+3*65536,'first count')
  write(ARENA+28,u32(SLOT),'saved table');write(ARENA+32,checksum,'pair check')
  assert(bytes(DATA,24)==sourcePairs,'Pair copy readback')
  write(ARENA+24,7,'valid last');filled=filled+1;remember()
  emit('filled',{index=189,source=g('s7'),bytes=24,epoch=epoch})
 end
 local function arenaAccess(a,n,cause,kind)
  if not ready then return end
  local p=phys(a);if cause=='DMA channel 6 write'then p=p+4 end
  if not overlap(p,n,phys(ARENA),N)then return end
  if kind=='Write'then guestWrites=guestWrites+1;error('Unexpected guest arena writer '..cause)end
  if kind=='Exec'then error('Unexpected execution of arena')end
  guestReads=guestReads+1
  local w=top();local pc=tonumber(regs.pc)
  local allowed=(w and w.used and cause=='Lua Breakpoint'and n==1 and p>=phys(DATA)+(w.index-179)*8 and p<phys(DATA)+(w.index-178)*8 and
   ((w.kind=='async'and pc>=0x80058ed8 and pc<=0x80058f1c)or(w.kind=='sync'and pc>=0x800590c4 and pc<=0x80059108)))
  assert(allowed,'Unexpected reserved arena read '..cause)
 end
 watch(phys(ARENA),'Read',N,function(a,n,c)arenaAccess(a,n,c,'Read')end)
 watch(phys(ARENA)-4,'Write',N+4,function(a,n,c)arenaAccess(a,n,c,'Write')end)
 watch(phys(ARENA),'Exec',N,function(a,n,c)arenaAccess(a,n,c,'Exec')end)
 watch(phys(SLOT),'Read',4,function(a,n,c)
  if not lease then return end
  if c~='Lua Breakpoint'or tonumber(regs.pc)~=lease.load_pc or phys(a)~=phys(SLOT)or n~=4 then restore('foreign reader');error('Foreign table reader during lease')end
 end)
 watch(phys(SLOT)-4,'Write',8,function(a,n,c)
  local p=phys(a);if c=='DMA channel 6 write'then p=p+4 end
  if overlap(p,n,phys(SLOT),4)and lease then restore('foreign writer');error('Foreign table writer during lease')end
 end)
 watch(phys(SLOT),'Exec',4,function()if ready then error('Unexpected table execution')end end)
 for _,a in ipairs({ORIGIN,LENGTH})do watch(phys(a),'Write',4,function()if ready and sourcePairs then invalidate('directory write')end end)end
 bp(0x80000080,function()if lease then restore('exception entry')end end)
 bp(0x80058d8c,function()enter('async')end);bp(0x80058fe8,function()enter('sync')end)
 bp(0x80058fe0,function()leave('async',56)end);bp(0x8005915c,function()leave('sync',40)end)
 bp(0x80058dfc,function()tableLoad('async')end);bp(0x80059044,function()tableLoad('sync')end)
 bp(0x80058e00,function()if lease then assert(lease.kind=='async','Lease kind');restore('post load')end end)
 bp(0x80059048,function()if lease then assert(lease.kind=='sync','Lease kind');restore('post load')end end)
 bp(0x80058f90,function()local w=top();if w and w.kind=='async'and scoped then w.offset=g('s3');w.size=g('s0');emit('async_job_values',{index=w.index,mode=w.mode,job=g('v0'),offset=w.offset,size=w.size,used_cache=w.used})end end)
 bp(0x800589bc,fill)
 bp(0x8010b130,function()
  if not ready then return end
  if heapEntered then invalidate('heap reinitialization');error('Heap reinitialization outside bounded run')end
  assert(g('a0')==ARENA+N and g('a1')==0x9a650 and g('a0')+g('a1')==0x801f8004,'Reserved heap actual arguments')
  heapEntered=true;emit('heap_arguments',{base=g('a0'),size=g('a1')})
 end)
 bp(0x80054308,function()
  if not ready then return end
  assert(heapEntered and not heapReturned and patch,'Heap return contract')
  write(0x800542c8,0x2484d970,'startup restore');patch=false;heapReturned=true;integrity();emit('heap_returned',{startup_word_restored=true})
 end)
 -- Executed only after the parent observer verifies the entire naturally loaded image.
 local function boot()
  if ready then invalidate('EXE reload');error('EXE reentry')end
  assert(PCSX.settings.emulator.Debug.Debug and not PCSX.settings.emulator.Dynarec and not PCSX.settings.emulator['8Megs'],'Interpreter/debug/2MB contract')
  assert(not PCSX.settings.emulator.FastBoot and not PCSX.settings.emulator.Debug.PCdrv,'Natural boot and PCdrv disabled')
  assert(u32(0x800542c8)==0x2484d970 and u32(0x80054280)==0x2463d970,'Startup source gates')
  epoch=epoch+1;originalArena=bytes(ARENA,N)
  for o=0,N-4,4 do write(ARENA+o,0,'arena initialize')end
  write(ARENA,MAGIC,'magic');write(ARENA+4,epoch,'epoch');write(ARENA+60,CANARY,'canary');remember()
  write(0x800542c8,0x2484d9b0,'coupled heap reserve');patch=true;ready=true
  emit('reservation_initialized',{base=ARENA,bytes=N,valid=0,epoch=epoch,mode=candidate and 'candidate'or 'control'})
 end
 local function vm(p)
  if p==0x80010be9 then assert(ready and heapReturned and not scoped and not ended,'Load window entry');integrity();scoped=true;emit('window_start')end
  if p==0x80010c77 then assert(scoped and not ended,'Load window end');integrity();restore('window end');emit('window_end',{successful_cache_jobs=hits,attempts=attempts,filled=filled,arena_guest_reads=guestReads,arena_guest_writes=guestWrites});invalidate('window end');scoped=false;ended=true end
 end
 local function tick()if ready then integrity();checkMdecComplete();assert(not lease,'Pointer lease survived a VSync')end end
 local function cleanup()
  if cleaned then return end
  local failures={};local intact=not ready or bytes(ARENA,N)==expectedArena
  local function attempt(name,fn)local ok,err=pcall(fn);if not ok then failures[name]=tostring(err)end end
  attempt('pointer',function()restore('cleanup');assert(u32(SLOT)~=BIAS,'Pointer remains published')end)
  attempt('startup',function()
   if patch then assert(u32(0x800542c8)==0x2484d9b0,'Foreign startup mutation');write(0x800542c8,0x2484d970,'abort startup restore');patch=false end
   if ready then assert(u32(0x800542c8)==0x2484d970,'Startup word not original')end
  end)
  if ready then
   attempt('invalidate',function()write(ARENA+24,0,'cleanup invalidate')end)
   attempt('arena',function()
    for o=0,N-4,4 do local a,b,c,d=originalArena:byte(o+1,o+4);write(ARENA+o,a+b*256+c*65536+d*16777216,'arena restore')end
    assert(bytes(ARENA,N)==originalArena,'Exact initial arena restoration')
   end)
  end
  cleaned=true
  local pointerRestored=not lease and u32(SLOT)~=BIAS
  local startupRestored=not patch and(not ready or u32(0x800542c8)==0x2484d970)
  local arenaRestored=not ready or bytes(ARENA,N)==originalArena
  emit('summary',{candidate=candidate,host_word_writes=writes,filled=filled,successful_cache_jobs=hits,attempts=attempts,arena_guest_reads=guestReads,arena_guest_writes=guestWrites,fallback=fallback,dma_counts=dmaCounts,dma_chain_nodes=dmaNodes,dma_maximum_chain_nodes=dmaMaximumNodes,mdec_epochs=mdecEpoch,mdec_epoch_uploads=epochUploads,mdec_epoch_completions=epochCompleted,mdec_table_uploads=mdecUploads,mdec_table_completions=mdecCompleted,mdec_pending_at_cleanup=mdecPending,mdec_armed_at_cleanup=mdecArmed,startup_restored=startupRestored,pointer_restored=pointerRestored,arena_restored=arenaRestored,arena_intact_before_cleanup=intact,restoration_failures=failures,window_ended=ended})
  assert(next(failures)==nil and intact and pointerRestored and startupRestored and arenaRestored,'Cache cleanup verification failed')
 end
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
   assert(filled==0 and u32(ARENA+24)==0 and not scoped and not ended,'MDEC reset only before cache lifetime')
   assert(not mdecArmed and not mdecPending and bit.band(u32(0x1f801088),0x01000000)==0 and bit.band(u32(0x1f801098),0x01000000)==0,'MDEC reset requires fully idle DMA')
   assert(mdecEpoch==0 or(epochUploads==2 and epochCompleted==2 and mdecUploads==mdecCompleted),'Prior MDEC transaction must be complete')
   assert(u32(g('sp')+0x10)==0x80109954 and u32(g('sp')+0x2c)==0x800694c8,'MDEC reset only from original display initializer')
   mdecEpoch=mdecEpoch+1;epochUploads=0;epochCompleted=0;mdecReset=true;mdecCommand=0
   emit('mdec_epoch_started',{epoch=mdecEpoch})
  else assert(pc==0x80109c58 and value==0x60000000 and mdecReset and epochUploads==0,'Unknown MDEC control write')end
 end)
 bp(0x80109d5c,function()if mdecArmed then mdecArmed=false;mdecPending=true;checkMdecComplete()end end)
 for channel=0,6 do
  local ch=channel;local address=0x1f801088+ch*16
  watch(address,'Write',4,function(a,n,c)
   local command=instructionAccess(a,n,c,43)
   if bit.band(command,0x01000000)==0 then return end
   local dpcr=u32(0x1f8010f0)
   if bit.band(dpcr,bit.lshift(8,ch*4))==0 then return end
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
 bp(0x80058e04,function()local w=top();if w and w.used then if g('s0')==0xffffffff then w.used=false;emit('interrupt_fallback',{wrapper='async'})else assert(g('s0')==BIAS,'Cached async table load')end end end)
 bp(0x8005904c,function()local w=top();if w and w.used then if g('t0')==0xffffffff then w.used=false;emit('interrupt_fallback',{wrapper='sync'})else assert(g('t0')==BIAS,'Cached sync table load')end end end)
 -- Read-only load metrics use actual guest calls and return PCs.
 local decodeNumber=0
 bp(0x80100c10,function()
  if not scoped then return end
  local function bcd(v)return bit.rshift(v,4)*10+bit.band(v,15)end
  local a=0x80150d74;local lba=(bcd(u8(a))*60+bcd(u8(a+1)))*75+bcd(u8(a+2))-150
  emit('cd_read',{return_pc=g('ra'),sectors=g('a0'),destination=g('a1'),mode=g('a2'),lba=lba,sector_offset=u32(0x80150d7c)})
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
