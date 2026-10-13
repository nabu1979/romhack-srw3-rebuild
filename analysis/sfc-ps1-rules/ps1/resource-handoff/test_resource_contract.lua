-- SPDX-License-Identifier: MIT
-- No emulator/game required. Works in stock Lua 5.1+ or Redux LuaJIT.
local base = assert(os.getenv('PS1_RESOURCE_DRAFT'), 'PS1_RESOURCE_DRAFT required')
local C = dofile(base .. '/resource_contract.lua')
local checks=0
local function eq(a,b,label) checks=checks+1;assert(a==b,(label or 'check')..': expected '..tostring(b)..', got '..tostring(a)) end
local function no(value,error,expected) eq(value,nil,'rejected');eq(error,expected,'rejection reason') end
local data,calls={},{}
-- Synthetic test fixture writes only a Lua table, never game or emulator memory.
local function fixture(a,width,v) for i=0,width-1 do data[a+i]=math.floor(v/2^(8*i))%256 end end
local read=C.new_reader(function(a,width)
  calls[#calls+1]={address=a,width=width}
  local v=0;for i=0,width-1 do if data[a+i]==nil then error('unmapped synthetic byte') end;v=v+data[a+i]*2^(8*i) end;return v
end)
eq(C.valid(0x80000000,1),true,'RAM first byte')
eq(C.valid(0x801FFFFF,1),true,'RAM final byte')
eq(C.valid(0x801FFFFE,2),true,'RAM final halfword')
eq(C.valid(0x801FFFFF,2),false,'boundary crossing')
eq(C.valid(0x80200000,1),false,'past end')
eq(C.valid(0x7FFFFFFF,1),false,'before start')
eq(C.valid(0xA0000000,1),false,'unverified mirror rejected')
eq(C.valid(0x80000000,0),false,'empty width')
eq(C.valid(0x80000000,-1),false,'negative width')
eq(C.valid(0x80000000.5,1),false,'fractional address')
local n=#calls;local v,e=read(0x801FFFFF,2);no(v,e,'read_outside_kseg0_ram');eq(#calls,n,'boundary rejects before I/O')
v,e=read(0x80000000,3);no(v,e,'unsupported_width');eq(#calls,n,'width rejects before I/O')
v,e=read(0x80000001,2);no(v,e,'unaligned_read');eq(#calls,n,'alignment rejects before I/O')
fixture(0x801FFFFC,4,0xFEDCBA98);eq(read(0x801FFFFC,4),0xFEDCBA98,'unsigned u32')
eq(read(0x801FFFFE,2),0xFEDC,'u16 width');eq(read(0x801FFFFF,1),0xFE,'u8 width')
local bad=C.new_reader(function() return -1 end);v,e=bad(0x80000000,1);no(v,e,'invalid_read_value')
bad=C.new_reader(function() return 256 end);v,e=bad(0x80000000,1);no(v,e,'invalid_read_value')
bad=C.new_reader(function() return nil end);v,e=bad(0x80000000,1);no(v,e,'invalid_read_value')
local units,raw,state=0x80100000,0x80101000,0x80110000
for i=0,15 do fixture(units+7*16+i,1,i) end
fixture(units+7*16+2,1,200);fixture(units+7*16+3,1,255)
local rowbase=raw+200*30
for i=0,29 do fixture(rowbase+i,1,i) end
fixture(rowbase,2,0x8123);fixture(rowbase+16,1,0xD4);fixture(rowbase+22,2,0xABCD);fixture(rowbase+24,2,0xFACE)
local row=assert(C.unit_row(read,units,raw,7,1))
eq(row.unit_index,7);eq(row.raw_index,200,'raw index is u8, ignores next byte');eq(row.raw_address,rowbase)
eq(row.robot_id,0x8123);eq(row.pilot_index,0xD4);eq(row.hp,0xABCD);eq(row.en,0xFACE)
eq(row.unit_bytes['3'],255);eq(row.raw_bytes['29'],29)
v,e=C.unit_row(read,units,raw,7,nil);no(v,e,'raw_index_width_not_verified')
v,e=C.unit_row(read,units,raw,7,2);no(v,e,'raw_index_width_not_verified')
v,e=C.unit_row(read,units,raw,128,1);no(v,e,'index_out_of_domain')
v,e=C.unit_row(read,units,0x801FFFF0,7,1);no(v,e,'address_outside_kseg0_ram')
eq(C.ammo_address(state,7,17),state+266+18*7+17,'ammo row arithmetic')
v,e=C.ammo_address(state,7,18);no(v,e,'mapped_index_out_of_domain')
v,e=C.ammo_address(state,7,-1);no(v,e,'mapped_index_out_of_domain')
v,e=C.ammo_address(state,128,0);no(v,e,'index_out_of_domain')
v,e=C.ammo_address(0x801FFFFF,0,0);no(v,e,'address_outside_kseg0_ram')
eq(C.low7(0x87),7);eq(C.low7(0xFF),127)
local function pre(s,addr,value,ctx,frame,tick)
 return {pc=s.pc,width=s.width,address=addr,value=value,context=ctx or 'a',frame=frame or 1,tick=tick or 1,owner={s1=0,s3=1}}
end
local function post(s,addr,ctx,frame,tick)
 return {pc=s.post_pc,width=s.width,address=addr,context=ctx or 'a',frame=frame or 1,tick=tick or 2}
end
local function fresh(s,before,value)
 local P=C.new_pairer(read);local a=0x80120000;fixture(a,s.width,before);assert(P.pre(s,pre(s,a,value)));return P,a
end
local s=C.stores[1];local P,a=fresh(s,5,4);fixture(a,1,4)
local result=assert(P.post(post(s,a)));eq(result.before,5);eq(result.after,4);eq(result.expected,4);eq(result.changed,true);eq(result.same_value_write,false);eq(result.classification,'changing');eq(result.delta,-1)
P,a=fresh(s,0,0);result=assert(P.post(post(s,a)));eq(result.classification,'same_value');eq(result.same_value_write,true)
P,a=fresh(s,5,0x104);fixture(a,1,4);result=assert(P.post(post(s,a)));eq(result.expected,4,'byte truncation')
P,a=fresh(s,5,4);fixture(a,1,3);result=assert(P.post(post(s,a)));eq(result.classification,'unexpected_post_value');eq(result.expected_matches,false)
for _,store in ipairs(C.stores) do
 P,a=fresh(store,50,49);fixture(a,store.width,49);result=assert(P.post(post(store,a)));eq(result.width,store.width);eq(result.after,49);eq(result.label,store.label)
end
P,a=fresh(C.stores[2],60000,0x10001);fixture(a,2,1);result=assert(P.post(post(C.stores[2],a)));eq(result.expected,1,'halfword truncation')
local function badpost(change,expected)
 local p,address=fresh(s,5,4);local o=post(s,address);change(o);local r,why=p.post(o);no(r,why,expected);eq(p.pending(),nil,'failed post clears stale pair');r,why=p.post(post(s,address));no(r,why,'post_without_pre')
end
badpost(function(o)o.pc=o.pc+4 end,'wrong_post_pc')
badpost(function(o)o.width=2 end,'wrong_post_width')
badpost(function(o)o.address=o.address+1 end,'wrong_post_address')
badpost(function(o)o.context='b' end,'stale_pair_context')
badpost(function(o)o.frame=2 end,'stale_pair_frame')
badpost(function(o)o.tick=3 end,'nonadjacent_observed_pair')
P=C.new_pairer(read);v,e=P.post(post(s,0x80120000));no(v,e,'post_without_pre')
P,a=fresh(s,5,4);v,e=P.pre(s,pre(s,a,4));no(v,e,'unpaired_pre_store');eq(P.pending(),nil)
P,a=fresh(s,5,4);eq(P.invalidate('reset').error,'reset');eq(P.pending(),nil)
P=C.new_pairer(read);local o=pre(s,0x80120000,4);o.width=2;v,e=P.pre(s,o);no(v,e,'wrong_store_width')
o=pre(s,0x80120000,4);o.pc=s.pc+4;v,e=P.pre(s,o);no(v,e,'wrong_pre_pc')
o=pre(s,0x80200000,4);v,e=P.pre(s,o);no(v,e,'invalid_store_address')
o=pre(s,0x80120000,-1);v,e=P.pre(s,o);no(v,e,'invalid_store_register')
-- API inventory: contract accepts only a read callback and exposes no mutator.
local allowed={VERSION=true,RAM_START=true,RAM_END=true,integer=true,valid=true,address=true,new_reader=true,bytes=true,unit_row=true,ammo_address=true,low7=true,new_pairer=true,stores=true,points=true}
for key in pairs(C) do eq(allowed[key],true,'contract export allowlist '..key) end
print('RESOURCE_CONTRACT_TESTS_PASS checks='..checks..' lua='..tostring(_VERSION)..' jit='..tostring(jit and jit.version or 'none'))
return {passed=true,checks=checks}
