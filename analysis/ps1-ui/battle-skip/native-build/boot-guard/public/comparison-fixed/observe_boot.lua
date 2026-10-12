-- SPDX-License-Identifier: MIT
-- Read-only finite stage observer. Exits host synchronously at target entry,
-- before the breakpoint callback returns and before original bootstrap runs.
local root=assert(os.getenv('PS1_BOOT_GUARD'))
local m=dofile(root..'/manifest.lua');local L=m.labels;local C=m.contract
local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters();local bit=require('bit');local ffi=require('ffi')
ffi.cdef[[typedef struct { long tv_sec; long tv_nsec; } boot_timespec; int clock_gettime(int, boot_timespec *); void _exit(int);]]
local stamp=ffi.new('boot_timespec[1]')
local function wall()assert(ffi.C.clock_gettime(1,stamp)==0);return tonumber(stamp[0].tv_sec)+tonumber(stamp[0].tv_nsec)*1e-9 end
local wall0=wall();local bps={};_G.PS1_BOOT_GUARD_HANDLES=bps;local events={};local calls={};local active={};local returns={};local initial=nil;local flushes=0;local init=false;local stores=0;local starts=0
local body_dma={writes=0,bytes=0}
local keep={'ra','gp','a0','a1','s0','s1','s2','s3','s4','s5','s6','s7','s8','sp'}
local function g(r)return tonumber(regs.GPR.n[r])end
local function sr()return tonumber(regs.CP0.r[12])end
local function u32(a)return tonumber(mem:readU32At(a))end
local ram=ffi.cast('const uint8_t*',PCSX.getMemPtr())
local function bytes(a,n)assert(a>=0x80000000 and a+n<=0x80200000,'Read-only RAM range');return ffi.string(ram+bit.band(a,0x1fffff),n)end
local function json(v)
 if type(v)=='table'then local arr=#v>0;local x={};for k,a in pairs(v)do x[#x+1]=(arr and ''or '"'..tostring(k)..'":')..json(a)end;return(arr and '['or'{')..table.concat(x,',')..(arr and ']'or'}')
 elseif type(v)=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"'else return tostring(v)end
