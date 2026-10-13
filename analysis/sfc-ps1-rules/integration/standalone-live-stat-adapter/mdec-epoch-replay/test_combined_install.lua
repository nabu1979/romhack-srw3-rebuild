-- SPDX-License-Identifier: MIT
-- Full real-module installation against a mock PCSX API; zero guest instructions.
local root=assert(os.getenv('PHASE76_SOURCE'))
local cfg=dofile(os.getenv('PHASE82_TEST_CONFIG') or root..'/prepared-01/config.lua')
local checks=0
local function check(ok,why)checks=checks+1;assert(ok,why)end
local regs={pc=0xBFC00000,GPR={n={},r={}},CP0={r={}}}
for _,n in ipairs({'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'})do regs.GPR.n[n]=0 end
for i=0,33 do regs.GPR.r[i]=0 end;for i=0,31 do regs.CP0.r[i]=0 end
local events,handles,files={},{},{}
local resumes,pauses,quits,inputs=0,0,0,0
local memory,owner_emits,getter_calls={},{},0
local byte_memory={}
local function physical(a)local p=a%0x20000000;if p<0x800000 then return p%0x200000 end;return p end
local function put(a,v,n)for i=0,(n or 4)-1 do byte_memory[physical(a+i)]=math.floor(v/256^i)%256 end end
local function get(a,n)
 if n==4 and memory[a]~=nil then return memory[a] end
 local v=0;for i=0,n-1 do v=v+(byte_memory[physical(a+i)]or 0)*256^i end;return v
