-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local m=dofile(root..'/private/probe-cases.lua');local memory=PCSX.getMemoryAsFile()
terrain_done_bp=PCSX.addBreakpoint(m.done,'Exec',4,'bounded terrain helper test',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();local rows={};local all=true
  for i,c in ipairs(m.cases) do
   local base=m.out+(i-1)*12
   local value=tonumber(memory:readU32At(base))
   local unchanged=tonumber(memory:readU32At(base+4))==c.robot_word and tonumber(memory:readU32At(base+8))==c.pilot_word
   local pass=value==c.expected and unchanged;all=all and pass
   rows[#rows+1]=string.format('{"mode":%d,"robot_rank":%d,"pilot_rank":%d,"other_robot_rank":%d,"other_pilot_rank":%d,"expected":%d,"observed":%d,"input_fields_unchanged":%s,"pass":%s}',c.mode,c.robot_rank,c.pilot_rank,c.other_robot_rank,c.other_pilot_rank,c.expected,value,tostring(unchanged),tostring(pass))
  end
  local f=assert(io.open(root..'/results/runtime.json','w'));f:write('{"scope":"Original terrain helper with explicit synthetic grade fields, param3=0, global modes 0/7/8/9; not whole battle execution","pc":'..tonumber(PCSX.getRegisters().pc)..',"all_pass":'..tostring(all)..',"cases":['..table.concat(rows,',')..']}\n');f:close()
  print('TERRAIN PROBE pass='..tostring(all)..' cases='..#rows);PCSX.quit(all and 0 or 2)
 end)
 if not ok then print(tostring(err));PCSX.quit(3) end
end)
