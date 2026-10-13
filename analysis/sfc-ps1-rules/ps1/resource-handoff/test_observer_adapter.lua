-- SPDX-License-Identifier: MIT
-- Executes the complete adapter against a table-backed PCSX mock, never the CPU.
local base=assert(os.getenv('PS1_RESOURCE_DRAFT'))
local C=dofile(base..'/resource_contract.lua')
local checks=0
local function eq(a,b,label)checks=checks+1;assert(a==b,(label or 'check')..': '..tostring(a)..' != '..tostring(b))end
local function truth(v,label)checks=checks+1;assert(v,label)end
local function serialize(t)
 local a={};for k,v in pairs(t) do a[#a+1]='['..string.format('%.0f',k)..']='..string.format('%.0f',v) end;return '{'..table.concat(a,',')..'}'
end
local function scenario(name,options)
 options=options or {};local root=base..'/synthetic-'..(options.output_name or (options.mapreadfail and 'missing-mapping' or (options.ammoreadfail and 'stale-pointer' or name)))
 -- Directories are made by the runner, not an emulator/game operation.
 local code={};for _,p in ipairs(C.points)do code[p.pc]=0 end
 code[0x80095A90]=0x92840000;code[0x80095A98]=0x34A50080;code[0x80095DA8]=0
 local regno={v1=3,a0=4}
 for _,s in ipairs(C.stores)do code[s.pc]=(s.width==1 and 40 or 41)*2^26+regno[s.base]*2^21+2*2^16+s.offset;code[s.post_pc]=0 end
 local f=assert(io.open(root..'/config.lua','w'));f:write('return {frames=3,event_cap='..(options.cap or 1000)..',actions={},snapshot="mock",screenshots=false,expected_commit_count='..(options.empty and 0 or 1)..',raw_index_width=1,contract_path='..string.format('%q',base..'/resource_contract.lua')..',code_words='..serialize(code)..',provenance={redux_build="396",bios="OpenBIOS",note="SYNTHETIC TEST ONLY"}}');f:close()
 os.remove(root..'/events.jsonl')
 local bytes={};local hooks,events={},{};local exitcode=nil
 local function fixture(a,w,v)for i=0,w-1 do bytes[a+i]=math.floor(v/2^(i*8))%256 end end
 local function rd(a,w)local v=0;for i=0,w-1 do assert(bytes[a+i]~=nil,string.format('missing mock byte %08X',a+i));v=v+bytes[a+i]*2^(i*8) end;return v end
 for pc,w in pairs(code)do fixture(pc,4,w)end
 if options.wrongcode then fixture(0x800957A8,4,1)end
 local units,raw,state,map=0x80100000,0x80101000,0x80110000,0x80118000
 fixture(0x8013C110,2,3);fixture(0x8013C112,2,7);fixture(0x8013C114,2,2)
 fixture(0x8013C108,2,2);fixture(0x8013C10A,2,4);fixture(0x8013C10C,2,1)
 fixture(0x8013BD28,4,units);fixture(0x8013BD34,4,raw);fixture(0x8013BD3C,4,state)
 for side=0,1 do
  fixture(0x8013BFFC+side,1,side+1);fixture(0x8013C0AC+side,1,side+2)
  for i=0,15 do fixture(units+(side+1)*16+i,1,0)end
  fixture(units+(side+1)*16+2,1,side+3)
  for i=0,29 do fixture(raw+(side+3)*30+i,1,0)end
  fixture(raw+(side+3)*30,2,100+side);fixture(raw+(side+3)*30+16,1,20+side)
  fixture(raw+(side+3)*30+22,2,60);fixture(raw+(side+3)*30+24,2,100)
 end
 for i,p in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278})do fixture(0x80052818+(i-1)*4,4,p);fixture(p+0x16,2,10+i);fixture(p+0x1A,1,2+i)end
 local registers={pc=0x80000000,GPR={n={}}}
 for _,n in ipairs({'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'})do registers.GPR.n[n]=0 end
 local r=registers.GPR.n;local cycles=0
 local mock={
  getRegisters=function()return registers end,
  getMemoryAsFile=function()return {readU8At=function(_,a)return rd(a,1)end,readU16At=function(_,a)return rd(a,2)end,readU32At=function(_,a)return rd(a,4)end,readAt=function(_,size,address)eq(size,2097152,'opaque RAM length');eq(address,0x80000000,'opaque RAM base');return string.rep(string.char(165),size)end}end,
  getCPUCycles=function()return cycles end,
  createSaveState=function()return 'SYNTHETIC SNAPSHOT ONLY' end,
  addBreakpoint=function(pc,kind,width,label,fn)eq(kind,'Exec','no write breakpoint');eq(width,4);assert(not hooks[pc]);hooks[pc]=fn;return {}end,
  quit=function(code_)exitcode=code_ end,
  SIO0={slots={{pads={{setOverride=function()error('no configured input')end,clearOverride=function()error('no configured input')end}}}}},
  CONSTS={PAD={BUTTON={}}},
  Events={createEventListener=function(event,fn)events[event]=fn;return {}end}}
 local env=setmetatable({PCSX=mock,os=setmetatable({getenv=function(k)if k=='PS1_RESOURCE_RUN'then return root end;return os.getenv(k)end},{__index=os})},{__index=_G})
 local chunk
 if _VERSION=='Lua 5.1'then chunk=assert(loadfile(base..'/observe_resources.lua'));setfenv(chunk,env)
 else chunk=assert(loadfile(base..'/observe_resources.lua','t',env))end
 chunk()
 events['ExecutionFlow::SaveStateLoaded']()
 local function hit(pc,values)
  for k,v in pairs(values or {})do r[k]=v end
  cycles=cycles+1;registers.pc=pc;assert(hooks[pc],string.format('missing hook %08X',pc))()
 end
 local row0,row1=raw+3*30,raw+4*30
 if options.empty then for _=1,3 do events['GPU::Vsync']()end
 elseif not options.wrongcode then
  hit(0x800957A8,{s1=0,s3=1,s4=row1,s7=row1,sp=0x801F0000,ra=0x80012340})
  if options.secondcommit then hit(0x800957A8)
  elseif options.eventcap then for _=1,40 do hit(0x80095758)end
  else
   hit(0x800958D8)
   fixture(units+16,1,1)
   hit(0x80095A94,{a0=row1,a1=2,s4=units+16})
   hit(0x80079FC4,{a0=options.wrongentry and 2 or 1,a1=130,ra=0x80095A9C})
   if not options.mapreadfail then fixture(map,1,options.unmanaged and 255 or (options.badmapping and 18 or 6))end;local ammo=state+266+18+6;if not options.ammoreadfail then fixture(ammo,1,10)end
   if not options.missingmapping then hit(0x8007A02C,{s0=map})end
   if options.stalepointer then fixture(0x8013BD3C,4,state+4)end
   if not (options.unmanaged or options.mapreadfail or options.ammoreadfail) then hit(0x8007A068,{v1=ammo,v0=9});fixture(ammo,1,9)end
   if options.missingpost then hit(0x80095D20)
   else
    if not (options.unmanaged or options.mapreadfail or options.ammoreadfail) then
      hit(0x8007A06C,{s4=options.zeroengate and 0 or 128})
      if not options.ensuppressed then hit(0x8007A0A8,{v1=row0,v0=100})end;hit(0x8007A0AC)
    end
    if options.unmanaged then hit(0x8007A06C);hit(0x8007A0AC)end
    if options.duplicatejoin then hit(0x8007A06C)end
    hit(0x80095A64,{v1=row1,v0=59});fixture(row1+22,2,59);hit(0x80095A68)
    hit(0x80095C0C,{a0=row1,v0=90});fixture(row1+24,2,90);hit(0x80095C10)
    hit(0x80095C4C,{v1=row1,v0=90});hit(0x80095C50)
    hit(0x80095D20)
   end
   if options.orphanen then hit(0x80079FC4,{a0=1,a1=2});hit(0x8007A0AC)end
   if options.orphanammo then hit(0x8007A06C)end
   hit(0x80095D78);hit(0x80095DA4,{ra=0x80012340})
   for _=1,3 do events['GPU::Vsync']()end
  end
 end
 f=assert(io.open(root..'/events.jsonl'));local log=f:read('*a');f:close()
 if options.wrongcode then eq(exitcode,4);truth(log:find('wrong_build_or_instruction',1,true),'wrong-build rejected')
 elseif options.secondcommit then eq(exitcode,5);truth(log:find('second_battle_commit_outside_scope',1,true),'second battle rejected')
 elseif options.empty then eq(exitcode,0);eq(log:find('contract_reject',1,true),nil,'empty chain segment passes');truth(log:find('window_complete',1,true),'empty chain finishes')
 elseif options.eventcap then eq(exitcode,3);truth(log:find('event_cap_reached',1,true),'event cap terminal record');local lines=0;for _ in log:gmatch('\n')do lines=lines+1 end;eq(lines,32,'exact finite event cap')
 elseif options.mapreadfail then eq(exitcode,6);truth(log:find('mapped_index_read_failed',1,true),'mapping read failure rejected without resource store');eq(log:find('\"label\":\"ammo\"',1,true),nil,'no ammo store in mapping read failure')
 elseif options.ammoreadfail then eq(exitcode,6);truth(log:find('ammo_before_read_failed',1,true),'ammo count read failure rejected without resource store');eq(log:find('\"label\":\"ammo\"',1,true),nil,'no ammo store in count read failure')
 elseif options.wrongentry then eq(exitcode,6);truth(log:find('count_call_arguments_or_ra_mismatch',1,true),'wrong delayed argument rejected')
 elseif options.duplicatejoin or options.orphanen or options.orphanammo or options.zeroengate then eq(exitcode,6);truth(log:find('post_without_pre',1,true),'unknown or repeated shared join remains rejected')
 elseif options.badmapping then eq(exitcode,6);truth(log:find('mapped_index_out_of_domain',1,true),'mapped 18..254 rejected')
 elseif options.stalepointer or options.missingmapping then eq(exitcode,6);truth(log:find('missing_or_mismatched_ammo_mapping',1,true),'stale or missing mapping rejected')
 elseif options.missingpost then eq(exitcode,6);truth(log:find('intervening_exec_point',1,true),'missing post rejected')
 else
  eq(exitcode,0);for _,boundary in ipairs({'initial','final'})do local rf=assert(io.open(root..'/'..boundary..'.ram','rb'));local buf=rf:read('*a');rf:close();eq(#buf,2097152,'opaque RAM file length');eq(buf:byte(1),165);eq(buf:byte(#buf),165)end;local sf=assert(io.open(root..'/final.snapshot'));eq(sf:read('*a'),'SYNTHETIC SNAPSHOT ONLY');sf:close();eq(log:find('contract_reject',1,true),nil,'positive run no rejections')
  truth(log:find('"same_value_write":true',1,true),'same-value write captured')
  truth(log:find('"same_value_write":false',1,true),'changing write captured')
  truth(log:find('"count_call_matches":true',1,true),'load-delay a0 and delay-slot a1 binding')
  truth(log:find('"expected_a0":1',1,true),'actual source byte expectation')
  truth(log:find('"pre_a0":'..string.format('%.0f',row1),1,true),'old a0 pointer retained separately')
  if options.unmanaged then truth(log:find('"managed":false',1,true),'unmanaged FF is normal');truth(log:find('known_unmanaged_sentinel_no_ammo_count',1,true),'sentinel distinguished')
  else truth(log:find('"mapping_valid":true',1,true),'actual ammo address binding')end
  truth(log:find('"map_return_verified":false',1,true),'does not claim map return')
  truth(log:find('"commit_id":1',1,true),'one commit captured')
  truth(log:find('"damage":7,"flags":3,"remaining":2,"side":0',1,true),'side 0 result fields')
  truth(log:find('"damage":4,"flags":2,"remaining":1,"side":1',1,true),'side 1 result fields')
  local n=0;for _ in log:gmatch('"kind":"post_store"')do n=n+1 end;eq(n,options.unmanaged and 3 or (options.ensuppressed and 4 or 5),'all exact store pairs')
  local skips=0;for _ in log:gmatch('"kind":"skip_store_join"')do skips=skips+1 end;eq(skips,options.unmanaged and 2 or (options.ensuppressed and 1 or 0),'shared joins not counted as stores')
  truth(log:find('"en_gate_at_ammo_join"',1,true),'actual shared-join s4 gate recorded')
 end
end
scenario('positive');scenario('wrong-code',{wrongcode=true});scenario('second-commit',{secondcommit=true});scenario('missing-post',{missingpost=true});scenario('stale-pointer',{stalepointer=true});scenario('missing-mapping',{missingmapping=true});scenario('event-cap',{eventcap=true,cap=32});scenario('unmanaged',{unmanaged=true});scenario('bad-mapping',{badmapping=true});scenario('empty-chain',{empty=true});scenario('mapping-read-failure',{mapreadfail=true});scenario('ammo-read-failure',{ammoreadfail=true});scenario('en-suppressed',{ensuppressed=true,output_name='positive'});scenario('wrong-entry',{wrongentry=true,output_name='bad-mapping'});scenario('duplicate-join',{unmanaged=true,duplicatejoin=true,output_name='unmanaged'});scenario('orphan-en',{orphanen=true,output_name='missing-post'});scenario('orphan-ammo',{orphanammo=true,output_name='missing-mapping'})
scenario('zero-en-gate',{ensuppressed=true,zeroengate=true,output_name='positive'})
print('RESOURCE_ADAPTER_TESTS_PASS checks='..checks..' scenarios=18 lua='.._VERSION)
return {passed=true,checks=checks,scenarios=18}
