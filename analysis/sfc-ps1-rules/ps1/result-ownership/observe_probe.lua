-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_RESULT_OWNER_PROBE_ROOT'))
local m=dofile(root..'/probe-cases.lua')
local memory=PCSX.getMemoryAsFile()
result_ownership_done=PCSX.addBreakpoint(m.done,'Exec',4,'bounded result ownership slices',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator()
  local rows={}
  for i,c in ipairs(m.cases) do
   local fields={}
   for j,name in ipairs(m.fields) do
    fields[#fields+1]='"'..name..'":'..tonumber(memory:readU32At(m.out+(i-1)*m.stride+(j-1)*4))
   end
   rows[#rows+1]='{"name":"'..c.name..'","observed":{'..table.concat(fields,',')..'}}'
  end
  local f=assert(io.open(root..'/observed.json','w'))
  f:write('{"scope":"Already-decided D=30/D=0 result-consumption slices and one absorption consumer; not full battle execution","pc":'..tonumber(PCSX.getRegisters().pc)..',"cases":['..table.concat(rows,',')..']}\n')
  f:close(); print('RESULT OWNERSHIP captured cases='..#rows); PCSX.quit(0)
 end)
 if not ok then print(tostring(err)); PCSX.quit(3) end
 return true
end)
