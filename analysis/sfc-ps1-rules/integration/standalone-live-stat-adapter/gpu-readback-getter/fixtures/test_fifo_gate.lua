local M=dofile(assert(os.getenv('FIXTURE_SOURCE'))..'/fifo_gate.lua')
local n=0
local function fresh()
 return {enabled=true,width=4,address=0x1f8010a8,cause='Lua Breakpoint',opcode=0xad090008,pending=0x01000200,dpcr_enabled=true,mode_ok=true,bcr=0x10004,madr=0x30000,token='same',fifo={ok=true,value=8,confirm=8,token='same',confirm_token='same'},protected={{start=0x40000,stop=0x40340},{start=0x50000,stop=0x50400}}}
end
local function check(name,change,want,reason)
 local v=fresh();change(v);local ok,r=M.check(v);n=n+1
 if ok~=want or(not ok and r~=reason)then error(name..': '..tostring(ok)..' '..tostring(r))end
 if ok and(r.bytes~=16 or r.words~=4 or r.stop-r.start~=16)then error(name..': extent')end
end
for _,f in ipairs({0,8,16})do check('F'..f,function(v)v.fifo.value=f;v.fifo.confirm=f end,true)end
for _,a in ipairs({0,0x1ffff0,0x3ffff0,0x7ffff0,0x80030000,0x80630000,0xa0030000})do check('address '..a,function(v)v.madr=a end,true)end
check('owner exact before',function(v)v.madr=0x3fff0 end,true)
check('owner exact after',function(v)v.madr=0x40340 end,true)
local cases={
 {'disabled_handle',function(v)v.enabled=false end,'disabled_handle'},
 {'wrong_width',function(v)v.width=2 end,'not_starting_sw'},
 {'wrong_address',function(v)v.address=0x1f8010e8 end,'not_starting_sw'},
 {'wrong_cause',function(v)v.cause='DMA channel 2 write' end,'not_starting_sw'},
 {'wrong_opcode',function(v)v.opcode=0 end,'not_starting_sw'},
 {'mode',function(v)v.pending=0x01000201 end,'chcr_mode'},
 {'dpcr',function(v)v.dpcr_enabled=false end,'dma_disabled'},
 {'settings',function(v)v.mode_ok=false end,'emulator_mode'},
 {'bcr_negative',function(v)v.bcr=-1 end,'bcr_domain'},
 {'bcr_fractional',function(v)v.bcr=1.5 end,'bcr_domain'},
 {'zero_hi',function(v)v.bcr=4 end,'zero_count'},
 {'zero_lo',function(v)v.bcr=0x10000 end,'zero_count'},
 {'overflow',function(v)v.bcr=0xffffffff end,'count_overflow'},
 {'madr_domain',function(v)v.madr=0x20030000 end,'madr_domain'},
 {'madr_domain_boundary',function(v)v.madr=0x800000 end,'madr_domain'},
 {'madr_fractional',function(v)v.madr=0.5 end,'madr_domain'},
 {'unaligned',function(v)v.madr=0x30001 end,'madr_alignment'},
 {'wrap',function(v)v.madr=0x1ffff4 end,'ram_wrap'},
 {'unknown',function(v)v.fifo=nil end,'fifo_unknown_or_error'},
 {'error',function(v)v.fifo.ok=false end,'fifo_unknown_or_error'},
 {'missing_token',function(v)v.token=nil;v.fifo.token=nil;v.fifo.confirm_token=nil end,'fifo_stale'},
 {'empty_token',function(v)v.token='';v.fifo.token='';v.fifo.confirm_token=''end,'fifo_stale'},
 {'stale',function(v)v.fifo.token='old' end,'fifo_stale'},
 {'confirm_stale',function(v)v.fifo.confirm_token='old' end,'fifo_stale'},
 {'negative',function(v)v.fifo.value=-4 end,'fifo_invalid'},
 {'nan',function(v)v.fifo.value=0/0 end,'fifo_invalid'},
 {'inf',function(v)v.fifo.value=math.huge end,'fifo_invalid'},
 {'changed',function(v)v.fifo.confirm=16 end,'fifo_changed'},
 {'odd18',function(v)v.fifo.value=18;v.fifo.confirm=18 end,'fifo_alignment'},
 {'excess20',function(v)v.fifo.value=20;v.fifo.confirm=20 end,'fifo_excess'},
 {'missing_owner',function(v)v.protected={}end,'protected_missing'},
 {'malformed_owner',function(v)v.protected[1].stop=v.protected[1].start end,'protected_invalid'},
 {'owner_left',function(v)v.madr=0x3fff8 end,'protected_overlap'},
 {'owner_right',function(v)v.madr=0x40338 end,'protected_overlap'},
 {'owner_inside',function(v)v.madr=0x40004 end,'protected_overlap'},
 {'owner_containment',function(v)v.madr=0x3fffc;v.bcr=0x10100 end,'protected_overlap'},
 {'carrier',function(v)v.madr=0x50000 end,'protected_overlap'},
}
for _,c in ipairs(cases)do check(c[1],c[2],false,c[3])end
print('GATE_HOST_PASS '..n)
return n
