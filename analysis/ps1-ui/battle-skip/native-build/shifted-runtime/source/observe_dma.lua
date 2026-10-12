-- SPDX-License-Identifier: MIT
-- Conservative owner exclusion from CHCR start, plus separate actual notifications.
-- Requested ranges are upper bounds, not a claim that all bytes transferred.
return function(C)
 local bit=require('bit');local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile();local handles={}
 local owner=assert(C.core_manifest.owner);local B,E=bit.band(owner.begin,0x1fffff),bit.band(owner.end_exclusive,0x1fffff)
 assert(owner.bytes==4096 and E-B==owner.bytes and B%4==0,'Manifest DMA owner bounds')
 local groups={};local total=0;local groupCount=0
 local function u(a)return tonumber(mem:readU32At(a))end
 local function p(a)return bit.band(a,0x1fffff)end
 local function ov(a,n)return a<E and B<a+n end
 local function check(a,n,kind,ch,command)
  if not(n>0 and n<=0x200000 and a>=0 and a+n<=0x200000)then
   C.emit('dma_rejected_span',{address=a,requested_byte_upper_bound=n,channel=ch,kind=kind,command=command});error('DMA range wrap/zero/overflow')
  end
  local overlaps=ov(a,n)
  if overlaps then
   if not(ch==3 and kind=='Write'and C.allow_aux_dma(a,n))then
    C.emit('dma_rejected_owner_overlap',{channel=ch,kind=kind,address=a,requested_byte_upper_bound=n,command=command});error('DMA aliases permanent owner')
   end
   C.emit('dma_start_span',{channel=ch,kind=kind,address=a,requested_byte_upper_bound=n,owner_overlap=true,command=command,actual_transfer_count_verified=false})
   return
  end
  -- All decoding/range/owner predicates above still execute for every node.
  -- Only repetitive successful non-owner detail output is bounded.
  local key=ch..':'..kind..':'..string.format('%08x',command);local g=groups[key]
  if not g then groupCount=groupCount+1;assert(groupCount<=64,'Finite DMA classification count');g={channel=ch,direction=kind,command=command,count=0,requested_bytes_sum=0,min_address=a,max_end=a+n,rolling32=0};groups[key]=g end
  g.count=g.count+1;total=total+1;g.requested_bytes_sum=g.requested_bytes_sum+n;g.min_address=math.min(g.min_address,a);g.max_end=math.max(g.max_end,a+n)
  assert(g.requested_bytes_sum<9007199254740992,'Exact aggregate byte-bound sum')
  g.rolling32=bit.bxor(bit.rol(g.rolling32,5),a,n,command,tonumber(regs.pc))%4294967296
  if g.count<=2 then C.emit('dma_nonowner_sample',{class=key,ordinal=g.count,channel=ch,kind=kind,address=a,requested_byte_upper_bound=n,owner_overlap=false,command=command,actual_transfer_count_verified=false})end
 end
 local function chain(a,ch,command)
  local seen={};local nodes=0
  while true do
   assert(a%4==0 and not seen[a],'GPU linked-list cycle/alignment');seen[a]=true;nodes=nodes+1;assert(nodes<=16384,'Finite GPU linked-list node cap')
   local tag=u(0x80000000+a);check(a,4*(1+bit.rshift(tag,24)),'Read',ch,command)
   local nextp=bit.band(tag,0xffffff);if bit.band(nextp,0x800000)~=0 then break end;a=p(bit.band(nextp,0x7ffffc))
  end
 end
 for channel=0,6 do
  local ch=channel;local address=0x1f801088+16*ch
  handles[#handles+1]=PCSX.addBreakpoint(address,'Write',4,'native owner DMA start',function(a,n,c)
   C.safe(function()
    local word=u(tonumber(regs.pc));assert(c=='Lua Breakpoint'and n==4 and bit.rshift(word,26)==43,'CHCR access must be CPU SW')
    local rs=bit.band(bit.rshift(word,21),31);local rt=bit.band(bit.rshift(word,16),31);local imm=bit.band(word,65535);if imm>=32768 then imm=imm-65536 end
    assert(bit.band(tonumber(regs.GPR.r[rs])+imm,0x1fffffff)==address,'CHCR effective address')
    local command=tonumber(regs.GPR.r[rt]);if bit.band(command,0x01000000)==0 then return end
    if bit.band(u(0x1f8010f0),bit.lshift(8,ch*4))==0 then
     C.emit('dma_disabled_start',{channel=ch,command=command});return
    end
    local madr=p(bit.band(u(address-8),0x7ffffc));local bcr=u(address-4)
    if ch==2 and command==0x01000401 then chain(madr,ch,command)
    elseif ch==2 or ch==4 then
     assert(command==0x01000200 or command==0x01000201,'Unknown GPU/SPU transfer mode')
     check(madr,4*bit.rshift(bcr,16)*bit.band(bcr,65535),bit.band(command,1)==1 and'Read'or'Write',ch,command)
    elseif ch==3 then assert(command==0x11000000,'Unknown CD transfer mode');check(madr,4*bit.band(bcr,65535),'Write',ch,command)
    elseif ch==6 then
     assert(command==0x11000002 and bcr>0 and bcr<=0x80000,'OTC mode/count')
     check(madr-4*bcr+4,4*bcr,'Write',ch,command)
    elseif ch==0 then
     assert(command==0x01000201,'Unknown MDEC input mode')
     check(madr,4*bit.rshift(bcr,16)*bit.band(bcr,65535),'Read',ch,command)
    else
     -- DMA1 decoding semantics and DMA5 are deliberately not generalized.
     error('DMA channel '..ch..' is not admitted by this finite observer')
    end
   end);return true
  end)
 end
 -- A channel may be armed while disabled, then enabled by DPCR. It needs a new
 -- decoder; silently accepting that route would miss a transfer start.
 handles[#handles+1]=PCSX.addBreakpoint(0x1f8010f0,'Write',4,'DPCR enable guard',function(a,n,c)
  C.safe(function()
   local w=u(tonumber(regs.pc));assert(c=='Lua Breakpoint'and n==4 and bit.rshift(w,26)==43,'DPCR CPU SW')
   local value=tonumber(regs.GPR.r[bit.band(bit.rshift(w,16),31)]);local old=u(0x1f8010f0)
   for ch=0,6 do local mask=bit.lshift(8,ch*4)
    if bit.band(old,mask)==0 and bit.band(value,mask)~=0 then
     assert(bit.band(u(0x1f801088+16*ch),0x01000000)==0,'Enabling an already-armed DMA channel is unclassified')
    end
   end
  end);return true
 end)
 local function summary()return {observations=total,classes=groups,rolling_algorithm='rotate-left-5 xor address xor requested_bytes xor command xor PC; noncryptographic',actual_transfer_count_verified=false,all_predicates_executed=true}end
 return {handles=handles,coverage='requested-span guard plus owner actual notifications; DMA1/5 unknown modes stop',summary=summary,
  flush_aggregates=function(reason)local s=summary();s.reason=reason;C.emit('dma_nonowner_summary',s)end}
end
