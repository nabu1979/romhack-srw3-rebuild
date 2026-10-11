-- SPDX-License-Identifier: MIT
local root=os.getenv('PS1_DAMAGE_PROTOTYPE_ROOT')
if not root then error('Missing fixture root') end
local m=dofile(root..'/probe-cases.lua')
local memory=PCSX.getMemoryAsFile()
local regs=PCSX.getRegisters()
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
local clobber={v0=true,v1=true,a0=true,t0=true,t1=true,s1=true,s2=true}
local before=nil
local seen={}
local starts=0
local identity_checks=0
local file,e=io.open(root..'/probe.exe','rb');if not file then error(e) end
local fixture=file:read('*a');file:close()
local function verify_identity()
 for _,r in ipairs(m.identity_ranges) do
  for address=r[1],r[2]-1 do
   if tonumber(memory:readU8At(address))~=fixture:byte(address-0x80010000+2049) then error('Loaded code identity mismatch') end
  end
 end
 identity_checks=identity_checks+1
end
local function fail(e) print('DAMAGE PROTOTYPE ERROR '..tostring(e));PCSX.quit(3) end
local function gprs() local r={};for _,n in ipairs(names) do r[n]=tonumber(regs.GPR.n[n]) end;return r end
local function frame() local r={};for o=0,0x404,4 do r[#r+1]=tonumber(memory:readU32At(m.frame+o)) end;return r end
prototype_entry=PCSX.addBreakpoint(m.start,'Exec',4,'isolated damage input',function()
 local ok,err=pcall(function()
  if before then error('Entry before previous exit') end
  verify_identity()
  starts=starts+1
  before={index=tonumber(memory:readU32At(m.index)),gprs=gprs(),frame=frame(),cycles=tonumber(PCSX.getCPUCycles())}
 end)
 if not ok then fail(err) end
 return true
end)
prototype_core=PCSX.addBreakpoint(m.resume,'Exec',4,'isolated damage core output',function()
 local ok,err=pcall(function()
  if not before then error('Core exit without entry') end
  verify_identity()
  local after=gprs();local mem=frame();local changes={};local same=true
  for _,n in ipairs(names) do if not clobber[n] and after[n]~=before.gprs[n] then changes[#changes+1]='"'..n..'"' end end
  for i,v in ipairs(mem) do if v~=before.frame[i] then same=false end end
  local i=before.index
  if seen[i+1] then error('Duplicate case') end
  seen[i+1]='{"index":'..i..',"core":'..after.s1..',"s2":'..after.s2..',"frame_unchanged":'..tostring(same)..',"preserved_register_changes":['..table.concat(changes,',')..'],"interpreter_cycles":'..(tonumber(PCSX.getCPUCycles())-before.cycles)..'}'
  before=nil
 end)
 if not ok then fail(err) end
 return true
end)
prototype_done=PCSX.addBreakpoint(m.done,'Exec',4,'bounded damage prototype complete',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator()
  verify_identity()
  if before or starts~=m.count or #seen~=m.count then error('Incomplete case capture') end
  local tails={};for i=0,m.count-1 do tails[#tails+1]=tonumber(memory:readU32At(m.out+4*i)) end
  local flow={};for i,name in ipairs(m.flow_fields) do flow[#flow+1]='"'..name..'":'..tonumber(memory:readU32At(m.flow_out+4*(i-1))) end
  local f,e=io.open(root..'/observed.json','w');if not f then error(e) end
  f:write('{"scope":"Self-authored MIPS candidate, byte-identical original tail and consumption slices, synthetic prepared input; no natural game execution","pc":'..tonumber(regs.pc)..',"identity_checks":'..identity_checks..',"runtime_code_identity_verified":true,"starts":'..starts..',"cores":['..table.concat(seen,',')..'],"tail_returns":['..table.concat(tails,',')..'],"flow":{'..table.concat(flow,',')..'}}\n');f:close()
  print('DAMAGE PROTOTYPE captured '..starts..' cores and tails plus downstream flow');PCSX.quit(0)
 end)
 if not ok then fail(err) end
 return true
end)
