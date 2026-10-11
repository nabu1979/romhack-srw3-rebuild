-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local m=dofile(root..'/private/probe-cases.lua');local memory=PCSX.getMemoryAsFile()
counter_done_bp=PCSX.addBreakpoint(m.done,'Exec',4,'bounded original counter decision',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();local rows={};local all=true
  for i,c in ipairs(m.cases) do
   local base=m.out+(i-1)*12
   local value=tonumber(memory:readU32At(base))
   local unchanged=tonumber(memory:readU32At(base+4))==c.hp
   local stack=tonumber(memory:readU32At(base+8))==m.stack
   local pass=value==c.expected and unchanged and stack;all=all and pass
   rows[#rows+1]=string.format('{"half_hit":%d,"half_damage":%d,"hp":%d,"expected":%d,"observed":%d,"hp_unchanged":%s,"stack_restored":%s,"pass":%s}',c.half_hit,c.half_damage,c.hp,c.expected,value,tostring(unchanged),tostring(stack),tostring(pass))
  end
  local hitrows={}
  for i,c in ipairs(m.hitcases) do
   local base=m.hitout+(i-1)*12
   local value=tonumber(memory:readU32At(base))
   local unchanged=tonumber(memory:readU32At(base+4))==c.spirit
   local stack=tonumber(memory:readU32At(base+8))==m.stack
   local pass=value==c.expected and unchanged and stack;all=all and pass
   hitrows[#hitrows+1]=string.format('{"raw_hit":%d,"evade":%d,"spirit":%d,"expected":%d,"observed":%d,"spirit_unchanged":%s,"stack_restored":%s,"pass":%s}',c.raw_hit,c.evade,c.spirit,c.expected,value,tostring(unchanged),tostring(stack),tostring(pass))
  end
  local guard=true
  for off=0,63 do
   if off~=22 and off~=23 then
    local expected=off%2==0 and 0x5a or 0xa5
    if tonumber(memory:readU8At(m.state+off))~=expected then guard=false end
   end
  end
  local pointer=tonumber(memory:readU32At(0x8013bd2c))==m.state
  all=all and guard and pointer
  local f=assert(io.open(root..'/results/runtime.json','w'));f:write('{"scope":"Original decision block 8007C69C..8007C72C and hit tail8007B500..8007B594; synthetic boundary inputs, not full AI or combat execution","pc":'..tonumber(PCSX.getRegisters().pc)..',"all_pass":'..tostring(all)..',"state_guard_unchanged":'..tostring(guard)..',"input_pointer_unchanged":'..tostring(pointer)..',"cases":['..table.concat(rows,',')..'],"hit_tail_cases":['..table.concat(hitrows,',')..']}\n');f:close()
  print('COUNTER PROBE pass='..tostring(all)..' cases='..#rows..' hit_tail_cases='..#hitrows);PCSX.quit(all and 0 or 2)
 end)
 if not ok then print(tostring(err));PCSX.quit(3) end
 return true
end)
