-- SPDX-License-Identifier: MIT
-- Observes original code without substituting the scheduler or BIOS random service.
local ffi=require('ffi');local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local m=dofile(root..'/private/probe-cases.lua');local regs=PCSX.getRegisters()
local ram=ffi.cast('uint8_t*',PCSX.getMemPtr());local rows={};local current=nil
hit_scheduler_bps={}
local function snap()
 local a={};for i=-16,411 do a[#a+1]=tonumber(ram[m.table-0x80000000+i]) end;return a
end
local function vec(a)return '['..table.concat(a,',')..']' end
local function safe(f)
 local ok,e=pcall(f);if not ok then print('SCHEDULER PROBE ERROR '..tostring(e));PCSX.quit(3) end
 return true
end
hit_scheduler_bps[#hit_scheduler_bps+1]=PCSX.addBreakpoint(m.target,'Exec',4,'scheduler entry observer',function()
 return safe(function()
  local i=#rows+1;local c=assert(m.cases[i]);current={army=tonumber(regs.GPR.n.a0),rate=tonumber(regs.GPR.n.a1),before=snap(),random={}}
  assert(current.army==c.army and current.rate==c.rate);PCSX.resumeEmulator()
 end)
end)
for _,pc in ipairs(m.rand_returns) do
 hit_scheduler_bps[#hit_scheduler_bps+1]=PCSX.addBreakpoint(pc,'Exec',4,'original BIOS rand return observer',function()
  return safe(function()assert(current);current.random[#current.random+1]=tonumber(regs.GPR.n.v0);PCSX.resumeEmulator() end)
 end)
end
for i,c in ipairs(m.cases) do
 hit_scheduler_bps[#hit_scheduler_bps+1]=PCSX.addBreakpoint(c.return_pc,'Exec',4,'scheduler return observer',function()
  return safe(function()
   assert(current and #rows+1==i);current.observed=tonumber(regs.GPR.n.v0);current.after=snap();rows[#rows+1]=current;current=nil;PCSX.resumeEmulator()
  end)
 end)
end
hit_scheduler_bps[#hit_scheduler_bps+1]=PCSX.addBreakpoint(m.done,'Exec',4,'bounded scheduler probe complete',function()
 return safe(function()
  PCSX.pauseEmulator();assert(#rows==#m.cases);local out={}
  for i,r in ipairs(rows) do out[#out+1]='{"index":'..i..',"army":'..r.army..',"rate":'..r.rate..',"observed":'..r.observed..',"random_returns":'..vec(r.random)..',"before_with_guards":'..vec(r.before)..',"after_with_guards":'..vec(r.after)..'}' end
  local f=assert(io.open(root..'/results/observed.json','w'));f:write('{"scope":"Original scheduler/init and original BIOS rand thunk; OpenBIOS; original game entry not executed","calls":['..table.concat(out,',')..']}\n');f:close()
  print('SCHEDULER OBSERVED cases='..#rows);PCSX.quit(0)
 end)
end)
