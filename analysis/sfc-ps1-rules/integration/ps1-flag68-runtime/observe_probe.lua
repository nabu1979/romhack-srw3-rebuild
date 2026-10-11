-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local m=dofile(root..'/private/probe-cases.lua');local memory=PCSX.getMemoryAsFile()
flag_done_bp=PCSX.addBreakpoint(m.done,'Exec',4,'bounded original VM flag route',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();local rows={};local all=true
  for i,c in ipairs(m.cases) do
   local p=m.out+(i-1)*m.stride;local guards=true
   for j=0,255 do if j~=0xa8 and tonumber(memory:readU8At(p+j))~=0xa5 then guards=false end end
   local value=tonumber(memory:readU8At(p+0xa8));local got=tonumber(memory:readU32At(p+256))
   local expected_bit=math.floor(c.expected/8)%2*8
   local pc=tonumber(memory:readU32At(p+260));local op=tonumber(memory:readU32At(p+264));local step=tonumber(memory:readU32At(p+268))
   local pass=value==c.expected and got==expected_bit and pc==m.expected_pc and op==0 and step==0 and guards;all=all and pass
   rows[#rows+1]=string.format('{"flag_index":%d,"initial_byte":%d,"expected_byte":%d,"observed_byte":%d,"flag68_getter":%d,"next_script_pc":%d,"next_opcode":%d,"step_counter":%d,"other_state_bytes_unchanged":%s,"pass":%s}',c.index,c.initial,c.expected,value,got,pc,op,step,tostring(guards),tostring(pass))
  end
  local f=assert(io.open(root..'/results/runtime.json','w'));f:write('{"scope":"Original interpreter, D0 dispatcher, flag setter and getter; self-authored script; no scenario or menu execution","all_pass":'..tostring(all)..',"cases":['..table.concat(rows,',')..']}\n');f:close();print('FLAG VM PROBE pass='..tostring(all));PCSX.quit(all and 0 or 2)
 end)
 if not ok then print(tostring(err));PCSX.quit(3) end
end)
