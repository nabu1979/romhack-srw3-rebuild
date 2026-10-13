-- SPDX-License-Identifier: MIT
-- Pacing-only observer: guest reads and ordinary controller overrides only.
-- No old host title patch, snapshots, memory writes, or register writes.
local root=assert(os.getenv('TITLE_CLOCK_RUN'))
local cfg=dofile(root..'/config.lua')
local ffi=require('ffi')
ffi.cdef('int fflush(void *stream); int clock_gettime(int clk, void *ts);')
local ts=ffi.new('int64_t[2]')
local function clock() assert(ffi.C.clock_gettime(1,ts)==0);return tonumber(ts[0])*1e9+tonumber(ts[1]) end
local h0=clock()
local function now()return clock()-h0 end
local mem=PCSX.getMemoryAsFile()
local regs=PCSX.getRegisters()
local function u32(a)return tonumber(mem:readU32At(a))end
local function u16(a)return tonumber(mem:readU16At(a))end
local function g(n)return tonumber(regs.GPR.n[n])end
local function cycles()return tonumber(PCSX.getCPUCycles())end
assert(cycles()==0,'Only natural cold boot at zero guest cycles')
assert(PCSX.settings.spu.Speed==1 and PCSX.settings.spu.UseNullSync==false,'Pinned SPU pacing settings')
assert(PCSX.settings.spu.Mute==false and PCSX.settings.spu.Streaming==true,'Actual unmuted SPU/CD output')
local pad=PCSX.SIO0.slots[1].pads[1]
local B=PCSX.CONSTS.PAD.BUTTON
local frame=0;local active=false;local finished=false;local titleStart=nil;local titleReturn=nil;local loopFrame=nil
local raw=nil;local rawBytes=0;local dims=nil;local shotCount=0
local timeline={};local events={};local marks={}
local csv={'vsync,cycles,host_before_ns,host_after_ns,screenshot_ns,enqueue_ns,raw_offset,raw_bytes,width,height,bpp\n'}
local fileAudio=assert(io.open(root..'/game-audio.f32le','rb'))
if cfg.capture then raw=Support.File.open(root..'/frames.raw','TRUNCATE');assert(not raw:failed() and raw:writable())end
local function json(v)
 local t=type(v)
 if t=='number'then assert(v==v and v~=math.huge and v~=-math.huge);return string.format('%.0f',v)end
 if t=='boolean'then return tostring(v)end
 if t=='string'then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','\\r')..'"'end
 if t=='table'then local a={};for k,x in pairs(v)do a[#a+1]=json(tostring(k))..':'..json(x)end;table.sort(a);return '{'..table.concat(a,',')..'}'end
 return 'null'
end
local function emit(kind,extra)
 assert(#events<2000,'Event bound')
 local o={kind=kind,vsync=frame,cycles=cycles(),host_ns=now()}
 if extra then for k,v in pairs(extra)do o[k]=v end end
 events[#events+1]=json(o)..'\n'
end
local function audioMark(kind)
 local hb=now();assert(ffi.C.fflush(nil)==0,'Flush before observed PCM position')
 local n=assert(fileAudio:seek('end'));local ha=now();assert(n%8==0,'f32 stereo PCM alignment')
 marks[#marks+1]=json({kind=kind,vsync=frame,cycles=cycles(),host_before_ns=hb,host_after_ns=ha,bytes=n,sample_frame=n/8})..'\n'
end
local function release()
 for _,b in ipairs({'START','CIRCLE','R1'})do pad.clearOverride(B[b])end
end
local function write(name,data)local f=assert(io.open(root..'/'..name,'wb'));assert(f:write(data));assert(f:close())end
local function stop(reason,code)
 if finished then return end;finished=true;release()
 local ok,err=pcall(function()audioMark('stop');if raw then raw:close();raw=nil end;fileAudio:close()end)
 if not ok then reason=reason..'; close error: '..tostring(err);code=3 end
 emit('complete',{reason=reason,code=code,shot_count=shotCount,raw_bytes=rawBytes,title_start=titleStart,title_return=titleReturn,loop_frame=loopFrame,controller_released=true})
 write('timeline.csv',table.concat(csv));write('events.jsonl',table.concat(events));write('audio-marks.jsonl',table.concat(marks))
 write('stop.json',json({reason=reason,code=code,vsync=frame,cycles=cycles(),shot_count=shotCount,raw_bytes=rawBytes,host_ns=now(),title_start=titleStart,title_return=titleReturn,loop_frame=loopFrame,guest_writes=0,snapshot_restore=false})..'\n')
 print('TITLE_CLOCK_STOP '..reason..' frame='..frame..' code='..code)
 PCSX.quit(code)
end
local function safe(f)
 return function(...)
  if finished then return true end
  local ok,err=pcall(f,...)
  if not ok then emit('observer_error',{error=tostring(err)});stop('observer error',3)end
  return true
 end
end
title_clock_bps={};title_clock_listeners={}
local function bp(a,name,fn)
 title_clock_bps[#title_clock_bps+1]=PCSX.addBreakpoint(a,'Exec',4,name,safe(fn))
end
bp(0x80054274,'Read-only natural EXE identity',function()
 assert(not active,'Duplicate natural EXE entry')
 for a,w in pairs(cfg.code_words)do assert(u32(a)==w,'Known observer instruction identity')end
 active=true;emit('natural_exe_entry')
end)
bp(0x80069d30,'Read-only title VM landmarks',function()
 if not active then return end
 local p=g('v0')
 if p==0x80010c77 then emit('background_entry');audioMark('background_entry')end
 if p==0x80010c87 then assert(not titleStart,'Duplicate title');titleStart=frame;emit('title_start');audioMark('title_start')end
 if p==0x80010c8c then assert(titleStart and not titleReturn,'Title return order');titleReturn=frame;emit('title_return');audioMark('title_return')end
 if p==0x80010cc8 or p==0x80010ccd then emit(p==0x80010cc8 and 'event_call' or 'event_return')end
end)
bp(0x8008881c,'Read-only first map-loop terminal',function()
 if not active or u32(0x8013bf78)~=0x80010d03 then return end
 assert(titleStart and titleReturn and not loopFrame,'Terminal title order')
 loopFrame=frame;release();emit('first_map_loop_setup',{pad_pressed=u16(0x801557e2),pad_held=u16(0x801557e4)});audioMark('first_map_loop_setup')
end)
bp(0x80095758,'Unexpected battle boundary',function()if active then stop('unexpected battle',4)end end)
for _,row in ipairs({{0x80055d20,'bgm_sequence_play'},{0x80055dc4,'bgm_sequence_volume'},{0x800a5bdc,'title_voice_handler'}})do
 bp(row[1],row[2],function()if active then emit(row[2],{a0=g('a0'),a1=g('a1')})end end)
end
local fixed={{3900,'START',true},{3930,'START',false},{4500,'START',true},{4530,'START',false},{5400,'CIRCLE',true},{5430,'CIRCLE',false},{6200,'R1',true},{6260,'R1',false},{8400,'R1',true},{8450,'R1',false},{8430,'START',true},{8445,'START',false}}
title_clock_listeners[#title_clock_listeners+1]=PCSX.Events.createEventListener('GPU::Vsync',safe(function()
 frame=frame+1
 local hb=now();local c=cycles();local sn=0;local en=0;local off=rawBytes;local size=0;local w=0;local h=0;local bpp=-1
 if frame>=cfg.first_frame and cfg.capture then
  local ss=PCSX.GPU.takeScreenShot();local hs=now();sn=hs-hb
  w=tonumber(ss.width);h=tonumber(ss.height);bpp=tonumber(ss.bpp);size=ss.data.size
  assert(w>0 and h>0 and w<=1024 and h<=512 and (bpp==0 or bpp==1),'Screenshot shape')
  assert(size==w*h*(bpp==0 and 2 or 3),'Raw byte length')
  if dims then assert(w==dims[1] and h==dims[2] and bpp==dims[3],'Video mode changed inside capture')else dims={w,h,bpp}end
  assert(shotCount<9001 and rawBytes+size<=2*1024*1024*1024,'Capture bound')
  raw:writeMoveSlice(ss.data);local he=now();en=he-hs
  assert(not raw:failed(),'Raw output failed')
  rawBytes=rawBytes+size;shotCount=shotCount+1
 end
 local ha=now()
 csv[#csv+1]=string.format('%d,%.0f,%.0f,%.0f,%.0f,%.0f,%.0f,%d,%d,%d,%d\n',frame,c,hb,ha,sn,en,off,size,w,h,bpp)
 if frame%60==0 or frame==cfg.first_frame then audioMark(frame==cfg.first_frame and 'capture_start' or 'periodic')end
 if frame%600==0 then print('TITLE_CLOCK_PROGRESS frame='..frame..' wall_ms='..math.floor(ha/1e6))end
 if loopFrame and frame>=loopFrame+1 then audioMark('capture_end');stop('first map-loop setup plus one VSync',0);return end
 for _,a in ipairs(fixed)do if frame==a[1]then if a[3]then pad.setOverride(B[a[2]])else pad.clearOverride(B[a[2]])end;emit('controller',{button=a[2],down=a[3]})end end
 if frame>=8700 then
  if frame%80==30 then pad.setOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=true})
  elseif frame%80==40 then pad.clearOverride(B.CIRCLE);emit('controller',{button='CIRCLE',down=false})end
 end
 if frame>=cfg.frame_bound then stop('VSync bound before terminal',2)end
end))
emit('observer_armed',{capture=cfg.capture,first_frame=cfg.first_frame,frame_bound=cfg.frame_bound,spu_speed=PCSX.settings.spu.Speed,null_sync=PCSX.settings.spu.UseNullSync})
