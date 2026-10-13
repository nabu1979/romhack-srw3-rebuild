-- SPDX-License-Identifier: MIT
-- Finite host-only extensions. No native guest execution or FIFO mutation.
return function(new,test,negative,positive,expect)
 local function getter(f,values,alter)
  f.fifo_calls=0;values=values or {0,0}
  PCSX.GPU={getReadFifoSize=function()
   f.fifo_calls=f.fifo_calls+1
   if alter then alter(f,f.fifo_calls) end
   return values[f.fifo_calls]
  end}
 end
 local function run(f,o)
  o=o or {};local old=f:get(0x1f8010a8,4)
  f:mmio(2,o.command or 0x01000200,o.address or 0x30000,o.bcr or 0x10004,o)
  expect(f:get(0x1f8010a8,4)==old,'starting SW was applied by host fixture')
  local preflights,admitted=0,0
  for _,v in ipairs(f.log)do
   if v.kind=='owner_gpu_readback_preflight'then preflights=preflights+1;f.preflight=v.data end
   if v.kind=='owner_dma_admitted' and v.data.channel==2 then admitted=admitted+1 end
  end
  if f.handle.is_stopped()then expect(preflights==0 and admitted==0,'rejected readback logged admission')
  elseif o.command==nil or o.command==0x01000200 then
   expect(preflights==1 and admitted==1,'missing readback admission');expect(f.fifo_calls==2,'not exactly two fresh getter calls')
   expect(f.preflight.bytes_upper_bound==4*math.floor((o.bcr or 0x10004)/65536)*((o.bcr or 0x10004)%65536),'wrong full extent')
  end
 end
 local function yes(name,options,values,stage)
  positive('readback_'..name,function(f)
   if stage=='pre_epoch'then elseif stage=='retired'then f:startup()else f:beg()end
   getter(f,values);run(f,options)
  end)
 end
 local function no(name,options,values,reason,stage)
  negative('readback_'..name,function(f)
   if stage=='pre_epoch'then elseif stage=='retired'then f:startup()else f:beg()end
   getter(f,values);run(f,options)
  end,reason)
 end
 for _,v in ipairs({0,4,8,12,16})do yes('F_'..v,nil,{v,v})end
 for _,v in ipairs({20,32,0x200000,0x1ffffffffffffc})do no('excess_'..v,nil,{v,v},'gpu_fifo_excess')end
 for _,v in ipairs({1,2,3,6,18})do no('unaligned_F_'..v,nil,{v,v},'gpu_fifo_unaligned')end
 for i,v in ipairs({-4,0.5,0/0,math.huge,-math.huge,'8',true,{},0x20000000000000})do
  no('invalid_first_'..i,nil,{v,8},'gpu_fifo_invalid')
  no('invalid_second_'..i,nil,{8,v},'gpu_fifo_invalid')
 end
 no('nil_first',nil,{[2]=8},'gpu_fifo_invalid');no('nil_second',nil,{[1]=8},'gpu_fifo_invalid')
 no('inconsistent',nil,{8,16},'gpu_fifo_inconsistent')
 for _,half in ipairs({0,4,0x10000})do no('zero_count_'..half,{bcr=half},{0,0},'gpu_readback_zero_count')end
 no('product_overflow',{bcr=0xffffffff},{0,0},'gpu_readback_count_overflow')
 no('product_under_arithmetic_cap_over_RAM',{bcr=0x20003fff},{0,0},'invalid_ram_access_width')
 no('extent_over_RAM',{bcr=0x00090000+0xffff},{0,0},'invalid_ram_access_width')
 yes('positive_hi_lo',{bcr=0x20003},{24,24})
 yes('maximum_RAM_pre_epoch',{address=0,bcr=0x00108000},{0,0},'pre_epoch')
 for _,seg in ipairs({0,0x80000000,0xa0000000})do for mirror=0,3 do
  yes('RAM_alias_'..seg..'_'..mirror,{address=seg+mirror*0x200000+0x30000},{8,8})
  yes('RAM_end_'..seg..'_'..mirror,{address=seg+mirror*0x200000+0x1ffff0},{16,16})
 end end
 yes('RAM_start',{address=0},{0,0})
 for _,a in ipairs({0x800000,0x20030000,0x80800000,0xa0800000,0xc0030000,0x1f800000,0xffffffff})do
  no('raw_domain_'..a,{address=a},{0,0},a%4==0 and 'unsupported_raw_ram_domain' or 'dma_raw_alignment')
 end
 for _,a in ipairs({0x30001,0x30002,0x30003})do no('unaligned_MADR_'..a,{address=a},{0,0},'dma_raw_alignment')end
 no('RAM_wrap',{address=0x1ffff4},{0,0},'ram_mirror_wrap')
 local owner=0x15d974;local carrier=0x13c000
 yes('owner_exact_before',{address=owner-16},{0,0});yes('owner_exact_after',{address=owner+832},{0,0})
 for _,a in ipairs({owner-12,owner,owner+4,owner+828})do no('owner_overlap_'..a,{address=a},{0,0},'dma_owner_overlap')end
 no('owner_containment',{address=owner-4,bcr=0x100d2},{0,0},'dma_owner_overlap')
 no('owner_in_fill_tail',{address=owner-8},{4,4},'dma_owner_overlap')
 yes('carrier_exact_before',{address=carrier-16},{0,0});yes('carrier_exact_after',{address=carrier+2048},{0,0})
 for _,a in ipairs({carrier-12,carrier,carrier+4,carrier+2044})do no('carrier_overlap_'..a,{address=a},{0,0},'dma_live_carrier_overlap')end
 no('carrier_containment',{address=carrier-4,bcr=0x10202},{0,0},'dma_live_carrier_overlap')
 no('carrier_in_fill_tail',{address=carrier-8},{4,4},'dma_live_carrier_overlap')
 yes('owner_before_epoch',{address=owner},{0,0},'pre_epoch');yes('carrier_before_epoch',{address=carrier},{0,0},'pre_epoch')
 yes('retired_carrier',{address=carrier},{0,0},'retired');no('owner_after_carrier_retired',{address=owner},{0,0},'dma_owner_overlap','retired')
 for _,at in ipairs({0x1fc01000,0x9fc01000,0xbfc01000})do yes('generic_BIOS_SW_'..at,{pc=at},{8,8})end
 for _,mode in ipairs({0x01000202,0x11000200,0x01000600})do no('wrong_mode_'..mode,{command=mode},{0,0},'gpu_mode')end
 no('disabled_dpcr',{dpcr=1},{0,0},'deferred_disabled_dma_start')
 negative('readback_pending_CHCR',function(f)getter(f);f:put(0x1f8010a8,0x01000000);run(f)end,'dma_restart_while_pending')
 no('subword_MMIO',{width=2},{0,0},'dma_mmio_width')
 negative('readback_missing_GPU_table',function(f)run(f)end,'unsupported_gpu_to_ram:missing_fifo_getter')
 for _,v in ipairs({false,4,'function',{},true})do
  negative('readback_nonfunction_getter_'..type(v)..'_'..tostring(v):gsub('table:.*','table'),function(f)PCSX.GPU={getReadFifoSize=v};run(f)end,'missing_fifo_getter')
 end
 for _,call in ipairs({1,2})do
  negative('readback_getter_error_'..call,function(f)getter(f,nil,function(_,n)if n==call then error('self_authored_getter_error')end end);run(f)end,'gpu_fifo_getter_error')
 end
 local changes={
  {'pc',function(f)f.regs.pc=f.regs.pc+4 end,'gpu_fifo_stale_pc'},
  {'cycle',function(f)f.cycle=f.cycle+1 end,'gpu_fifo_stale_cycle'},
  {'opcode',function(f)f:put(f.regs.pc,0xad090004)end,'gpu_fifo_stale_instruction'},
  {'command',function(f)f.regs.GPR.n.t1=0x01000201 end,'gpu_fifo_stale_command'},
  {'base',function(f)f.regs.GPR.n.t0=0x1f8010ac end,'dma_mmio_raw_ea'},
  {'CHCR',function(f)f:put(0x1f8010a8,0x01000000)end,'gpu_fifo_stale_chcr'},
  {'MADR',function(f)f:put(0x1f8010a0,0x30004)end,'gpu_fifo_stale_madr'},
  {'BCR',function(f)f:put(0x1f8010a4,0x10005)end,'gpu_fifo_stale_bcr'},
  {'DPCR',function(f)f:put(0x1f8010f0,0)end,'gpu_fifo_stale_dpcr'},
  {'API',function()PCSX.GPU.getReadFifoSize=function()return 0 end end,'gpu_fifo_stale_api'},
  {'GPU_table',function()PCSX.GPU={getReadFifoSize=PCSX.GPU.getReadFifoSize}end,'gpu_fifo_stale_api'},
  {'settings',function()PCSX.settings.emulator.Dynarec=true end,'settings_debug_interpreter_2mb'},
  {'session',function(f)f.session=false end,'external_session_guard_failed'},
  {'stopped',function(f)f.events['ExecutionFlow::Reset']()end,'reset_forbidden'},
 }
 for _,item in ipairs(changes)do for _,call in ipairs({1,2})do
  negative('readback_stale_'..item[1]..'_'..call,function(f)
   getter(f,nil,function(x,n)if n==call then item[2](x)end end)
   -- The CHCR fault itself intentionally changes this host shadow.
   f:mmio(2,0x01000200,0x30000,0x10004)
   expect(f.fifo_calls==call,'stale sample did not stop immediately')
   for _,e in ipairs(f.log)do expect(e.kind~='owner_dma_admitted' and e.kind~='owner_gpu_readback_preflight','stale admission')end
  end,item[3])
 end end
 for _,call in ipairs({1,2})do
  negative('readback_disabled_handle_after_getter_'..call,function(f)
   getter(f,nil,function(x,n)if n==call then x.hooks[1].enabled=false end end);f:mmio(2,0x01000200,0x30000,0x10004);f.hooks[1].enabled=true
  end,'observer_handle_disabled')
 end
 for _,call in ipairs({1,2})do
  negative('readback_session_guard_mutation_'..call,function(f)
   getter(f,nil,function(x,n)
    if n==call then x.cfg.verify_session=function()x.regs.pc=x.regs.pc+4;return true end end
   end);f:mmio(2,0x01000200,0x30000,0x10004);expect(f.fifo_calls==call)
  end,'gpu_fifo_stale_pc')
 end
 -- Real generic decoder is reused: signed offset, different rs/rt, MMIO alias.
 for _,spec in ipairs({{0x1f8010a8,0xaca6fff8,'a1','a2',8},{0xbf8010a8,0xafba0010,'sp','k0',-16},{0x9f8010a8,0xac020000,'r0','v0',0}})do
  test('readback_generic_decoded_SW_'..spec[1],function()
   local f=new();f:beg();getter(f,{8,8});local a,word,base,value,delta=table.unpack(spec)
   if base=='r0'then word=0xac620000;base='v1' end
   f:put(0x1f8010a0,0x30000);f:put(0x1f8010a4,0x10004);f:put(0x1f8010f0,0x8888888)
   f:put(0x80008000,word);f.regs.GPR.n[base]=a+delta;f.regs.GPR.n[value]=0x01000200
   f:fire('Write',a,4,'Lua Breakpoint',0x80008000);f:good();expect(f.fifo_calls==2)
  end)
 end
 for _,spec in ipairs({{'wrong_opcode',0x8d090000,'Lua Breakpoint','dma_mmio_requires_sw'}, {'wrong_cause',0xad090000,'DMA channel 2 write','dma_mmio_non_cpu'}})do
  negative('readback_'..spec[1],function(f)
   getter(f);f:put(0x1f8010a0,0x30000);f:put(0x1f8010a4,0x10004);f:put(0x1f8010f0,0x8888888)
   f:put(0x80008000,spec[2]);f.regs.GPR.n.t0=0x1f8010a8;f.regs.GPR.n.t1=0x01000200;f:fire('Write',0x1f8010a8,4,spec[3],0x80008000)
  end,spec[4])
 end
 positive('readback_fresh_each_callback',function(f)
  f:beg();getter(f,{8,8,0,0});f:mmio(2,0x01000200,0x30000,0x10004);f:mmio(2,0x01000200,0x30010,0x10004)
  expect(f.fifo_calls==4,'FIFO observation reused across callbacks')
  local values={};for _,e in ipairs(f.log)do if e.kind=='owner_gpu_readback_preflight'then values[#values+1]=e.data.fifo_bytes end end
  expect(#values==2 and values[1]==8 and values[2]==0,'FIFO observations stale across callbacks')
 end)
 positive('readback_nonstarting_SW_no_API_needed',function(f)f:mmio(2,0x00000200,0x30000,0x10004);expect(f.handle.summary().dma_counts['2']==nil)end)
 positive('access_kind_retained_when_runner_sets_event_kind',function(f)
  f:fire('Read',f.cfg.owner_start,4,'Lua Breakpoint',0x80010000)
  local e=f.log[#f.log];expect(e.kind=='owner_access' and e.data.kind==nil and e.data.access_kind=='Read');e.data.kind=e.kind;expect(e.data.access_kind=='Read')
 end)
end
