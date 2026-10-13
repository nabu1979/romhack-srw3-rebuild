-- SPDX-License-Identifier: MIT
-- Pure Lua 5.1-compatible, read-only contract. No PCSX, FFI, CPU calls, or writes.
local M = { VERSION = 1, RAM_START = 0x80000000, RAM_END = 0x80200000 }
local floor = math.floor
function M.integer(v) return type(v) == 'number' and v == v and v ~= math.huge and v ~= -math.huge and v == floor(v) end
function M.valid(a, n)
  return M.integer(a) and M.integer(n) and n > 0 and a >= M.RAM_START and a <= M.RAM_END - n
end
function M.address(base, index, stride, offset, width, limit)
  if not M.integer(index) or index < 0 or index >= limit then return nil, 'index_out_of_domain' end
  if not M.valid(base, 1) then return nil, 'base_outside_kseg0_ram' end
  local a = base + index * stride + offset
  if not M.valid(a, width) then return nil, 'address_outside_kseg0_ram' end
  return a
end
function M.new_reader(read)
  assert(type(read) == 'function', 'read(address,width) function required')
  return function(a, width)
    if width ~= 1 and width ~= 2 and width ~= 4 then return nil, 'unsupported_width' end
    if not M.valid(a, width) then return nil, 'read_outside_kseg0_ram' end
    if a % width ~= 0 then return nil, 'unaligned_read' end
    local ok, value = pcall(read, a, width)
    if not ok then return nil, 'read_failed:' .. tostring(value) end
    if not M.integer(value) or value < 0 or value >= 2 ^ (8 * width) then return nil, 'invalid_read_value' end
    return value
  end
end
function M.bytes(read, a, n)
  if not M.valid(a, n) then return nil, 'bytes_outside_kseg0_ram' end
  local result = {}
  for i = 0, n - 1 do
    local v, e = read(a + i, 1)
    if v == nil then return nil, e end
    result[tostring(i)] = v
  end
  return result
end
function M.unit_row(read, units, raw, index, raw_index_width)
  if raw_index_width ~= 1 then return nil, 'raw_index_width_not_verified' end
  local address, e = M.address(units, index, 16, 0, 16, 128)
  if not address then return nil, e end
  local raw_index, ie = read(address + 2, raw_index_width)
  if raw_index == nil then return nil, ie end
  -- Index representation domain is not an allocation-size claim.
  local raw_address, re = M.address(raw, raw_index, 30, 0, 30, 2 ^ (raw_index_width * 8))
  if not raw_address then return nil, re end
  local unit_bytes, ue = M.bytes(read, address, 16)
  if not unit_bytes then return nil, ue end
  local raw_bytes, be = M.bytes(read, raw_address, 30)
  if not raw_bytes then return nil, be end
  local robot, e0 = read(raw_address, 2)
  local pilot, e1 = read(raw_address + 16, 1)
  local hp, e2 = read(raw_address + 22, 2)
  local en, e3 = read(raw_address + 24, 2)
  if robot == nil or pilot == nil or hp == nil or en == nil then return nil, e0 or e1 or e2 or e3 end
  return {unit_index = index, unit_address = address, unit_bytes = unit_bytes,
    raw_index = raw_index, raw_index_width = raw_index_width, raw_address = raw_address,
    raw_bytes = raw_bytes, robot_id = robot, pilot_index = pilot, hp = hp, en = en}
end
function M.ammo_address(state, unit_index, mapped_index)
  if not M.integer(mapped_index) or mapped_index < 0 or mapped_index >= 18 then return nil, 'mapped_index_out_of_domain' end
  return M.address(state, unit_index, 18, 266 + mapped_index, 1, 128)
end
function M.low7(value)
  if not M.integer(value) or value < 0 or value >= 2^32 then return nil, 'invalid_register' end
  return value % 128
end
function M.new_pairer(read)
  local pending, serial = nil, 0
  local P = {}
  function P.pending() return pending end
  function P.invalidate(reason)
    local old = pending; pending = nil
    if old then return {error = reason or 'pending_invalidated', pre = old} end
  end
  function P.pre(spec, observed)
    if pending then local old = pending; pending = nil; return nil, 'unpaired_pre_store', old end
    if observed.pc ~= spec.pc then return nil, 'wrong_pre_pc' end
    if observed.width ~= spec.width then return nil, 'wrong_store_width' end
    if not M.valid(observed.address, spec.width) or observed.address % spec.width ~= 0 then return nil, 'invalid_store_address' end
    if not M.integer(observed.value) or observed.value < 0 or observed.value >= 2^32 then return nil, 'invalid_store_register' end
    local before, e = read(observed.address, spec.width)
    if before == nil then return nil, e end
    serial = serial + 1
    pending = {id = serial, label = spec.label, pc = spec.pc, post_pc = spec.post_pc,
      width = spec.width, address = observed.address, before = before,
      source_register = observed.value, expected = observed.value % (2 ^ (8 * spec.width)),
      context = observed.context, frame = observed.frame, tick = observed.tick, owner = observed.owner}
    return pending
  end
  function P.post(observed)
    if not pending then return nil, 'post_without_pre' end
    local p = pending; pending = nil
    if observed.pc ~= p.post_pc then return nil, 'wrong_post_pc', p end
    if observed.width ~= p.width then return nil, 'wrong_post_width', p end
    if observed.address ~= p.address then return nil, 'wrong_post_address', p end
    if observed.context ~= p.context then return nil, 'stale_pair_context', p end
    if observed.frame ~= p.frame then return nil, 'stale_pair_frame', p end
    if observed.tick ~= p.tick + 1 then return nil, 'nonadjacent_observed_pair', p end
    local after, e = read(p.address, p.width)
    if after == nil then return nil, e, p end
    return {id = p.id, label = p.label, pre_pc = p.pc, post_pc = p.post_pc,
      address = p.address, width = p.width, before = p.before, expected = p.expected, after = after,
      expected_matches = after == p.expected, changed = p.before ~= after,
      same_value_write = p.before == after and after == p.expected,
      delta = after - p.before, context = p.context, owner = p.owner,
      classification = after ~= p.expected and 'unexpected_post_value' or (p.before == after and 'same_value' or 'changing')}
  end
  return P
end
-- Store points and their source-verified next sequential instructions.
M.stores = {
  {label='ammo', pc=0x8007A068, post_pc=0x8007A06C, width=1, base='v1', offset=0},
  {label='helper_en', pc=0x8007A0A8, post_pc=0x8007A0AC, width=2, base='v1', offset=24},
  {label='commit_hp', pc=0x80095A64, post_pc=0x80095A68, width=2, base='v1', offset=22},
  {label='primary_en', pc=0x80095C0C, post_pc=0x80095C10, width=2, base='a0', offset=24},
  {label='secondary_en', pc=0x80095C4C, post_pc=0x80095C50, width=2, base='v1', offset=24}
}
M.points = {
  {pc=0x80079FC4, label='helper_entry'}, {pc=0x8007A02C, label='helper_mapping'},
  {pc=0x800957A8, label='commit_entry'}, {pc=0x800958D8, label='commit_loop'},
  {pc=0x80095A94, label='commit_count_call_pre_delay'},
  {pc=0x80095D20, label='commit_iteration_tail'},
  {pc=0x80095D78, label='commit_body_end'}, {pc=0x80095DA4, label='commit_return_instruction'},
  {pc=0x80095758, label='producer'}, {pc=0x80064578, label='normal_enqueue_entry'}
}
return M
