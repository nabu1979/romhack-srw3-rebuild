-- SPDX-License-Identifier: MIT
-- Same-build Redux 396/OpenBIOS, one bounded naturally reached battle.
-- Only debugger execution hooks and read access touch CPU/RAM. Snapshot load and
-- controller replay reproduce the already-authorized run; no game function call.
local M={}
function M.install(cfg,outer_emit,outer_stop)
local C = dofile(assert(cfg.contract_path, 'contract_path required'))
local regs, mem = PCSX.getRegisters(), PCSX.getMemoryAsFile()
local function integer(v) return C.integer(v) end
assert(integer(cfg.frames) and cfg.frames > 0 and cfg.frames <= 36000, 'frames must be 1..36000')
assert(integer(cfg.event_cap) and cfg.event_cap >= 32 and cfg.event_cap <= 200000, 'event_cap must be 32..200000')
assert(cfg.expected_commit_count==nil or cfg.expected_commit_count==0 or cfg.expected_commit_count==1, 'expected_commit_count must be 0 or 1')
local expected_commits = cfg.expected_commit_count==nil and 1 or cfg.expected_commit_count
assert(cfg.coldboot==true and cfg.snapshot==nil,'coldboot resource observation required')
assert(type(cfg.code_words) == 'table', 'verified code_words required')
assert(cfg.raw_index_width == 1, 'original UNIT+2 must use verified u8')
assert(type(cfg.provenance) == 'table' and cfg.provenance.redux_build == '396' and cfg.provenance.bios == 'OpenBIOS', 'same-build provenance required')
local names = {'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local frame, seq, tick, ready, done = 0, 0, 0, false, false
local commit_id, helper_id, iteration, in_commit = 0, 0, 0, false
local helper, count_call, pending_return = nil, nil, nil
local point_counts, store_counts, skip_join_counts = {}, {}, {}
local reject_count = 0
local bps, listeners = {}, {}
-- Hold strong references for the full observation lifetime.
resource_observer_handles = {breakpoints=bps, listeners=listeners}
local NULL = {}
local function json(value)
  if value == NULL or value == nil then return 'null' end
  if type(value) == 'table' then
    local parts = {}; for k,v in pairs(value) do parts[#parts+1] = json(tostring(k)) .. ':' .. json(v) end
    table.sort(parts); return '{' .. table.concat(parts, ',') .. '}'
  elseif type(value) == 'string' then
    return '"' .. value:gsub('[%z\1-\31\\"]', function(ch)
      if ch == '\\' then return '\\\\' elseif ch == '"' then return '\\"' end
      return string.format('\\u%04x', string.byte(ch))
    end) .. '"'
  elseif type(value) == 'number' then assert(value == value and value ~= math.huge and value ~= -math.huge); return string.format('%.0f', value)
  elseif type(value) == 'boolean' then return tostring(value) end
  error('unsupported_json_type:' .. type(value))
end
local function nullable(v) if v == nil then return NULL end; return v end
local read = C.new_reader(function(a, width)
  if width == 1 then return tonumber(mem:readU8At(a)) end
  if width == 2 then return tonumber(mem:readU16At(a)) end
  if width == 4 then return tonumber(mem:readU32At(a)) end
  error('unreachable_width')
end)
local pairer = C.new_pairer(read)
local function gprs()
  local out = {}; for _,name in ipairs(names) do out[name] = tonumber(regs.GPR.n[name]) end; return out
end
local function context() return tostring(commit_id) .. ':' .. tostring(iteration) .. ':' .. tostring(helper_id) end
local function emit(kind,data)
  if done then return end
  seq=seq+1;assert(seq<=cfg.event_cap,'resource_event_cap')
  local d=data or {};d.resource_seq=seq;d.resource_frame=frame;d.point_tick=tick
  d.commit_id=commit_id;d.helper_id=helper_id;d.iteration=iteration;d.in_commit=in_commit
  outer_emit('resource_'..kind,d)
end
local function invalid(where,reason,extra)
  reject_count=reject_count+1;done=true
  outer_stop('resource_contract_reject',{where=where,error=reason,detail=extra})
  error('resource_abort:'..tostring(reason),0)
end
local function read_field(out, key, a, width)
  local v,e = read(a,width); out[key]=nullable(v)
  if e then out.errors=out.errors or {}; out.errors[key]=e end
  return v
end
local function pointers()
  local p={}; read_field(p,'units',0x8013BD28,4); read_field(p,'raw',0x8013BD34,4); read_field(p,'state',0x8013BD3C,4)
  return p
end
local function snapshot()
  local out={pointers=pointers(), actors={}, descriptors={}, results={}}
  for side=0,1 do
    local a=side==0 and 0x8013C110 or 0x8013C108
    local d={address=a,side=side};out.results[tostring(side)]=d
    read_field(d,'flags',a,2);read_field(d,'damage',a+2,2);read_field(d,'remaining',a+4,2)
  end
  local p=out.pointers
  for side=0,1 do
    local d={side=side}; out.actors[tostring(side)]=d
    local actor=read_field(d,'actor_byte',0x8013BFFC+side,1)
    local action=read_field(d,'action_byte',0x8013C0AC+side,1)
    d.weapon_slot=NULL
    if action==0xFB or action==0xFC or action==0xFD then d.action_kind='nonweapon'
    elseif action and action<128 then d.action_kind='weapon_slot'; d.weapon_slot=action
    else d.action_kind='unclassified_action_byte' end
    d.unit_index_low7 = actor and actor%128 or NULL
    if actor then
      local row,e=C.unit_row(read,p.units,p.raw,actor%128,cfg.raw_index_width)
      d.row=nullable(row); d.row_error=nullable(e)
      d.row_basis='actor_byte low 7 bits; preserve actor_byte separately'
    end
  end
  for i,expected in ipairs({0x8015A428,0x801557C0,0x8015D948,0x80156278}) do
    local d={table_address=0x80052818+(i-1)*4,expected_pointer=expected,
      role=(i==1 or i==3) and 'primary' or 'secondary', side=math.floor((i-1)/2)}
    out.descriptors[tostring(i-1)]=d
    local a=read_field(d,'pointer',d.table_address,4)
    d.pointer_matches=a==expected
    if a==expected then read_field(d,'total_en_u16',a+0x16,2); read_field(d,'extra_en_u8',a+0x1A,1)
    else d.error='descriptor_pointer_mismatch'; d.total_en_u16=NULL; d.extra_en_u8=NULL end
  end
  if helper then out.current_helper=helper end
  return out
end
local function helper_snapshot(r)
  local p=pointers(); local index=C.low7(r.a0); local slot=C.low7(r.a1)
  local row,e=C.unit_row(read,p.units,p.raw,index,cfg.raw_index_width)
  return {id=helper_id,entry_a0=r.a0,entry_a1=r.a1,unit_index=nullable(index),weapon_slot=nullable(slot),
    flag80=(r.a1%256)>=128,entry_ra=r.ra,entry_sp=r.sp,entry_tick=tick,
    mapped_index=NULL,map_entry=NULL,ammo_address=NULL,ammo_before=NULL,managed=NULL,
    row=nullable(row),row_error=nullable(e),pointers=p,commit_id=commit_id,
    count_call=nullable(count_call),mapping_seen=false}
end
local function ownership(r)
  return {s1_loop=r.s1,s3_other_side=r.s3,s4_original_pointer=r.s4,s7_resolved_pointer=r.s7,sp=r.sp,
    helper=helper and {id=helper.id,unit_index=helper.unit_index,weapon_slot=helper.weapon_slot,
      map_entry=helper.map_entry,mapped_index=helper.mapped_index,ammo_address=helper.ammo_address,
      entry_ra=helper.entry_ra,entry_sp=helper.entry_sp} or NULL}
end
local function record_point(p)
  if not ready or done then return true end
  tick=tick+1; point_counts[p.label]=(point_counts[p.label] or 0)+1
  local orphan=pairer.invalidate('intervening_exec_point'); if orphan then invalid(p.label,orphan.error,orphan.pre) end
  local r=gprs()
  if p.label=='commit_entry' then
    if commit_id >= 1 then
      invalid(p.label,'second_battle_commit_outside_scope');return true
    end
    if in_commit then invalid(p.label,'nested_or_unclosed_commit') end
    commit_id=commit_id+1; iteration=0; helper=nil; count_call=nil; pending_return=nil; in_commit=true
  elseif p.label=='commit_loop' then
    iteration=iteration+1; helper=nil; count_call=nil
    if iteration>2 then invalid(p.label,'third_commit_iteration');return true end
  elseif p.label=='helper_entry' then
    helper_id=helper_id+1; helper=helper_snapshot(r)
    if count_call then
      local expected_a1=count_call.a1+(count_call.a1%256<128 and 128 or 0)
      helper.count_call_matches=(count_call.expected_a0==r.a0 and expected_a1==r.a1 and helper.flag80 and r.ra==count_call.expected_ra and r.sp==count_call.sp)
      if not helper.count_call_matches then invalid(p.label,'count_call_arguments_or_ra_mismatch',helper) end
    end
    count_call=nil
  elseif p.label=='helper_mapping' then
    if not helper or helper.mapping_seen then invalid(p.label,'missing_or_stale_helper_entry')
    else
      helper.mapping_seen=true
      local mapped,e=read(r.s0,1); helper.map_entry=r.s0; helper.mapped_index=nullable(mapped); helper.mapping_error=nullable(e)
      local current=pointers()
      if mapped==nil then
        invalid(p.label,'mapped_index_read_failed',{address=r.s0,read_error=nullable(e)})
      elseif current.state~=helper.pointers.state or current.units~=helper.pointers.units or current.raw~=helper.pointers.raw then
        helper.mapping_error='pointer_changed_since_helper_entry'; invalid(p.label,helper.mapping_error)
      elseif mapped==0xFF then
        helper.managed=false;helper.ammo_address=NULL;helper.ammo_before=NULL
        helper.mapping_error=NULL;helper.mapping_note='known_unmanaged_sentinel_no_ammo_count'
      elseif mapped then
        helper.managed=mapped<18
        local a,ae=C.ammo_address(current.state,helper.unit_index,mapped)
        helper.ammo_address=nullable(a);helper.mapping_error=nullable(ae)
        if a then
          local v,ve=read(a,1); helper.ammo_before=nullable(v);helper.ammo_error=nullable(ve)
          if v==nil then invalid(p.label,'ammo_before_read_failed',{address=a,read_error=nullable(ve)}) end
        end
        if ae then invalid(p.label,ae,{mapped_index=mapped}) end
      end
    end
  elseif p.label=='commit_count_call_pre_delay' then
    local expected_a0,e=read(r.s4,1)
    count_call={pre_a0=r.a0,expected_a0=nullable(expected_a0),expected_a0_address=r.s4,expected_a0_error=nullable(e),
      a1=r.a1,expected_ra=p.pc+8,tick=tick,sp=r.sp,iteration=iteration,
      note='a0 may still be old under the preceding LBU load delay; expected_a0 reads its verified s4 source. a1 is before ORI delay slot.'}
    if expected_a0==nil then invalid(p.label,'count_call_unit_read_failed',{address=r.s4,read_error=nullable(e)}) end
  elseif p.label=='commit_iteration_tail' then
    helper=nil; count_call=nil
  elseif p.label=='commit_body_end' then
    pending_return={ra=r.ra,sp=r.sp,tick=tick}
  elseif p.label=='commit_return_instruction' then
    if not in_commit or not pending_return then invalid(p.label,'return_without_body_end') end
    -- This is BEFORE jr ra, not proof the return has executed or the map is visible.
    in_commit=false; helper=nil; count_call=nil; pending_return=nil
  end
  emit('exec_point',{label=p.label,ordinal=point_counts[p.label],gpr=r,ownership=ownership(r),state=snapshot(),
    timing=p.label=='commit_return_instruction' and 'before_jr_ra_not_map_return' or 'before_instruction'})
  return true
end
local diagnostic_store_seen={}
local function pre_store(s)
  if not ready or done then return true end
  tick=tick+1; point_counts[s.label..'_pre']=(point_counts[s.label..'_pre'] or 0)+1
  local r=gprs(); local address=r[s.base]+s.offset
  -- Fixed diagnostic store gate, BEFORE the original writer instruction.
  -- Only the original guest writer is allowed to perform the observed store.
  local expected=nil
  if s.label=='commit_hp' then
    expected=iteration==1 and {0x8019AD4C,900,575} or iteration==2 and {0x8019AED2,800,443} or nil
  elseif s.label=='primary_en' or s.label=='secondary_en' then
    expected=iteration==1 and {0x8019AD4E,80,80} or iteration==2 and {0x8019AED4,91,91} or nil
  elseif s.label=='ammo' and iteration==2 then expected={0x8019BB49,8,7} end
  local key=s.label..':'..tostring(iteration)
  local before=read(address,s.width)
  if not in_commit or commit_id~=1 or not expected or diagnostic_store_seen[key] or
     address~=expected[1] or before~=expected[2] or r.v0%(2^(8*s.width))~=expected[3] then
    invalid(s.label,'fixed_diagnostic_writer_mismatch',{address=address,before=nullable(before),source=r.v0,iteration=iteration})
    return true
  end
  diagnostic_store_seen[key]=true
  if helper and s.label=='helper_en' then helper.helper_en_store_seen=true end
  local owned=ownership(r)
  if s.width==2 then
    local rawrow,rawerror=C.bytes(read,r[s.base],30)
    owned.target_raw_address=r[s.base];owned.target_raw_bytes=nullable(rawrow);owned.target_raw_error=nullable(rawerror)
  end
  if s.label=='ammo' then
    local live=pointers()
    local mapped=helper and type(helper.map_entry)=='number' and read(helper.map_entry,1) or nil
    owned.mapping_valid=helper~=nil and helper.mapping_seen and not helper.ammo_store_seen and type(helper.ammo_address)=='number' and address==helper.ammo_address
      and live.units==helper.pointers.units and live.raw==helper.pointers.raw and live.state==helper.pointers.state and mapped==helper.mapped_index
    if helper then helper.ammo_store_seen=true end
    if not owned.mapping_valid then invalid(s.label,'missing_or_mismatched_ammo_mapping',{actual_address=address,helper=nullable(helper)}) end
  end
  local pre,e,stale=pairer.pre(s,{pc=tonumber(regs.pc),address=address,width=s.width,value=r.v0,
    context=context(),frame=frame,tick=tick,owner=owned})
  if not pre then invalid(s.label,e,stale); return true end
  emit('pre_store',{store=pre,gpr=r,state=snapshot(),timing='before_exact_store_instruction'})
  return true
end
local function post_store(s)
  if not ready or done then return true end
  tick=tick+1; point_counts[s.label..'_post']=(point_counts[s.label..'_post'] or 0)+1
  local p=pairer.pending()
  if helper and s.label=='ammo' then
    local flag=tonumber(regs.GPR.n.s4)
    helper.en_gate_at_ammo_join={pc=s.post_pc,s4=flag,nonzero=flag~=0,note='before verified BNE s4,zero to helper EN shared join'}
  end
  if not p and helper then
    local reason=nil
    if s.label=='ammo' and helper.mapping_seen and helper.managed==false and helper.mapped_index==0xFF and not helper.ammo_store_seen then
      reason='unmanaged_ff_bypasses_ammo_store'
    elseif s.label=='helper_en' and helper.flag80==true and helper.en_gate_at_ammo_join and helper.en_gate_at_ammo_join.nonzero==true and not helper.helper_en_store_seen then
      reason='flag80_bypasses_helper_en_store'
    end
    helper.skip_joins=helper.skip_joins or {}
    if reason and not helper.skip_joins[s.label] then
      helper.skip_joins[s.label]=true;skip_join_counts[s.label]=(skip_join_counts[s.label] or 0)+1
      emit('skip_store_join',{label=s.label,reason=reason,gpr=gprs(),state=snapshot(),timing='shared_successor_join_without_store'})
      return true
    end
  end
  local post,e,stale=pairer.post({pc=tonumber(regs.pc),address=p and p.address or nil,width=s.width,
    context=context(),frame=frame,tick=tick})
  if not post then invalid(s.label,e,stale); return true end
  store_counts[s.label]=store_counts[s.label] or {paired=0,same_value=0,changing=0,unexpected_post_value=0}
  local c=store_counts[s.label];c.paired=c.paired+1;c[post.classification]=c[post.classification]+1
  emit('post_store',{store=post,gpr=gprs(),state=snapshot(),timing='at_verified_successor_before_its_instruction'})
  if not post.expected_matches then invalid(s.label,'store_result_not_expected',post) end
  return true
end
local required={}
local function install(pc,label,fn)
  assert(not required[pc], 'duplicate exec point')
  required[pc]=true
  assert(integer(cfg.code_words[pc]),string.format('missing verified instruction word for %08X',pc))
  bps[#bps+1]=PCSX.addBreakpoint(pc,'Exec',4,'resource_'..label,function(...)
    if done or not ready then return true end
    local args={...};local ok,why=pcall(function() return fn((table.unpack or unpack)(args)) end)
    if not ok then done=true;outer_stop('resource_callback_exception',{error=tostring(why),label=label}) end
    return true
  end)
end
for _,p in ipairs(C.points) do local point=p; install(point.pc,point.label,function() return record_point(point) end) end
for _,s in ipairs(C.stores) do local store=s
  install(store.pc,store.label..'_pre',function() return pre_store(store) end)
  install(store.post_pc,store.label..'_post',function() return post_store(store) end)
end
for _,pc in ipairs({0x80095A90,0x80095A98,0x80095DA8}) do
  assert(integer(cfg.code_words[pc]),string.format('missing verified load/delay-slot word for %08X',pc));required[pc]=true
end
local function verify_build()
  for pc in pairs(required) do
    local actual,e=read(pc,4)
    if actual~=cfg.code_words[pc] then invalid('code_words','wrong_build_or_instruction',{address=pc,expected=cfg.code_words[pc],actual=nullable(actual),read_error=nullable(e)}); return false end
  end
  -- Verify store op/base/source/immediate too, independently of supplied words.
  local regno={v1=3,a0=4}
  for _,s in ipairs(C.stores) do
    local w=cfg.code_words[s.pc]; local op=math.floor(w/2^26)
    if op~=(s.width==1 and 40 or 41) or math.floor(w/2^21)%32~=regno[s.base] or math.floor(w/2^16)%32~=2 or w%65536~=s.offset then
      invalid('store_instruction','opcode_or_operands_mismatch',s); return false
    end
  end
  local ss=snapshot()
  for _,d in pairs(ss.descriptors) do if not d.pointer_matches then invalid('descriptor_table','stale_or_uninitialized_descriptor',d); return false end end
  return true
end
local handle={}
function handle.activate()
  assert(not ready and not done,'resource_activation_state')
  if not verify_build() then error('resource_build_gate',0) end
  ready=true;frame=0;emit('continuous_resource_ready',{state=snapshot()});return true
end
function handle.vsync() if ready and not done then frame=frame+1 end end
function handle.summary()
  return {ready=ready,done=done,commit_count=commit_id,in_commit=in_commit,helper_id=helper_id,
    point_counts=point_counts,store_counts=store_counts,skip_join_counts=skip_join_counts,
    rejection_count=reject_count,pending_pair=pairer.pending()~=nil,unconsumed_count_call=count_call~=nil}
end
function handle.check_complete()
  assert(ready and not done,'resource_not_active_or_stopped')
  local orphan=pairer.invalidate('observation_ended_before_post');if orphan then invalid('final',orphan.error,orphan.pre) end
  if commit_id~=1 or in_commit then invalid('final','missing_or_incomplete_single_commit') end
  if count_call~=nil or helper~=nil or pending_return~=nil then invalid('final','open_resource_context') end
  for _,key in ipairs({'commit_hp:1','primary_en:1','secondary_en:1','commit_hp:2','ammo:2','primary_en:2','secondary_en:2'}) do
    if not diagnostic_store_seen[key] then invalid('final','missing_fixed_writer',key) end
  end
  assert(reject_count==0,'resource_rejections')
  emit('window_complete',{state=snapshot(),summary=handle.summary()});return true
end
function handle.is_stopped() return done end
emit('observer_armed',{read_only_cpu=true,snapshot_required=false,event_cap=cfg.event_cap,required_exec_points=required})
resource_observer_handles.owner=handle
return handle
end
return M
