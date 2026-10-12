-- SPDX-License-Identifier: MIT
-- Read-only observer. No host RAM/register writes, snapshots or PC control.
local root=os.getenv('PS1_LOADER_FIXTURE')
local m=dofile(root..'/manifest.lua')
local mem=PCSX.getMemoryAsFile()
local regs=PCSX.getRegisters()
local bit=require('bit')
local bps={};local active={};local returned={};local log={};local initial=nil;local handoff_result=nil;local flushes=0;local initialized=false;local starts=0
local metrics={instruction_observations=0,min_main_sp=0x80200000,non_main_sp_observations=0,non_main_sp_counts={},aux_dma_spans={},patch_stores=0,aux_cpu_stores=0,aux_dma_writes=0,aux_instructions=0,post_handoff_wrapper_instructions=0}
local keep={'ra','gp','a0','a1','s0','s1','s2','s3','s4','s5','s6','s7','s8','sp'}
local function g(r)return tonumber(regs.GPR.n[r])end
local function u32(a)return tonumber(mem:readU32At(a))end
local function sr()return tonumber(regs.CP0.r[12])end
local function json(v)
 if type(v)=='table' then
  local arr=#v>0;local x={}
  for k,a in pairs(v)do x[#x+1]=(arr and '' or '"'..tostring(k)..'":')..json(a)end
  return (arr and '['or'{')..table.concat(x,',')..(arr and ']'or'}')
 elseif type(v)=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'
 else return tostring(v)end
end
local function output(result,code)
 result.metrics=metrics;result.io=log;result.flushes=flushes;result.case=m.case;result.initial=initial;result.starts=starts
 local f,e=io.open(root..'/observed.json','w');if not f then error(e)end;f:write(json(result)..'\n');f:close();print('LOADER FIXTURE '..m.case..' '..(result.passed and 'PASS'or'FAIL'));PCSX.quit(code)
end
local function fail(e)output({passed=false,error=tostring(e)},3)end
local function add(pc,name,fn)
 bps[#bps+1]=PCSX.addBreakpoint(pc,'Exec',4,name,function()
  local ok,e=pcall(fn);if not ok then fail(e)end;return true
 end)
end
add(m.labels.entry,'wrapper entry',function()
 starts=starts+1;if starts~=1 then error('Repeated wrapper boot')end
 initial={sr=sr()};for _,r in ipairs(keep)do initial[r]=g(r)end
 if m.deep_observer then
  local function watch(address,kind,size,fn)
   bps[#bps+1]=PCSX.addBreakpoint(address,kind,size,'loader deep '..kind,function(a,n,c)
    local ok,e=pcall(fn,tonumber(a),tonumber(n),tostring(c));if not ok then fail(e)end;return true
   end)
  end
  local function instruction(a,n,c)
   metrics.instruction_observations=metrics.instruction_observations+1
   local sp=g('sp');local pc=tonumber(regs.pc)
   if sp>=0x80100000 and sp<=0x80200000 then
    metrics.min_main_sp=math.min(metrics.min_main_sp,sp)
    if sp<0x801f8000 then error('Bootstrap main stack crossed candidate lower bound')end
   else metrics.non_main_sp_observations=metrics.non_main_sp_observations+1;local key=string.format('%08x',sp);metrics.non_main_sp_counts[key]=(metrics.non_main_sp_counts[key]or 0)+1 end
   if pc>=0x801f6004 and pc<0x801f7004 then
    if not initialized or flushes<1 or pc>=0x801f6fc4 then error('Aux execution before init admission/outside code')end
    metrics.aux_instructions=metrics.aux_instructions+1
   end
   if handoff_result and pc>=0x801e8000 and pc<0x801e9000 then metrics.post_handoff_wrapper_instructions=metrics.post_handoff_wrapper_instructions+1;error('Temporary wrapper referenced after handoff')end
  end
  watch(0,'Exec',0x200000,instruction);watch(0xbfc00000,'Exec',0x80000,instruction)
  watch(m.contract.entry+0x400,'Write',44,function(a,n,c)
   if c~='Lua Breakpoint'then return end
   if not initialized or tonumber(regs.pc)~=m.labels.publish+16 then error('Unexpected CPU patch writer')end
   metrics.patch_stores=metrics.patch_stores+1
  end)
  watch(0x1f6004,'Write',4096,function(a,n,c)
   if c=='DMA channel 3 write'then
    if initialized then error('Aux DMA after initialization')end
    local address=bit.band(a,0x1fffff)
    if address<0x1f6004 or address+n>0x1f7004 then error('Aux DMA exceeds complete transfer owner')end
    metrics.aux_dma_spans[#metrics.aux_dma_spans+1]={address=address,bytes=n};metrics.aux_dma_writes=metrics.aux_dma_writes+1
   elseif c=='Lua Breakpoint'then
    local address=bit.band(a,0x1fffff);local pc=tonumber(regs.pc)
    if not initialized or address<0x1f6fc4 or address+n>0x1f7004 or pc<0x801f6004 or pc>=0x801f6fc4 then error('Unexpected aux CPU writer')end
    metrics.aux_cpu_stores=metrics.aux_cpu_stores+1
   else error('Unexpected aux write cause '..c)end
  end)
 end
 print('LOADER WRAPPER ENTERED')
end)
for _,kind in ipairs({'open','read','close','flush'})do
 add(m.labels[kind],'wrapper '..kind,function()
  if not initial then error('I/O before wrapper entry')end
  local ret=g('ra');if active[ret] then error('Overlapping wrapper call')end
  local event={kind=kind,return_pc=ret,a0=g('a0'),a1=g('a1'),a2=g('a2'),sr=sr()};active[ret]=event;log[#log+1]=event
  if kind=='flush'then flushes=flushes+1 end
  if not returned[ret]then
   returned[ret]=true
   add(ret,kind..' returned',function()
    local ev=active[ret];if not ev then error('Return without wrapper call')end;active[ret]=nil;ev.result=g('v0');ev.dma3_chcr=u32(0x1f8010b8);ev.sr_after=sr()
    if ev.kind=='read' and bit.band(ev.dma3_chcr,0x01000000)~=0 then error('Read returned with CD DMA still active')end
   end)
  end
 end)
end
add(m.labels.state_init,'dedicated init',function()
 if flushes~=1 then error('Missing pre-init FlushCache')end
 if bit.band(sr(),0x401)~=0 then error('Init outside critical section')end
 initialized=true
end)
add(m.labels.publish,'publish phase',function()
 if not initialized then error('Publish before init')end
 for i=0,15 do
  local expected=({[0]=0x53514b31,[3]=1,[15]=0x51cafe51})[i] or 0
  if u32(0x801f6fc4+4*i)~=expected then error('Incomplete state before publication')end
 end
end)
add(m.contract.entry,'target handoff',function()
 if not initial then error('Target entry without wrapper')end
 for _,r in ipairs(keep)do if initial[r]~=g(r)then error('Incoming register not restored '..r)end end
 if sr()~=initial.sr then error('Incoming CP0 SR not restored')end
 if next(active)then error('Outstanding wrapper BIOS call')end
 local success=m.case=='success'
 if initialized~=success then error('Incorrect success/fallback path')end
 for _,p in ipairs(m.contract.patches)do if u32(p[1])~=(success and p[3]or p[2])then error('Partial/wrong patch publication')end end
 if flushes~=(success and 2 or 1)then error('Wrong FlushCache count')end
 local opens,closes,reads=0,0,{}
 for _,e in ipairs(log)do
  if e.kind=='open' and e.result<0x80000000 then opens=opens+1 end
  if e.kind=='close'then closes=closes+1 end
  if e.kind=='read'then reads[#reads+1]={requested=e.a2,returned=e.result,cd_dma_idle=bit.band(e.dma3_chcr,0x01000000)==0}end
 end
 if opens~=closes then error('FD cleanup mismatch')end
 local final={sr=sr()};for _,r in ipairs(keep)do final[r]=g(r)end
 handoff_result={passed=true,target_entered=true,initialized=initialized,registers_preserved=true,sr_preserved=true,final=final,patch_words=(success and 11 or 0),opens=opens,closes=closes,reads=reads}
end)
add(m.target_done,'target own-code completion',function()
 if not handoff_result or u32(m.contract.entry+0x300)~=0x600df00d then error('Target did not execute its own completion code')end
 if m.deep_observer and metrics.patch_stores~=(m.case=='success' and 11 or 0)then error('Observed CPU publication count')end
 handoff_result.target_code_completed=true;output(handoff_result,0)
end)
add(m.labels.diagnostic_stop,'diagnostic target stop',function()
 if m.case=='success' or m.case=='missing_aux' or m.case=='short_aux' or m.case=='corrupt_aux'then error('Unexpected target diagnostic stop')end
 if initialized or flushes~=0 then error('Invalid target published or handed off')end
 if next(active)then error('Outstanding BIOS call at stop')end
 local opens,closes=0,0
 for _,e in ipairs(log)do if e.kind=='open' and e.result<0x80000000 then opens=opens+1 end;if e.kind=='close'then closes=closes+1 end end
 if opens~=closes then error('FD cleanup at diagnostic stop')end
 output({passed=true,target_entered=false,initialized=false,diagnostic_stop=true,opens=opens,closes=closes},0)
end)
print('LOADER OBSERVER READY '..m.case)