end
local function fire(event)for _,fn in ipairs(events[event]or{})do fn()end end
local real={settings={emulator={Debug={Debug=true,PCdrv=false},Dynarec=false,['8Megs']=false,FastBoot=false}},
 getRegisters=function()return regs end,getCPUCycles=function()return 0 end,
 getMemoryAsFile=function()return{readU8At=function(_,a)return get(a,1)end,readU16At=function(_,a)return get(a,2)end,readU32At=function(_,a)return get(a,4)end,readAtToSlice=function(_,n)return string.rep('r',n)end}end,
 addBreakpoint=function(pc,kind,width,label,fn)local h={pc=pc,kind=kind,width=width,label=label,callback=fn,isEnabled=function()return true end};handles[#handles+1]=h;return h end,
 pauseEmulator=function()pauses=pauses+1;fire('ExecutionFlow::Pause')end,
 resumeEmulator=function()resumes=resumes+1;fire('ExecutionFlow::Run')end,
 quit=function()quits=quits+1 end,
 GPU={getReadFifoSize=function()getter_calls=getter_calls+1;return 0 end,takeScreenShot=function()return{data='mockpixels',width=1,height=1,bpp=16}end},
 Events={createEventListener=function(event,fn)events[event]=events[event]or{};table.insert(events[event],fn);return{callback=fn}end},
 SIO0={slots={{pads={{setOverride=function()inputs=inputs+1 end,clearOverride=function()inputs=inputs+1 end}}}}},
 CONSTS={PAD={BUTTON={START=1,CIRCLE=2,CROSS=3,UP=4,DOWN=5,LEFT=6,RIGHT=7}}}}
local env=setmetatable({PCSX=real,os={getenv=function()return nil end,rename=function(a,b)files[b]=assert(files[a]);files[a]=nil;return true end},io={open=function(path,mode)return{write=function(_,s)files[path]=(mode=='ab'and(files[path]or'')or'')..s;return true end,close=function()return true end}end}},{__index=_G});env._G=env
function env.dofile(path)
 local module=assert(loadfile(path,'t',env))()
 if path==cfg.owner_module then
  local install=module.install
  module.install=function(c,emit,stop)
   return install(c,function(kind,data)owner_emits[#owner_emits+1]={kind=kind,data=data};return emit(kind,data)end,stop)
  end
 end
 return module
end
local M=env.dofile(root..'/continuous_glue.lua');local h=M.install(cfg)
check(not h.is_stopped(),'combined install rejected');check(resumes==1,'exactly one first resume');check(inputs==0,'no controller input at install')
local s=h.summary();check(s.armed and s.owner.armed and s.owner.started,'owner live before initial resume');check(s.native.entry_count==0 and s.resource.ready==false,'battle observers wait naturally')
check(#env.phase76_continuous_handles.breakpoints==#handles and #handles>70,'all real observer handles retained')
fire('GPU::Vsync');check(h.summary().frame==1 and not h.is_stopped(),'first VSync owner integrity + replay')
-- Self-authored SW and CH2 values invoke the actual owner callback through
-- the actual glue. This executes no guest instruction and uses no game RAM.
regs.pc=0x80008000;regs.GPR.n.t0=0x1F8010A8;regs.GPR.n.t1=0x01000200
memory[regs.pc]=0xAD090000;memory[0x1F8010A0]=0x10000
memory[0x1F8010A4]=0x00010001;memory[0x1F8010A8]=0;memory[0x1F8010F0]=0x08888888
local start=#owner_emits;local fired=0
for _,hook in ipairs(handles)do
 if hook.kind=='Write' and hook.pc==0x1F8010A8 then fired=fired+1;hook.callback(0x1F8010A8,4,'Lua Breakpoint')end
end
check(fired==1 and not h.is_stopped(),'actual owner CH2 callback reaches actual glue')
check(getter_calls==2,'actual owner makes both fresh getter observations')
check(#owner_emits==start+3,'exactly three owner DMA events')
check(owner_emits[start+1].kind=='owner_dma_register' and owner_emits[start+2].kind=='owner_gpu_readback_preflight' and owner_emits[start+3].kind=='owner_dma_admitted','actual owner register/preflight/admitted ordering')
local dma=h.summary().dma_logging
check(dma.total_register==1 and dma.total_admitted==1 and dma.group_count==2 and dma.pending_register==nil,'actual glue retains and closes readback pair')
check(owner_emits[start+2].data.fifo_bytes==0 and owner_emits[start+2].data.bytes_upper_bound==4,'actual preflight records F and complete requested bound')
check(memory[0x1F8010A8]==0 and memory[0x10000]==nil and regs.pc==0x80008000 and regs.GPR.n.t1==0x01000200,'callback never executes SW or mutates fixture RAM/registers')
check(resumes==1 and inputs==0,'no additional resume or controller edge for DMA observation')
-- Replay only the owner API fixture callbacks through the real glue. The
-- fixture simulates copy/clear effects itself; observers still cannot write.
local oc=dofile(cfg.owner_manifest);local r=regs.GPR.n;local b=oc.bootstrap_labels
for a,w in pairs(oc.code_words)do put(a,w)end
for i,v in ipairs(oc.carrier_expected)do put(oc.carrier_start+i-1,v,1)end
for _,t in ipairs(oc.mdec_tables)do
 for i,v in ipairs(t.expected)do put(t.address+i-1,v,1)end;put(t.address-4,t.command)
end
local function equal(a,b)
 for k,v in pairs(a)do if b[k]~=v then return false end end
 for k,v in pairs(b)do if a[k]~=v then return false end end;return true
end
local function clone(a)local b={};for k,v in pairs(a)do b[k]=v end;return b end
local function owner_fire(kind,a,n,at)
 regs.pc=at;local mem_before,word_before,regs_before=clone(byte_memory),clone(memory),clone(r)
 local pc_before=regs.pc;local p=physical(a);local hits=0
 for _,hook in ipairs(handles)do
  local q=physical(hook.pc)
  if hook.label:match('^standalone owner ')and hook.kind==kind and p<q+hook.width and q<p+n then
   hits=hits+1;hook.callback(a,n,'Lua Breakpoint')
  end
 end
 check(hits>0 and not h.is_stopped(),'actual owner fixture callback accepted: '..string.format('%08X',at))
 check(equal(mem_before,byte_memory)and equal(word_before,memory)and equal(regs_before,r)and regs.pc==pc_before,'observer callback leaves all fixture memory/registers unchanged')
end
local function exec(a)owner_fire('Exec',a,4,a)end
r.sp=0x801f7000;r.ra=0x80012340;exec(b.entry)
for i=0,207 do
 r.t0=oc.source+4*i;r.t1=oc.owner_start+4*i
 owner_fire('Read',r.t0,4,b.copy_begin);r.t3=get(r.t0,4)
 owner_fire('Write',r.t1,4,b.copy_begin+8);put(r.t1,r.t3)
end
r.t0=oc.source+832;r.t1=oc.owner_start+832;r.t2=0;exec(b.copy_end)
r.sp=0x801f7000-24;r.ra=b.flush_return;exec(oc.flush_entry);exec(b.flush_return)
r.sp=0x801f7000;r.ra=0x80012340;exec(oc.original_entry)
for i=0,511 do r.v0=oc.carrier_start+4*i;owner_fire('Write',r.v0,4,oc.clear_store_pc);put(r.v0,0)end
exec(oc.clear_end_pc);r.ra=oc.heap_return;r.a0=oc.owner_start+832;r.a1=0x9a350;exec(oc.heap_entry);exec(oc.heap_return)
local function sw(address,value,at)
 put(at,0xad090000);r.t0=address;r.t1=value;owner_fire('Write',address,4,at)
end
local epoch_events,transfer_events=0,0
local mdec_start=#owner_emits
for epoch=1,4 do
 sw(0x1f801824,0x80000000,0x80109c20)
 for index,t in ipairs(oc.mdec_tables)do
  sw(0x1f801820,t.command,0x80109d48)
  r.s1=t.address-4;r.s0=0x10020;r.sp=0x801f6000;put(r.sp+24,t.return_pc)
  put(0x1f801080,t.address);put(0x1f801084,0x10020)
  sw(0x1f801088,0x01000201,0x80109d58)
  local d=h.summary().dma_logging
  check(d.pending_register==nil and d.total_register==1+2*(epoch-1)+index and d.total_admitted==d.total_register,'actual MDEC transfer event preserves closed DMA log pair')
 end
end
for i=mdec_start+1,#owner_emits do
 local event=owner_emits[i];local d=event.data
 if event.kind=='owner_mdec_epoch_started'then
  epoch_events=epoch_events+1;check(d.mdec_epoch==epoch_events and d.mdec_total==2*(epoch_events-1)and d.mdec_uploads==0,'actual epoch event counters reach glue')
 elseif event.kind=='owner_mdec_table_uploaded'then
  transfer_events=transfer_events+1
  check(d.mdec_epoch==math.floor((transfer_events-1)/2)+1 and d.mdec_uploads==(transfer_events-1)%2+1 and d.mdec_total==transfer_events and d.bytes_upper_bound==128 and d.pre_start==true,'actual transfer event counters reach glue')
  check(owner_emits[i-1].kind=='owner_dma_admitted','actual transfer event follows paired admission')
 end
end
local es=files[cfg.output..'/events.jsonl'];local _,ne=es:gsub('"kind":"owner_mdec_epoch_started"','');local _,nt=es:gsub('"kind":"owner_mdec_table_uploaded"','')
check(epoch_events==4 and transfer_events==8 and ne==4 and nt==8,'each actual owner epoch/transfer persists once in glue JSONL')
s=h.summary();check(s.owner.mdec_epoch==4 and s.owner.mdec_uploads==2 and s.owner.mdec_total==8,'combined summary retains cumulative counts')
check(s.dma_logging.total_register==9 and s.dma_logging.total_admitted==9 and s.dma_logging.pending_register==nil,'four complete epochs leave no unpaired admission')
check(resumes==1 and inputs==0 and getter_calls==2,'owner logging adds no resume/input/getter operation')
fire('ExecutionFlow::Reset');check(h.is_stopped() and pauses>=1 and quits>=1,'reset stops combined observers')
local frame=h.summary().frame;fire('GPU::Vsync');check(h.summary().frame==frame and inputs==0,'no continuation after combined stop')
check(files[cfg.output..'/complete.json']==nil,'never marks incomplete coldboot complete')
print(string.format('combined real-module installation mock: %d checks passed; zero guest instructions, no emulator/game process',checks))