end
local function event(name)local e={name=name,cycles=tonumber(PCSX.getCPUCycles()),wall_seconds=wall()-wall0,pc=tonumber(regs.pc),sr=sr()};events[#events+1]=e;return e end
local function context()local t={sr=sr(),hi=tonumber(regs.GPR.n.hi),lo=tonumber(regs.GPR.n.lo)};for _,r in ipairs({'r0','at','v0','v1','a0','a1','a2','a3','t0','t1','t2','t3','t4','t5','t6','t7','s0','s1','s2','s3','s4','s5','s6','s7','t8','t9','k0','k1','gp','sp','s8','ra'})do t[r]=g(r)end;return t end
local function save(name,s)local f=assert(io.open(root..'/'..name,'wb'));f:write(s);f:close()end
local function finish(ok,why)
 event('host_stop');save('observed.json',json({passed=ok,reason=why or '',case=m.case,initial=initial,final=context(),events=events,io=calls,body_dma=body_dma,flushes=flushes,initialized=init,patch_stores=stores,starts=starts,stop_pc=tonumber(regs.pc),host_ram_or_register_writes=0,snapshot_restore=false,synchronous_exit_before_callback_return=true})..'\n')
 print('BOOT GUARD '..(ok and 'PASS'or'FAIL')..' '..(why or''));io.stdout:flush();io.stderr:flush();ffi.C._exit(ok and 0 or 3)
end
local function add(pc,name,fn)bps[#bps+1]=PCSX.addBreakpoint(pc,'Exec',4,name,function()local ok,err=xpcall(fn,debug.traceback);if not ok then finish(false,err)end;return true end)end
bps[#bps+1]=PCSX.addBreakpoint(bit.band(C.load,0x1fffff),'Write',C.size,'read-only target body DMA timing',function(a,n,c)
 if tostring(c)=='DMA channel 3 write'then
  local address=bit.band(tonumber(a),0x1fffff);local width=tonumber(n);local now={cycles=tonumber(PCSX.getCPUCycles()),wall_seconds=wall()-wall0,address=address,bytes=width}
  if not body_dma.first then body_dma.first=now end;body_dma.last=now;body_dma.writes=body_dma.writes+1;body_dma.bytes=body_dma.bytes+width
 end;return true
end)
local expected_body_file=assert(io.open(root..'/expected-body.bin','rb'));local expected_body=expected_body_file:read('*a');expected_body_file:close();assert(#expected_body==C.size)
local function capture_entry()
 local actual=bytes(C.load,C.size);assert(actual==expected_body,'Complete loaded BOOT body identity at entry')
 save('entry-body.bin',actual);save('entry-ram.bin',bytes(0x80000000,0x200000))
end
if m.baseline then
 add(C.entry,'baseline target entry STOP',function()
  event('target_entry');if m.proof_t0_expected then assert(g('t0')==m.proof_t0_expected,'First target instruction has not executed')end;initial=context();assert(bit.band(u32(0x1f8010b8),0x01000000)==0,'Baseline entry DMA idle');capture_entry();finish(true,'Baseline loaded BOOT verified; synchronous stop before entry instruction')
 end)
 print('BASELINE BOOT OBSERVER READY');io.stdout:flush();return
end
local expected_file=assert(io.open(root..'/expected-aux.bin','rb'));local expected=expected_file:read('*a');expected_file:close();assert(#expected==4096)
local initialized_file=assert(io.open(root..'/expected-initialized.bin','rb'));local initialized=initialized_file:read('*a');initialized_file:close();assert(#initialized==4096)
add(L.entry,'boot wrapper entry',function()starts=starts+1;assert(starts==1);initial=context();event('wrapper_entry')end)
for _,stage in ipairs({'header_crc_begin','header_crc_end','target_body_read','body_crc_begin','body_crc_end','target_preimage_begin','target_preimage_verified','target_valid','aux_crc_begin','aux_crc_end','aux_validated','preimage_verified','state_init_done','publication_done'})do
 if L[stage]then add(L[stage],stage,function()event(stage)
  if stage=='aux_validated'then assert(bytes(0x801f6004,4096)==expected,'Whole aux bytes before initialization');save('loaded-aux.bin',bytes(0x801f6004,4096))end
  if stage=='state_init_done'then assert(init and bytes(0x801f6004,4096)==initialized,'Initialized whole owner identity');save('initialized-aux.bin',bytes(0x801f6004,4096))end
 end)end
end
for _,kind in ipairs({'open','read','close','flush'})do
 add(L[kind],'boot '..kind,function()
  assert(initial,'I/O before wrapper entry');local ret=g('ra');assert(not active[ret],'Overlapping wrapper I/O')
  local e=event(kind..'_begin');e.kind=kind;e.return_pc=ret;e.a0=g('a0');e.a1=g('a1');e.a2=g('a2');active[ret]=e;calls[#calls+1]=e
  if kind=='flush'then flushes=flushes+1 end
  if not returns[ret]then returns[ret]=true;add(ret,kind..' return',function()
   local e=assert(active[ret],'Return without I/O');active[ret]=nil;local now=event(e.kind..'_end');e.return_cycles=now.cycles;e.return_wall_seconds=now.wall_seconds;e.result=g('v0');e.dma3_chcr=u32(0x1f8010b8);e.sr_after=sr()
   if e.kind=='read'then assert(bit.band(e.dma3_chcr,0x01000000)==0,'CD DMA active after read return')end
  end)end
 end)
end
add(L.state_init,'boot init',function()assert(flushes==1 and bit.band(sr(),0x401)==0,'Init flush/critical ordering');init=true;event('state_init')end)
add(L.publish+16,'boot patch store',function()assert(init,'Publish before init');stores=stores+1 end)
add(C.entry,'target entry STOP before instruction',function()
 event('target_entry');capture_entry();if m.entry_instruction_proof then assert(u32(C.entry)==0x3c088001 and g('t0')==0,'Synthetic first LUI has not executed')end;assert(initial,'No wrapper');for _,r in ipairs(keep)do assert(initial[r]==g(r),'Register restoration '..r)end;assert(initial.sr==sr(),'Whole SR restoration');assert(not next(active),'Outstanding BIOS I/O')
 local success=m.expect_success;assert(init==success,'Expected initialization path');assert(stores==(success and 11 or 0),'All-or-none 11 patch stores');assert(flushes==(success and 2 or 1),'Flush count')
 for i,p in ipairs(C.patches)do local want=(m.expected_final_patches and m.expected_final_patches[i])or(success and p[3]or p[2]);assert(u32(p[1])==want,'Installed patch/preimage')end
 local opens,closes=0,0;for _,e in ipairs(calls)do if e.kind=='open'and e.result<0x80000000 then opens=opens+1 end;if e.kind=='close'then closes=closes+1 end end;assert(opens==closes,'FD cleanup')
 if success then assert(bytes(0x801f6004,4096)==initialized,'Final initialized owner');save('handoff-aux.bin',bytes(0x801f6004,4096))end
 assert(not m.expect_stop,'Expected fail-closed target stop');if m.guard_mode=='reduced-v2' then local verified=false;for _,ev in ipairs(events)do if ev.name=='target_preimage_verified'then verified=true end end;assert(verified,'Target entered without first preimage gate')end;finish(true,'Stopped before original/self-authored target entry instruction')
end)
add(L.diagnostic_stop,'diagnostic stop',function()assert(m.expect_stop and not init and stores==0 and flushes==0,'Unexpected diagnostic path');assert(not next(active));local opens,closes=0,0;for _,e in ipairs(calls)do if e.kind=='open'and e.result<0x80000000 then opens=opens+1 end;if e.kind=='close'then closes=closes+1 end end;assert(opens==closes,'Diagnostic FD cleanup');if m.corrupt_preimage then assert(opens==1 and closes==1 and #calls==4,'Damaged target must stop before auxiliary I/O')end;finish(true,'Fail-closed diagnostic before target entry')end)
print('BOOT GUARD OBSERVER READY');io.stdout:flush()
