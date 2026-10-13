-- SPDX-License-Identifier: MIT
-- Fixed Redux396 read/stop-only resident-owner observer. No guest writes,
-- injected calls, cache invalidation, state restore, or controller control.
local M={VERSION=1}
local floor=math.floor
local U32=4294967296
local function integer(v) return type(v)=='number' and v==floor(v) and v>=0 and v<U32 end
local function need(ok,why) if not ok then error(why,0) end end
local function eq(a,b,why) need(a==b,why..':expected='..tostring(b)..':actual='..tostring(a)) end
local function bit(v,n) return floor(v/2^n)%2 end
local function deepcopy(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=deepcopy(x) end return r end
local function overlap(a,n,b,m) return n>0 and m>0 and a<b+m and b<a+n end
-- Only the three ordinary RAM segments and their four 2 MiB mirrors.
function M.normalize(a,n)
 need(integer(a) and integer(n) and n>0 and n<=0x200000,'invalid_ram_access_width')
 local segment
 for _,s in ipairs({0,0x80000000,0xa0000000}) do if a>=s and a<s+0x800000 then segment=s;break end end
 need(segment~=nil,'unsupported_raw_ram_domain')
 local relative=a-segment;local p=relative%0x200000
 need(p+n<=0x200000,'ram_mirror_wrap')
 return p,segment,floor(relative/0x200000)
end
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'}
function M.install(cfg,emit,stop)
 need(type(cfg)=='table' and cfg.version==1 and type(emit)=='function' and type(stop)=='function','invalid_owner_install')
 need(type(cfg.verify_session)=='function','missing_external_session_guard')
 need(not _G.standalone_owner_observer_installed,'owner_observer_reload_forbidden')
 _G.standalone_owner_observer_installed=true
 local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters();local hooks,listeners={},{}
 local s={version=1,armed=false,stopped=false,finished=false,epoch=false,stage='pre_epoch',reads=0,stores=0,clear_stores=0,
  flush_calls=0,pre_epoch={Read=0,Write=0,Exec=0,dma_starts=0},owner={Read=0,Write=0,Exec=0},dma_counts={},dma_nodes=0,
  dma_native_callbacks=0,checkpoints={},first_use=false,commit_count=0,source_live=false,heap_seen=false,heap_returned=false,
  mdec_command=0,mdec_epoch=0,mdec_uploads=0,mdec_total=0,last_cycle=tonumber(PCSX.getCPUCycles())}
 local handle={}
 _G.standalone_owner_observer_handles={hooks=hooks,listeners=listeners,owner=handle}
 local owner=cfg.owner_start;local op=M.normalize(owner,832);local carrier=cfg.carrier_start;local cp=M.normalize(carrier,2048)
 local source=cfg.source;local sp=M.normalize(source,832);local b=cfg.bootstrap_labels
 local function rd(a,n)
  local v
  if n==1 then v=tonumber(mem:readU8At(a)) elseif n==2 then v=tonumber(mem:readU16At(a)) elseif n==4 then v=tonumber(mem:readU32At(a)) else error('unsupported_host_read_width',0) end
  need(integer(v) and v<2^(8*n),'host_read_error');return v
 end
 local function g(name) local v=tonumber(regs.GPR.n[name]);need(integer(v),'invalid_register:'..name);return v end
 local function pc() return tonumber(regs.pc) end
 local function canonical(a,n) return 0x80000000+M.normalize(a,n) end
 local function instruction()
  local raw=pc();need(integer(raw) and raw%4==0,'invalid_instruction_address')
  local p
  for _,segment in ipairs({0,0x80000000,0xa0000000}) do
   if raw>=segment and raw<segment+0x800000 then p=canonical(raw,4);break end
   if raw>=segment+0x1fc00000 and raw+4<=segment+0x1fc80000 then p=0xbfc00000+raw-segment-0x1fc00000;break end
  end
  need(p~=nil,'unsupported_instruction_domain');return p,rd(p,4)
 end
 local function verify_blob(a,expected,label)
  for i,v in ipairs(expected) do eq(rd(a+i-1,1),v,label..'_byte_'..(i-1)) end
 end
 local function data_word(expected,index) local i=index*4+1;return expected[i]+256*expected[i+1]+65536*expected[i+2]+16777216*expected[i+3] end
 local function out(kind,data) data=data or {};data.stage=s.stage;data.epoch=s.epoch;emit('owner_'..kind,data) end
 local function reject(why)
  if not s.stopped then s.stopped=true;s.rejection=tostring(why);pcall(out,'reject',{reason=s.rejection,pc=pc()}) end
  -- Never depend on logging or the caller's stop callback for the actual pause.
  pcall(stop,s.rejection);pcall(PCSX.pauseEmulator)
 end
 local function integrity()
  local settings=PCSX.settings.emulator
  need(settings.Debug.Debug and not settings.Dynarec and not settings['8Megs'],'settings_debug_interpreter_2mb')
  need(not settings.FastBoot and not settings.Debug.PCdrv,'settings_natural_boot_pcdrv')
  need(cfg.verify_session()==true,'external_session_guard_failed')
  for _,h in ipairs(hooks) do need(h:isEnabled(),'observer_handle_disabled') end
  local cycle=tonumber(PCSX.getCPUCycles());need(type(cycle)=='number' and cycle>=s.last_cycle,'cycle_rollback_or_reset');s.last_cycle=cycle
 end
 local function safe(fn)
  return function(...)
   if s.stopped then reject(s.rejection);return true end
   local ok,why=pcall(function(...) need(not s.finished,'execution_after_map_endpoint');need(s.started,'execution_without_start_event');integrity();fn(...) end,...)
   if not ok then reject(why) end
   return true
  end
 end
 local function watch(a,kind,n,fn)
  local h=PCSX.addBreakpoint(a,kind,n,'standalone owner '..kind,safe(function(raw,width,cause) fn(tonumber(raw),tonumber(width),tostring(cause)) end))
  need(h and h:isEnabled(),'breakpoint_install_failed');hooks[#hooks+1]=h
 end
 local function exec(at,fn)
  watch(at,'Exec',4,function(a,n,c)
   eq(c,'Lua Breakpoint','non_cpu_exec');eq(n,4,'exec_width');eq(canonical(a,4),at,'exec_address');eq(canonical(pc(),4),at,'exec_pc')
   need(cfg.code_words[at]~=nil,'missing_hook_instruction_identity');eq(rd(at,4),cfg.code_words[at],'hook_instruction_identity')
   fn()
  end)
 end
 local function pending_dma(label)
  for ch=0,6 do need(bit(rd(0x1f801088+16*ch,4),24)==0,label..'_pending_dma_'..ch) end
 end
 local function checkpoint(name)
  integrity();need(s.epoch and s.stores==208 and s.reads==208 and s.flush_calls==1,'checkpoint_incomplete_owner')
  verify_blob(owner,cfg.owner_expected,name..'_owner');s.checkpoints[#s.checkpoints+1]=name;out('checkpoint',{name=name,bytes=832})
 end
 local function cpu_access(a,n,c,kind)
  eq(c,'Lua Breakpoint','unknown_cpu_access_cause')
  local p=M.normalize(a,n);local at,w=instruction();local opcode=floor(w/2^26);local rs=floor(w/2^21)%32;local rt=floor(w/2^16)%32
  local im=w%65536;if im>=32768 then im=im-65536 end
  local width=({[32]=1,[36]=1,[33]=2,[37]=2,[35]=4,[50]=4,[40]=1,[41]=2,[43]=4,[58]=4})[opcode]
  need(width~=nil and width==n,'unapproved_cpu_access_opcode_or_width')
  local writing=opcode==40 or opcode==41 or opcode==43 or opcode==58
  eq(writing,kind=='Write','cpu_access_direction');local ea=(g(names[rs+1])+im)%U32
  eq(ea,a,'raw_effective_address');eq(M.normalize(ea,n),p,'normalized_effective_address');need(ea%n==0,'cpu_unaligned_access')
  return at,w,g(names[rt+1]),p
 end
 local function owner_access(a,n,c,kind)
  if c=='DMA channel 6 write' then a=a+4 end
  local p=M.normalize(a,n);if not overlap(p,n,op,832) then return end
  need(c=='Lua Breakpoint' or c:match('^DMA channel [0-6] '..string.lower(kind)..'$'),'unknown_owner_access_cause')
  local raw=a;if c=='DMA channel 6 write' then raw=a-4 end
  out('access',{access_kind=kind,raw_address=raw,normalized_address=p,width=n,cause=c,pc=pc(),otc_corrected=c=='DMA channel 6 write'})
  if not s.epoch then s.pre_epoch[kind]=s.pre_epoch[kind]+1;return end
  s.owner[kind]=s.owner[kind]+1
  if c~='Lua Breakpoint' then s.dma_native_callbacks=s.dma_native_callbacks+1;error('foreign_dma_owner_access:'..c,0) end
  if kind=='Exec' then
   need(s.stage=='live' and s.heap_returned,'owner_exec_before_startup_complete');eq(n,4,'owner_exec_width');eq(canonical(pc(),4),canonical(a,4),'owner_exec_pc')
   local address=canonical(a,4);need(cfg.owner_exec_words[address]~=nil,'owner_table_padding_or_unknown_exec');eq(rd(address,4),cfg.owner_exec_words[address],'owner_exec_word')
   if not s.first_use then eq(address,owner,'first_owner_use_not_entry');checkpoint('first_use');s.first_use=true end
   return
  end
  local at,w,value=cpu_access(a,n,c,kind)
  if kind=='Write' then
   need(s.stage=='copy','owner_write_after_copy_or_before_bootstrap');eq(at,b.copy_begin+8,'copy_store_pc');eq(w,cfg.code_words[at],'copy_store_word');eq(n,4,'copy_store_width')
   eq(s.reads,s.stores+1,'copy_read_store_alternation');need(s.stores<208,'too_many_copy_stores');eq(p,op+4*s.stores,'copy_store_order')
   eq(value,data_word(cfg.owner_expected,s.stores),'copy_store_value');s.stores=s.stores+1;return
  end
  need(s.stage=='live' and s.first_use,'owner_read_before_live_first_use')
  local allowed=false
  for _,rule in ipairs(cfg.read_rules) do
   if at==rule.pc and w==rule.word and n==rule.width then for _,addr in ipairs(rule.addresses) do if canonical(a,n)==addr then allowed=true end end end
  end
  need(allowed,'unlisted_owner_read')
 end
 local function protected(a,n,label)
  local p=M.normalize(a,n)
  if s.epoch then
   need(not overlap(p,n,op,832),'dma_owner_overlap:'..label)
   if s.source_live then need(not overlap(p,n,cp,2048),'dma_live_carrier_overlap:'..label) end
  end
  return p
 end
 local function dma_raw(a,n,label)
  need(a%4==0,'dma_raw_alignment:'..label);return protected(a,n,label)
 end
 local function mmio_store(a,n,c,target)
  eq(c,'Lua Breakpoint','dma_mmio_non_cpu');eq(n,4,'dma_mmio_width');need(a%4==0,'dma_mmio_alignment')
  local domain=a%0x20000000;eq(domain,target,'dma_mmio_target');local at,w=instruction()
  eq(floor(w/2^26),43,'dma_mmio_requires_sw');local rs=floor(w/2^21)%32;local rt=floor(w/2^16)%32;local im=w%65536;if im>=32768 then im=im-65536 end
  eq((g(names[rs+1])+im)%U32,a,'dma_mmio_raw_ea');return g(names[rt+1]),at
 end
 local function chain(start)
  local seen={};local p=dma_raw(start,4,'gpu_chain_header');local count=0
  while true do
   need(not seen[p],'gpu_chain_loop');seen[p]=true;count=count+1;need(count<=16384,'gpu_chain_node_cap')
   protected(p,4,'gpu_chain_header');local tag=rd(0x80000000+p,4);local words=floor(tag/0x1000000)
   protected(p,4+4*words,'gpu_chain_header_payload');local nextp=tag%0x1000000
   if bit(nextp,23)==1 then eq(nextp,0xffffff,'gpu_chain_invalid_terminator');break end
   p=dma_raw(nextp,4,'gpu_chain_next')
  end
  s.dma_nodes=s.dma_nodes+count;return count
 end
 local function dma(ch,a,n,c)
  local addr=0x1f801088+16*ch;local command,at=mmio_store(a,n,c,addr)
  local old=rd(addr,4);local madr=rd(addr-8,4);local bcr=rd(addr-4,4);local dpcr=rd(0x1f8010f0,4)
  out('dma_register',{channel=ch,raw_address=a,pc=at,madr=madr,bcr=bcr,old_chcr=old,pending_chcr=command,dpcr=dpcr})
  if bit(command,24)==0 then return end
  need(bit(dpcr,3+4*ch)==1,'deferred_disabled_dma_start');need(bit(old,24)==0,'dma_restart_while_pending')
  need(ch~=1 and ch~=5,'unsupported_dma_channel_'..ch)
  local bytes,nodes
  if ch==0 then
   need(s.epoch and not s.source_live and s.mdec_epoch>0,'mdec_table_without_epoch')
   eq(command,0x01000201,'mdec_mode');eq(at,0x80109d58,'mdec_start_pc');eq(bcr,0x10020,'mdec_exact_32_words')
   need(s.mdec_uploads<2,'mdec_table_count');need(bit(rd(0x1f801098,4),24)==0,'mdec_dma1_pending')
   local t=cfg.mdec_tables[s.mdec_uploads+1];need(t~=nil,'missing_mdec_table_permission')
   eq(canonical(madr,128),t.address,'mdec_table_address');eq(s.mdec_command,t.command,'mdec_table_command')
   eq(g('s1'),t.address-4,'mdec_source_register');eq(g('s0'),0x10020,'mdec_bcr_register');eq(rd(g('sp')+24,4),t.return_pc,'mdec_reset_caller')
   eq(rd(t.address-4,4),t.command,'mdec_source_command');verify_blob(t.address,t.expected,'mdec_constant_table');dma_raw(madr,128,'mdec_constant_table')
   s.mdec_uploads=s.mdec_uploads+1;s.mdec_total=s.mdec_total+1;bytes=128
  elseif ch==2 then
   if command==0x01000200 then
    -- Two fresh, non-consuming native observations in this starting-SW callback.
    -- Protect all requested bytes, including the empty-FIFO fill tail.
    local lo=bcr%65536;local hi=floor(bcr/65536);local words=hi*lo
    need(lo>0 and hi>0,'gpu_readback_zero_count');need(words<=floor(0x7fffffff/4),'gpu_readback_count_overflow')
    bytes=4*words;dma_raw(madr,bytes,'gpu_to_ram')
    local gpu=PCSX.GPU
    need(type(gpu)=='table' and type(gpu.getReadFifoSize)=='function','unsupported_gpu_to_ram:missing_fifo_getter')
    local getter=gpu.getReadFifoSize;local raw_pc=pc();local cycle=tonumber(PCSX.getCPUCycles());local start_at,start_word=instruction()
    eq(start_at,at,'gpu_fifo_stale_instruction')
    local function current()
     integrity();need(PCSX.GPU==gpu and gpu.getReadFifoSize==getter,'gpu_fifo_stale_api')
     eq(pc(),raw_pc,'gpu_fifo_stale_pc');eq(tonumber(PCSX.getCPUCycles()),cycle,'gpu_fifo_stale_cycle')
     local here,word=instruction();eq(here,start_at,'gpu_fifo_stale_instruction');eq(word,start_word,'gpu_fifo_stale_instruction')
     local value,site=mmio_store(a,n,c,addr);eq(value,command,'gpu_fifo_stale_command');eq(site,at,'gpu_fifo_stale_sw')
     eq(rd(addr,4),old,'gpu_fifo_stale_chcr');eq(rd(addr-8,4),madr,'gpu_fifo_stale_madr');eq(rd(addr-4,4),bcr,'gpu_fifo_stale_bcr')
     eq(rd(0x1f8010f0,4),dpcr,'gpu_fifo_stale_dpcr');need(not s.stopped,'gpu_fifo_stale_stop')
    end
    current();local ok,f=pcall(getter);need(ok,'gpu_fifo_getter_error');current()
    local confirm_ok,confirm=pcall(getter);need(confirm_ok,'gpu_fifo_getter_error');current()
    local function fifo_integer(v) return type(v)=='number' and v>=0 and v<=0x1fffffffffffff and v==floor(v) end
    need(fifo_integer(f) and fifo_integer(confirm),'gpu_fifo_invalid');eq(f,confirm,'gpu_fifo_inconsistent')
    need(f%4==0,'gpu_fifo_unaligned');need(f<=bytes,'gpu_fifo_excess')
    out('gpu_readback_preflight',{madr=madr,words=words,bytes_upper_bound=bytes,fifo_bytes=f,pre_start=true})
   elseif command==0x01000401 then nodes=chain(madr)
   else eq(command,0x01000201,'gpu_mode');local lo=bcr%65536;local hi=floor(bcr/65536);need(lo>0 and hi>0,'gpu_zero_count');bytes=4*lo*hi;dma_raw(madr,bytes,'gpu_ram_to_gpu') end
  elseif ch==3 then
   eq(command,0x11000000,'cd_mode');bytes=4*(bcr%65536);need(bytes>0,'cd_zero_count');dma_raw(madr,bytes,'cd_requested_upper_bound')
  elseif ch==4 then
   need(command==0x01000200 or command==0x01000201,'spu_mode');local lo=bcr%65536;local hi=floor(bcr/65536);need(lo>0 and hi>0,'spu_zero_count');bytes=4*lo*hi;dma_raw(madr,bytes,'spu')
  elseif ch==6 then
   eq(command,0x11000002,'otc_mode');need(bcr>0 and bcr<=0x80000,'otc_count');local p=M.normalize(madr,4);need(madr%4==0,'otc_alignment')
   local first=p-4*bcr+4;need(first>=0,'otc_underflow');bytes=4*bcr;protected(first,bytes,'otc_actual')
  else error('unsupported_dma_channel',0) end
  if not s.epoch then s.pre_epoch.dma_starts=s.pre_epoch.dma_starts+1 end
  s.dma_counts[tostring(ch)]=(s.dma_counts[tostring(ch)] or 0)+1
  out('dma_admitted',{channel=ch,madr=madr,bcr=bcr,chcr=command,bytes_upper_bound=bytes,chain_nodes=nodes,pre_start=true})
  if ch==0 then out('mdec_table_uploaded',{mdec_epoch=s.mdec_epoch,mdec_uploads=s.mdec_uploads,mdec_total=s.mdec_total,madr=madr,bytes_upper_bound=128,pre_start=true}) end
 end
 local ok,why=pcall(function()
  eq(cfg.owner_start,0x8015d974,'owner_start');eq(cfg.owner_bytes,832,'owner_length');eq(#cfg.owner_expected,832,'owner_expected_length');eq(#cfg.carrier_expected,2048,'carrier_expected_length')
  eq(pc(),0xbfc00000,'installation_must_precede_first_guest_instruction');eq(tonumber(PCSX.getCPUCycles()),0,'installation_cycles_must_be_zero');integrity();pending_dma('installation')
  watch(op,'Read',832,function(a,n,c) owner_access(a,n,c,'Read') end)
  watch(op-4,'Write',836,function(a,n,c) owner_access(a,n,c,'Write') end)
  watch(op,'Exec',832,function(a,n,c) owner_access(a,n,c,'Exec') end)
  for _,kind in ipairs({'Read','Write'}) do local k=kind
   watch(cp-(k=='Write' and 4 or 0),k,2048+(k=='Write' and 4 or 0),function(a,n,c)
    if c=='DMA channel 6 write' then a=a+4 end
    local p=M.normalize(a,n);if not overlap(p,n,cp,2048) or not s.epoch or not s.source_live then return end
    if k=='Read' then
     local at,w=cpu_access(a,n,c,k);eq(at,b.copy_begin,'copy_read_pc');eq(w,cfg.code_words[at],'copy_read_instruction');eq(n,4,'copy_read_width')
     need(s.stage=='copy' and s.reads==s.stores and s.reads<208,'copy_read_sequence');eq(p,sp+4*s.reads,'copy_read_order')
     eq(rd(a,4),data_word(cfg.owner_expected,s.reads),'copy_source_word');s.reads=s.reads+1
    else
     local at,w,value=cpu_access(a,n,c,k);need(s.stage=='clearing','live_carrier_write_before_clear');eq(at,cfg.clear_store_pc,'carrier_clear_pc');eq(w,cfg.code_words[at],'carrier_clear_word')
     eq(n,4,'carrier_clear_width');eq(value,0,'carrier_clear_value');eq(p,cp+4*s.clear_stores,'carrier_clear_order');s.clear_stores=s.clear_stores+1
    end
   end)
  end
  watch(cp,'Exec',2048,function(a,n,c)
   if not s.epoch then return end
   if not s.source_live then error('retired_carrier_exec',0) end
   eq(c,'Lua Breakpoint','carrier_exec_cause');eq(n,4,'carrier_exec_width');local at=canonical(a,4)
   need(at>=carrier and at<carrier+76 and cfg.code_words[at]~=nil,'carrier_padding_or_source_exec');eq(canonical(pc(),4),at,'carrier_exec_pc');eq(rd(at,4),cfg.code_words[at],'bootstrap_instruction')
   need(s.stage=='copy' or s.stage=='copied' or s.stage=='flushing' or s.stage=='flushed','bootstrap_exec_wrong_stage')
  end)
  exec(b.entry,function()
   need(not s.epoch and s.stage=='pre_epoch','bootstrap_reentry');pending_dma('bootstrap_entry')
   verify_blob(carrier,cfg.carrier_expected,'carrier_entry');verify_blob(source,cfg.owner_expected,'source_entry')
   s.incoming_sp=g('sp');s.incoming_ra=g('ra');need(s.incoming_sp%8==0,'bootstrap_stack_alignment');local frame=M.normalize(s.incoming_sp-24,24)
   need(not overlap(frame,24,cp,2048) and not overlap(frame,24,op,832),'bootstrap_stack_overlap')
   s.epoch=true;s.source_live=true;s.stage='copy';out('epoch_started',{sp=s.incoming_sp,ra=s.incoming_ra,carrier_bytes=2048,source_bytes=832})
  end)
  exec(b.copy_end,function()
   need(s.stage=='copy','copy_end_stage');eq(s.reads,208,'copy_reads');eq(s.stores,208,'copy_stores');verify_blob(owner,cfg.owner_expected,'copy_end')
   eq(g('t0'),source+832,'copy_source_end');eq(g('t1'),owner+832,'copy_destination_end');eq(g('t2'),0,'copy_remaining');s.stage='copied';s.checkpoints[#s.checkpoints+1]='copy_end'
  end)
  exec(cfg.flush_entry,function()
   if not s.epoch or s.stage=='live' then return end
   need(s.stage=='copied' and s.flush_calls==0,'flush_order');eq(g('ra'),b.flush_return,'flush_return_address');eq(g('sp'),s.incoming_sp-24,'flush_frame')
   s.flush_calls=1;s.stage='flushing';out('flush_entered',{calls=1})
  end)
  exec(b.flush_return,function() need(s.stage=='flushing' and s.flush_calls==1,'flush_return_order');s.stage='flushed';checkpoint('flush_return') end)
  exec(cfg.original_entry,function()
   need(s.stage=='flushed','original_entry_before_flush');eq(g('sp'),s.incoming_sp,'bootstrap_restored_sp');eq(g('ra'),s.incoming_ra,'bootstrap_restored_ra');s.stage='clearing';out('original_entry',{restored_sp_ra=true})
  end)
  exec(cfg.clear_end_pc,function()
   need(s.stage=='clearing','clear_end_order');eq(s.clear_stores,512,'carrier_clear_stores');for i=0,2047 do eq(rd(carrier+i,1),0,'carrier_clear_readback') end
   s.source_live=false;s.stage='live';checkpoint('original_clear_done')
  end)
  exec(cfg.heap_entry,function()
   need(s.stage=='live' and not s.heap_seen,'heap_entry_order');eq(g('ra'),cfg.heap_return,'heap_return_pc');eq(g('a0'),owner+832,'heap_base');eq(g('a1'),0x9a350,'heap_size');s.heap_seen=true;out('heap_entry',{base=g('a0'),size=g('a1')})
  end)
  exec(cfg.heap_return,function() need(s.heap_seen and not s.heap_returned,'heap_return_order');s.heap_returned=true;checkpoint('heap_return') end)
  exec(cfg.commit_pc,function()
   need(s.stage=='live' and s.first_use and s.commit_count==0,'commit_order');checkpoint('commit');s.commit_count=1
  end)
  for ch=0,6 do local channel=ch;watch(0x1f801088+16*channel,'Write',4,function(a,n,c) dma(channel,a,n,c) end) end
  -- Exact SW-only MDEC command/control state, with no decoder admission.
  watch(0x1f801820,'Write',4,function(a,n,c)
   local value,at=mmio_store(a,n,c,0x1f801820)
   need(s.epoch and s.mdec_epoch>0 and at==0x80109d48,'unlisted_mdec_command');local t=cfg.mdec_tables[s.mdec_uploads+1]
   need(t and value==t.command,'mdec_decode_or_unknown_command');s.mdec_command=value
  end)
  watch(0x1f801824,'Write',4,function(a,n,c)
   local value,at=mmio_store(a,n,c,0x1f801824)
   need(bit(rd(0x1f801088,4),24)==0 and bit(rd(0x1f801098,4),24)==0,'mdec_control_with_pending_dma')
   if not s.epoch then need(bit(value,31)==1,'unlisted_pre_epoch_mdec_control');s.mdec_command=0;return end
   if at==0x80109c20 and value==0x80000000 then
    need(s.mdec_epoch==0 or s.mdec_uploads==2,'incomplete_prior_mdec_epoch');s.mdec_epoch=s.mdec_epoch+1;s.mdec_uploads=0;s.mdec_command=0
    out('mdec_epoch_started',{mdec_epoch=s.mdec_epoch,mdec_uploads=s.mdec_uploads,mdec_total=s.mdec_total,pc=at})
   else need(at==0x80109c58 and value==0x60000000 and s.mdec_epoch>0 and s.mdec_uploads==0,'unlisted_mdec_control') end
  end)
  listeners[#listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::SaveStateLoaded',function() reject('save_state_load_forbidden') end)
  listeners[#listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::Reset',function() reject('reset_forbidden') end)
  listeners[#listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::Run',function()
   if s.started then reject('second_resume_forbidden');return end
   local valid,reason=pcall(function() need(s.armed and not s.stopped and not s.finished,'resume_without_live_observer');eq(pc(),0xbfc00000,'first_resume_pc');integrity();s.started=true end)
   if not valid then reject(reason) end
  end)
  listeners[#listeners+1]=PCSX.Events.createEventListener('ExecutionFlow::Pause',function()
   if not s.stopped and not s.finished then reject('unexpected_midrun_pause') end
  end)
  listeners[#listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',safe(function() end))
  integrity();s.armed=true;out('armed',{breakpoints=#hooks,first_pc=pc(),bytes=832,read_only_guest=true,physical_bus_reads=false})
 end)
 if not ok then reject(why) end
 function handle.summary() return deepcopy(s) end
 function handle.is_stopped() return s.stopped end
 function handle.check_alive() if s.stopped then reject(s.rejection);return false end local good,err=pcall(integrity);if not good then reject(err) end;return not s.stopped end
 function handle.checkpoint(name,gate)
  if s.stopped then reject(s.rejection);return false end
  local good,err=pcall(function()
   eq(name,'map','external_checkpoint_name');need(not s.finished and s.commit_count==1 and s.first_use and s.heap_returned,'incomplete_map_endpoint')
   need(type(gate)=='table' and gate.native_pass==true and gate.resource_pass==true and gate.phase_pass==true,'missing_gm_semantic_gates')
   pending_dma('map_endpoint');checkpoint('map');s.finished=true;s.stage='finished';out('complete',{copy_words=208,owner_bytes=832,semantic_gates=true})
  end)
  if not good then reject(err) end;return not s.stopped and s.finished
 end
 return handle
end
return M
