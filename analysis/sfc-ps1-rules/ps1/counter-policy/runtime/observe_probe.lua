-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local m=dofile(root..'/private/probe-cases.lua');local memory=PCSX.getMemoryAsFile()
policy_done_bp=PCSX.addBreakpoint(m.done,'Exec',4,'bounded original policy branches',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();local rows={};local all=true
  for i,c in ipairs(m.cases) do
   local base=m.out+(i-1)*20
   local value=tonumber(memory:readU32At(base))
   local unchanged=tonumber(memory:readU32At(base+4))==c.hp and tonumber(memory:readU32At(base+8))==c.max_hp and tonumber(memory:readU32At(base+12))==c.defender_level and tonumber(memory:readU32At(base+16))==c.attacker_level
   local pass=value==c.expected and unchanged;all=all and pass
   rows[#rows+1]=string.format('{"mode":%d,"hit_nonzero":%d,"damage":%d,"hp":%d,"max_hp":%d,"attacker_level":%d,"defender_level":%d,"special_gate":%d,"expected":%d,"observed":%d,"inputs_unchanged":%s,"pass":%s}',c.mode,c.hit_nonzero,c.damage,c.hp,c.max_hp,c.attacker_level,c.defender_level,c.special_gate,c.expected,value,tostring(unchanged),tostring(pass))
  end
  local guard=true
  for off=0,63 do
   local v=off%2==0 and 0x5a or 0xa5
   if off~=22 and off~=23 and off~=26 and off~=27 and tonumber(memory:readU8At(m.robot+off))~=v then guard=false end
   if off~=2 and tonumber(memory:readU8At(m.pilot+off))~=v then guard=false end
  end
  all=all and guard
  local f=assert(io.open(root..'/results/runtime.json','w'));f:write('{"scope":"Relocated byte-identical original mode1/mode2 post-calculation and level-only branch slices; own boundary return markers; not full policy/AI execution","pc":'..tonumber(PCSX.getRegisters().pc)..',"all_pass":'..tostring(all)..',"state_guards_unchanged":'..tostring(guard)..',"cases":['..table.concat(rows,',')..']}\n');f:close()
  print('POLICY PROBE pass='..tostring(all)..' cases='..#rows);PCSX.quit(all and 0 or 2)
 end)
 if not ok then print(tostring(err));PCSX.quit(3) end
 return true
end)
