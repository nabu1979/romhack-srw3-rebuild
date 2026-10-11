-- SPDX-License-Identifier: MIT
local root=os.getenv('PS1_FINAL_BOUNDARY_ROOT')
if not root then error('Missing fixture root') end
local m=dofile(root..'/probe-cases.lua')
local memory=PCSX.getMemoryAsFile()
local regs=PCSX.getRegisters()
local file,e=io.open(root..'/probe.exe','rb');if not file then error(e) end
local fixture=file:read('*a');file:close()
local seen={}
local hits={}
local identity_checks=0
local outer_before=nil
local outer_finishes=0
local sfc_before=nil
local sfc_starts=0
local sfc_finishes=0
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local sfc_clobber={v0=true,v1=true,t0=true,t1=true}

bounded_breakpoints={}
local function fail(e) print('PS1 FINAL BOUNDARY ERROR '..tostring(e));PCSX.quit(3) end
local function verify_identity(full)
 for i,r in ipairs(m.identity_ranges) do
  if full or i<#m.identity_ranges then
   for address=r[1],r[2]-1 do
    if tonumber(memory:readU8At(address))~=fixture:byte(address-0x80010000+2049) then error('Loaded code identity mismatch') end
   end
  end
 end
 identity_checks=identity_checks+1
end
bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(m.sfc_entry,'Exec',4,'SFC candidate entry',function()
 local ok,err=pcall(function()
  if sfc_before then error('Overlapping SFC candidate call') end
  sfc_starts=sfc_starts+1;sfc_before={}
  for _,n in ipairs(names) do sfc_before[n]=tonumber(regs.GPR.n[n]) end
 end)
 if not ok then fail(err) end
 return true
end)
bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(m.sfc_exit,'Exec',4,'SFC candidate exit',function()
 local ok,err=pcall(function()
  if not sfc_before then error('SFC candidate exit without entry') end
  for _,n in ipairs(names) do
   if not sfc_clobber[n] and sfc_before[n]~=tonumber(regs.GPR.n[n]) then error('SFC register preservation failed: '..n) end
  end
  sfc_finishes=sfc_finishes+1;sfc_before=nil
 end)
 if not ok then fail(err) end
 return true
end)
for name,pc in pairs(m.stages) do
 bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(pc,'Exec',4,name,function()
  local ok,err=pcall(function()
   local index=tonumber(memory:readU32At(m.index))+1
   if not seen[index] then seen[index]={} end
   if seen[index][name] then error('Duplicate stage for case') end
   seen[index][name]=tonumber(name=='input' and regs.GPR.n.v0 or regs.GPR.n.s2)
   if name=='input' then
    if outer_before then error('Overlapping native postcore call') end
    outer_before=tonumber(memory:readU16At(0x801d4016));verify_identity(index==1)
   end
  end)
  if not ok then fail(err) end
  return true
 end)
end
bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(0x80095760,'Exec',4,'native postcore return',function()
 local ok,err=pcall(function()
  if outer_before==nil then error('Native exit without entry') end
  if tonumber(memory:readU16At(0x801d4016))~=outer_before then error('Native boundary wrote target HP') end
  if tonumber(memory:readU16At(m.result+6))~=0xa55a then error('Native result guard changed') end
  outer_before=nil;outer_finishes=outer_finishes+1
 end)
 if not ok then fail(err) end
 return true
end)
for _,a in ipairs(m.adapters) do
 hits[a.name]=0
 bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(a.pc,'Exec',4,a.name,function()
  hits[a.name]=hits[a.name]+1
  return true
 end)
end
for _,pc in ipairs(m.forbidden) do
 bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(pc,'Exec',4,'forbidden non-neutral path',function()
  fail('Non-neutral path reached: '..pc);return true
 end)
end
bounded_breakpoints[#bounded_breakpoints+1]=PCSX.addBreakpoint(m.done,'Exec',4,'boundary complete',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();verify_identity(true)
  if outer_before or outer_finishes~=m.count then error('Incomplete native postcore calls') end
  local rows={}
  for i=1,m.count do
   if not seen[i] then error('Missing case') end
   local fields={'"index":'..(i-1)}
   for name,_ in pairs(m.stages) do
    if seen[i][name]==nil then error('Missing stage') end
    fields[#fields+1]='"'..name..'":'..seen[i][name]
   end
   for j,name in ipairs({'tail_return','stored_primary','stored_secondary','result_flags'}) do
    fields[#fields+1]='"'..name..'":'..tonumber(memory:readU32At(m.out+(i-1)*16+(j-1)*4))
   end
   rows[#rows+1]='{'..table.concat(fields,',')..'}'
  end
  if sfc_before or sfc_starts~=m.sfc_count or sfc_finishes~=m.sfc_count then error("Incomplete SFC candidate calls") end
  local sfc={}
  for i=0,m.sfc_count-1 do
   sfc[#sfc+1]='{"index":'..i..',"damage":'..tonumber(memory:readU32At(m.sfc_out+i*8))..',"kill_flag":'..tonumber(memory:readU32At(m.sfc_out+i*8+4))..'}'
  end
  local hs={};for n,v in pairs(hits) do hs[#hs+1]='"'..n..'":'..v end
  local f,e=io.open(root..'/observed.json','w');if not f then error(e) end
  f:write('{"native_hp_unchanged":true,"native_result_guard_unchanged":true,"native_postcore_finishes":'..outer_finishes..',"sfc_candidate_registers_preserved":true,"sfc_candidate_starts":'..sfc_starts..',"runtime_code_identity_verified":true,"identity_checks":'..identity_checks..',"neutral_adapter_calls":{'..table.concat(hs,',')..'},"cases":['..table.concat(rows,',')..'],"sfc_cases":['..table.concat(sfc,',')..']}\n');f:close()
  print('PS1 FINAL BOUNDARY captured '..m.count..' cases');PCSX.quit(0)
 end)
 if not ok then fail(err) end
 return true
end)
