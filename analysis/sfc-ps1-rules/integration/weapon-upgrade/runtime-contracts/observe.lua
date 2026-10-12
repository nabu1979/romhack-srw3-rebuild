-- SPDX-License-Identifier: MIT
-- Observation only. The bootstrap owns all artificial state initialization.
local root=os.getenv('WEAPON_CONTRACT_ROOT');if not root then error('Missing fixture root') end
local m=dofile(root..'/probe-cases.lua')
local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters()
local f=assert(io.open(root..'/probe.exe','rb'));local fixture=f:read('*a');f:close()
local checks=0;local events={};local points={};local hits={};local active=-1;local machine_probes={}
contract_breakpoints={}
local function num(v)return tonumber(v) end
local function fail(e) print('WEAPON CONTRACT ERROR '..tostring(e));PCSX.quit(3) end
local function protect(fn)return function()local ok,e=pcall(fn);if not ok then fail(e) end;return true end end
local function add(pc,name,fn)contract_breakpoints[#contract_breakpoints+1]=PCSX.addBreakpoint(pc,'Exec',4,name,protect(fn)) end
local function identify()
 for _,r in ipairs(m.identity_ranges) do for p=r[1],r[2]-1 do
  if num(mem:readU8At(p))~=fixture:byte(p-0x80010000+2049) then error('Code identity mismatch at '..p) end
 end end
 checks=checks+1
end
local function hexbytes(p,n)local t={};for i=0,n-1 do t[#t+1]=string.format('%02x',num(mem:readU8At(p+i))) end;return table.concat(t) end
local function case()return num(mem:readU32At(m.index)) end
local function record(name)
 local c=case();if not hits[c+1] then hits[c+1]={} end
 hits[c+1][name]=(hits[c+1][name] or 0)+1
end
for name,pc in pairs({weapon_commit=0x800a9adc,weapon_money_low=0x800a9b5c,weapon_money_high=0x800a9b64,
 selected_stage_clear=0x800a9bc8,selected_stage_set=0x800a9bf8,linked_stage_clear=0x800a9e04,linked_stage_set=0x800a9e30,
 class_linked_stage=0x800a9d74,machine_commit=0x800a7e60,machine_money_low=0x800a7f00,machine_money_high=0x800a7f08,
 native_machine_cost=0x800a83bc,excluded_commit=0x80161000,builder_adapter=0x800b627c,sound_adapter=0x80056db8,
 machine_input=0x800a868c,machine_stage_store=0x800a87c8,
 vm_call=0x80069de0,vm_return=0x80069f18,choice=0x8006ae90,window_hide=0x8006a4b8,menu_visibility=0x8006b31c,
 menu_reset=0x8006a610,fade=0x800d9b48}) do add(pc,name,function()record(name) end) end
add(0x80069aac,'interpreter entry',function() if active<0 then identify() end;active=case() end)
add(0x80069ad4,'dispatch trace',function()
 events[#events+1]={index=case(),opcode=num(mem:readU32At(m.gp+0x28c)),argument_pointer=num(mem:readU32At(m.gp+0x288)),depth=num(mem:readU32At(m.gp+0x2a8))}
 if #events>100 then error('Bounded VM command budget exceeded') end
end)
for _,cp in ipairs(m.checkpoints) do add(cp.pc,'checkpoint',function()
 if case()~=cp.index then error('Case index mismatch') end
 local r={};for _,n in ipairs({'s0','s1','s2','s3','s4','s5','s6','s7','s8','gp','sp','ra'}) do r[n]=num(regs.GPR.n[n]) end
 points[#points+1]={index=cp.index,phase=cp.phase,registers=r,rows_hex=hexbytes(m.raw,116*30),state_hex=hexbytes(m.state,64),
  money=num(mem:readU16At(m.state+22))+65536*num(mem:readU8At(m.state+24)),
  vm_pointer=num(mem:readU32At(m.gp+0x288)),vm_opcode=num(mem:readU32At(m.gp+0x28c)),
  vm_depth=num(mem:readU32At(m.gp+0x2a8)),vm_state=num(mem:readU32At(m.gp+0x2b0)),
  vm_stack_first=num(mem:readU32At(0x80150d08)),vm_stack_guard=num(mem:readU32At(0x80150d0c)),
  vm_stack_previous_guard=num(mem:readU32At(0x80150d04)),vm_stack_second_guard=num(mem:readU32At(0x80150d10)),
  raw_before_guard=hexbytes(m.raw-16,16),raw_after_guard=hexbytes(m.raw+3480,16),
  state_before_guard=hexbytes(m.state-16,16),state_after_guard=hexbytes(m.state+64,16),
  window_flags=num(mem:readU32At(0x801548cc)),fade_flags=num(mem:readU32At(0x80155800)),
  stack_lower_guard=num(mem:readU32At(m.frame-0x1000)),stack_upper_guard=num(mem:readU32At(m.frame)),
  menu_first=num(mem:readU8At(0x80152660)),selection_first=num(mem:readU8At(0x80156168))}
end) end
for name,pc in pairs({before_input=0x800a868c,before_commit=0x800a7e60}) do add(pc,'machine stage observation',function()
 machine_probes[#machine_probes+1]={phase=name,index=case(),rows_hex=hexbytes(m.raw,116*30),state_hex=hexbytes(m.state,64),
  hp_stage=math.floor(num(mem:readU16At(m.raw+2))/8192)%8+8*(num(mem:readU16At(m.raw+4))%2)}
end) end
-- The class-based linked-row route and non-idle fade colour helper are outside this bounded fixture.
for _,pc in ipairs({0x800a9cc0,0x8005fa34,0x8007f2e8,0x800a9a08}) do add(pc,'forbidden unmodelled route',function()error('Unmodelled route '..pc) end) end
local function json(v)
 local t=type(v)
 if t=='number' then return tostring(v) elseif t=='boolean' then return v and 'true' or 'false'
 elseif t=='string' then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'
 elseif t=='table' then
  local a={};if #v>0 then for _,x in ipairs(v) do a[#a+1]=json(x) end;return '['..table.concat(a,',')..']' end
  for k,x in pairs(v) do a[#a+1]=json(tostring(k))..':'..json(x) end;return '{'..table.concat(a,',')..'}'
 else error('Unsupported JSON value') end
end
add(m.done,'complete',function()
 PCSX.pauseEmulator();identify()
 if #points~=#m.checkpoints then error('Missing checkpoints') end
 local f=assert(io.open(root..'/observed.json','w'));f:write(json({runtime_code_identity_verified=true,identity_checks=checks,points=points,events=events,hits=hits,machine_probes=machine_probes})..'\n');f:close()
 print('WEAPON CONTRACT captured '..#points..' checkpoints');PCSX.quit(0)
end)
