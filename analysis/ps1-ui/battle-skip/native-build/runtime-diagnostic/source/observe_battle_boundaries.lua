-- SPDX-License-Identifier: MIT
-- Battle metadata and semantic-boundary captures only; no host guest-state edits.
return function(C)
 local regs=PCSX.getRegisters();local mem=PCSX.getMemoryAsFile();local handles={};local enabled=false;local fetch=0;local counts={}
 local function u(a,n)if n==1 then return tonumber(mem:readU8At(a))elseif n==2 then return tonumber(mem:readU16At(a))else return tonumber(mem:readU32At(a))end end
 local function state()
  local t={parameter=u(0x8013bf78),opcode=u(0x8013bf7c),depth=u(0x8013bf98),raw_pointer=u(0x8013bd34),
   side=u(0x80151450),queue_hp=u(0x80157428,2),queue_attacker_en=u(0x8015742a,2),queue_defender_en=u(0x8015742c,2),
   event_continuation=u(0x80156488),sound_queue=u(0x801565f9,1),cd_pending=u(0x80150d54),cd_state=u(0x80150d50),
   raw_hp0=u(0x8019ad4c,2),raw_hp1=u(0x8019aed2,2),results={},descriptors={}}
  for _,p in ipairs({0x8013c108,0x8013c110})do t.results[tostring(p)]={flags=u(p,2),damage=u(p+2,2),display_remainder=u(p+4,2),tail=u(p+6,2)}end
  for _,p in ipairs({0x8015a428,0x8015d948})do t.descriptors[tostring(p)]={hp=u(p+14,2),max_hp=u(p+16,2),en=u(p+18,2),attacker_cost=u(p+24,2),defender_cost=u(p+27,1)}end
  return t
 end
 local function bp(a,name,fn)handles[#handles+1]=PCSX.addBreakpoint(a,'Exec',4,name,function()C.safe(function()if enabled then fn()end end);return true end)end
 local selected={[0x80011e4f]='before-calculate',[0x80011e5c]='before-animation',[0x80011e61]='animation-return',
  [0x8001385e]='map-rebuild-entry',[0x80011e64]='map-rebuild-return',[0x80011eee]='before-commit',
  [0x80011ef0]='after-commit',[0x80018460]='cleanup-entry',[0x80018462]='cleanup-return'}
 bp(0x80069d30,'preserved original VM fetch boundary',function()
  fetch=fetch+1;assert(fetch<=50000,'Finite VM fetch cap')
  local p=tonumber(regs.GPR.n.v0);assert(p>=0x80000000 and p+2<=0x80200000,'VM fetch RAM range')
  C.emit('vm_fetch',{fetch_pc=p,opcode=u(p,1),subcode=u(p+1,1),ordinal=fetch,state=state()})
  if selected[p]then counts[selected[p]]=(counts[selected[p]]or 0)+1;C.capture(selected[p]..'-'..counts[selected[p]],state())end
  if p==0x800173b1 then
   assert(counts.commit==1,'Exactly one original commit before outer return')
   C.capture('outer-return',state());C.on_outer_return(state(),counts);enabled=false
  end
 end)
 for _,r in ipairs({{0x8009426c,'calculate'},{0x8009510c,'producer'},{0x800957a8,'commit'},
  {0x80095758,'calculation_result_store'},{0x80095a64,'raw_hp_store'},{0x800d0ce0,'display_hp_store'},
  {0x80064578,'hp_enqueue'},{0x80064694,'attacker_en'},{0x8006450c,'defender_en'},{0x800d7b60,'side_end'}})do
  local address,name=r[1],r[2];bp(address,name,function()
   counts[name]=(counts[name]or 0)+1;C.emit('original_battle_point',{name=name,ordinal=counts[name],state=state()})
  end)
 end
 return {handles=handles,begin=function()assert(not enabled,'Single battle observation window');enabled=true;C.capture('battle-window-start',state())end,state=state}
end
