-- SPDX-License-Identifier: MIT
-- Table-mock observer tests only. No native instruction/game execution.
local root=assert(os.getenv('PHASE76_SOURCE'))
local original=assert(os.getenv('PHASE76_ORIGINAL'))
local M=dofile(root..'/native_observer.lua')
local checks,cases=0,0
local function check(v,message) checks=checks+1;assert(v,message or 'check failed') end
local function eq(a,b,message) check(a==b,(message or 'not equal')..': '..tostring(a)..' vs '..tostring(b)) end
local function clone(v) if type(v)~='table' then return v end;local t={};for k,x in pairs(v) do t[k]=clone(x) end;return t end
local function contract_json()
  local pcs,ranges={},{}
  for _,pc in ipairs(M.required_external_pcs) do pcs[#pcs+1]=tostring(pc) end
  for _,r in ipairs(M.required_table_ranges) do ranges[#ranges+1]='{"address":'..r.address..',"length":'..r.length..'}' end
  return '{"required_external_pcs":['..table.concat(pcs,',')..'],"required_table_ranges":['..table.concat(ranges,',')..']}\n'
end
local f=assert(io.open(original..'/native-contract.json','r'));eq(f:read('*a'),contract_json(),'exported contract JSON identity');f:close()
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local function environment(previous,natural,mutate_cfg)
  cases=cases+1
  local e={bytes={},r={},hooks={},listeners={},events={},stops={},pc=0}
  for _,name in ipairs(names) do e.r[name]=0 end
  function e.put(a,v,n) for i=0,n-1 do e.bytes[a+i]=math.floor(v/2^(8*i))%256 end end
  function e.read(a,n)
    if e.bad_read==a then return nil end
    local v=0;for i=0,n-1 do v=v+(e.bytes[a+i] or 0)*2^(8*i) end;return v
  end
  local cfg={natural=natural~=false,previous_state=previous,
    labels={guard=0x8015D974,sfc=0x8007B8B4,fallback=0x8007B930,tail=0x8007BA68,bridge=0x8007B8AC,accept_thunk=0x8015DC70,reject_thunk=0x8015DC78},
    mapping={[0x8007B598]=0x8007B598,[0x8007BACC]=0x8007BA68,[0x8007BAE8]=0x8007BA84,[0x8007BAF4]=0x8007BA90},
    code_words={},selected_table_spans={}}
  cfg.external_identity={start=0x8015D974,bytes=832,code_bytes=780,table_address=0x8015DC80}
  cfg.source_stat_bytes={14,90,185,0,16,90,187,0,18,90,189,0,20,90,191,0,12,95,167,0,14,95,169,0,16,95,171,0,17,95,173,0,164,1,94,1,100,100,0,0}
  for pc=0x8015D974,0x8015DCB0,4 do cfg.code_words[pc]=0 end
  for i=0,9 do local p=1+i*4;local b=cfg.source_stat_bytes;cfg.code_words[0x8015DC80+i*4]=b[p]+256*b[p+1]+65536*b[p+2]+16777216*b[p+3] end
  for pc=0x8007B598,0x8007BC08,4 do cfg.code_words[pc]=0 end
  for _,pc in ipairs(M.required_external_pcs) do cfg.code_words[pc]=0 end
  -- Self-authored semantic mock SH encodings, not a source-code fixture.
  cfg.code_words[0x80095758]=41*2^26+19*2^21+18*2^16+4
  cfg.code_words[0x8009575C]=41*2^26+19*2^21+18*2^16+2
  for pc,w in pairs(cfg.code_words) do e.put(pc,w,4) end
  for _,s in ipairs(M.required_table_ranges) do local t={address=s.address,expected={}};for i=1,s.length do t.expected[i]=0 end;cfg.selected_table_spans[#cfg.selected_table_spans+1]=t end
  e.cfg=cfg
  _G.PCSX={getRegisters=function()
      return setmetatable({GPR={n=setmetatable({},{__index=e.r,__newindex=function() error('guest_register_write') end})}},
        {__index=function(_,k) if k=='pc' then return e.pc end end,__newindex=function() error('guest_register_write') end})
    end,
    getMemoryAsFile=function() return {readU8At=function(_,a)return e.read(a,1)end,readU16At=function(_,a)return e.read(a,2)end,readU32At=function(_,a)return e.read(a,4)end} end,
    addBreakpoint=function(pc,kind,width,label,fn) eq(kind,'Exec');eq(width,4);check(not e.hooks[pc],'duplicate mock PC');e.hooks[pc]=fn;return {pc=pc,callback=fn} end,
    Events={createEventListener=function(kind,fn)e.listeners[kind]=fn;return {callback=fn}end}}
  function e.raw()
    for _,p in ipairs({{0x8013BD28,0x8019A218},{0x8013BD34,0x8019AC28},{0x8013BD38,0x8019A6B8},{0x8013BD3C,0x8019B9C0}}) do e.put(p[1],p[2],4) end
    for _,a in ipairs({{0x8019A5F8,0x8019AEBC,0x8019A7C0,22,224,322,4,0x2B161303,8,800,91},{0x8019A288,0x8019AD36,0x8019A724,9,211,170,2,0x0F091403,1,900,80}}) do
      e.put(a[1],a[8],4);e.put(a[1]+4,0,4);e.put(a[1]+8,65535,4)
      e.put(a[2],a[5],2);e.put(a[2]+2,a[9],2);e.put(a[2]+16,0xFF00+a[4],2)
      e.put(a[3],a[6]+a[7]*65536,4);e.put(a[3]+9,100,1)
      e.put(a[2]+22,a[10],2);e.put(a[2]+24,a[11],2)
    end
    e.put(0x8019AEBC+7,3,1);e.put(0x8019BB49,8,1);e.put(0x80150391,9,1)
    e.put(0x80150CF0,0x8016AADB-64*19-3,4);e.put(0x8016AADB,24,1);e.put(0x8016AB1B,24,1)
    e.put(0x8013BFFC,62,1);e.put(0x8013BFFD,7,1);e.put(0x8013C0AC,1,1);e.put(0x8013C0AD,2,1)
    for i,p in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278}) do e.put(0x80052818+4*(i-1),p,4);e.put(p+0x16,0,2);e.put(p+0x1A,0,1) end
  end
  e.raw()
  if mutate_cfg then mutate_cfg(cfg,e) end
  e.handle=M.install(cfg,function(kind,data)e.events[#e.events+1]={kind=kind,data=clone(data)} end,function(reason)e.stops[#e.stops+1]=reason end)
  function e.fire(pc) e.pc=pc;assert(e.hooks[pc],string.format('missing mock hook %08X',pc));e.hooks[pc]();return #e.stops==0 end
  function e.entry(side,caller)
    local enemy=side==0;local info={att=enemy and 62 or 7,def=enemy and 7 or 62,slot=enemy and 1 or 2,weapon=enemy and 825 or 784,
      result=enemy and 0x8013C110 or 0x8013C108,flags=enemy and 3 or 2,amount=enemy and 325 or 357,sp=0x801FE408,side=side}
    for i,name in ipairs(names) do e.r[name]=i*16 end
    e.r.r0=0;e.r.sp=info.sp;e.r.ra=caller or 0x80095284;e.r.a0=info.att;e.r.a1=info.def;e.r.a2=info.slot;e.r.s3=info.result
    e.put(info.result,info.flags,2);e.put(info.result+2,0,2);e.put(info.result+4,0,2);e.put(info.sp+0x1C8,255,1)
    e.info=info;e.entry_r=clone(e.r);e.fire(0x8007B598);return info
  end
  function e.prepare()
    local i=e.info;local sp=i.sp-0x408
    for k,name in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','s8','ra'}) do e.put(sp+0x3E0+4*(k-1),e.entry_r[name],4) end
    e.r.sp=sp;e.r.ra=0x8007B888;e.r.s0=100;e.r.s1=24;e.r.s2=i.def;e.r.s3=sp+0x10+20*i.slot;e.r.s4=i.slot;e.r.s5=i.def;e.r.s7=100;e.r.s8=i.att
    e.put(sp+0x3D8,0,1);e.put(sp+0x5D0,255,1);e.put(e.r.s3+0x2C,i.weapon,2);e.put(e.r.s3+0x30,i.side==0 and 500 or 420,2);e.put(e.r.s3+0x32,i.side*256,2)
    e.put(sp+0x37E,i.side==0 and 76 or 72,1);e.put(sp+0x37F,i.side==0 and 76 or 84,1);e.put(sp+0x379,100,1);e.put(sp+0x3A9,100,1)
    e.put(sp+0x3D0,120,1);e.put(sp+0x3D1,120,1);e.put(sp+0x1DE,i.side==0 and 100 or 80,2)
    e.put(sp+0x26,i.side==0 and 800 or 900,2);e.put(sp+0x2A,i.side==0 and 800 or 900,2)
    e.put(sp+0x1D6,i.side==0 and 900 or 800,2);e.put(sp+0x1DA,i.side==0 and 900 or 800,2)
    e.put(sp+0x364,0,4);e.put(e.r.s3+0x3E,0,1)
  end
  function e.guard() e.prepare();e.fire(e.cfg.labels.guard) end
  function e.sfc(mutator)
    e.r.a0=e.info.side==0 and 0x8015DC9C or 0x8015DC84;e.r.a1=e.info.side==0 and 0x8015DC84 or 0x8015DC9C
    e.r.t0=e.info.side==0 and 0x8015DCA2 or 0x8015DCA0;e.r.a2=100;e.r.a3=100
    if mutator then mutator(e) end;e.fire(e.cfg.labels.sfc)
  end
  function e.tail() e.r.s1=e.info.amount;e.r.s2=0x51EB851F;e.fire(e.cfg.labels.tail) end
  function e.returns()
    e.r.v0=0;e.fire(0x8007BA84);e.fire(0x8007BA90)
    for k,v in pairs(e.entry_r) do e.r[k]=v end;e.r.v0=e.info.amount;e.fire(e.entry_r.ra)
    e.r.s2=e.info.amount
  end
  function e.through_return(side,caller)
    e.entry(side,caller);e.guard();if caller then e.fire(e.cfg.labels.fallback) else e.sfc() end;e.tail();e.returns()
  end
  function e.stages()
    for _,pc in ipairs({0x800952D8,0x80095304,0x80095318}) do e.fire(pc) end
    for _,p in ipairs({{0x800953BC,0x800953C4},{0x800954B4,0x800954BC},{0x80095538,0x80095540}}) do e.fire(p[1]);e.r.v0=0;e.fire(p[2]) end
    for _,pc in ipairs({0x800955D0,0x800955E0,0x80095664}) do e.fire(pc) end
  end
  function e.store()
    e.fire(0x80095758);if #e.stops>0 then return end
    e.put(e.info.result+4,e.info.amount,2);e.fire(0x8009575C);if #e.stops>0 then return end
    e.put(e.info.result+2,e.info.amount,2);e.fire(0x80095760)
  end
  function e.exchange() for side=0,1 do e.through_return(side);e.stages();e.store() end end
  function e.rejected(substring)
    eq(#e.stops,1,'one synchronous stop');check(e.handle.summary().stopped,'stop persisted');check(e.stops[1]:find(substring,1,true)~=nil,'wrong stop: '..e.stops[1])
    local count=#e.events;e.fire(0x80095758);eq(#e.events,count,'no continued processing after stop')
  end
  return e
end

do local e=environment();e.exchange();eq(#e.stops,0,'both complete');local s=e.handle.summary();eq(s.actual_count,2);eq(s.completed_count,2);eq(s.sfc_count,2)
  e.put(0x8013C114,0,2);e.put(0x8013C10C,0,2);e.fire(0x800957A8);eq(#e.stops,0,'precommit accepted');eq(e.handle.summary().commit_count,1)
  e.through_return(0,0x8007C69C);eq(#e.stops,0,'postcommit prediction still uses fallback');eq(e.handle.summary().fallback_count,1)
  e.fire(0x800957A8);e.rejected('second_original_commit') end
do local e=environment();for _,pc in ipairs({0x8007C69C,0x8008D5A8,0x80093F0C,0x80094034}) do e.through_return(0,pc) end;eq(#e.stops,0);eq(e.handle.summary().fallback_count,4);eq(e.handle.summary().actual_count,0) end
do local e=environment();e.put(0x8007B600,1,4);e.entry(0);e.rejected('code_identity') end
do local e=environment();e.put(0x8019BB49,7,1);e.entry(0);e.rejected('gm_ammo_before_commit') end
do local e=environment();e.put(0x800308E0,1,1);e.entry(0);e.rejected('selected_source') end
do local e=environment();e.put(0x8019AEBC+7,4,1);e.entry(0);e.rejected('enemy_weapon_upgrade') end
do local e=environment();e.put(0x8019A5F8+4,1,4);e.entry(0);e.rejected('counter_policy_high_bit') end
do local e=environment();e.entry(0);e.prepare();e.put(e.r.sp+0x404,0x8007C69C,4);e.fire(e.cfg.labels.guard);e.rejected('saved_caller') end
do local e=environment();e.entry(0);e.prepare();e.r.s3=0xDEADBEEF;e.fire(e.cfg.labels.guard);e.rejected('prepared_weapon_pointer') end
do local e=environment();e.entry(0);e.prepare();e.put(e.r.sp+0x379,99,1);e.fire(e.cfg.labels.guard);e.rejected('prepared_attack_morale') end
do local e=environment();e.entry(0);e.prepare();e.put(e.r.s3+0x32,0x200,2);e.put(e.r.sp+0x364,0x20,4);e.fire(e.cfg.labels.guard);e.rejected('tail_absorption_condition') end
do local e=environment();e.entry(0);e.prepare();e.put(e.r.s3+0x3E,2,1);e.put(e.r.sp+0x364,0x80,4);e.fire(e.cfg.labels.guard);e.rejected('tail_zero_condition') end
do local e=environment();e.entry(0);e.prepare();e.put(e.info.result,7,2);e.fire(e.cfg.labels.guard);e.rejected('resolved_result_flags') end
do local e=environment();e.entry(0);e.guard();e.fire(e.cfg.labels.fallback);e.rejected('unexpected_fallback_path') end
do local e=environment();e.entry(0,0x8007C69C);e.guard();e.sfc();e.rejected('unapproved_sfc_path') end
do local e=environment();e.entry(0);e.guard();e.sfc();e.r.s1=324;e.r.s2=0x51EB851F;e.fire(e.cfg.labels.tail);e.rejected('sfc_computed_core') end
do local e=environment();e.entry(0);e.guard();e.sfc();e.tail();e.r.v0=1;e.fire(0x8007BA84);e.rejected('native_tail_helper_not_zero') end
do local e=environment();e.through_return(0);e.fire(0x800952D8);e.r.s2=650;e.fire(0x80095304);e.rejected('outer_damage_changed') end
for _,pair in ipairs({{0x800953BC,0x800953C4,'barrier'},{0x800954B4,0x800954BC,'shield'},{0x80095538,0x80095540,'evasion'}}) do
  local e=environment();e.through_return(0);for _,pc in ipairs({0x800952D8,0x80095304,0x80095318}) do e.fire(pc) end;e.fire(pair[1]);e.r.v0=1;e.fire(pair[2]);e.rejected('unsupported_special_result:'..pair[3]);eq(e.read(e.info.result+2,2),0,'unsupported modifier cannot commit result')
end
do local e=environment();e.through_return(0);for _,pc in ipairs({0x800952D8,0x80095304,0x80095318}) do e.fire(pc) end;e.fire(0x800955D0);e.rejected('missing_neutral_barrier') end
do local e=environment();e.through_return(0);e.fire(0x8009534C);e.rejected('unsupported_outer_path:linked_builder') end
do local e=environment();e.fire(0x80095758);e.rejected('missing_actual_result_context') end
do local e=environment();e.through_return(0);e.stages();e.put(0x8015A428+0x16,20,2);e.fire(0x80095758);e.rejected('descriptor_total_en');eq(e.read(e.info.result+2,2),0) end
do local e=environment();e.through_return(0);e.stages();e.fire(0x80095758);e.put(e.info.result+4,324,2);e.fire(0x8009575C);e.rejected('first_result_store_value') end
do local e=environment();e.fire(0x800957A8);e.rejected('actual_count_before_commit') end
do local e=environment();e.exchange();e.put(0x8013C114,0,2);e.put(0x8013C10C,0,2);e.put(0x8019AD4C,575,2);e.fire(0x800957A8);e.rejected('raw_hp_before_commit') end
do local e=environment();e.exchange();e.entry(0);e.rejected('third_actual_call') end
do local e=environment();e.entry(0);e.prepare();e.put(e.r.sp+0x37E,75,1);e.fire(e.cfg.labels.guard);e.rejected('prepared_selected_attack') end
do local e=environment();e.bad_read=0x8013BD28;e.entry(0);e.rejected('invalid_read_value') end
do local ok,err=pcall(function() environment(nil,true,function(cfg)cfg.mapping[0x8007BAE8]=nil end) end);check(not ok and tostring(err):find('missing_candidate_mapping',1,true),'missing mapping fails install') end
do local ok,err=pcall(function() environment(nil,true,function(cfg)cfg.selected_table_spans={} end) end);check(not ok and tostring(err):find('missing_selected_source_byte',1,true),'missing source coverage fails install') end
do local ok,err=pcall(function() environment(nil,true,function(cfg)cfg.code_words[0x80095758]=0 end) end);check(not ok and tostring(err):find('wrong_result_store_semantics',1,true),'wrong store semantics fails install') end

-- Standalone live-row ABI and coldboot-negative additions.
do local ok,err=pcall(function()environment(nil,false)end);check(not ok and tostring(err):find('coldboot_without_host_restore_required',1,true),'reload activation forbidden') end
do local ok,err=pcall(function()environment({version=1,actual_count=0,completed_count=0,sfc_count=0,fallback_count=0,entry_count=0,commit_count=0,stopped=false},true)end);check(not ok,'restored host state forbidden') end
do local e=environment();e.entry(0);e.guard();e.sfc(function(x)x.r.a0=x.r.a0-4 end);e.rejected('live_attack_row_pointer') end
do local e=environment();e.entry(0);e.guard();e.sfc(function(x)x.r.a1=x.r.a1+4 end);e.rejected('live_defense_row_pointer') end
do local e=environment();e.entry(0);e.guard();e.sfc(function(x)x.r.t0=x.r.t0-2 end);e.rejected('live_weapon_power_pointer') end
do local e=environment();e.entry(0);e.guard();e.sfc(function(x)x.r.a2=99 end);e.rejected('live_attack_morale') end
do local e=environment();e.entry(0);e.guard();e.sfc(function(x)x.put(0x8019A726,3,1)end);e.rejected('pilot_id_level') end
do local e=environment();e.entry(0);e.guard();e.sfc(function(x)x.put(0x8015DC84,17,1)end);e.rejected('source_stat_table') end
do local e=environment();e.exchange();e.put(0x8013C114,0,2);e.put(0x8013C10C,0,2);e.put(0x8019A726,3,1);e.fire(0x800957A8);e.rejected('pilot_id_level') end
do local e=environment();e.exchange();e.put(0x8013C114,0,2);e.put(0x8013C10C,0,2);e.put(0x8015DC84,17,1);e.fire(0x800957A8);e.rejected('code_identity') end
do local e=environment();e.put(0x8015DCAC,1,4);e.entry(0);e.rejected('code_identity') end
do local e=environment();e.entry(0);e.guard();e.sfc();local d=e.handle.summary().current.source_stats;eq(d.attack_row,0x8015DC9C);eq(d.defense_row,0x8015DC84);eq(d.attack_coef,49400);eq(d.defense_coef,16830);eq(d.attack_byte,17);eq(d.power,350) end
do local e=environment();e.exchange();e.put(0x8013C114,0,2);e.put(0x8013C10C,0,2);e.fire(0x800957A8);check(e.handle.check_complete(),'final complete gate') end
do local e=environment();local ok=pcall(e.handle.check_complete);check(not ok,'incomplete final rejected') end
check(type(_G.gm_native_observer_handles)=='table' and #_G.gm_native_observer_handles>=cases-5,'strong hook ownership')
print(string.format('native observer table mocks: %d cases, %d checks passed; no guest/native/game execution',cases,checks))
return {cases=cases,checks=checks,passed=true}
