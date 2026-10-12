-- SPDX-License-Identifier: MIT
-- Pure uint32 model for the fixed OpenBIOS rand, without guest writes.
-- All operands are doubles intentionally; never compute seed*1103515245 directly.
local function step(seed)
  assert(type(seed)=='number' and seed>=0 and seed<4294967296 and seed==math.floor(seed),'uint32 seed required')
  local lo=seed%65536.0
  local hi=math.floor(seed/65536.0)
  local p=lo*20077.0+12345.0 -- 0x4E6D low multiplier + 0x3039
  local upper=(hi*20077.0+lo*16838.0+math.floor(p/65536.0))%65536.0 -- 0x41C6
  local result=upper*65536.0+p%65536.0
  return result,upper%32768.0
end
return {step=step}
