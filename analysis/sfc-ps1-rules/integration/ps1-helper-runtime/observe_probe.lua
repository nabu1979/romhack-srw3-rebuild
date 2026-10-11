-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local manifest=dofile(root..'/private/probe-cases.lua')
local memory=PCSX.getMemoryAsFile()
helper_done_bp=PCSX.addBreakpoint(manifest.done,'Exec',4,'bounded arithmetic helper tests',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator()
  local records={};local all=true
  for i,c in ipairs(manifest.cases) do
   local base=manifest.out+(i-1)*64
   local group=math.floor(c.offset/4)*4
   local shift=2^(8*(c.offset%4));local modulus=2^(8*c.width)
   local value=math.floor(tonumber(memory:readU32At(base+group))/shift)%modulus
   local guard=true
   for offset=0,60,4 do
    local expected=0xa5a5a5a5
    if offset==group then
     expected=expected-(math.floor(expected/shift)%modulus)*shift+c.expected*shift
    end
    guard=guard and tonumber(memory:readU32At(base+offset))==expected
   end
   local pass=value==c.expected and guard;all=all and pass
   records[#records+1]=string.format('{"name":"%s","base":%d,"delta":%d,"expected":%d,"observed":%d,"guard_bytes_match":%s,"pass":%s}',c.name,c.base,c.delta,c.expected,value,tostring(guard),tostring(pass))
  end
  local f=assert(io.open(root..'/results/runtime.json','w'))
  f:write('{"scope":"Original helper bytes, self-authored harness, independent Redux interpreter; retail entry not run","pc":'..tostring(tonumber(PCSX.getRegisters().pc))..',"all_pass":'..tostring(all)..',"cases":['..table.concat(records,',')..']}\n');f:close()
  print('HELPER PROBE all_pass='..tostring(all)..' cases='..#records)
  PCSX.quit(all and 0 or 2)
 end)
 if not ok then print('HELPER PROBE ERROR '..tostring(err));PCSX.quit(3) end
end)
