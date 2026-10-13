-- SPDX-License-Identifier: MIT
-- Finite self-authored MDEC callback tests; no guest execution or state mutation.
return function(new,test,negative,positive,expect,command,mdecreset,upload)
 local function complete(f,n)
  for i=1,n do mdecreset(f);upload(f,1);upload(f,2) end
 end
 local function setup(f,n) f:startup();complete(f,n or 3);mdecreset(f) end
 local function start(f,o)
  o=o or {};local t=f.cfg.mdec_tables[1]
  if not o.no_command then command(f,0x1f801820,o.table_command or t.command,o.command_pc or 0x80109d48) end
  local r=f.regs.GPR.n;r.s1=t.address-4;r.s0=0x10020;r.sp=0x801f6000;f:put(r.sp+24,t.return_pc)
  if o.alter then o.alter(f,t) end
  f:mmio(0,o.mode or 0x01000201,o.address or t.address,o.bcr or 0x10020,{pc=o.pc or 0x80109d58,dpcr=o.dpcr,width=o.width})
 end
 local function logs(f,epochs,uploads)
  local es,ts=0,0
  for i,row in ipairs(f.log) do
   local d=row.data
   if row.kind=='owner_mdec_epoch_started' then
    es=es+1;expect(d.mdec_epoch==es and d.mdec_uploads==0 and d.mdec_total==2*(es-1),'epoch counters incorrect')
    expect(d.pc==0x80109c20 and d.epoch==true,'epoch context missing')
   elseif row.kind=='owner_mdec_table_uploaded' then
    ts=ts+1;expect(d.mdec_total==ts and d.mdec_epoch==math.floor((ts-1)/2)+1 and d.mdec_uploads==(ts-1)%2+1,'transfer counters incorrect')
    expect(d.bytes_upper_bound==128 and d.pre_start==true,'transfer extent/context missing')
    expect(f.log[i-1].kind=='owner_dma_admitted' and f.log[i-1].data.channel==0,'transfer log breaks register/admitted pairing')
   end
  end
  expect(es==epochs and ts==uploads,'epoch/transfer event missing or duplicate')
  local s=f.handle.summary();expect(s.mdec_epoch==epochs and s.mdec_total==uploads,'summary counters incorrect')
 end
 for _,n in ipairs({3,4,8,16}) do
  positive('mdec_complete_epochs_'..n,function(f)f:startup();complete(f,n);logs(f,n,2*n);expect(f.handle.summary().mdec_uploads==2)end)
 end
 positive('mdec_epoch_logging_before_first_transfer',function(f)setup(f,3);logs(f,4,6);expect(f.handle.summary().mdec_uploads==0)end)
 positive('mdec_all_128_bytes_both_tables_after_many_epochs',function(f)setup(f,8);upload(f,1);upload(f,2);logs(f,9,18)end)
 for _,n in ipairs({0,1}) do
  negative('mdec_later_incomplete_reset_'..n,function(f)setup(f);if n==1 then upload(f,1)end;mdecreset(f)end,'incomplete_prior_mdec_epoch')
 end
 negative('mdec_third_upload_same_epoch_direct_dma',function(f)f:startup();complete(f,3);f:mmio(0,0x01000201,f.cfg.mdec_tables[1].address,0x10020,{pc=0x80109d58})end,'mdec_table_count')
 negative('mdec_third_upload_same_epoch_command',function(f)f:startup();complete(f,3);command(f,0x1f801820,f.cfg.mdec_tables[1].command,0x80109d48)end,'mdec_decode_or_unknown_command')
 negative('mdec_table2_before_table1',function(f)setup(f);upload(f,2)end,'mdec_decode_or_unknown_command')
 negative('mdec_table1_repeated_within_epoch',function(f)setup(f);upload(f,1);upload(f,1)end,'mdec_decode_or_unknown_command')
 for _,value in ipairs({0,0x20000000,0x30000000,0x40000002,0xffffffff}) do
  negative('mdec_later_unknown_command_'..value,function(f)setup(f);command(f,0x1f801820,value,0x80109d48)end,'mdec_decode_or_unknown_command')
 end
 negative('mdec_later_missing_command',function(f)setup(f);start(f,{no_command=true})end,'mdec_table_command')
 negative('mdec_later_command_wrong_pc',function(f)setup(f);start(f,{command_pc=0x80008000})end,'unlisted_mdec_command')
 negative('mdec_later_start_wrong_pc',function(f)setup(f);start(f,{pc=0x80008000})end,'mdec_start_pc')
 negative('mdec_later_unknown_mode',function(f)setup(f);start(f,{mode=0x01000200})end,'mdec_mode')
 negative('mdec_later_dma1_rejected',function(f)setup(f);f:mmio(1,0x01000200,0x10000,0x10020)end,'unsupported_dma_channel_1')
 negative('mdec_later_dma1_pending',function(f)setup(f);start(f,{alter=function(x)x:put(0x1f801098,0x1000000)end})end,'mdec_dma1_pending')
 negative('mdec_later_dma0_pending_reset',function(f)setup(f);f:put(0x1f801088,0x1000000);mdecreset(f)end,'mdec_control_with_pending_dma')
 negative('mdec_later_dma1_pending_reset',function(f)setup(f);f:put(0x1f801098,0x1000000);mdecreset(f)end,'mdec_control_with_pending_dma')
 for _,bcr in ipairs({0,0x1001f,0x10021,0x20010})do
  negative('mdec_later_not_exact_bcr_'..bcr,function(f)setup(f);start(f,{bcr=bcr})end,'mdec_exact_32_words')
 end
 negative('mdec_later_wrong_source_command',function(f)setup(f);start(f,{alter=function(x,t)x:put(t.address-4,0)end})end,'mdec_source_command')
 negative('mdec_later_wrong_source_register',function(f)setup(f);start(f,{alter=function(x)x.regs.GPR.n.s1=0 end})end,'mdec_source_register')
 negative('mdec_later_wrong_bcr_register',function(f)setup(f);start(f,{alter=function(x)x.regs.GPR.n.s0=0 end})end,'mdec_bcr_register')
 negative('mdec_later_wrong_caller',function(f)setup(f);start(f,{alter=function(x)x:put(x.regs.GPR.n.sp+24,0)end})end,'mdec_reset_caller')
 for _,index in ipairs({1,2})do for _,offset in ipairs({0,63,127})do
  negative('mdec_later_table'..index..'_wrong_byte_'..offset,function(f)
   setup(f);if index==2 then upload(f,1)end
   upload(f,index,function(x,t)x:put(t.address+offset,(x:get(t.address+offset,1)+1)%256,1)end)
  end,'mdec_constant_table')
 end end
 negative('mdec_later_wrong_source_address',function(f)setup(f);start(f,{address=f.cfg.mdec_tables[1].address+4})end,'mdec_table_address')
 negative('mdec_later_invalid_source_domain',function(f)setup(f);start(f,{address=0x20100000})end,'unsupported_raw_ram_domain')
 negative('mdec_later_full_extent_wrap',function(f)setup(f);start(f,{address=0x801fffc0})end,'ram_mirror_wrap')
 -- These adversarial manifests deliberately move the allowed table: prove the
 -- unchanged full extent/owner guard still applies after table byte validation.
 for _,offset in ipairs({-124,0,828})do
  negative('mdec_later_owner_extent_overlap_'..offset,function(f)
   setup(f);local t=f.cfg.mdec_tables[1];t.address=f.cfg.owner_start+offset
   f:bytes(t.address,t.expected);f:put(t.address-4,t.command);start(f)
  end,'dma_owner_overlap:mdec_constant_table')
 end
 negative('mdec_table_while_carrier_live',function(f)f:beg();mdecreset(f);start(f)end,'mdec_table_without_epoch')
 negative('mdec_later_unlisted_control',function(f)setup(f);command(f,0x1f801824,0x40000000,0x80109c58)end,'unlisted_mdec_control')
 positive('mdec_later_exact_control',function(f)setup(f);command(f,0x1f801824,0x60000000,0x80109c58);upload(f,1);upload(f,2);logs(f,4,8)end)
 for _,segment in ipairs({0,0x80000000,0xa0000000})do for mirror=0,3 do
  positive('mdec_later_ram_alias_'..segment..'_'..mirror,function(f)setup(f);local t=f.cfg.mdec_tables[1];start(f,{address=segment+mirror*0x200000+t.address%0x200000});upload(f,2);logs(f,4,8)end)
 end end
 local function same(a,b)
  if type(a)~='table' or type(b)~='table'then return a==b end
  for k,v in pairs(a)do if not same(v,b[k])then return false end end
  for k in pairs(b)do if a[k]==nil then return false end end;return true
 end
 local function copy(v)local r={};for k,x in pairs(v)do r[k]=type(x)=='table'and copy(x)or x end;return r end
 positive('mdec_multiple_epochs_callbacks_readonly',function(f)
  f:startup();local fire=f.fire
  function f:fire(kind,a,n,c,pc)
   if pc then self.regs.pc=pc end
   local mem,regs=copy(self.mem),copy(self.regs);fire(self,kind,a,n,c,pc)
   expect(same(mem,self.mem)and same(regs,self.regs),'owner callback mutated guest fixture memory/registers')
  end
  complete(f,8);logs(f,8,16)
 end)
end
