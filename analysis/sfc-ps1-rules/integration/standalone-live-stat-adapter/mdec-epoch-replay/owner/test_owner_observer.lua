-- SPDX-License-Identifier: MIT
-- Self-authored deterministic PCSX callback fixture. This is not native execution.
local ROOT=os.getenv('PHASE76_ROOT') or 'private/phase76-owner-observer'
local M=dofile(ROOT..'/owner_observer.lua')
local manifest=dofile(ROOT..'/owner_manifest.lua')
local names={'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','s8','t8','t9','k0','k1','gp','sp','ra'}
local function cp(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=cp(x) end return r end
local function expect(x,m) if not x then error(m or 'test failure',0) end end
local function physical(a) local t=a%0x20000000;if t<0x800000 then return t%0x200000 end return t end
local function new(options)
 options=options or {};_G.standalone_owner_observer_installed=nil;_G.standalone_owner_observer_handles=nil
 local f={mem={},hooks={},events={},log={},pause=0,stops=0,cycle=0,cfg=cp(manifest),regs={pc=0xbfc00000,GPR={n={}}},session=true}
 for _,n in ipairs(names) do f.regs.GPR.n[n]=0 end
 function f:put(a,v,n) n=n or 4;for i=0,n-1 do self.mem[physical(a+i)]=math.floor(v/256^i)%256 end end
 function f:get(a,n) local v=0;for i=0,n-1 do v=v+(self.mem[physical(a+i)] or 0)*256^i end return v end
 function f:bytes(a,list) for i,v in ipairs(list) do self:put(a+i-1,v,1) end end
 for a,w in pairs(f.cfg.code_words) do if not(a>=f.cfg.owner_start and a<f.cfg.owner_start+832) then f:put(a,w) end end
 f:bytes(f.cfg.carrier_start,f.cfg.carrier_expected)
 for _,t in ipairs(f.cfg.mdec_tables) do f:bytes(t.address,t.expected);f:put(t.address-4,t.command) end
 local mem={readU8At=function(_,a)return f:get(a,1)end,readU16At=function(_,a)return f:get(a,2)end,readU32At=function(_,a)return f:get(a,4)end}
 PCSX={settings={emulator={Debug={Debug=true,PCdrv=false},Dynarec=false,FastBoot=false,['8Megs']=false}},
  getMemoryAsFile=function()return mem end,getRegisters=function()return f.regs end,getCPUCycles=function()return f.cycle end,
  pauseEmulator=function()f.pause=f.pause+1 end,Events={createEventListener=function(k,fn)f.events[k]=fn;return{event=k}end},
  addBreakpoint=function(a,k,n,label,fn)local h={a=a,k=k,n=n,fn=fn,enabled=true};function h:isEnabled()return self.enabled end;f.hooks[#f.hooks+1]=h;return h end}
 f.cfg.verify_session=function()return f.session end
 if options.before then options.before(f) end
 f.handle=M.install(f.cfg,function(k,d) if options.log_failure then error('fixture_log_failure') end;f.log[#f.log+1]={kind=k,data=cp(d)} end,function()f.stops=f.stops+1;if options.stop_failure then error('fixture_stop_failure') end end)
 if not f.handle.is_stopped() then f.events['ExecutionFlow::Run']() end
 function f:fire(kind,a,n,c,pc)
  if pc then self.regs.pc=pc end;self.cycle=self.cycle+1
  for _,h in ipairs(self.hooks) do
   local p=physical(a);local q=physical(h.a)
   if h.enabled and h.k==kind and p<q+h.n and q<p+n then expect(h.fn(a,n,c or 'Lua Breakpoint')==true,'callback failed retention') end
  end
 end
 function f:exec(a)self:fire('Exec',a,4,'Lua Breakpoint',a)end
 function f:beg()
  self.regs.GPR.n.sp=0x801f7000;self.regs.GPR.n.ra=0x80012340;self:exec(self.cfg.bootstrap_labels.entry)
 end
 function f:copyword(i,mutate)
  local r=self.regs.GPR.n;local b=self.cfg.bootstrap_labels;r.t0=self.cfg.source+4*i;r.t1=self.cfg.owner_start+4*i
  self:fire('Read',r.t0,4,'Lua Breakpoint',b.copy_begin);r.t3=self:get(r.t0,4)
  if mutate then mutate(self) end
  self:fire('Write',r.t1,4,'Lua Breakpoint',b.copy_begin+8)
  if not self.handle.is_stopped() then self:put(r.t1,r.t3) end
 end
 function f:copied(count)
  self:beg();for i=0,(count or 208)-1 do self:copyword(i) end
 end
 function f:flush()
  local r=self.regs.GPR.n;local b=self.cfg.bootstrap_labels;r.t0=self.cfg.source+832;r.t1=self.cfg.owner_start+832;r.t2=0
  self:exec(b.copy_end);r.sp=0x801f7000-24;r.ra=b.flush_return;self:exec(self.cfg.flush_entry);self:exec(b.flush_return)
 end
 function f:startup(alter_heap)
  self:copied();self:flush();local r=self.regs.GPR.n;r.sp=0x801f7000;r.ra=0x80012340;self:exec(self.cfg.original_entry)
  for i=0,511 do r.v0=self.cfg.carrier_start+4*i;self:fire('Write',r.v0,4,'Lua Breakpoint',self.cfg.clear_store_pc);if not self.handle.is_stopped() then self:put(r.v0,0) end end
  self:exec(self.cfg.clear_end_pc);r.ra=self.cfg.heap_return;r.a0=self.cfg.owner_start+832;r.a1=0x9a350;if alter_heap then alter_heap(self)end;self:exec(self.cfg.heap_entry);self:exec(self.cfg.heap_return)
 end
 function f:live()self:startup();self:exec(self.cfg.owner_start)end
 function f:mmio(ch,command,madr,bcr,opts)
  opts=opts or {};local addr=0x1f801088+16*ch;self:put(addr-8,madr);self:put(addr-4,bcr);self:put(0x1f8010f0,opts.dpcr or 0x8888888)
  local at=opts.pc or 0x80008000;self:put(at,0xad090000);self.regs.GPR.n.t0=addr;self.regs.GPR.n.t1=command
  self:fire('Write',addr,opts.width or 4,'Lua Breakpoint',at)
 end
 function f:good()expect(not self.handle.is_stopped(),'unexpected reject '..tostring(self.handle.summary().rejection))end
 function f:bad(pattern)
  expect(self.handle.is_stopped(),'negative failed to stop');expect(self.pause>0 and self.stops>0,'failure did not request pause');
  if pattern then expect(string.find(self.handle.summary().rejection,pattern,1,true),self.handle.summary().rejection..' lacks '..pattern) end
  for _,h in ipairs(self.hooks)do expect(h.enabled,'failure disabled breakpoint')end
 end
 return f
end
local cases={};local function test(name,fn)fn();cases[#cases+1]=name;print('PASS '..name)end
local function negative(name,run,pattern,opts)test(name,function()local f=new(opts);run(f);f:bad(pattern)end)end
local function positive(name,run)test(name,function()local f=new();run(f);f:good()end)end
positive('complete_copy_flush_clear_heap_first_use_commit_map',function(f)
 f:live();f:exec(f.cfg.commit_pc);expect(f.handle.checkpoint('map',{native_pass=true,resource_pass=true,phase_pass=true}));local s=f.handle.summary()
 expect(s.reads==208 and s.stores==208 and s.clear_stores==512 and s.flush_calls==1 and s.finished and #s.checkpoints==7)
end)
positive('pre_epoch_access_distinct_from_owner',function(f)f:fire('Write',f.cfg.owner_start,4,'Lua Breakpoint',0x80010000);expect(f.handle.summary().pre_epoch.Write==1 and f.handle.summary().owner.Write==0);f:startup()end)
positive('every_manifest_table_read',function(f)
 f:live()
 for _,r in ipairs(f.cfg.read_rules)do local rs=math.floor(r.word/2^21)%32;local nam=({'a0','a1','t0'})[rs==4 and 1 or(rs==5 and 2 or 3)];local off=r.word%65536
  for _,a in ipairs(r.addresses)do f.regs.GPR.n[nam]=a-off;f:fire('Read',a,r.width,'Lua Breakpoint',r.pc)end
 end
end)
for _,segment in ipairs({0,0x80000000,0xa0000000})do for mirror=0,3 do
 local a=segment+mirror*0x200000+0x15d974
 test('normalize_'..string.format('%08x',a),function()local p,se,mi=M.normalize(a,832);expect(p==0x15d974 and se==segment and mi==mirror)end)
 positive('raw_alias_exec_'..string.format('%08x',a),function(f)f:startup();f:fire('Exec',a,4,'Lua Breakpoint',a);local last=f.log[#f.log-1];expect(f.handle.summary().first_use)end)
end end
for _,spec in ipairs({{0x2015d974,4,'domain'},{0xc015d974,4,'domain'},{0x801fffff,2,'wrap'},{0x8015d974,0,'width'},{0x8015d974,0x200001,'width'}})do test('normalize_reject_'..spec[3]..'_'..spec[1]..'_'..spec[2],function()expect(not pcall(M.normalize,spec[1],spec[2]))end)end
negative('late_install_pc',function()end,'installation_must', {before=function(f)f.regs.pc=0x80010000 end})
negative('late_install_cycles',function()end,'installation_cycles',{before=function(f)f.cycle=1 end})
negative('initial_pending_dma',function()end,'installation_pending',{before=function(f)f:put(0x1f8010e8,0x1000000)end})
negative('carrier_mismatch',function(f)f:put(f.cfg.carrier_start+2047,1,1);f:beg()end,'carrier_entry')
negative('source_mismatch',function(f)f:put(f.cfg.source,1,1);f:beg()end,'carrier_entry')
negative('207_copy_words',function(f)f:copied(207);f:flush()end,'copy_reads')
negative('209_copy_words',function(f)f:copied();f:copyword(208)end,'copy_read_sequence')
negative('duplicate_copy_index',function(f)f:beg();f:copyword(0);f:copyword(0)end,'copy_read_order')
negative('out_of_order_copy',function(f)f:beg();f:copyword(1)end,'copy_read_order')
negative('wrong_copy_value',function(f)f:beg();f:copyword(0,function(x)x.regs.GPR.n.t3=x.regs.GPR.n.t3+1 end)end,'copy_store_value')
negative('write_without_read',function(f)f:beg();f.regs.GPR.n.t1=f.cfg.owner_start;f:fire('Write',f.cfg.owner_start,4,'Lua Breakpoint',f.cfg.bootstrap_labels.copy_begin+8)end,'alternation')
negative('copy_source_read_wrong_pc',function(f)f:beg();f.regs.GPR.n.t0=f.cfg.source;f:put(0x80010000,0x8d0b0000);f:fire('Read',f.cfg.source,4,'Lua Breakpoint',0x80010000)end,'copy_read_pc')
negative('copy_end_readback_mismatch',function(f)f:copied();f:put(f.cfg.owner_start+831,1,1);f:flush()end,'copy_end_byte')
negative('flush_before_copy',function(f)f:beg();f:exec(f.cfg.flush_entry)end,'flush_order')
negative('missing_flush',function(f)f:copied();f:exec(f.cfg.original_entry)end,'original_entry_before_flush')
negative('flush_return_before_call',function(f)f:copied();f:exec(f.cfg.bootstrap_labels.flush_return)end,'flush_return_order')
negative('wrong_flush_ra',function(f)f:copied();local r=f.regs.GPR.n;r.t0=f.cfg.source+832;r.t1=f.cfg.owner_start+832;r.t2=0;f:exec(f.cfg.bootstrap_labels.copy_end);f:exec(f.cfg.flush_entry)end,'flush_return_address')
negative('wrong_restored_sp',function(f)f:copied();f:flush();f:exec(f.cfg.original_entry)end,'bootstrap_restored_sp')
negative('wrong_restored_ra',function(f)f:copied();f:flush();f.regs.GPR.n.sp=0x801f7000;f:exec(f.cfg.original_entry)end,'bootstrap_restored_ra')
negative('premature_source_reuse',function(f)f:beg();f.regs.GPR.n.v0=f.cfg.carrier_start;f:fire('Write',f.cfg.carrier_start,4,'Lua Breakpoint',f.cfg.clear_store_pc)end,'live_carrier_write_before_clear')
negative('unobserved_carrier_clear',function(f)f:copied();f:flush();f.regs.GPR.n.sp=0x801f7000;f.regs.GPR.n.ra=0x80012340;f:exec(f.cfg.original_entry);f:exec(f.cfg.clear_end_pc)end,'carrier_clear_stores')
negative('first_use_corrupt_byte',function(f)f:startup();f:put(f.cfg.owner_start+831,1,1);f:exec(f.cfg.owner_start)end,'first_use_owner')
negative('owner_exec_before_startup',function(f)f:beg();f:exec(f.cfg.owner_start)end,'owner_exec_before_startup')
for _,offset in ipairs({780,800,820,828})do negative('table_or_padding_exec_'..offset,function(f)f:startup();f:exec(f.cfg.owner_start+offset)end,'table_padding')end
negative('unlisted_owner_read',function(f)f:live();f:put(0x80010000,0x91090000);f.regs.GPR.n.t0=f.cfg.owner_start;f:fire('Read',f.cfg.owner_start,1,'Lua Breakpoint',0x80010000)end,'unlisted_owner_read')
negative('post_copy_identical_write',function(f)f:live();f:put(0x80010000,0xad090000);f.regs.GPR.n.t0=f.cfg.owner_start;f.regs.GPR.n.t1=f:get(f.cfg.owner_start,4);f:fire('Write',f.cfg.owner_start,4,'Lua Breakpoint',0x80010000)end,'owner_write_after_copy')
negative('owner_left_boundary_cross',function(f)f:live();f:fire('Write',f.cfg.owner_start-2,4,'DMA channel 3 write',0x80010000)end,'foreign_dma_owner')
negative('owner_full_containment',function(f)f:live();f:fire('Read',f.cfg.owner_start-4,840,'DMA channel 2 read',0x80010000)end,'foreign_dma_owner')
positive('otc_shift_left_nonoverlap_filter',function(f)f:live();f:fire('Write',f.cfg.owner_start-8,4,'DMA channel 6 write',0x80010000)end)
negative('otc_last_word_corrected_into_owner',function(f)f:live();f:fire('Write',f.cfg.owner_start-4,4,'DMA channel 6 write',0x80010000)end,'foreign_dma_owner')
negative('sticky_failure_and_resume',function(f)f:live();f.events['ExecutionFlow::Reset']();local reason=f.handle.summary().rejection;f.events['ExecutionFlow::Run']();expect(f.handle.summary().rejection==reason)end,'reset_forbidden')
negative('settings_changed',function(f)PCSX.settings.emulator['8Megs']=true;f.handle.check_alive()end,'settings_debug')
negative('disabled_handle',function(f)f.hooks[1].enabled=false;f.handle.check_alive();f.hooks[1].enabled=true end,'observer_handle_disabled')
negative('external_session_failure',function(f)f.session=false;f.handle.check_alive()end,'external_session_guard')
negative('reset_event',function(f)f.events['ExecutionFlow::Reset']()end,'reset_forbidden')
negative('snapshot_event',function(f)f.events['ExecutionFlow::SaveStateLoaded']()end,'save_state_load')
negative('pause_event',function(f)f.events['ExecutionFlow::Pause']()end,'unexpected_midrun_pause')
negative('repeat_run_event',function(f)f.events['ExecutionFlow::Run']();f.events['ExecutionFlow::Run']()end,'second_resume')
negative('logging_error_keeps_pause',function()end,'fixture_log_failure',{log_failure=true})
negative('stop_error_keeps_native_pause',function(f)f.events['ExecutionFlow::Reset']()end,'reset_forbidden',{stop_failure=true})
negative('commit_before_first_use',function(f)f:startup();f:exec(f.cfg.commit_pc)end,'commit_order')
negative('commit_bytes_mismatch',function(f)f:live();f:put(f.cfg.owner_start+831,1,1);f:exec(f.cfg.commit_pc)end,'commit_owner')
negative('map_missing_semantic_gates',function(f)f:live();f:exec(f.cfg.commit_pc);f.handle.checkpoint('map',{native_pass=true})end,'missing_gm')
negative('map_bytes_mismatch',function(f)f:live();f:exec(f.cfg.commit_pc);f:put(f.cfg.owner_start+831,1,1);f.handle.checkpoint('map',{native_pass=true,resource_pass=true,phase_pass=true})end,'map_owner')
negative('map_pending_dma',function(f)f:live();f:exec(f.cfg.commit_pc);f:put(0x1f8010e8,0x1000000);f.handle.checkpoint('map',{native_pass=true,resource_pass=true,phase_pass=true})end,'map_endpoint_pending')
for _,spec in ipairs({{2,0x01000201,0x10004},{3,0x11000000,4},{4,0x01000201,0x10004},{4,0x01000200,0x10004},{6,0x11000002,4}})do
 local ch,cmd,bcr=spec[1],spec[2],spec[3]
 positive('dma_mode_nonoverlap_'..ch..'_'..cmd,function(f)f:beg();f:mmio(ch,cmd,0x10000,bcr)end)
 negative('dma_owner_first_'..ch..'_'..cmd,function(f)f:beg();f:mmio(ch,cmd,f.cfg.owner_start,bcr)end,'dma_owner_overlap')
 negative('dma_owner_last_'..ch..'_'..cmd,function(f)f:beg();f:mmio(ch,cmd,f.cfg.owner_start+828,bcr)end,'dma_owner_overlap')
 negative('dma_zero_'..ch..'_'..cmd,function(f)f:mmio(ch,cmd,0x10000,0)end)
 negative('dma_raw_domain_'..ch..'_'..cmd,function(f)f:mmio(ch,cmd,0x20100000,bcr)end,'raw_ram_domain')
end
for _,ch in ipairs({1,5})do negative('unsupported_channel_'..ch,function(f)f:mmio(ch,0x01000200,0x10000,0x10004)end,'unsupported_dma_channel')end
negative('gpu_to_ram_unsupported',function(f)f:mmio(2,0x01000200,0x10000,0x10004)end,'unsupported_gpu_to_ram')
negative('mdec_decode_unsupported',function(f)f:mmio(0,0x01000201,0x10000,0x10020)end,'mdec_table_without_epoch')
negative('deferred_disabled_start',function(f)f:mmio(6,0x11000002,0x10000,4,{dpcr=1})end,'deferred_disabled')
negative('dma_restart_pending',function(f)f:put(0x1f8010e8,0x1000000);f:mmio(6,0x11000002,0x10000,4)end,'restart_while_pending')
negative('dma_mmio_subword',function(f)f:mmio(6,0x11000002,0x10000,4,{width=2})end,'dma_mmio_width')
negative('gpu_product_overflow',function(f)f:mmio(2,0x01000201,0x10000,0xffffffff)end,'invalid_ram_access_width')
negative('spu_mirror_wrap',function(f)f:mmio(4,0x01000201,0x801ffffc,0x10002)end,'ram_mirror_wrap')
negative('otc_underflow',function(f)f:mmio(6,0x11000002,0,2)end,'otc_underflow')
negative('live_carrier_dma',function(f)f:beg();f:mmio(3,0x11000000,f.cfg.source,32)end,'dma_live_carrier')
positive('pre_epoch_owner_overlap_recorded_not_owned',function(f)f:mmio(3,0x11000000,f.cfg.owner_start,4);expect(f.handle.summary().pre_epoch.dma_starts==1)end)
positive('gpu_zero_payload_chain',function(f)f:beg();f:put(0x10000,0xffffff);f:mmio(2,0x01000401,0x10000,0);expect(f.handle.summary().dma_nodes==1)end)
positive('gpu_two_node_chain',function(f)f:beg();f:put(0x10000,0x01010020);f:put(0x10020,0x00ffffff);f:mmio(2,0x01000401,0x10000,0);expect(f.handle.summary().dma_nodes==2)end)
negative('gpu_chain_header_overlap',function(f)f:beg();f:mmio(2,0x01000401,f.cfg.owner_start,0)end,'dma_owner_overlap')
negative('gpu_chain_payload_only_overlap',function(f)f:beg();f:put(f.cfg.owner_start-4,0x01ffffff);f:mmio(2,0x01000401,f.cfg.owner_start-4,0)end,'dma_owner_overlap')
negative('gpu_chain_cycle',function(f)f:put(0x10000,0x10000);f:mmio(2,0x01000401,0x10000,0)end,'gpu_chain_loop')
negative('gpu_chain_invalid_terminator',function(f)f:put(0x10000,0x800000);f:mmio(2,0x01000401,0x10000,0)end,'invalid_terminator')
negative('gpu_chain_unaligned_next',function(f)f:put(0x10000,0x10002);f:mmio(2,0x01000401,0x10000,0)end,'dma_raw_alignment')
negative('gpu_chain_payload_wrap',function(f)f:put(0x1ffffc,0x01ffffff);f:mmio(2,0x01000401,0x1ffffc,0)end,'ram_mirror_wrap')
negative('gpu_chain_node_cap',function(f)for i=0,16384 do f:put(0x10000+4*i,0x10004+4*i)end;f:mmio(2,0x01000401,0x10000,0)end,'gpu_chain_node_cap')
-- MDEC admission is restricted to the old, pinned 128-byte constants. No decode.
local function command(f,address,value,at)
 f:put(at,0xad090000);f.regs.GPR.n.t0=address;f.regs.GPR.n.t1=value;f:fire('Write',address,4,'Lua Breakpoint',at)
end
local function mdecreset(f) command(f,0x1f801824,0x80000000,0x80109c20) end
local function upload(f,index,alter)
 local t=f.cfg.mdec_tables[index];command(f,0x1f801820,t.command,0x80109d48)
 local r=f.regs.GPR.n;r.s1=t.address-4;r.s0=0x10020;r.sp=0x801f6000;f:put(r.sp+24,t.return_pc)
 if alter then alter(f,t)end
 f:mmio(0,0x01000201,t.address,0x10020,{pc=0x80109d58})
end
positive('mdec_two_exact_constant_uploads',function(f)f:startup();mdecreset(f);upload(f,1);upload(f,2);expect(f.handle.summary().mdec_total==2)end)
positive('mdec_two_reset_epochs_only',function(f)f:startup();for j=1,2 do mdecreset(f);upload(f,1);upload(f,2)end;expect(f.handle.summary().mdec_total==4)end)
negative('mdec_wrong_constant_byte',function(f)f:startup();mdecreset(f);upload(f,1,function(x,t)x:put(t.address,255,1)end)end,'mdec_constant_table')
negative('mdec_wrong_saved_return',function(f)f:startup();mdecreset(f);upload(f,1,function(x)x:put(x.regs.GPR.n.sp+24,0)end)end,'mdec_reset_caller')
negative('mdec_dma1_pending',function(f)f:startup();mdecreset(f);upload(f,1,function(x)x:put(0x1f801098,0x1000000)end)end,'mdec_dma1_pending')
negative('mdec_wrong_source_register',function(f)f:startup();mdecreset(f);upload(f,1,function(x)x.regs.GPR.n.s1=0 end)end,'mdec_source_register')
negative('mdec_wrong_command',function(f)f:startup();mdecreset(f);command(f,0x1f801820,0x30000000,0x80109d48)end,'mdec_decode_or_unknown')
negative('mdec_short_bcr',function(f)f:startup();mdecreset(f);f:mmio(0,0x01000201,0x8012ab14,0x1001f,{pc=0x80109d58})end,'mdec_exact_32_words')
negative('mdec_reset_before_prior_uploads',function(f)f:startup();mdecreset(f);mdecreset(f)end,'incomplete_prior_mdec')
positive('mdec_third_reset_epoch',function(f)f:startup();for j=1,3 do mdecreset(f);upload(f,1);upload(f,2)end;expect(f.handle.summary().mdec_epoch==3 and f.handle.summary().mdec_uploads==2 and f.handle.summary().mdec_total==6)end)
negative('unknown_pre_epoch_access_cause',function(f)f:fire('Read',f.cfg.owner_start,4,'unknown device')end,'unknown_owner_access_cause')
negative('cpu_wrong_read_width',function(f)f:live();local r=f.cfg.read_rules[1];f.regs.GPR.n.a0=f.cfg.owner_start+780;f:fire('Read',f.regs.GPR.n.a0,2,'Lua Breakpoint',r.pc)end,'unapproved_cpu_access_opcode_or_width')
negative('cpu_raw_ea_alias_mismatch',function(f)f:live();local r=f.cfg.read_rules[1];f.regs.GPR.n.a0=r.addresses[1];f:fire('Read',r.addresses[1]+0x200000,1,'Lua Breakpoint',r.pc)end,'raw_effective_address')
negative('heap_wrong_base',function(f)f:startup(function(x)x.regs.GPR.n.a0=0x8015d974 end)end,'heap_base')
negative('heap_wrong_size',function(f)f:startup(function(x)x.regs.GPR.n.a1=0x9a354 end)end,'heap_size')
negative('bootstrap_reentry',function(f)f:live();f:exec(f.cfg.bootstrap_labels.entry)end)
negative('finished_map_resume',function(f)f:live();f:exec(f.cfg.commit_pc);expect(f.handle.checkpoint('map',{native_pass=true,resource_pass=true,phase_pass=true}));f.events['ExecutionFlow::Run']()end,'second_resume_forbidden')
for _,at in ipairs({0x1fc01000,0x9fc01000,0xbfc01000}) do
 positive('bios_rom_mmio_pc_'..at,function(f)f:mmio(6,0x11000002,0x10000,4,{pc=at})end)
 negative('bios_rom_unsupported_dma_stops_'..at,function(f)f:mmio(2,0x01000200,0x10000,0x10004,{pc=at})end,'unsupported_gpu_to_ram')
 negative('bios_rom_owner_read_unlisted_'..at,function(f)f:live();f:put(at,0x91090000);f.regs.GPR.n.t0=f.cfg.owner_start;f:fire('Read',f.cfg.owner_start,1,'Lua Breakpoint',at)end,'unlisted_owner_read')
end
negative('unknown_instruction_domain',function(f)f:mmio(6,0x11000002,0x10000,4,{pc=0xbf801000})end,'unsupported_instruction_domain')
negative('heap_gate_instruction_mismatch',function(f)f:startup();f:put(f.cfg.heap_entry,0);f:exec(f.cfg.heap_entry)end,'hook_instruction_identity')
negative('commit_gate_instruction_mismatch',function(f)f:live();f:put(f.cfg.commit_pc,0);f:exec(f.cfg.commit_pc)end,'hook_instruction_identity')
negative('missing_gate_identity',function(f)f:live();f.cfg.code_words[f.cfg.commit_pc]=nil;f:exec(f.cfg.commit_pc)end,'missing_hook_instruction_identity')
expect(#cases==156,'original phase76 case count changed')
dofile(ROOT..'/test_gpu_readback.lua')(new,test,negative,positive,expect)
expect(#cases==312,'phase78 case count changed')
dofile(ROOT..'/test_mdec_epochs.lua')(new,test,negative,positive,expect,command,mdecreset,upload)
print('TOTAL '..#cases..' HOST CASES PASS')
local out=assert(io.open(ROOT..'/host-test-summary.json','w'));out:write('{"status":"PASS","kind":"mocked PCSX API; not native CPU execution","cases":'..#cases..',"names":[')
for i,name in ipairs(cases)do if i>1 then out:write(',')end;out:write('"'..name..'"')end;out:write(']}\n');out:close()
