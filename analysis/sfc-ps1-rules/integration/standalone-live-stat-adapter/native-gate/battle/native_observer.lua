-- SPDX-License-Identifier: MIT
-- Read-only observer for one fixed, naturally reached GM exchange.
-- Expected original/candidate words and selected source bytes come from cfg.
-- This module never writes guest memory/registers, calls game functions, owns
-- controller input, creates snapshots, or substitutes a result on rejection.
local M = { VERSION = 1 }
local floor = math.floor
local function integer(n) return type(n)=='number' and n==n and n==floor(n) and n~=math.huge and n~=-math.huge end
local function require_(ok, reason) if not ok then error(reason, 0) end end
local function bit(n, mask) return floor(n / mask) % 2 end
local function copy(v)
  if type(v)~='table' then return v end
  local result={}; for k,x in pairs(v) do result[k]=copy(x) end; return result
end
local NAMES={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local SAVED={'s0','s1','s2','s3','s4','s5','s6','s7','s8','gp'}
local GUARD_PRESERVED={'s0','s3','s4','s5','s6','s7','s8','gp','sp','ra'}
local CALLERS={ [0x8007C69C]=true,[0x8008D5A8]=true,[0x80093F0C]=true,[0x80094034]=true,[0x80095284]=true }
local EXTERNAL={0x8007C69C,0x8008D5A8,0x80093F0C,0x80094034,0x80095284,
  0x800952D8,0x80095304,0x80095318,0x8009534C,0x800953BC,0x800953C4,
  0x80095460,0x800954B4,0x800954BC,0x80095538,0x80095540,0x800955D0,
  0x800955E0,0x80095664,0x80095758,0x8009575C,0x80095760,0x800957A8,
  0x800B3E88,0x800B3E8C}
-- Bounded prefix/post-core ranges already audited by gm-native-design and
-- ps1-final. Export all words so identity is not inferred from isolated hooks.
do
  local seen={}; M.required_external_pcs={}
  local function add(pc) if not seen[pc] then seen[pc]=true;M.required_external_pcs[#M.required_external_pcs+1]=pc end end
  for _,pc in ipairs(EXTERNAL) do add(pc) end
  for pc=0x8009510C,0x80095760,4 do add(pc) end
  table.sort(M.required_external_pcs)
end
-- Small, already selected static records and pointer/growth/terrain inputs.
-- Lengths include bounded record gaps only for identity, without naming them.
M.required_table_ranges={
  {address=0x800253DC,length=58},{address=0x80025096,length=62},
  {address=0x8002B3B9,length=31},{address=0x80029FE7,length=49},
  {address=0x800308E0,length=17},{address=0x80030627,length=17},
  {address=0x80021458,length=8},{address=0x800217DC,length=4},{address=0x800217A8,length=4},
  {address=0x80027E6C,length=8},{address=0x80028378,length=4},{address=0x80028118,length=4},
  {address=0x8002BD58,length=8},{address=0x8002CA40,length=4},{address=0x8002C99C,length=4},
  {address=0x80032A80,length=4},{address=0x80032B4C,length=28},
  {address=0x80032B80,length=4},{address=0x80032BC0,length=4},
  {address=0x80032C00,length=4},{address=0x80032C2C,length=4},
  {address=0x80032C80,length=4},{address=0x80032CAC,length=4},{address=0x80032CF4,length=4},
  {address=0x80032F60,length=3},{address=0x800332E4,length=3},{address=0x80033604,length=3},
  {address=0x800338C0,length=3},{address=0x80033A50,length=3},
  {address=0x80033D78,length=4},{address=0x80033E5C,length=6},
  {address=0x80050E00,length=4},{address=0x80050E08,length=4},{address=0x80050E6C,length=4},
  {address=0x80051048,length=1},{address=0x800519F0,length=2},
  {address=0x80052AEC,length=4},{address=0x80052B6C,length=4}
}

function M.install(cfg,emit,stop)
  require_(type(cfg)=='table' and type(emit)=='function' and type(stop)=='function','invalid_install_arguments')
  require_(type(cfg.code_words)=='table' and type(cfg.labels)=='table' and type(cfg.mapping)=='table','missing_private_identity_or_mapping')
  require_(type(cfg.selected_table_spans)=='table','missing_selected_table_spans')
  local regs,mem=PCSX.getRegisters(),PCSX.getMemoryAsFile()
  local hooks,listeners={},{}
  -- Retain every object for the full Lua-state lifetime, including reload slices.
  _G.gm_native_observer_handles=_G.gm_native_observer_handles or {}
  local handles={breakpoints=hooks,listeners=listeners}
  _G.gm_native_observer_handles[#_G.gm_native_observer_handles+1]=handles
  local state=copy(cfg.previous_state or {version=M.VERSION,actual_count=cfg.previous_actual_count or 0,
    completed_count=cfg.previous_completed_count or 0,sfc_count=0,fallback_count=0,entry_count=0,commit_count=0,stopped=false})
  require_(state.version==M.VERSION and not state.stopped,'invalid_or_stopped_previous_state')
  for _,key in ipairs({'actual_count','completed_count','sfc_count','fallback_count','entry_count','commit_count'}) do
    require_(integer(state[key]) and state[key]>=0,'invalid_counter:'..key)
  end
  require_(state.actual_count<=2 and state.completed_count<=state.actual_count and state.sfc_count<=state.actual_count and state.commit_count<=1,'invalid_previous_scope_counts')
  local active=cfg.natural==true
  local function read(a,n)
    require_(integer(a) and a>=0x80000000 and a+n<=0x80200000 and a%n==0,'invalid_read_address')
    local v
    if n==1 then v=tonumber(mem:readU8At(a)) elseif n==2 then v=tonumber(mem:readU16At(a)) elseif n==4 then v=tonumber(mem:readU32At(a)) else error('invalid_read_width',0) end
    require_(integer(v) and v>=0 and v<2^(8*n),'invalid_read_value')
    return v
  end
  local function eq(actual,want,label) require_(actual==want,label..':expected='..tostring(want)..':actual='..tostring(actual)) end
  local function gprs()
    local r={};for _,name in ipairs(NAMES) do local v=tonumber(regs.GPR.n[name]);require_(integer(v) and v>=0 and v<2^32,'invalid_gpr:'..name);r[name]=v end;return r
  end
  local function announce(kind,data)
    data=data or {};data.actual_count=state.actual_count;data.completed_count=state.completed_count
    data.sfc_count=state.sfc_count;data.commit_count=state.commit_count;emit(kind,data)
  end
  local function reject(reason)
    if state.stopped then return end
    state.stopped=true;state.rejection=tostring(reason)
    -- Emission must never prevent the synchronous stop request.
    pcall(announce,'native_reject',{reason=state.rejection})
    stop(state.rejection)
  end
  local function safe(fn)
    return function(...)
      if not active or state.stopped then return true end
      local ok,why=pcall(fn,...);if not ok then reject(why) end;return true
    end
  end
  require_(cfg.natural==true and cfg.previous_state==nil,'coldboot_without_host_restore_required')
  require_(type(cfg.external_identity)=='table' and cfg.external_identity.start==0x8015D974 and
    cfg.external_identity.bytes==832 and cfg.external_identity.code_bytes==780 and
    cfg.external_identity.table_address==0x8015DC80,'fixed_standalone_owner_manifest_required')
  require_(type(cfg.source_stat_bytes)=='table' and #cfg.source_stat_bytes==40,'fixed_source_stat_table_required')
  local expected_labels={guard=0x8015D974,sfc=0x8007B8B4,fallback=0x8007B930,tail=0x8007BA68,
    bridge=0x8007B8AC,accept_thunk=0x8015DC70,reject_thunk=0x8015DC78}
  for name,address in pairs(expected_labels) do eq(cfg.labels[name],address,'fixed_standalone_label:'..name) end
  local words={}
  for pc=cfg.external_identity.start,cfg.external_identity.start+cfg.external_identity.bytes-4,4 do words[pc]=true end
  for pc=0x8007B598,0x8007BC08,4 do words[pc]=true end
  for _,pc in ipairs(M.required_external_pcs) do words[pc]=true end
  for pc in pairs(words) do require_(integer(cfg.code_words[pc]) and cfg.code_words[pc]>=0 and cfg.code_words[pc]<2^32,string.format('missing_code_word:%08X',pc)) end
  local function verify_code()
    for pc in pairs(words) do eq(read(pc,4),cfg.code_words[pc],string.format('code_identity_%08X',pc)) end
  end
  local source_bytes={}
  for _,span in ipairs(cfg.selected_table_spans) do
    require_(type(span)=='table' and integer(span.address) and type(span.expected)=='table' and #span.expected>0,'invalid_selected_table_span')
    for i,v in ipairs(span.expected) do
      local a=span.address+i-1;require_(a>=0x80000000 and a<0x80200000 and integer(v) and v>=0 and v<256,'invalid_selected_source_byte')
      require_(source_bytes[a]==nil or source_bytes[a]==v,'conflicting_selected_source_bytes');source_bytes[a]=v
    end
  end
  for _,span in ipairs(M.required_table_ranges) do for a=span.address,span.address+span.length-1 do require_(source_bytes[a]~=nil,string.format('missing_selected_source_byte:%08X',a)) end end
  local function verify_tables() for a,v in pairs(source_bytes) do eq(read(a,1),v,string.format('selected_source_%08X',a)) end end
  local function map(pc) local v=cfg.mapping[pc];require_(integer(v) and v>=0x8007B598 and v<0x8007BC0C,string.format('missing_candidate_mapping:%08X',pc));return v end
  local function label(name) local v=cfg.labels[name];require_(integer(v) and words[v],'missing_candidate_label:'..name);return v end
  local internal={entry=map(0x8007B598),guard=label('guard'),sfc=label('sfc'),fallback=label('fallback'),tail=label('tail'),
    first_zero_return=map(0x8007BAE8),second_zero_return=map(0x8007BAF4)}
  eq(internal.tail,map(0x8007BACC),'tail_mapping')
  local actors={
    {unit=0x8019A5F8,robot=0x8019AEBC,pilot=0x8019A7C0,row=22,rid=224,pid=322,level=4,unitword=0x2B161303,flags=8,hp=800,en=91},
    {unit=0x8019A288,robot=0x8019AD36,pilot=0x8019A724,row=9,rid=211,pid=170,level=2,unitword=0x0F091403,flags=1,hp=900,en=80}}
  local function raw_profile()
    for _,p in ipairs({{0x8013BD28,0x8019A218},{0x8013BD34,0x8019AC28},{0x8013BD38,0x8019A6B8},{0x8013BD3C,0x8019B9C0}}) do eq(read(p[1],4),p[2],'live_base') end
    for _,a in ipairs(actors) do
      eq(read(a.unit,4),a.unitword,'packed_unit');eq(read(a.unit+4,4)%2,0,'counter_policy_high_bit');eq(read(a.unit+8,4),65535,'raw_status')
      eq(read(a.robot,2),a.rid,'robot_id');eq(read(a.robot+2,2),a.flags,'variant_hp_upgrade')
      eq(read(a.robot+4,2),0,'other_upgrades');eq(read(a.robot+6,1)%2,0,'dex_upgrade_high_bit')
      eq(read(a.robot+18,2),0,'parts_first');eq(read(a.robot+20,2),0,'parts_second');eq(read(a.robot+16,2),0xFF00+a.row,'pilot_row')
      eq(read(a.pilot,4)%0x1000000,a.pid+a.level*65536,'pilot_id_level');eq(read(a.pilot+9,1),100,'raw_morale')
      eq(read(a.robot+22,2),a.hp,'raw_hp_before_commit');eq(read(a.robot+24,2),a.en,'raw_en_before_commit')
    end
    eq(read(actors[1].robot+7,1)%16,3,'enemy_weapon_upgrade');eq(floor(read(actors[2].robot+8,1)/16),0,'gm_weapon_upgrade')
    eq(read(0x8019BB49,1),8,'gm_ammo_before_commit');eq(read(0x80150391,1)%16,9,'space_mode')
    local tiles=read(0x80150CF0,4)
    eq(tiles+64*19+3,0x8016AADB,'map_tile_pointer');eq(read(0x8016AADB,1),24,'enemy_tile');eq(read(0x8016AB1B,1),24,'gm_tile')
    eq(read(0x8013BFFC,1),62,'selected_enemy');eq(read(0x8013BFFD,1),7,'selected_gm')
    eq(read(0x8013C0AC,1),1,'enemy_action');eq(read(0x8013C0AD,1),2,'gm_action')
  end
  local function source_stats(c,r)
    for i,v in ipairs(cfg.source_stat_bytes) do eq(read(0x8015DC80+i-1,1),v,'source_stat_table') end
    local enemy_level=read(0x8019A7C2,1);local gm_level=read(0x8019A726,1)
    eq(enemy_level,4,'source_enemy_live_level');eq(gm_level,2,'source_gm_live_level')
    local enemy_row=0x8015DC80+16+(enemy_level-1)*4
    local gm_row=0x8015DC80+(gm_level-1)*4
    local attacker=c.side==0 and enemy_row or gm_row
    local defender=c.side==0 and gm_row or enemy_row
    local power=c.side==0 and 0x8015DCA2 or 0x8015DCA0
    local ac=(read(attacker,1)*10+read(power,2))*read(attacker+1,1)
    local dc=read(defender+2,2)*read(defender+1,1)
    c.source_stats={attack_row=attacker,defense_row=defender,power_address=power,attack_byte=read(attacker,1),attack_joint=read(attacker+1,1),defense_value=read(defender+2,2),defense_joint=read(defender+1,1),power=read(power,2),attack_coef=ac,defense_coef=dc,enemy_level=enemy_level,gm_level=gm_level}
    eq(ac,c.attack_coef,'source_derived_attack_coefficient');eq(dc,c.defense_coef,'source_derived_defense_coefficient')
    eq(floor(math.max(0,ac*100-dc*100)/10000),c.expected,'source_derived_comparison_oracle')
    if r then
      eq(r.a0,attacker,'live_attack_row_pointer');eq(r.a1,defender,'live_defense_row_pointer')
      eq(r.t0,power,'live_weapon_power_pointer');eq(r.a2,100,'live_attack_morale');eq(r.a3,100,'live_defense_morale')
    end
  end
  local function result_flags(c) eq(read(c.result,2),c.flags,'resolved_result_flags') end
  local function descriptors()
    for i,p in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278}) do
      eq(read(0x80052818+4*(i-1),4),p,'descriptor_pointer');eq(read(p+0x16,2),0,'descriptor_total_en');eq(read(p+0x1A,1),0,'descriptor_extra_en')
    end
  end
  local function side_info(side)
    if side==0 then return {side=0,attacker=62,defender=7,slot=1,weapon=825,result=0x8013C110,flags=3,expected=325,attack_coef=49400,defense_coef=16830} end
    return {side=1,attacker=7,defender=62,slot=2,weapon=784,result=0x8013C108,flags=2,expected=357,attack_coef=52200,defense_coef=16435}
  end
  local function prepared(c,r)
    local sp=c.inner_sp
    eq(r.sp,sp,'callee_sp');eq(r.s8,c.attacker,'prepared_attacker');eq(r.s5,c.defender,'prepared_defender');eq(r.s4,c.slot,'prepared_slot')
    eq(r.s3,sp+0x10+20*c.slot,'prepared_weapon_pointer');eq(r.s2,c.defender,'original_defender_register')
    eq(read(sp+0x404,4),0x80095284,'saved_actual_ra');eq(read(sp+0x3EC,4),c.result,'saved_result_pointer');result_flags(c)
    eq(read(sp+0x3D8,1),0,'prediction_half');eq(read(sp+0x5D0,1),255,'linked_target')
    eq(read(r.s3+0x2C,2),c.weapon,'prepared_weapon_id');eq(read(r.s3+0x30,2),c.side==0 and 500 or 420,'prepared_ps1_power')
    local wf=read(r.s3+0x32,2);eq(bit(wf,0x100),c.side,'prepared_attack_selector')
    eq(read(sp+0x37E+c.side,1),c.side==0 and 76 or 84,'prepared_selected_attack')
    eq(read(sp+0x379,1),100,'prepared_attack_morale');eq(read(sp+0x3A9,1),100,'prepared_defense_morale')
    eq(read(sp+0x3D0,1),120,'prepared_native_attack_factor');eq(read(sp+0x3D1,1),120,'prepared_native_defense_factor')
    eq(read(sp+0x1DE,2),c.side==0 and 100 or 80,'prepared_native_armor')
    eq(r.s0,100,'prepared_weapon_factor');eq(r.s1,24,'prepared_defender_tile');eq(r.s7,100,'prepared_tile_factor')
    local att=actors[c.side+1];local def=actors[2-c.side]
    eq(read(sp+0x26,2),att.hp,'prepared_attacker_hp');eq(read(sp+0x2A,2),att.hp,'prepared_attacker_max_hp')
    eq(read(sp+0x1D6,2),def.hp,'prepared_defender_hp');eq(read(sp+0x1DA,2),def.hp,'prepared_defender_max_hp')
    local df,wt=read(sp+0x364,4),read(r.s3+0x3E,1)
    require_(not(bit(wf,0x200)==1 and bit(df,0x20)==1),'tail_absorption_condition')
    require_(not(wt>=2 and bit(df,0x80)==1),'tail_zero_condition')
    c.prepared={weapon_flags=wf,weapon_type=wt,defense_flags=df,defender_hp=def.hp,defender_max_hp=def.hp}
  end
  local function check_tail_inputs(c,r)
    local p=c.prepared;require_(p~=nil,'missing_prepared_tail_contract')
    eq(read(c.inner_sp+0x3D8,1),0,'tail_prediction_half');eq(read(r.s3+0x32,2),p.weapon_flags,'tail_weapon_flags')
    eq(read(r.s3+0x3E,1),p.weapon_type,'tail_weapon_type');eq(read(c.inner_sp+0x364,4),p.defense_flags,'tail_defense_flags')
    eq(read(c.inner_sp+0x1D6,2),p.defender_hp,'tail_defender_hp');eq(read(c.inner_sp+0x1DA,2),p.defender_max_hp,'tail_defender_max_hp')
  end
  local function current() require_(state.current~=nil,'missing_damage_entry');return state.current end
  local function outer() require_(state.outer~=nil,'missing_actual_result_context');return state.outer end
  local function preserved(c,r)
    for _,name in ipairs(GUARD_PRESERVED) do eq(r[name],c.guard_gpr[name],'guard_preserved_'..name) end
  end
  local installed={}
  local function hook(pc,name,fn)
    require_(not installed[pc],'duplicate_observer_pc:'..name);installed[pc]=true
    require_(integer(cfg.code_words[pc]),'missing_hook_word:'..name)
    hooks[#hooks+1]=PCSX.addBreakpoint(pc,'Exec',4,'gm_native_'..name,safe(function()
      eq(tonumber(regs.pc),pc,'hook_pc');eq(read(pc,4),cfg.code_words[pc],'hook_instruction:'..name);fn(gprs())
    end))
  end
  hook(internal.entry,'entry',function(r)
    verify_code();require_(state.current==nil and state.outer==nil,'nested_or_unfinished_damage_invocation')
    require_(CALLERS[r.ra],'unknown_runtime_caller_outside_diagnostic')
    local c={actual=r.ra==0x80095284,entry_gpr=copy(r),entry_sp=r.sp,inner_sp=r.sp-0x408,caller=r.ra,zero_returns=0}
    if c.actual then
      require_(state.commit_count==0,'actual_damage_after_original_commit')
      require_(state.actual_count<2,'third_actual_call');local s=side_info(state.actual_count);for k,v in pairs(s) do c[k]=v end
      eq(r.a0,c.attacker,'entry_attacker');eq(r.a1,c.defender,'entry_defender');eq(r.a2,c.slot,'entry_slot');eq(r.s3,c.result,'entry_result_pointer')
      -- Do not read caller locals or result until caller and pointer are proven.
      result_flags(c);eq(read(r.sp+0x1C8,1),255,'entry_linked_target');raw_profile();verify_tables();source_stats(c)
      state.actual_count=state.actual_count+1
    end
    state.entry_count=state.entry_count+1;state.current=c
    announce('native_entry',{actual=c.actual,caller=c.caller,side=c.side,entry_sp=c.entry_sp})
  end)
  hook(internal.guard,'guard',function(r)
    local c=current();require_(not c.guard_seen,'duplicate_guard');eq(r.sp,c.inner_sp,'guard_sp');eq(read(r.sp+0x404,4),c.caller,'saved_caller')
    for i,name in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','s8','ra'}) do eq(read(r.sp+0x3E0+4*(i-1),4),c.entry_gpr[name],'saved_slot_'..name) end
    if c.actual then raw_profile();verify_tables();source_stats(c);prepared(c,r) end
    c.guard_seen=true;c.guard_gpr=copy(r);announce('native_guard',{actual=c.actual,side=c.side,prepared=c.prepared})
  end)
  hook(internal.sfc,'sfc',function(r)
    local c=current();require_(c.actual and c.guard_seen and not c.sfc_seen and not c.fallback_seen,'unapproved_sfc_path')
    preserved(c,r);raw_profile();verify_tables();source_stats(c,r)
    eq(read(r.sp+0x379,1),100,'sfc_live_attack_morale');eq(read(r.sp+0x3A9,1),100,'sfc_live_defense_morale');result_flags(c)
    c.sfc_seen=true;state.sfc_count=state.sfc_count+1;announce('native_sfc',{side=c.side,attack_coef=c.source_stats.attack_coef,defense_coef=c.source_stats.defense_coef,attack_morale=r.a2,defense_morale=r.a3,source_stats=copy(c.source_stats)})
  end)
  hook(internal.fallback,'fallback',function(r)
    local c=current();require_(c.guard_seen and not c.actual and not c.sfc_seen and not c.fallback_seen,'unexpected_fallback_path')
    for _,name in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','s8','gp','sp','ra'}) do eq(r[name],c.guard_gpr[name],'fallback_preserved_'..name) end
    c.fallback_seen=true;state.fallback_count=state.fallback_count+1;announce('native_fallback',{caller=c.caller})
  end)
  hook(internal.tail,'tail',function(r)
    local c=current();require_(not c.tail_seen and (c.sfc_seen or c.fallback_seen),'tail_without_selected_core')
    if c.actual then preserved(c,r);eq(r.s1,c.expected,'sfc_computed_core');eq(r.s2,0x51EB851F,'tail_reciprocal');check_tail_inputs(c,r);result_flags(c) end
    c.tail_seen=true;announce('native_tail',{actual=c.actual,side=c.side,core=r.s1,reciprocal=r.s2})
  end)
  for number,name in ipairs({'first_zero_return','second_zero_return'}) do local ordinal=number
    hook(internal[name],name,function(r)
      local c=current();require_(c.tail_seen,'zero_return_before_tail');eq(c.zero_returns,ordinal-1,'zero_return_order')
      if c.actual then eq(r.v0,0,'native_tail_helper_not_zero') end
      c.zero_returns=ordinal;announce('native_tail_zero_return',{side=c.side,ordinal=ordinal,value=r.v0})
    end)
  end
  local function returned(r,pc)
    local c=current();eq(c.caller,pc,'wrong_caller_return');require_(c.tail_seen and c.zero_returns==2,'incomplete_damage_tail')
    eq(r.sp,c.entry_sp,'restored_sp');eq(r.ra,c.caller,'restored_ra');for _,name in ipairs(SAVED) do eq(r[name],c.entry_gpr[name],'restored_'..name) end
    if c.actual then
      eq(r.v0,c.expected,'actual_tail_return');result_flags(c);raw_profile()
      c.stage=0;c.special_counts={barrier=0,shield=0,evasion=0};c.outer_sp=r.sp;state.outer=c
    end
    state.current=nil;announce('native_return',{actual=c.actual,side=c.side,value=r.v0,caller=pc})
  end
  for pc in pairs(CALLERS) do local p=pc;hook(p,'caller_return_'..string.format('%08X',p),function(r) returned(r,p) end) end
  local function outer_state(c,r)
    eq(r.sp,c.outer_sp,'outer_sp');eq(r.s3,c.result,'outer_result_pointer');eq(r.s2,c.expected,'outer_damage_changed');result_flags(c)
  end
  for _,row in ipairs({{0x800952D8,1,'after_spirit'},{0x80095304,2,'after_critical'},{0x80095318,3,'after_defend'},
      {0x800955D0,4,'after_special_gates'},{0x800955E0,5,'after_positive_minimum'},{0x80095664,6,'after_mercy'}}) do
    local pc,stage,name=row[1],row[2],row[3]
    hook(pc,name,function(r)
      local c=outer();eq(c.stage,stage-1,'outer_stage_order');outer_state(c,r)
      if stage==4 then require_(c.pending_special==nil,'unreturned_special_helper');for _,key in ipairs({'barrier','shield','evasion'}) do eq(c.special_counts[key],1,'missing_neutral_'..key) end end
      c.stage=stage;announce('native_outer_stage',{side=c.side,stage=name,damage=r.s2})
    end)
  end
  for _,row in ipairs({{'barrier',0x800953BC,0x800953C4},{'shield',0x800954B4,0x800954BC},{'evasion',0x80095538,0x80095540}}) do
    local name,pc,ret=row[1],row[2],row[3]
    hook(pc,name..'_call',function(r)
      local c=outer();eq(c.stage,3,'special_stage');outer_state(c,r);eq(c.special_counts[name],0,'duplicate_special_call');require_(c.pending_special==nil,'nested_special_call')
      c.pending_special={name=name,return_pc=ret};announce('native_special_call',{side=c.side,helper=name})
    end)
    hook(ret,name..'_return',function(r)
      local c=outer();require_(c.pending_special and c.pending_special.name==name and c.pending_special.return_pc==ret,'unpaired_special_return')
      outer_state(c,r);eq(r.v0,0,'unsupported_special_result:'..name);c.pending_special=nil;c.special_counts[name]=c.special_counts[name]+1
      announce('native_special_neutral',{side=c.side,helper=name,value=r.v0})
    end)
  end
  for _,row in ipairs({{0x8009534C,'linked_builder'},{0x80095460,'barrier_jump_table'}}) do local name=row[2];hook(row[1],name,function() error('unsupported_outer_path:'..name,0) end) end
  -- Decode required store operand semantics separately from identity equality.
  local function require_store(pc,offset)
    local w=cfg.code_words[pc]
    require_(floor(w/2^26)==41 and floor(w/2^21)%32==19 and floor(w/2^16)%32==18 and w%65536==offset,'wrong_result_store_semantics')
  end
  require_store(0x80095758,4);require_store(0x8009575C,2)
  hook(0x80095758,'pre_result_store',function(r)
    local c=outer();eq(c.stage,6,'incomplete_outer_resolution');require_(not c.pre_store_seen,'duplicate_result_producer');outer_state(c,r)
    raw_profile();verify_tables();source_stats(c);descriptors();require_(c.pending_special==nil,'pending_special_before_result')
    eq(read(c.result+2,2),0,'unexpected_previous_primary_result');eq(read(c.result+4,2),0,'unexpected_previous_secondary_result')
    c.pre_store_seen=true;announce('native_result_accepted_before_store',{side=c.side,amount=r.s2,flags=c.flags,address=c.result})
  end)
  hook(0x8009575C,'between_result_stores',function(r)
    local c=outer();require_(c.pre_store_seen and not c.first_store_seen,'unpaired_first_result_store');outer_state(c,r)
    eq(read(c.result+4,2),c.expected,'first_result_store_value');eq(read(c.result+2,2),0,'primary_result_written_early');c.first_store_seen=true
  end)
  hook(0x80095760,'after_result_stores',function(r)
    local c=outer();require_(c.first_store_seen,'unpaired_second_result_store');outer_state(c,r)
    eq(read(c.result+2,2),c.expected,'second_result_store_value');eq(read(c.result+4,2),c.expected,'secondary_result_changed')
    eq(state.completed_count,c.side,'result_direction_order');state.completed_count=state.completed_count+1;state.outer=nil
    announce('native_result_stored',{side=c.side,amount=c.expected,flags=c.flags,address=c.result})
  end)
  hook(0x800957A8,'pre_original_commit',function()
    verify_code();require_(state.current==nil and state.outer==nil,'pending_calculation_at_commit')
    eq(state.actual_count,2,'actual_count_before_commit');eq(state.sfc_count,2,'sfc_count_before_commit');eq(state.completed_count,2,'result_count_before_commit');eq(state.commit_count,0,'second_original_commit')
    for side=0,1 do local c=side_info(side);result_flags(c);eq(read(c.result+2,2),c.expected,'primary_result_before_commit');eq(read(c.result+4,2),0,'display_result_not_consumed_before_commit') end
    raw_profile();verify_tables();for side=0,1 do source_stats(side_info(side)) end;descriptors();state.commit_count=1;announce('native_original_commit_accepted',{expected_enemy_hp=443,expected_gm_hp=575,expected_enemy_en=91,expected_gm_en=80,expected_gm_ammo=7})
  end)
  listeners[#listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function()
    local ok,why=pcall(function()
      if active then reject('unexpected_snapshot_reload') else active=true;announce('native_snapshot_ready',{}) end
    end)
    if not ok then reject(why) end
  end)
  local handle={}
  function handle.summary() return copy(state) end
  function handle.is_stopped() return state.stopped end
  function handle.check_complete()
    require_(not state.stopped and state.current==nil and state.outer==nil,'native_incomplete_at_map')
    eq(state.actual_count,2,'final_actual_count');eq(state.completed_count,2,'final_result_count')
    eq(state.sfc_count,2,'final_sfc_count');eq(state.commit_count,1,'final_commit_count')
    verify_code();verify_tables();for side=0,1 do source_stats(side_info(side)) end
    return true
  end
  function handle.is_ready() return active end
  handles.owner=handle
  announce('native_observer_armed',{read_only_guest=true,active=active,internal_pcs=copy(internal),restored_host_state=cfg.previous_state~=nil})
  return handle
end
return M
