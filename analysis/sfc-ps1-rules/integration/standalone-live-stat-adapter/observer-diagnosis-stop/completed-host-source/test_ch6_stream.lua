-- SPDX-License-Identifier: MIT
-- Finite extension of the existing combined fixture, using unchanged modules.
local base=assert(os.getenv('PHASE76_SOURCE'))
local f=assert(io.open(base..'/test_combined_install.lua','rb'));local source=f:read('*a');f:close()
local marker="fire('ExecutionFlow::Reset');check(h.is_stopped() and pauses>=1 and quits>=1,'reset stops combined observers')"
local at=assert(source:find(marker,1,true));source=source:sub(1,at-1)
-- Keep original short-stream checks unchanged; bound only fixture log retention
-- during the synthetic stream. Actual raw_emit still serializes every record.
local before="local env=setmetatable({PCSX=real,os="
local prefix=[[local longstream=false
local stats={calls=0,raw_lines=0,io_depth_min=1000000,io_depth_max=0,reentries=0,traces={},summary_checks=0}
local mode=os.getenv('PHASE83_MODE')or'normal'
local reentering=false
local function io_observe(path,s)
 if not longstream or path~=cfg.output..'/events.jsonl'then return end
 stats.raw_lines=stats.raw_lines+1
 if stats.raw_lines%1000==0 then
  local depth=0;while debug.getinfo(depth+1,'f')do depth=depth+1 end
  stats.io_depth_min=math.min(stats.io_depth_min,depth);stats.io_depth_max=math.max(stats.io_depth_max,depth)
 end
 if mode=='io_failure'and stats.calls==11212 and not reentering then reentering=true;error('phase83_injected_write_failure',0)end
 if mode=='reentry'and stats.calls==11212 and not reentering then
  reentering=true;stats.reentries=stats.reentries+1;phase83_nested()
 end
end
]]
local pi,pj=assert(source:find(before,1,true));source=source:sub(1,pi-1)..prefix..before..source:sub(pj+1)
local old="write=function(_,s)files[path]=(mode=='ab'and(files[path]or'')or'')..s;return true end"
local new="write=function(_,s)io_observe(path,s);files[path]=(mode=='ab'and not longstream and(files[path]or'')or'')..s;return true end"
local i,j=assert(source:find(old,1,true));source=source:sub(1,i-1)..new..source:sub(j+1)
local mark='function env.dofile(path)'
local tracing=[[env.pcall=function(fn,...)
 return xpcall(fn,function(err)
  if longstream and #stats.traces<4 then stats.traces[#stats.traces+1]=debug.traceback(tostring(err),2)end
  return err
 end,...)
end
]]
i,j=assert(source:find(mark,1,true));source=source:sub(1,i-1)..tracing..source:sub(i)
source=source..[[
longstream=true
local retained_start=#owner_emits
local baseline=collectgarbage('count')
local samples={}
local function sample(i)
 collectgarbage('collect');local count=collectgarbage('count');samples[#samples+1]={call=i,kib=count}
 local s=h.summary();assert(not s.stopped and s.owner.mdec_epoch==4 and s.owner.mdec_total==8,'summary counters changed')
 stats.summary_checks=stats.summary_checks+1
end
function phase83_nested()
 -- Explicit one-level synthetic re-entry; never guest execution.
 local called=0
 for _,hook in ipairs(handles)do if hook.kind=='Write'and hook.pc==0x1f8010e8 then
  called=called+1;hook.callback(0x1f8010e8,4,'Lua Breakpoint')
 end end
 assert(called==1)
end
function phase83_step(i)
 stats.calls=i;put(0x1f8010e0,i%2==0 and 1563220 or 1563476);put(0x1f8010e4,0);put(0x1f8010e8,0x10000002)
 if mode=='bad_mode'and i==11212 then
  put(0x1f8010e4,4);sw(0x1f8010e8,0x11000003,0x801060d4)
 else sw(0x1f8010e8,0,0x801060d4)end
 -- Do not retain the complete event stream in the mock wrapper.
 while #owner_emits>retained_start do owner_emits[#owner_emits]=nil end
 if i%1000==0 then sample(i)end
end
function phase83_finish()
 if not h.is_stopped()then
  -- This explicit stop exercises summary serialization with a pending CH6 row.
  pcall(h.stop,'phase83_finite_host_endpoint')
 end
 assert(h.is_stopped()and pauses>=1 and quits>=1 and resumes==1 and inputs==0)
 local body=assert(files[cfg.output..'/stop.json'],'structured stop summary absent')
 assert(body:find('"dma_pending":',1,true)and body:find('"owner":',1,true),'stop omitted summaries')
 assert(files[cfg.output..'/stop.capture.json']and files[cfg.output..'/stop.ram'],'capture missing')
 assert(get(0x1f8010e8,4)==0x10000002,'observer applied guest MMIO store')
 local result={mode=mode,calls=stats.calls,raw_lines=stats.raw_lines,io_depth_min=stats.io_depth_min,io_depth_max=stats.io_depth_max,summary_checks=stats.summary_checks,reentries=stats.reentries,baseline_kib=baseline,samples=samples,traces=stats.traces,stopped=true,stop_json_bytes=#body,guest_instructions=0,resumes=resumes,inputs=inputs}
 local function json(v)
  if type(v)=='table'then local o={};for k,x in pairs(v)do o[#o+1]=json(tostring(k))..':'..json(x)end;table.sort(o);return'{'..table.concat(o,',')..'}'end
  if type(v)=='string'then return '"'..v:gsub('[%z\1-\31\\"]',function(c)return string.format('\\u%04x',c:byte())end)..'"'end
  if type(v)=='number'or type(v)=='boolean'then return tostring(v)end;return'null'
 end
 return json(result)
end
]]
assert(load(source,'@phase83_self_authored_combined_fixture','t',_G))()
