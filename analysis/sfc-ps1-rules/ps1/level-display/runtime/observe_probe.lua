-- SPDX-License-Identifier: MIT
local root=assert(os.getenv('PS1_HELPER_PROBE_ROOT'));local m=dofile(root..'/private/probe-cases.lua');local memory=PCSX.getMemoryAsFile()
level_done_bp=PCSX.addBreakpoint(m.done,'Exec',4,'bounded level number output',function()
 local ok,err=pcall(function()
  PCSX.pauseEmulator();local rows={};local all=true
  for i,level in ipairs(m.levels) do
   local p=m.out+(i-1)*m.stride;local expected=tostring(level);local count=tonumber(memory:readU8At(p));local chars={};local bytes={};local guards=true
   for j=0,15 do bytes[#bytes+1]=tonumber(memory:readU8At(p+j)) end
   for j=1,math.min(count,15) do chars[#chars+1]=string.char(bytes[j+1]) end
   local digits=table.concat(chars)
   for j=#expected+1,15 do if bytes[j+1]~=0xa5 then guards=false end end
   local cursor=tonumber(memory:readU32At(p+16));local input=tonumber(memory:readU32At(p+20));local before=tonumber(memory:readU32At(p+24))
   local inputExpected=0xa500a5a5+level*0x10000
   local pass=count==#expected and digits==expected and cursor==m.ring+#expected and input==inputExpected and before==0xa5a5a5a5 and guards;all=all and pass
   rows[#rows+1]=string.format('{"effective_level":%d,"UI_digit_count":%d,"UI_digits":"%s","UI_cursor":%.0f,"input_word":%.0f,"outside_output_unchanged":%s,"pass":%s}',level,count,digits,cursor,input,tostring(before==0xa5a5a5a5 and guards),tostring(pass))
  end
  local f=assert(io.open(root..'/results/runtime.json','w'));f:write('{"scope":"Original six-word UI caller copy plus original number/decimal/glyph/ring routines; no full status screen execution","all_pass":'..tostring(all)..',"cases":['..table.concat(rows,',')..']}\n');f:close();print('LEVEL DISPLAY pass='..tostring(all));PCSX.quit(all and 0 or 2)
 end)
 if not ok then print(tostring(err));PCSX.quit(3) end
end)
