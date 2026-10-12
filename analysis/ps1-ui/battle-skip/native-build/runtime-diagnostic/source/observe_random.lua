-- SPDX-License-Identifier: MIT
-- Full mutation journal for the selected combat window under pinned OpenBIOS.
-- Source inspection is not runtime validation of these callbacks.
return function(C)
 local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile()
 local handles={};local returns={};local token=nil;local enabled=false;local seq=0
 local totals={rand_entry=0,rand_write=0,rand_return=0,srand_entry=0,srand_write=0,srand_return=0,seed_write=0}
 local function u(a)return tonumber(mem:readU32At(a))end
 local function g(n)return tonumber(regs.GPR.n[n])end
 local function pc()return tonumber(regs.pc)end
 local function emit(k,t)seq=seq+1;t=t or {};t.journal_sequence=seq;t.pc=pc();t.sp=g('sp');t.cycles=tonumber(PCSX.getCPUCycles());C.emit(k,t)end
 local function bp(a,name,fn)
  handles[#handles+1]=PCSX.addBreakpoint(a,'Exec',4,name,function()C.safe(function()if enabled then fn()end end);return true end)
 end
 local function nextseed(seed)
  local low=seed%65536;local high=math.floor(seed/65536)
  return (low*20077+((high*20077+low*16838)%65536)*65536+12345)%4294967296
 end
 local function entry(kind)
  assert(not token,'Nested or unfinished rand/srand requires explicit observer handling')
  totals[kind..'_entry']=totals[kind..'_entry']+1
  token={kind=kind,ordinal=totals[kind..'_entry'],ra=g('ra'),sp=g('sp'),seed_before=u(0x8464),argument=g('a0'),writes=0,committed=false}
  local ra=token.ra;emit('rng_entry',token)
  if not returns[ra]then
   returns[ra]=true;bp(ra,'actual BIOS random call returned',function()
    if not token or token.ra~=ra then return end
    assert(g('sp')==token.sp,'Random return SP/token owner')
    assert(token.writes==1,'Exactly one BIOS state store per random call')
    local expected=token.kind=='rand'and nextseed(token.seed_before)or token.argument
    assert(u(0x8464)==expected,'Committed random state at post-delay saved RA')
    if token.kind=='rand'then
     assert(token.committed and g('v0')==math.floor(expected/65536)%32768,'rand committed state and masked return')
    end
    totals[token.kind..'_return']=totals[token.kind..'_return']+1
    emit('rng_return',{call=token,seed_after=u(0x8464),value=token.kind=='rand'and g('v0')or nil})
    token=nil
   end)
  end
 end
 bp(0xbfc062fc,'OpenBIOS rand entry',function()entry('rand')end)
 bp(0xbfc06328,'OpenBIOS srand entry',function()entry('srand')end)
 handles[#handles+1]=PCSX.addBreakpoint(0x8464,'Write',4,'all BIOS random state writes',function(a,n,c)
  C.safe(function()
   if not enabled then return end
   assert(c=='Lua Breakpoint'and n==4 and bit.band(a,0x1fffffff)==0x8464,'Foreign/partial/DMA seed writer')
   assert(token and token.writes==0,'Seed store has one active random call')
   local expectedPC=token.kind=='rand'and 0xbfc06318 or 0xbfc06330
   assert(pc()==expectedPC and u(0x8464)==token.seed_before,'Exact BIOS seed store owner/prior state')
   local proposed=token.kind=='rand'and g('v0')or g('a0')
   assert(proposed==(token.kind=='rand'and nextseed(token.seed_before)or token.argument),'Random store value')
   token.writes=1;totals.seed_write=totals.seed_write+1;totals[token.kind..'_write']=totals[token.kind..'_write']+1
   emit('rng_store_pre',{call=token,address=a,width=n,proposed=proposed,committed=false})
  end);return true
 end)
 bp(0xbfc0631c,'rand seed store committed',function()
  assert(token and token.kind=='rand'and token.writes==1,'Matched rand post-store')
  assert(u(0x8464)==nextseed(token.seed_before),'Actual rand store committed');token.committed=true
  emit('rng_store_committed',{ordinal=token.ordinal,state=u(0x8464)})
 end)
 bp(0x80068fec,'original counter-based reseed call',function()
  emit('reseed_source',{flags=u(0x80155800),seed_source=u(0x8013c020),sdk_counter=u(0x80125550)})
 end)
 bp(0x80068fdc,'original reseed skip branch',function()
  emit('reseed_branch',{flags=u(0x80155800),skip=bit.band(u(0x80155800),0x20)~=0})
 end)
 for _,address in ipairs({0x8013c020,0x80125550})do
  local address=address
  handles[#handles+1]=PCSX.addBreakpoint(address,'Write',4,'counter source ownership',function(a,n,c)
   C.safe(function()if enabled then emit('counter_write_pre',{address=a,width=n,cause=c,old_value=u(address),timing=c=='Lua Breakpoint'and'pre CPU store'or'cause-specific notification'})end end);return true
  end)
 end
 return {handles=handles,begin=function()
  assert(not enabled and C.bios_identity_verified,'Pinned BIOS instruction and dispatcher gates required')
  assert(u(0x2bc)==0xbfc062fc and u(0x2c0)==0xbfc06328,'Actual A0 rand/srand dispatch slots')
  enabled=true;emit('rng_window_start',{seed=u(0x8464),seed_source=u(0x8013c020),sdk_counter=u(0x80125550)})
 end,finish=function()
  assert(enabled and not token,'No pending random call/store at finite stop')
  for _,kind in ipairs({'rand','srand'})do assert(totals[kind..'_entry']==totals[kind..'_write']and totals[kind..'_entry']==totals[kind..'_return'],'Complete random mutation counts')end
  emit('rng_window_end',{totals=totals,terminal_seed=u(0x8464),future_seed_identity_required=false});enabled=false
 end}
end
