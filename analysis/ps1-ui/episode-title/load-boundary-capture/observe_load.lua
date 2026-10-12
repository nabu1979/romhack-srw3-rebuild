-- SPDX-License-Identifier: MIT
-- Read-only bounded load profiler. No snapshots, instruction patches, register writes,
-- media writes, wait bypass, or resource payload exports. Controller input is scripted.
local root=assert(os.getenv('PS1_LOAD_RUN'));local cfg=dofile(root..'/config.lua')
local ffi=require('ffi');local bit=require('bit');local mem=PCSX.getMemoryAsFile();local regs=PCSX.getRegisters()
local ram=ffi.cast('const uint8_t*',PCSX.getMemPtr());local pad=PCSX.SIO0.slots[1].pads[1];local B=PCSX.CONSTS.PAD.BUTTON
ffi.cdef('int clock_gettime(int clk, void *ts);')
local ts=ffi.new('int64_t[2]');local function host()assert(ffi.C.clock_gettime(1,ts)==0);return tonumber(ts[0])*1000000000+tonumber(ts[1])end
local events=assert(io.open(root..'/events.jsonl','wb'));events:setvbuf('full',262144)
local function read(n)local f=assert(io.open(root..'/'..n,'rb'));local b=f:read('*a');f:close();return b end
local expected=read('expected-exe.payload')
local ready=false;local scoped=false;local finished=false;local frame=0;local seq=0;local nextId=0
local stack={};local routes={};local handles={};local lastCycle=nil;local observerNs=0;local callbackCount=0;local currentRead=nil
load_capture_bps=handles;load_capture_listeners={}
local function g(n)return tonumber(regs.GPR.n[n])end
local function u8(a)return tonumber(mem:readU8At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function u32(a)return tonumber(mem:readU32At(a))end
local function valid(a,n)return a>=0x80000000 and a+n<=0x80200000 end
local function bytes(a,n)assert(valid(a,n),'RAM range');return ffi.string(ram+bit.band(a,0x1fffff),n)end
local function cycle()
 local n=tonumber(PCSX.getCPUCycles());assert(not lastCycle or n>=lastCycle,'Guest cycle reset/wrap; refuse negative durations');lastCycle=n;return n
end
local function json(x)
 if type(x)=='number'then return string.format('%.0f',x)end
 if type(x)=='boolean'then return tostring(x)end
 if type(x)=='string'then return '"'..x:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r')..'"'end
 if type(x)=='table'then local t={};for k,v in pairs(x)do t[#t+1]=json(tostring(k))..':'..json(v)end;table.sort(t);return '{'..table.concat(t,',')..'}'end
 return 'null'
end
local function state()
 return {vm_argument=u32(0x8013bf78),vm_opcode=u32(0x8013bf7c),vm_depth=u32(0x8013bf98),
 async_pending=u32(0x80150d54),async_state=u32(0x80150d50),sync_remaining=u32(0x80125984),sync_handshake=u32(0x80125994),
 sync_destination=u32(0x80125978),sync_words_per_sector=u32(0x80125980),sync_sector_cursor=u32(0x80125990)}
end
local function stackIds()local t={};for i,x in ipairs(stack)do t[i]=x.id end;return t end
local function emit(kind,x)
 seq=seq+1;assert(seq<=16000,'Trace event bound');local o={seq=seq,kind=kind,frame=frame,cycles=cycle(),host_monotonic_ns=host(),cpu_pc=tonumber(regs.pc),sp=g('sp'),stack=stackIds()}
 if ready then o.state=state()end;if x then for k,v in pairs(x)do o[k]=v end end
 events:write(json(o)..'\n');if seq%512==0 then events:flush()end;return o
end
local function verifyGates()for a,w in pairs(cfg.gates)do assert(u32(a)==w,'Original instruction gate '..string.format('%08x',a))end end
local function finish(reason,code)
 if finished then return end;finished=true
 for _,name in ipairs({'START','R1','CIRCLE'})do pad.clearOverride(B[name])end
 local ok,err=pcall(function()
  if ready then verifyGates()end
  emit('complete',{reason=reason,success=code==0,open_calls=#stack,observer_callback_ns=observerNs,observer_callback_count=callbackCount,ram_writes=0,register_writes=0,snapshot_restore=false})
  events:flush();events:close()
  if ready then local ss=PCSX.GPU.takeScreenShot();local f=assert(io.open(root..'/final.pixels','wb'));f:write(tostring(ss.data));f:close();f=assert(io.open(root..'/final.json','wb'));f:write(json({width=tonumber(ss.width),height=tonumber(ss.height),bpp=tonumber(ss.bpp),frame=frame})..'\n');f:close()end
 end)
 if not ok then print('FINAL ERROR '..tostring(err));code=3 end
 PCSX.quit(code)
end
local function safe(fn)
 if finished then return end
 local start=host();callbackCount=callbackCount+1
 local ok,err=pcall(fn);observerNs=observerNs+host()-start
 if not ok then print('LOAD OBSERVER ERROR '..tostring(err));pcall(function()emit('observer_error',{error=tostring(err)})end);finish('observer_error',3)end
end
local onReturn
local function bp(a,fn)
 if not routes[a]then
  routes[a]={};handles[#handles+1]=PCSX.addBreakpoint(a,'Exec',4,'load '..string.format('%08x',a),function()
   safe(function()
    if ready and scoped and onReturn then onReturn(a)end
    for _,f in ipairs(routes[a])do if not finished then f()end end
   end);return true
  end)
 end
 if fn then routes[a][#routes[a]+1]=fn end
end
local function ancestor(name)
 for i=#stack,1,-1 do if stack[i].name==name then return stack[i]end end
end
local function readPhase(ra)
 if ra==0x800589b0 or ra==0x800589bc then return 'index_header'end
 if ra==0x80058b3c or ra==0x80058b48 then return 'payload'end
 return 'other'
end
local function bcd(n)assert(bit.band(n,15)<10 and bit.rshift(n,4)<10,'BCD');return bit.rshift(n,4)*10+bit.band(n,15)end
local function msf(a)
 assert(valid(a,3),'MSF address');local m,s,f=u8(a),u8(a+1),u8(a+2);local seconds=bcd(s);local frames=bcd(f)
 assert(seconds<60 and frames<75,'MSF range');return {minute=m,second=s,sector=f,lba=(bcd(m)*60+seconds)*75+frames-150}
end
local function enter(name,address)
 if not ready or not scoped then return end
 nextId=nextId+1;assert(nextId<6000 and #stack<40,'Call bound')
 local x={id=nextId,name=name,address=address,return_pc=g('ra'),entry_sp=g('sp'),a0=g('a0'),a1=g('a1'),a2=g('a2'),a3=g('a3'),parent=stack[#stack]and stack[#stack].id or 0}
 assert(valid(x.return_pc,4)and x.return_pc%4==0 and valid(x.entry_sp,32),'Call/return RAM bound')
 if name=='indexed_read'then
  x.file_id=bit.band(x.a0,255);assert(x.file_id<32,'file id');x.index=x.a2;x.metadata_pointer=u32(0x8011d0b8+x.file_id*4);x.work_buffer=x.a3;x.output_buffer=u32(x.entry_sp+16)
 elseif name=='whole_read'then x.file_id=bit.band(x.a0,255);x.offset=x.a1;x.work_buffer=x.a2;x.requested_bytes=x.a3
 elseif name=='archive_read'then x.size_argument=u32(x.entry_sp+16);x.work_buffer=u32(x.entry_sp+20);x.output_buffer=u32(x.entry_sp+24)
 elseif name=='cd_read'then
  x.phase=readPhase(x.return_pc);x.sectors=x.a0;x.destination=x.a1;x.mode=x.a2;x.location=msf(0x80150d74);x.byte_offset=u32(0x80150d7c)
  local wrapper=ancestor('indexed_read')or ancestor('whole_read');if wrapper then x.resource_call=wrapper.id;x.file_id=wrapper.file_id;x.index=wrapper.index;x.metadata_pointer=wrapper.metadata_pointer end
  assert(x.sectors>0 and x.sectors<=2048 and valid(x.destination,x.sectors*2048),'CD buffer/sector bound');currentRead=x.id
 elseif name=='cd_wait'then x.phase=readPhase(x.return_pc);x.read_id=currentRead
 elseif name=='decode'then assert(valid(x.a0,1)and valid(x.a1,1),'Decode pointers')
 elseif name=='cd_control'then x.command=bit.band(x.a0,255);if x.command==2 and x.a1~=0 then x.location=msf(x.a1)end
 elseif name=='gpu_load_image'or name=='gpu_store_image'or name=='gpu_move_image'then
  assert(valid(x.a0,8),'GPU rectangle');x.rectangle={x=u16(x.a0),y=u16(x.a0+2),w=u16(x.a0+4),h=u16(x.a0+6)};x.requested_transfer_bytes=x.rectangle.w*x.rectangle.h*2
 end
 stack[#stack+1]=x;bp(x.return_pc);local o=emit('enter',x);x.start_cycles=o.cycles;x.start_frame=o.frame
end
onReturn=function(a)
 local x=stack[#stack];if not x then return end
 if x.return_pc~=a or x.entry_sp~=g('sp')then
  for i=1,#stack-1 do assert(stack[i].return_pc~=a or stack[i].entry_sp~=g('sp'),'Non-LIFO instrumented return')end
  return
 end
 local extra={id=x.id,name=x.name,return_value=g('v0'),return_pc=a,parent=x.parent}
 if x.name=='decode'then
  assert(u32(0x801576c4)==x.a0 and u32(0x801576c0)==x.a1,'Decoder start identity')
  extra.input_bytes=u32(0x801576cc)-x.a0;extra.output_bytes=u32(0x801576c8)-x.a1
  assert(extra.input_bytes>=0 and extra.output_bytes>=0 and valid(x.a0,extra.input_bytes)and valid(x.a1,extra.output_bytes),'Decoder size bound')
  assert(extra.output_bytes==g('v0')and extra.output_bytes==u32(0x801576d0),'Decoder size return')
 end
 local o=emit('return',extra);assert(o.cycles>=x.start_cycles,'Negative call cycles');stack[#stack]=nil
end
for address,name in pairs(cfg.functions)do bp(address,function()enter(name,address)end)end
bp(0x80054274,function()
 assert(not ready,'Duplicate EXE entry');assert(bytes(0x80010000,#expected)==expected,'Natural native EXE bytes');ready=true;verifyGates();emit('native_exe_verified',{payload_bytes=#expected,ram_writes=0})
end)
bp(0x80069d30,function()
 if not ready then return end;local p=g('v0');if not valid(p,1)then return end
 if p==cfg.begin_fetch then assert(not scoped,'Repeated scope start');verifyGates();scoped=true;emit('window_start',{fetch=p,opcode=u8(p)})end
 if scoped then
  emit('vm_fetch',{fetch=p,opcode=u8(p)})
  if p==cfg.black_tail_end_fetch then emit('black_tail_boundary',{fetch=p})end
  if p==cfg.stop_fetch then
   assert(#stack==0,'Open calls at stop');assert(u32(0x80150d54)==0 and u32(0x80150d50)==2,'Async load still pending');assert(u32(0x80125984)==0 and u32(0x80125994)==0,'Sync load still pending')
   emit('load_window_complete',{fetch=p,before_title=true});finish('First-episode loaders completed; before title/background transition',0)
  end
 end
end)
for _,pair in ipairs({{0x80100544,'sector_callback'},{0x80100694,'sector_committed'},{0x801007f0,'sector_committed_alt'},{0x80100534,'handshake_clear'},{0x80100cd4,'handshake_timeout_clear'},{0x800589bc,'header_read_complete'},{0x80058b48,'payload_read_complete'}})do
 local a,name=pair[1],pair[2];bp(a,function()if scoped then emit(name,{read_id=currentRead,a0=g('a0'),a1=g('a1'),return_value=g('v0')})end end)
end
bp(0x8008881c,function()if ready then finish('Unexpected late map-loop guard',4)end end)
bp(0x80095758,function()if ready then finish('Unexpected battle guard',4)end end)
local fixed={{3900,'START',true},{3930,'START',false},{4500,'START',true},{4530,'START',false},{5400,'CIRCLE',true},{5430,'CIRCLE',false},{6200,'R1',true},{6260,'R1',false},{8400,'R1',true},{8450,'R1',false},{8430,'START',true},{8445,'START',false}}
load_capture_listeners[#load_capture_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',function()
 safe(function()
  frame=frame+1
  for _,x in ipairs(fixed)do if frame==x[1]then if x[3]then pad.setOverride(B[x[2]])else pad.clearOverride(B[x[2]])end;emit('controller',{button=x[2],down=x[3]})end end
  if frame>=8700 then if frame%80==30 then pad.setOverride(B.CIRCLE)elseif frame%80==40 then pad.clearOverride(B.CIRCLE)end end
  if scoped then emit('vsync',{interrupted_pc=tonumber(regs.pc),read_id=currentRead})elseif frame%600==0 then emit('boot_progress')end
  if frame>=cfg.frames then finish('Frame bound before load completion',2)end
 end)
end)
emit('observer_armed',{snapshot_restore=false,ram_writes=0,register_writes=0,cycles_unit='Redux guest cycle',host_time_includes_observer=true})
