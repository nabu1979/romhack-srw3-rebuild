-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'))
local m=dofile(root..'/private/probe-cases.lua');local memory=PCSX.getMemoryAsFile()
entry_done_bp=PCSX.addBreakpoint(m.done,'Exec',4,'bounded original E8 select/call',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();local rows={};local all=true
  for i,c in ipairs(m.cases) do
   local p=m.out+(i-1)*m.stride
   local function r(o) return tonumber(memory:readU32At(p+o)) end
   local masked=c.flags-bit.band(c.flags,0xf00)
   local pass=r(0)==0x6002 and r(4)==m.selected and r(8)==64*0x1000000 and r(12)==m.script and r(16)==c.depth and r(20)==c.flags and r(24)==0xf000 and r(28)==m.selected and r(32)==m.selected and r(36)==c.depth+1 and r(40)==masked and r(44)==m.script+6 and r(48)==m.blockbase and r(52)==0xa540a5a5 and r(56)==0xa5a5a5a5
   all=all and pass
   rows[#rows+1]=string.format('{"selector":64,"initial_cached_selector":%d,"initial_flags":%.0f,"initial_depth":%d,"select_return":%d,"selected_pointer":%.0f,"select_kept_pc":%s,"select_kept_flags":%s,"cached_selector":%d,"call_return":%d,"call_pc":%.0f,"call_depth":%d,"call_flags":%.0f,"pushed_return_pointer":%.0f,"block_pointer_unchanged":%s,"selector_unchanged":%s,"next_stack_slot_unchanged":%s,"pass":%s}',c.cached,c.flags,c.depth,r(0),r(4),tostring(r(12)==m.script),tostring(r(20)==c.flags),math.floor(r(8)/0x1000000),r(24),r(32),r(36),r(40),r(44),tostring(r(48)==m.blockbase),tostring(r(52)==0xa540a5a5),tostring(r(56)==0xa5a5a5a5),tostring(pass))
  end
  local f=assert(io.open(root..'/results/runtime.json','w'));f:write('{"scope":"Original E8 handler and resolver at original addresses; six select/call pairs on a private copy of actual block64. Stops on return before any archive command executes.","all_pass":'..tostring(all)..',"cases":['..table.concat(rows,',')..']}\n');f:close();print('ENTRY SELECT/CALL pass='..tostring(all));PCSX.quit(all and 0 or 2)
 end)
 if not ok then print(tostring(err));PCSX.quit(3) end
end)
